from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Service, MechanicProfile, Vehicle, Booking, RefreshSession, AuditLog

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ('email',)
    list_display = ('email','username','role','is_active')
    fieldsets = ((None, {'fields': ('email','username','password')}), ('Personal info', {'fields': ('first_name','last_name','phone')}), ('Permissions', {'fields': ('role','is_active','is_staff','is_superuser','groups','user_permissions')}))
    add_fieldsets = ((None, {'classes': ('wide',), 'fields': ('email','username','password1','password2','role')}),)
    USERNAME_FIELD='email'

admin.site.register([Service, MechanicProfile, Vehicle, Booking, RefreshSession, AuditLog])
