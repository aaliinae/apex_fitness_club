import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction, IntegrityError
from django.db.models import Count, Q, Min
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import ClientRecord, PersonalTrainer, AvailabilitySlot, Appointment, Confirmation
from .serializers import RegistrationSerializer, ClientSerializer, TrainerSerializer, SlotSerializer, ValidatedSlotSerializer, AppointmentSerializer
from .permissions import IsStaffRole, IsClubStaff
User=get_user_model()

class RegisterView(APIView):
    permission_classes=[permissions.AllowAny]
    def post(self,request):
        s=RegistrationSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors,status=400)
        user=s.save()
        return Response({'message':'Registration complete. You can now sign in and choose a trainer.','user':{'id':user.id,'email':user.email,'first_name':user.first_name,'last_name':user.last_name}},status=201)

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def health(request): return Response({'status':'ok','service':'Apex Fitness Club API'})

@api_view(['GET'])
def me(request):
    u=request.user
    return Response({'id':u.id,'email':u.email,'first_name':u.first_name,'last_name':u.last_name,'role':u.role,'phone':u.phone})

class TrainerList(generics.ListAPIView):
    serializer_class=TrainerSerializer
    def get_queryset(self): return PersonalTrainer.objects.filter(is_active=True).order_by('name')

class SlotList(generics.ListAPIView):
    serializer_class=SlotSerializer
    def get_queryset(self):
        qs=AvailabilitySlot.objects.select_related('trainer').filter(is_available=True,start_at__gte=timezone.now(),trainer__is_active=True).exclude(appointments__booking_status='confirmed')
        trainer=self.request.query_params.get('trainer'); start=self.request.query_params.get('from'); end=self.request.query_params.get('to')
        if trainer: qs=qs.filter(trainer_id=trainer)
        if self.request.user.role=='trainer' and hasattr(self.request.user,'trainer_profile'):
            qs=qs.filter(trainer=self.request.user.trainer_profile)
        if start: qs=qs.filter(start_at__date__gte=start)
        if end: qs=qs.filter(start_at__date__lte=end)
        return qs

class SlotCreate(APIView):
    permission_classes=[IsStaffRole]
    def post(self,request):
        s=ValidatedSlotSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors,status=400)
        if request.user.role=='trainer' and (not hasattr(request.user,'trainer_profile') or s.validated_data['trainer']!=request.user.trainer_profile): return Response({'detail':'You can manage availability only for your own trainer profile.'},status=403)
        slot=s.save(created_by=request.user)
        return Response(SlotSerializer(slot).data,status=201)

class SlotDetail(APIView):
    permission_classes=[IsStaffRole]
    def patch(self,request,pk):
        try: slot=AvailabilitySlot.objects.get(pk=pk)
        except AvailabilitySlot.DoesNotExist: return Response({'detail':'Slot not found.'},status=404)
        if request.user.role=='trainer' and (not hasattr(request.user,'trainer_profile') or slot.trainer_id!=request.user.trainer_profile.id): return Response({'detail':'You can manage only your own trainer profile.'},status=403)
        if 'is_available' in request.data and not request.data['is_available'] and slot.appointments.filter(booking_status='confirmed').exists():
            return Response({'detail':'This slot has a confirmed booking. Handle the appointment with the client before blocking it.'},status=409)
        if request.user.role=='trainer' and 'trainer' in request.data and str(request.data['trainer'])!=str(slot.trainer_id):
            return Response({'detail':'You can manage availability only for your own trainer profile.'},status=403)
        booked=slot.appointments.filter(booking_status='confirmed').exists()
        if booked and any(field in request.data for field in ('trainer','start_at','end_at')):
            return Response({'detail':'A confirmed booking locks the trainer and time for this slot.'},status=409)
        s=ValidatedSlotSerializer(slot,data=request.data,partial=True)
        if not s.is_valid(): return Response(s.errors,status=400)
        return Response(SlotSerializer(s.save()).data)

class BookingListCreate(APIView):
    def get(self,request):
        qs=Appointment.objects.select_related('client','trainer','slot')
        if request.user.role=='client': qs=qs.filter(client=request.user)
        elif request.user.role=='trainer':
            if not hasattr(request.user,'trainer_profile'): return Response([])
            qs=qs.filter(trainer=request.user.trainer_profile)
        return Response(AppointmentSerializer(qs, many=True).data)
    def post(self,request):
        if request.user.role!='client': return Response({'detail':'Only client accounts can book sessions.'},status=403)
        slot_id=request.data.get('slot')
        if not slot_id or not str(slot_id).isdigit(): return Response({'detail':'Select an available time slot.'},status=400)
        try:
            with transaction.atomic():
                slot=AvailabilitySlot.objects.select_for_update().select_related('trainer').get(pk=slot_id)
                if not slot.is_available or not slot.trainer.is_active or Appointment.objects.filter(slot=slot,booking_status='confirmed').exists():
                    return Response({'detail':'This slot is no longer available. Please choose another time.'},status=409)
                if slot.start_at <= timezone.now(): return Response({'detail':'This time slot has already passed.'},status=400)
                ref='APX-'+secrets.token_hex(4).upper()
                appt=Appointment.objects.create(client=request.user,trainer=slot.trainer,slot=slot,appointment_datetime=slot.start_at,booking_reference=ref)
        except AvailabilitySlot.DoesNotExist: return Response({'detail':'Time slot not found.'},status=404)
        except IntegrityError: return Response({'detail':'This slot is no longer available. Please choose another time.'},status=409)
        recipient=request.user.email
        subject=f'Apex Fitness Club booking confirmed — {ref}'
        body=f"Hello {request.user.first_name},\n\nYour personal training session is confirmed.\nTrainer: {appt.trainer.name}\nDate and time: {timezone.localtime(slot.start_at):%d %B %Y, %H:%M}\nBooking reference: {ref}\n\nApex Fitness Club"
        try:
            sent=send_mail(subject,body,settings.DEFAULT_FROM_EMAIL,[recipient],fail_silently=False)
            is_console=settings.EMAIL_BACKEND== 'django.core.mail.backends.console.EmailBackend'
            Confirmation.objects.create(appointment=appt,recipient=recipient,message_status='logged' if is_console else ('sent' if sent else 'failed'),error_message='' if (sent or is_console) else 'Email backend did not report delivery.')
        except Exception as exc:
            Confirmation.objects.create(appointment=appt,recipient=recipient,message_status='failed',error_message=str(exc)[:255])
        return Response({'message':'Booking confirmed. Your booking reference is '+ref,'appointment':AppointmentSerializer(appt).data},status=201)

class ClientList(generics.ListAPIView):
    permission_classes=[IsClubStaff]; serializer_class=ClientSerializer
    def get_queryset(self):
        qs=ClientRecord.objects.select_related('user').order_by('-registration_date')
        q=self.request.query_params.get('search')
        if q: qs=qs.filter(Q(user__first_name__icontains=q)|Q(user__last_name__icontains=q)|Q(user__email__icontains=q)|Q(user__phone__icontains=q))
        return qs
class ClientDetail(APIView):
    permission_classes=[IsClubStaff]
    def patch(self,request,pk):
        try: record=ClientRecord.objects.select_related('user').get(pk=pk)
        except ClientRecord.DoesNotExist: return Response({'detail':'Client not found.'},status=404)
        for field in ('first_name','last_name'):
            if field in request.data:
                value=str(request.data[field]).strip()
                if not value: return Response({field:['This field may not be blank.']},status=400)
                setattr(record.user,field,value)
        if 'status' in request.data:
            if request.data['status'] not in ('active','inactive'): return Response({'status':['Status must be active or inactive.']},status=400)
            record.status=request.data['status']
        if 'notes' in request.data: record.notes=request.data['notes']
        record.user.save(); record.save()
        return Response(ClientSerializer(record).data)

@api_view(['GET'])
@permission_classes([IsClubStaff])
def kpis(request):
    active=Appointment.objects.exclude(booking_status='cancelled')
    finished=Appointment.objects.filter(booking_status__in=['attended','no_show'])
    no_shows=finished.filter(booking_status='no_show').count()
    failed=Confirmation.objects.filter(message_status='failed').count()
    total_conf=Confirmation.objects.count()
    first_bookings=active.values('client').annotate(first_booking=Min('created_at'))
    onboarding=[]
    for row in first_bookings:
        registered=ClientRecord.objects.filter(user_id=row['client']).values_list('registration_date',flat=True).first()
        if registered: onboarding.append(max(0,(row['first_booking']-registered).total_seconds()/60))
    conflicts=active.values('slot_id').annotate(total=Count('id')).filter(total__gt=1).count()
    return Response({'clients':ClientRecord.objects.count(),'trainers':PersonalTrainer.objects.filter(is_active=True).count(),'appointments':active.count(),'active_slot_conflicts':conflicts,'avg_onboarding_minutes':round(sum(onboarding)/len(onboarding),1) if onboarding else None,'no_show_rate':round(no_shows/finished.count()*100,1) if finished.exists() else None,'email_failure_rate':round(failed/total_conf*100,1) if total_conf else 0,'note':'Operational indicators for the pilot; not a full analytics dashboard.'})



class AppointmentStatusUpdate(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        try:
            appointment = Appointment.objects.select_related(
                'trainer', 'client', 'slot'
            ).get(pk=pk)
        except Appointment.DoesNotExist:
            return Response(
                {'detail': 'Appointment not found.'},
                status=404
            )

        value = request.data.get('booking_status')

        if value not in ('attended', 'no_show', 'cancelled', 'confirmed'):
            return Response(
                {'detail': 'Invalid appointment status.'},
                status=400
            )

        role = request.user.role

        if role == 'client':
            if appointment.client_id != request.user.id:
                return Response(
                    {'detail': 'You can only cancel your own appointments.'},
                    status=403
                )

            if value != 'cancelled':
                return Response(
                    {'detail': 'Clients can only cancel appointments.'},
                    status=403
                )

            if appointment.booking_status != 'confirmed':
                return Response(
                    {'detail': 'Only confirmed appointments can be cancelled.'},
                    status=409
                )

        elif role == 'trainer':
            if (
                not hasattr(request.user, 'trainer_profile')
                or appointment.trainer_id != request.user.trainer_profile.id
            ):
                return Response(
                    {'detail': 'You can update only your own appointments.'},
                    status=403
                )

        elif role not in ('manager', 'receptionist'):
            return Response(
                {'detail': 'Permission denied.'},
                status=403
            )

        if value == 'confirmed' and Appointment.objects.filter(
            slot=appointment.slot,
            booking_status='confirmed'
        ).exclude(pk=appointment.pk).exists():
            return Response(
                {'detail': 'This slot already has another confirmed booking.'},
                status=409
            )

        appointment.booking_status = value

        try:
            appointment.save(update_fields=['booking_status'])
        except IntegrityError:
            return Response(
                {'detail': 'This slot already has another confirmed booking.'},
                status=409
            )

        return Response(AppointmentSerializer(appointment).data)

