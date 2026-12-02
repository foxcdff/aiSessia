import hashlib
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = 'client', 'Клиент'
        MECHANIC = 'mechanic', 'Механик'
        ADMIN = 'admin', 'Администратор'
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CLIENT)
    phone = models.CharField(max_length=30, blank=True)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return self.get_full_name() or self.email

class Service(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=80, default='Обслуживание')
    image_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['category', 'name']
        indexes = [models.Index(fields=['is_active', 'category'], name='core_srv_active_cat_idx')]
    def __str__(self): return self.name

class MechanicProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='mechanic_profile')
    specialization = models.CharField(max_length=150, blank=True)
    is_available = models.BooleanField(default=True)
    def __str__(self): return self.user.get_full_name() or self.user.email

class Vehicle(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vehicles')
    make = models.CharField(max_length=80)
    model = models.CharField(max_length=80)
    year = models.PositiveSmallIntegerField()
    plate_number = models.CharField(max_length=20, unique=True)
    vin = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f'{self.make} {self.model} ({self.plate_number})'

class Booking(models.Model):
    class Status(models.TextChoices):
        CREATED = 'created', 'Создана'
        CONFIRMED = 'confirmed', 'Подтверждена'
        COMPLETED = 'completed', 'Завершена'
        CANCELLED = 'cancelled', 'Отменена'
    client = models.ForeignKey(User, on_delete=models.PROTECT, related_name='bookings')
    mechanic = models.ForeignKey(User, on_delete=models.PROTECT, related_name='mechanic_bookings')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='bookings')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name='bookings')
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-start_at']
        indexes = [models.Index(fields=['mechanic', 'start_at', 'end_at'], name='core_bk_mech_start_end_idx'), models.Index(fields=['client', 'start_at'], name='core_bk_client_start_idx')]
    def __str__(self): return f'{self.service} / {self.start_at:%Y-%m-%d %H:%M}'

class RefreshSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='refresh_sessions')
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    @staticmethod
    def hash_token(token): return hashlib.sha256(token.encode()).hexdigest()
    @property
    def is_active(self): return self.revoked_at is None and self.expires_at > timezone.now()

class AuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_events')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='audit_events', null=True, blank=True)
    action = models.CharField(max_length=80)
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-created_at']
