from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    ROLE_CHOICES=[('client','Client'),('receptionist','Receptionist'),('trainer','Personal Trainer'),('manager','Club Manager')]
    role=models.CharField(max_length=20,choices=ROLE_CHOICES,default='client')
    phone=models.CharField(max_length=30,blank=True)

class ClientRecord(models.Model):
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name='client_record')
    registration_date=models.DateTimeField(default=timezone.now)
    status=models.CharField(max_length=20,default='active',choices=[('active','Active'),('inactive','Inactive')])
    notes=models.TextField(blank=True)
    def __str__(self): return self.user.get_full_name() or self.user.email

class PersonalTrainer(models.Model):
    user=models.OneToOneField('core.User',null=True,blank=True,on_delete=models.SET_NULL,related_name='trainer_profile')
    name=models.CharField(max_length=120)
    specialty=models.CharField(max_length=120,default='Personal Training')
    bio=models.TextField(blank=True)
    is_active=models.BooleanField(default=True)
    def __str__(self): return self.name

class AvailabilitySlot(models.Model):
    trainer=models.ForeignKey(PersonalTrainer,on_delete=models.CASCADE,related_name='slots')
    start_at=models.DateTimeField()
    end_at=models.DateTimeField()
    is_available=models.BooleanField(default=True)
    created_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name='created_slots')
    class Meta:
        ordering=['start_at']
        constraints=[models.UniqueConstraint(fields=['trainer','start_at'],name='unique_trainer_start_slot')]
    def __str__(self): return f'{self.trainer} — {self.start_at:%d %b %H:%M}'

class Appointment(models.Model):
    STATUS=[('confirmed','Confirmed'),('cancelled','Cancelled'),('attended','Attended'),('no_show','No-show')]
    client=models.ForeignKey(User,on_delete=models.PROTECT,related_name='appointments')
    trainer=models.ForeignKey(PersonalTrainer,on_delete=models.PROTECT,related_name='appointments')
    slot=models.ForeignKey(AvailabilitySlot,on_delete=models.PROTECT,related_name='appointments')
    appointment_datetime=models.DateTimeField()
    booking_status=models.CharField(max_length=20,choices=STATUS,default='confirmed')
    booking_reference=models.CharField(max_length=16,unique=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['appointment_datetime']
        constraints=[models.UniqueConstraint(fields=['slot'],condition=models.Q(booking_status='confirmed'),name='unique_confirmed_booking_per_slot')]
    def __str__(self): return f'{self.booking_reference} — {self.client}'

class Confirmation(models.Model):
    appointment=models.ForeignKey(Appointment,on_delete=models.CASCADE,related_name='confirmations')
    message_status=models.CharField(max_length=20,choices=[('sent','Sent'),('failed','Failed'),('logged','Logged')],default='logged')
    sent_time=models.DateTimeField(default=timezone.now)
    recipient=models.EmailField()
    error_message=models.CharField(max_length=255,blank=True)
