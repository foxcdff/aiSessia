import csv
from datetime import datetime, time, timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from .models import Service, Vehicle, Booking, RefreshSession, AuditLog, User
from .permissions import IsAdminRole, IsMechanicOrAdmin, IsClientOrAdmin
from .serializers import (UserSerializer, RegisterSerializer, LoginSerializer, ServiceSerializer,
    VehicleSerializer, BookingSerializer, BookingCreateSerializer, StatusSerializer, AuditLogSerializer)
from .services import create_booking, change_booking_status

UserModel = get_user_model()

def token_pair(user):
    refresh = RefreshToken.for_user(user)
    raw = str(refresh)
    RefreshSession.objects.create(user=user, token_hash=RefreshSession.hash_token(raw), expires_at=timezone.now() + settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'])
    return {'access': str(refresh.access_token), 'refresh': raw}

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data); serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'user': UserSerializer(user).data, 'tokens': token_pair(user)}, status=201)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        serializer = LoginSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        return Response({'user': UserSerializer(user).data, 'tokens': token_pair(user)})

class RefreshView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        raw = request.data.get('refresh', '')
        try:
            token = RefreshToken(raw)
            session = RefreshSession.objects.get(token_hash=RefreshSession.hash_token(raw), user_id=token['user_id'], revoked_at__isnull=True, expires_at__gt=timezone.now())
            return Response({'access': str(token.access_token)})
        except (TokenError, KeyError, RefreshSession.DoesNotExist):
            return Response({'detail': 'Refresh-токен недействителен или отозван'}, status=401)

class LogoutView(APIView):
    def post(self, request):
        raw = request.data.get('refresh', '')
        if raw:
            RefreshSession.objects.filter(user=request.user, token_hash=RefreshSession.hash_token(raw), revoked_at__isnull=True).update(revoked_at=timezone.now())
        return Response(status=204)

class MeView(APIView):
    def get(self, request): return Response(UserSerializer(request.user).data)

class ServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceSerializer
    queryset = Service.objects.all()
    def destroy(self, request, *args, **kwargs):
        service = self.get_object()
        service.is_active = False
        service.save(update_fields=['is_active'])
        return Response(status=204)
    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsAdminRole()]
        return [permissions.AllowAny()]
    def get_queryset(self):
        qs = Service.objects.all()
        if not (self.request.user.is_authenticated and (self.request.user.role == 'admin' or self.request.user.is_superuser)):
            qs = qs.filter(is_active=True)
        search = self.request.query_params.get('search')
        category = self.request.query_params.get('category')
        if search: qs = qs.filter(name__icontains=search) | qs.filter(description__icontains=search)
        if category: qs = qs.filter(category=category)
        return qs.order_by('category', 'name')

class VehicleViewSet(viewsets.ModelViewSet):
    serializer_class = VehicleSerializer
    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsClientOrAdmin()]
        return [permissions.IsAuthenticated()]
    def get_queryset(self):
        if self.request.user.role == User.Role.ADMIN: return Vehicle.objects.select_related('owner').all()
        return Vehicle.objects.filter(owner=self.request.user)
    def perform_create(self, serializer): serializer.save(owner=self.request.user)

class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    queryset = Booking.objects.select_related('client', 'mechanic', 'service', 'vehicle')
    def get_queryset(self):
        user = self.request.user
        qs = self.queryset
        if user.role == User.Role.CLIENT: return qs.filter(client=user)
        if user.role == User.Role.MECHANIC: return qs.filter(mechanic=user)
        return qs.all()
    def update(self, request, *args, **kwargs):
        raise PermissionDenied('Изменение записи напрямую запрещено')
    def partial_update(self, request, *args, **kwargs):
        raise PermissionDenied('Изменение записи напрямую запрещено')
    def destroy(self, request, *args, **kwargs):
        raise PermissionDenied('Удаление записи запрещено; используйте отмену')
    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.CLIENT:
            raise PermissionDenied('Создавать запись может только клиент')
        serializer = BookingCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        booking = create_booking(client=request.user, mechanic_id=data['mechanic'].id, service=data['service'], vehicle=data['vehicle'], start_at=data['start_at'], comment=data.get('comment', ''))
        return Response(BookingSerializer(booking).data, status=201)
    @action(detail=True, methods=['post'], url_path='status')
    def set_status(self, request, pk=None):
        booking = self.get_object()
        serializer = StatusSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        updated = change_booking_status(booking=booking, actor=request.user, new_status=serializer.validated_data['status'])
        return Response(BookingSerializer(updated).data)

class MechanicListView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        qs = User.objects.filter(role=User.Role.MECHANIC, is_active=True).order_by('id')
        return Response([{'id': x.id, 'name': x.get_full_name() or x.email, 'email': x.email} for x in qs])

class AvailabilityView(APIView):
    def get(self, request):
        mechanic_id = request.query_params.get('mechanic')
        date_value = request.query_params.get('date')
        if not mechanic_id or not date_value: raise ValidationError('Укажите mechanic и date')
        try: day = datetime.strptime(date_value, '%Y-%m-%d').date()
        except ValueError: raise ValidationError('Дата должна быть в формате YYYY-MM-DD')
        start = timezone.make_aware(datetime.combine(day, time.min))
        end = start + timedelta(days=1)
        bookings = Booking.objects.filter(mechanic_id=mechanic_id, status__in=['created','confirmed'], start_at__lt=end, end_at__gt=start).values('start_at','end_at')
        return Response(list(bookings))

class AdminUsersView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAdminRole]
    queryset = User.objects.all().order_by('id')

class AdminUserRoleView(APIView):
    permission_classes = [IsAdminRole]
    def patch(self, request, pk):
        try: user = User.objects.get(pk=pk)
        except User.DoesNotExist: raise NotFound()
        role = request.data.get('role')
        if role not in User.Role.values: raise ValidationError({'role': 'Недопустимая роль'})
        user.role = role; user.save(update_fields=['role'])
        if role == User.Role.MECHANIC:
            from .models import MechanicProfile
            MechanicProfile.objects.get_or_create(user=user)
        return Response(UserSerializer(user).data)

class StaffBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsMechanicOrAdmin]
    def get_queryset(self):
        qs = Booking.objects.select_related('client','mechanic','service','vehicle')
        date_value = self.request.query_params.get('date')
        if date_value:
            try: day = datetime.strptime(date_value, '%Y-%m-%d').date()
            except ValueError: raise ValidationError('Дата должна быть YYYY-MM-DD')
            start = timezone.make_aware(datetime.combine(day, time.min)); end = start + timedelta(days=1)
            qs = qs.filter(start_at__gte=start, start_at__lt=end)
        if self.request.user.role == User.Role.MECHANIC: qs = qs.filter(mechanic=self.request.user)
        return qs

class AuditLogView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]
    queryset = AuditLog.objects.select_related('actor').all()

class ReportCSVView(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        try:
            date_from = datetime.strptime(request.query_params.get('from', ''), '%Y-%m-%d').date()
            date_to = datetime.strptime(request.query_params.get('to', ''), '%Y-%m-%d').date()
        except ValueError: raise ValidationError('Укажите from и to в формате YYYY-MM-DD')
        if date_to <= date_from: raise ValidationError('Дата to должна быть позже from')
        start = timezone.make_aware(datetime.combine(date_from, time.min)); end = timezone.make_aware(datetime.combine(date_to + timedelta(days=1), time.min))
        sql = """SELECT s.id, s.name, COUNT(b.id) AS total_bookings,
                 COALESCE(SUM(b.status = %s), 0) AS cancelled_bookings
                 FROM core_service s LEFT JOIN core_booking b
                 ON b.service_id = s.id AND b.start_at >= %s AND b.start_at < %s
                 GROUP BY s.id, s.name ORDER BY s.name"""
        with connection.cursor() as cursor:
            cursor.execute(sql, [Booking.Status.CANCELLED, start, end]); rows = cursor.fetchall()
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="autoservice-report.csv"'
        response.write('\ufeff')
        writer = csv.writer(response); writer.writerow(['id','service','total_bookings','cancelled_bookings'])
        writer.writerows(rows)
        return response
