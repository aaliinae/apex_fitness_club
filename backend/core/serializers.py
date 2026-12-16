from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers
from .models import ClientRecord, PersonalTrainer, AvailabilitySlot, Appointment, Confirmation
User=get_user_model()
class RegistrationSerializer(serializers.Serializer):
    first_name=serializers.CharField(max_length=150)
    last_name=serializers.CharField(max_length=150)
    email=serializers.EmailField()
    phone=serializers.RegexField(r'^\+?[0-9 ()-]{7,20}$')
    password=serializers.CharField(write_only=True,min_length=8)
    def validate_email(self,v):
        if User.objects.filter(email__iexact=v).exists(): raise serializers.ValidationError('An account with this email already exists. Please contact reception.')
        return v.lower()
    def validate_phone(self,v):
        normalized=''.join(ch for ch in v if ch.isdigit())
        if len(normalized)<7 or len(normalized)>20:
            raise serializers.ValidationError('Enter a phone number containing 7 to 20 digits.')
        for existing in User.objects.exclude(phone='').values_list('phone',flat=True):
            if ''.join(ch for ch in existing if ch.isdigit())==normalized:
                raise serializers.ValidationError('This phone number is already registered. Please contact reception.')
        return v
    def validate_password(self,v): validate_password(v); return v
    def create(self,data):
        user=User.objects.create_user(username=data['email'].lower(),email=data['email'].lower(),first_name=data['first_name'],last_name=data['last_name'],phone=data['phone'],password=data['password'],role='client')
        ClientRecord.objects.create(user=user)
        return user
class ClientSerializer(serializers.ModelSerializer):
    full_name=serializers.SerializerMethodField(); email=serializers.EmailField(source='user.email',read_only=True); phone=serializers.CharField(source='user.phone',read_only=True); first_name=serializers.CharField(source='user.first_name'); last_name=serializers.CharField(source='user.last_name')
    class Meta:
        model=ClientRecord; fields=['id','full_name','email','phone','first_name','last_name','registration_date','status','notes']
    def get_full_name(self,obj): return obj.user.get_full_name()
class TrainerSerializer(serializers.ModelSerializer):
    class Meta: model=PersonalTrainer; fields=['id','name','specialty','bio','is_active']
class SlotSerializer(serializers.ModelSerializer):
    trainer_name=serializers.CharField(source='trainer.name',read_only=True)
    is_booked=serializers.SerializerMethodField()
    class Meta: model=AvailabilitySlot; fields=['id','trainer','trainer_name','start_at','end_at','is_available','is_booked']
    def get_is_booked(self,obj): return Appointment.objects.filter(slot=obj,booking_status='confirmed').exists()
class AppointmentSerializer(serializers.ModelSerializer):
    client_name=serializers.CharField(source='client.get_full_name',read_only=True); trainer_name=serializers.CharField(source='trainer.name',read_only=True); start_at=serializers.DateTimeField(source='slot.start_at',read_only=True); end_at=serializers.DateTimeField(source='slot.end_at',read_only=True)
    class Meta: model=Appointment; fields=['id','booking_reference','client','client_name','trainer','trainer_name','slot','start_at','end_at','appointment_datetime','booking_status','created_at']; read_only_fields=['id','booking_reference','client','trainer','appointment_datetime','booking_status','created_at']


# Availability must represent a positive time interval.
class ValidatedSlotSerializer(SlotSerializer):
    def validate(self, attrs):
        start = attrs.get('start_at', getattr(self.instance, 'start_at', None))
        end = attrs.get('end_at', getattr(self.instance, 'end_at', None))
        if start and end and end <= start:
            raise serializers.ValidationError({'end_at': 'End time must be later than start time.'})
        trainer=attrs.get('trainer',getattr(self.instance,'trainer',None))
        if start and trainer:
            overlaps=AvailabilitySlot.objects.filter(trainer=trainer,start_at__lt=end,end_at__gt=start)
            if self.instance: overlaps=overlaps.exclude(pk=self.instance.pk)
            if overlaps.exists(): raise serializers.ValidationError({'start_at':'This trainer already has an overlapping slot.'})
        if start and start <= timezone.now(): raise serializers.ValidationError({'start_at':'Availability must be in the future.'})
        return attrs
