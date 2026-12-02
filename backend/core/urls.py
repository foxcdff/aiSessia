from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (RegisterView, LoginView, RefreshView, LogoutView, MeView, ServiceViewSet,
    VehicleViewSet, BookingViewSet, MechanicListView, AvailabilityView, AdminUsersView,
    AdminUserRoleView, StaffBookingsView, AuditLogView, ReportCSVView)

router = DefaultRouter()
router.register('services', ServiceViewSet, basename='service')
router.register('vehicles', VehicleViewSet, basename='vehicle')
router.register('bookings', BookingViewSet, basename='booking')
urlpatterns = [
    path('auth/register/', RegisterView.as_view()), path('auth/login/', LoginView.as_view()),
    path('auth/refresh/', RefreshView.as_view()), path('auth/logout/', LogoutView.as_view()),
    path('auth/me/', MeView.as_view()), path('mechanics/', MechanicListView.as_view()),
    path('availability/', AvailabilityView.as_view()), path('staff/bookings/', StaffBookingsView.as_view()),
    path('admin/users/', AdminUsersView.as_view()), path('admin/users/<int:pk>/role/', AdminUserRoleView.as_view()),
    path('admin/audit/', AuditLogView.as_view()), path('admin/report.csv', ReportCSVView.as_view()),
    path('', include(router.urls)),
]
