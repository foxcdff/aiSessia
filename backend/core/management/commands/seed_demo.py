from datetime import datetime, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import User, Service, MechanicProfile, Vehicle, Booking, AuditLog

class Command(BaseCommand):
    help = 'Create demo users, 20 services, vehicles and 30 bookings'
    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(email='admin@example.com', defaults={'username':'admin','role':'admin','is_staff':True,'is_superuser':True,'first_name':'Администратор'})
        admin.role='admin'; admin.is_staff=True; admin.is_superuser=True; admin.set_password('Admin123!'); admin.save()
        mechanic, _ = User.objects.get_or_create(email='mechanic@example.com', defaults={'username':'mechanic','role':'mechanic','first_name':'Иван','last_name':'Механиков'})
        mechanic.role='mechanic'; mechanic.set_password('Mechanic123!'); mechanic.save(); MechanicProfile.objects.get_or_create(user=mechanic, defaults={'specialization':'Диагностика и ремонт'})
        client, _ = User.objects.get_or_create(email='client@example.com', defaults={'username':'client','role':'client','first_name':'Алексей','last_name':'Клиентов'})
        client.role='client'; client.set_password('Client123!'); client.save()
        names = [
            ('Замена масла','ТО',30,8500),('Компьютерная диагностика','Диагностика',45,6000),('Замена тормозных колодок','Тормоза',60,12000),
            ('Замена тормозных дисков','Тормоза',90,25000),('Развал-схождение','Ходовая',60,10000),('Замена воздушного фильтра','ТО',20,3500),
            ('Замена салонного фильтра','ТО',25,4000),('Замена свечей зажигания','Двигатель',45,9000),('Промывка инжектора','Двигатель',90,18000),
            ('Замена аккумулятора','Электрика',30,5000),('Проверка генератора','Электрика',40,6500),('Замена ремня ГРМ','Двигатель',180,55000),
            ('Замена антифриза','Охлаждение',60,9500),('Замена тормозной жидкости','Тормоза',50,8000),('Ремонт подвески','Ходовая',120,30000),
            ('Замена амортизаторов','Ходовая',100,28000),('Обслуживание кондиционера','Кондиционер',60,15000),('Заправка кондиционера','Кондиционер',40,10000),
            ('Замена шин','Шины',60,12000),('Балансировка колёс','Шины',40,7000),
        ]
        services=[]
        for name,cat,duration,price in names:
            obj,_=Service.objects.get_or_create(name=name, defaults={'category':cat,'duration_minutes':duration,'price':Decimal(price),'description':f'Профессиональная услуга: {name.lower()}.', 'image_url':'https://images.unsplash.com/photo-1486262715619-67b85e0b08d3?w=800'})
            services.append(obj)
        vehicle,_=Vehicle.objects.get_or_create(plate_number='777ABC01', defaults={'owner':client,'make':'Toyota','model':'Camry','year':2018,'vin':'DEMO123456789'})
        # Twenty-five historical records and five upcoming records for the live demo.
        base=timezone.make_aware(datetime(2026, 10, 1, 9, 0))
        for i in range(25):
            service=services[i % len(services)]
            start=base+timedelta(days=i, hours=(i%4)*2)
            end=start+timedelta(minutes=service.duration_minutes)
            Booking.objects.get_or_create(client=client, mechanic=mechanic, service=service, vehicle=vehicle, start_at=start, defaults={'end_at':end,'status':Booking.Status.CANCELLED if i%7==0 else Booking.Status.COMPLETED})
        for i in range(5):
            service=services[i]
            day=timezone.localdate()+timedelta(days=i+1)
            start=timezone.make_aware(datetime.combine(day, datetime.min.time()).replace(hour=9+i*2))
            end=start+timedelta(minutes=service.duration_minutes)
            Booking.objects.get_or_create(client=client, mechanic=mechanic, service=service, vehicle=vehicle, comment=f'seed_demo_future_{i}', defaults={'start_at':start,'end_at':end,'status':Booking.Status.CONFIRMED if i%2 else Booking.Status.CREATED})
        self.stdout.write(self.style.SUCCESS('Demo data ready: 3 users, 20 services, 1 vehicle, at least 30 bookings'))
