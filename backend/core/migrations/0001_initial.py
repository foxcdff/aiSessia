# Initial schema for AutoService Booking.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.contrib.auth.validators
from django.contrib.auth.models import UserManager

class Migration(migrations.Migration):
    initial = True
    dependencies = [('auth', '0012_alter_user_first_name_max_length')]
    operations = [
        migrations.CreateModel(name='User', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('password', models.CharField(max_length=128, verbose_name='password')),
            ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
            ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
            ('username', models.CharField(error_messages={'unique': 'A user with that username already exists.'}, help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.', max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name='username')),
            ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
            ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
            ('email', models.EmailField(max_length=254, unique=True)),
            ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
            ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
            ('date_joined', models.DateTimeField(auto_now_add=True, verbose_name='date joined')),
            ('role', models.CharField(choices=[('client','Клиент'),('mechanic','Механик'),('admin','Администратор')], default='client', max_length=20)),
            ('phone', models.CharField(blank=True, max_length=30)),
            ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
            ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
        ], options={'verbose_name':'user','verbose_name_plural':'users','swappable':'AUTH_USER_MODEL'}, managers=[('objects', UserManager())]),
        migrations.CreateModel(name='Service', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=150)), ('description', models.TextField(blank=True)),
            ('duration_minutes', models.PositiveIntegerField()), ('price', models.DecimalField(decimal_places=2,max_digits=10)),
            ('category', models.CharField(default='Обслуживание',max_length=80)), ('image_url', models.URLField(blank=True)),
            ('is_active', models.BooleanField(default=True)), ('created_at', models.DateTimeField(auto_now_add=True)),
        ], options={'ordering':['category','name']}),
        migrations.CreateModel(name='MechanicProfile', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('specialization',models.CharField(blank=True,max_length=150)),('is_available',models.BooleanField(default=True)),
            ('user',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='mechanic_profile',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='Vehicle', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('make',models.CharField(max_length=80)),('model',models.CharField(max_length=80)),('year',models.PositiveSmallIntegerField()),
            ('plate_number',models.CharField(max_length=20,unique=True)),('vin',models.CharField(blank=True,max_length=40)),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='vehicles',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='Booking', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('start_at',models.DateTimeField()),('end_at',models.DateTimeField()),
            ('status',models.CharField(choices=[('created','Создана'),('confirmed','Подтверждена'),('completed','Завершена'),('cancelled','Отменена')],default='created',max_length=20)),
            ('comment',models.TextField(blank=True)),('created_at',models.DateTimeField(auto_now_add=True)),('updated_at',models.DateTimeField(auto_now=True)),
            ('client',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='bookings',to=settings.AUTH_USER_MODEL)),
            ('mechanic',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='mechanic_bookings',to=settings.AUTH_USER_MODEL)),
            ('service',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='bookings',to='core.service')),
            ('vehicle',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='bookings',to='core.vehicle')),
        ], options={'ordering':['-start_at']}),
        migrations.CreateModel(name='RefreshSession', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('token_hash',models.CharField(max_length=64,unique=True)),('expires_at',models.DateTimeField()),
            ('revoked_at',models.DateTimeField(blank=True,null=True)),('created_at',models.DateTimeField(auto_now_add=True)),
            ('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='refresh_sessions',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='AuditLog', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('action',models.CharField(max_length=80)),('old_status',models.CharField(blank=True,max_length=20)),
            ('new_status',models.CharField(blank=True,max_length=20)),('details',models.JSONField(blank=True,default=dict)),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('actor',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name='audit_events',to=settings.AUTH_USER_MODEL)),
            ('booking',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.CASCADE,related_name='audit_events',to='core.booking')),
        ], options={'ordering':['-created_at']}),
        migrations.AddIndex(model_name='service', index=models.Index(fields=['is_active','category'],name='core_srv_active_cat_idx')),
        migrations.AddIndex(model_name='booking', index=models.Index(fields=['mechanic','start_at','end_at'],name='core_bk_mech_start_end_idx')),
        migrations.AddIndex(model_name='booking', index=models.Index(fields=['client','start_at'],name='core_bk_client_start_idx')),
    ]
