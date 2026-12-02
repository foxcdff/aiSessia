from django.contrib import admin
from .models import User, Service, MechanicProfile, Vehicle, Booking, RefreshSession, AuditLog

@admin.register(User)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('email', 'username', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('email', 'username', 'first_name', 'last_name')

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'duration_minutes', 'price', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'mechanic', 'service', 'start_at', 'end_at', 'status')
    list_filter = ('status', 'service')
    search_fields = ('client__email', 'mechanic__email', 'vehicle__plate_number')

admin.site.register([MechanicProfile, Vehicle, RefreshSession, AuditLog])
