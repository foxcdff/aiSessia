from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User, Service, Vehicle, Booking, AuditLog

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'first_name', 'last_name', 'phone', 'role']
        read_only_fields = ['id', 'role']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    class Meta:
        model = User
        fields = ['email', 'username', 'password', 'first_name', 'last_name', 'phone']
    def validate_password(self, value):
        validate_password(value)
        return value
    def create(self, validated_data):
        return User.objects.create_user(role=User.Role.CLIENT, **validated_data)

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    def validate(self, attrs):
        user = authenticate(username=attrs['email'], password=attrs['password'])
        if not user:
            raise serializers.ValidationError('Неверный email или пароль')
        if not user.is_active:
            raise serializers.ValidationError('Учётная запись отключена')
        attrs['user'] = user
        return attrs

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = '__all__'
    def validate_duration_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError('Длительность услуги должна быть не меньше 1 минуты')
        return value
    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Цена услуги не может быть отрицательной')
        return value

class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = ['id', 'make', 'model', 'year', 'plate_number', 'vin', 'created_at']
        read_only_fields = ['id', 'created_at']

class BookingSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source='service.name', read_only=True)
    service_duration = serializers.IntegerField(source='service.duration_minutes', read_only=True)
    mechanic_name = serializers.SerializerMethodField()
    vehicle_label = serializers.SerializerMethodField()
    client_email = serializers.EmailField(source='client.email', read_only=True)
    class Meta:
        model = Booking
        fields = ['id', 'client', 'client_email', 'mechanic', 'mechanic_name', 'service', 'service_name', 'service_duration', 'vehicle', 'vehicle_label', 'start_at', 'end_at', 'status', 'comment', 'created_at']
        read_only_fields = ['id', 'client', 'end_at', 'status', 'created_at']
    def get_mechanic_name(self, obj): return obj.mechanic.get_full_name() or obj.mechanic.email
    def get_vehicle_label(self, obj): return f'{obj.vehicle.make} {obj.vehicle.model} · {obj.vehicle.plate_number}'

class BookingCreateSerializer(serializers.Serializer):
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.filter(is_active=True))
    vehicle = serializers.PrimaryKeyRelatedField(queryset=Vehicle.objects.all())
    mechanic = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role=User.Role.MECHANIC, is_active=True))
    start_at = serializers.DateTimeField()
    comment = serializers.CharField(required=False, allow_blank=True)
    def validate_vehicle(self, value):
        request = self.context['request']
        if value.owner_id != request.user.id:
            raise serializers.ValidationError('Этот автомобиль вам не принадлежит')
        return value

class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Booking.Status.choices)

class AuditLogSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(read_only=True, allow_null=True)
    actor_email = serializers.EmailField(source='actor.email', read_only=True)
    class Meta:
        model = AuditLog
        fields = ['id', 'actor_email', 'booking_id', 'action', 'old_status', 'new_status', 'details', 'created_at']
