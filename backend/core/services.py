from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied
from .models import Booking, User, AuditLog

class BookingConflict(APIException):
    status_code = 409
    default_detail = 'Механик уже занят в выбранное время'
    default_code = 'booking_conflict'

ALLOWED_TRANSITIONS = {
    Booking.Status.CREATED: {Booking.Status.CONFIRMED, Booking.Status.CANCELLED},
    Booking.Status.CONFIRMED: {Booking.Status.COMPLETED, Booking.Status.CANCELLED},
    Booking.Status.COMPLETED: set(),
    Booking.Status.CANCELLED: set(),
}

def create_booking(*, client, mechanic_id, service, vehicle, start_at, comment=''):
    end_at = start_at + timedelta(minutes=service.duration_minutes)
    if start_at <= timezone.now():
        raise BookingConflict('Нельзя записаться на прошедшее время')
    with transaction.atomic():
        # Lock the mechanic row before checking bookings. This serializes bookings for this mechanic.
        mechanic = User.objects.select_for_update().get(pk=mechanic_id, role=User.Role.MECHANIC, is_active=True)
        conflict = Booking.objects.filter(
            mechanic=mechanic,
            status__in=[Booking.Status.CREATED, Booking.Status.CONFIRMED],
            start_at__lt=end_at,
            end_at__gt=start_at,
        ).exists()
        if conflict:
            raise BookingConflict()
        booking = Booking.objects.create(
            client=client, mechanic=mechanic, service=service, vehicle=vehicle,
            start_at=start_at, end_at=end_at, comment=comment,
        )
        AuditLog.objects.create(actor=client, booking=booking, action='booking_created', new_status=booking.status)
        return booking

def change_booking_status(*, booking, actor, new_status):
    with transaction.atomic():
        locked = Booking.objects.select_for_update().select_related('client', 'mechanic').get(pk=booking.pk)
        old_status = locked.status
        if new_status not in ALLOWED_TRANSITIONS[old_status]:
            raise BookingConflict(f'Недопустимый переход: {old_status} → {new_status}')
        if actor.role == User.Role.CLIENT:
            if locked.client_id != actor.id or new_status != Booking.Status.CANCELLED:
                raise PermissionDenied('Нельзя изменить эту запись')
        elif actor.role == User.Role.MECHANIC:
            if locked.mechanic_id != actor.id or new_status not in (Booking.Status.CONFIRMED, Booking.Status.COMPLETED, Booking.Status.CANCELLED):
                raise PermissionDenied('Недостаточно прав для изменения записи')
        elif actor.role != User.Role.ADMIN and not actor.is_superuser:
            raise PermissionDenied('Недостаточно прав')
        locked.status = new_status
        locked.save(update_fields=['status', 'updated_at'])
        AuditLog.objects.create(actor=actor, booking=locked, action='status_changed', old_status=old_status, new_status=new_status)
        return locked
