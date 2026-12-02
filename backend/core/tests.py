from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Service, Vehicle, Booking, RefreshSession, AuditLog
from .services import create_booking, change_booking_status, BookingConflict

User=get_user_model()

class BookingBase(TestCase):
    def setUp(self):
        self.client_user=User.objects.create_user(email='client@test.com',username='client',password='Password123!',role='client')
        self.mechanic=User.objects.create_user(email='mechanic@test.com',username='mechanic',password='Password123!',role='mechanic')
        self.other=User.objects.create_user(email='other@test.com',username='other',password='Password123!',role='client')
        self.admin=User.objects.create_user(email='admin@test.com',username='admin',password='Password123!',role='admin')
        self.service=Service.objects.create(name='Замена масла',duration_minutes=60,price=Decimal('10000'))
        self.vehicle=Vehicle.objects.create(owner=self.client_user,make='Toyota',model='Camry',year=2018,plate_number='ABC123')
        self.start=timezone.now()+timedelta(days=2)
    def make_booking(self, **kwargs):
        data={'client':self.client_user,'mechanic_id':self.mechanic.id,'service':self.service,'vehicle':self.vehicle,'start_at':self.start}
        data.update(kwargs); return create_booking(**data)

class BookingRulesTests(BookingBase):
    def test_booking_end_uses_service_duration(self):
        b=self.make_booking(); self.assertEqual(b.end_at-b.start_at,timedelta(minutes=60))
    def test_service_duration_must_be_positive(self):
        from .serializers import ServiceSerializer
        serializer=ServiceSerializer(data={'name':'Некорректная услуга','duration_minutes':0,'price':'100.00'})
        self.assertFalse(serializer.is_valid())
    def test_same_mechanic_overlapping_time_is_rejected(self):
        self.make_booking()
        with self.assertRaises(BookingConflict): self.make_booking(start_at=self.start+timedelta(minutes=30))
    def test_back_to_back_bookings_are_allowed(self):
        self.make_booking(); b=self.make_booking(start_at=self.start+timedelta(minutes=60)); self.assertEqual(b.status,'created')
    def test_cancelled_booking_does_not_block_time(self):
        b=self.make_booking(); b.status='cancelled'; b.save(); self.assertTrue(self.make_booking().pk)
    def test_different_mechanics_can_book_same_time(self):
        another=User.objects.create_user(email='m2@test.com',username='m2',password='Password123!',role='mechanic')
        b=self.make_booking(mechanic_id=another.id); self.assertEqual(b.mechanic_id,another.id)
    def test_past_booking_is_rejected(self):
        with self.assertRaises(BookingConflict): self.make_booking(start_at=timezone.now()-timedelta(days=1))
    def test_status_created_to_confirmed(self):
        b=self.make_booking(); b=change_booking_status(booking=b,actor=self.mechanic,new_status='confirmed'); self.assertEqual(b.status,'confirmed')
    def test_status_created_to_cancelled(self):
        b=self.make_booking(); b=change_booking_status(booking=b,actor=self.client_user,new_status='cancelled'); self.assertEqual(b.status,'cancelled')
    def test_completed_is_terminal(self):
        b=self.make_booking(); b.status='completed'; b.save()
        with self.assertRaises(BookingConflict): change_booking_status(booking=b,actor=self.admin,new_status='cancelled')
    def test_client_cannot_confirm(self):
        b=self.make_booking()
        with self.assertRaises(Exception): change_booking_status(booking=b,actor=self.client_user,new_status='confirmed')
    def test_mechanic_cannot_change_other_mechanics_booking(self):
        b=self.make_booking(); other_mechanic=User.objects.create_user(email='m3@test.com',username='m3',password='Password123!',role='mechanic')
        with self.assertRaises(Exception): change_booking_status(booking=b,actor=other_mechanic,new_status='confirmed')
    def test_audit_log_created_with_booking(self):
        b=self.make_booking(); self.assertTrue(AuditLog.objects.filter(booking=b,action='booking_created').exists())
    def test_status_change_writes_audit_log(self):
        b=self.make_booking(); change_booking_status(booking=b,actor=self.mechanic,new_status='confirmed')
        self.assertTrue(AuditLog.objects.filter(booking=b,old_status='created',new_status='confirmed').exists())
    def test_client_vehicle_ownership_validation(self):
        from .serializers import BookingCreateSerializer
        vehicle=Vehicle.objects.create(owner=self.other,make='Kia',model='Rio',year=2020,plate_number='XYZ777')
        serializer=BookingCreateSerializer(data={'service':self.service.id,'vehicle':vehicle.id,'mechanic':self.mechanic.id,'start_at':self.start.isoformat()},context={'request':type('R',(),{'user':self.client_user})()})
        self.assertFalse(serializer.is_valid())
    def test_user_cannot_fetch_another_clients_booking(self):
        b=self.make_booking(); api=APIClient(); api.force_authenticate(self.other)
        response=api.get(f'/api/bookings/{b.id}/'); self.assertEqual(response.status_code,404)
    def test_client_booking_list_only_contains_own(self):
        self.make_booking(); api=APIClient(); api.force_authenticate(self.other)
        response=api.get('/api/bookings/'); self.assertEqual(response.data['count'],0)
    def test_booking_api_creates_booking_with_service_duration(self):
        api=APIClient(); api.force_authenticate(self.client_user)
        response=api.post('/api/bookings/', {'service':self.service.id,'vehicle':self.vehicle.id,'mechanic':self.mechanic.id,'start_at':self.start.isoformat()}, format='json')
        self.assertEqual(response.status_code,201)
        self.assertEqual(Booking.objects.get(pk=response.data['id']).end_at-Booking.objects.get(pk=response.data['id']).start_at,timedelta(minutes=60))
    def test_booking_api_returns_409_for_overlapping_slot(self):
        self.make_booking(); api=APIClient(); api.force_authenticate(self.client_user)
        response=api.post('/api/bookings/', {'service':self.service.id,'vehicle':self.vehicle.id,'mechanic':self.mechanic.id,'start_at':(self.start+timedelta(minutes=20)).isoformat()}, format='json')
        self.assertEqual(response.status_code,409)
    def test_mechanic_cannot_create_client_booking(self):
        api=APIClient(); api.force_authenticate(self.mechanic)
        response=api.post('/api/bookings/', {'service':self.service.id,'vehicle':self.vehicle.id,'mechanic':self.mechanic.id,'start_at':self.start.isoformat()}, format='json')
        self.assertEqual(response.status_code,403)
    def test_mechanic_cannot_create_client_vehicle(self):
        api=APIClient(); api.force_authenticate(self.mechanic)
        response=api.post('/api/vehicles/', {'make':'Kia','model':'Rio','year':2021,'plate_number':'MECH001'}, format='json')
        self.assertEqual(response.status_code,403)

class RefreshTokenTests(BookingBase):
    def test_logout_revokes_refresh_session(self):
        raw=str(RefreshToken.for_user(self.client_user))
        session=RefreshSession.objects.create(user=self.client_user,token_hash=RefreshSession.hash_token(raw),expires_at=timezone.now()+timedelta(days=1))
        api=APIClient(); api.force_authenticate(self.client_user)
        valid=api.post('/api/auth/refresh/',{'refresh':raw},format='json')
        self.assertEqual(valid.status_code,200)
        response=api.post('/api/auth/logout/',{'refresh':raw},format='json')
        self.assertEqual(response.status_code,204)
        session.refresh_from_db(); self.assertIsNotNone(session.revoked_at)
        revoked=api.post('/api/auth/refresh/',{'refresh':raw},format='json')
        self.assertEqual(revoked.status_code,401)

class ConcurrentBookingTests(TransactionTestCase):
    reset_sequences=True
    def setUp(self):
        self.client_user=User.objects.create_user(email='raceclient@test.com',username='raceclient',password='Password123!',role='client')
        self.mechanic=User.objects.create_user(email='racemechanic@test.com',username='racemechanic',password='Password123!',role='mechanic')
        self.service=Service.objects.create(name='Race service',duration_minutes=60,price=Decimal('100'))
        self.vehicle=Vehicle.objects.create(owner=self.client_user,make='Test',model='Car',year=2020,plate_number='RACE01')
    def test_competing_threads_only_create_one_booking(self):
        # Must run on MySQL/InnoDB; SQLite ignores select_for_update semantics.
        import threading
        from django.db import close_old_connections
        start=timezone.now()+timedelta(days=4); results=[]; lock=threading.Lock(); barrier=threading.Barrier(10)
        def worker():
            close_old_connections()
            barrier.wait(timeout=20)
            try:
                create_booking(client=self.client_user,mechanic_id=self.mechanic.id,service=self.service,vehicle=self.vehicle,start_at=start)
                result='created'
            except BookingConflict: result='conflict'
            finally:
                close_old_connections()
            with lock: results.append(result)
        threads=[threading.Thread(target=worker) for _ in range(10)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(results.count('created'),1)
        self.assertEqual(results.count('conflict'),9)
        self.assertEqual(Booking.objects.count(),1)
