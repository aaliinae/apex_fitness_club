from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.test import override_settings
from datetime import timedelta
from rest_framework.test import APIClient
from .models import ClientRecord, PersonalTrainer, AvailabilitySlot, Appointment
User=get_user_model()
class ApexFlowTests(TestCase):
    def setUp(self):
        self.api=APIClient()
        self.client_user=User.objects.create_user(username='client@test.local',email='client@test.local',password='StrongPass123!',first_name='Test',last_name='Client',phone='+77001234567',role='client')
        self.trainer=PersonalTrainer.objects.create(name='Demo Trainer')
        start=timezone.now()+timedelta(days=2)
        self.slot=AvailabilitySlot.objects.create(trainer=self.trainer,start_at=start,end_at=start+timedelta(hours=1))
    def test_registration_creates_timestamped_client_record(self):
        response=self.api.post('/api/register/',{'first_name':'New','last_name':'Member','email':'new@test.local','phone':'+77007654321','password':'StrongPass123!'},format='json')
        self.assertEqual(response.status_code,201)
        self.assertTrue(ClientRecord.objects.filter(user__email='new@test.local').exists())
    def test_duplicate_email_is_rejected(self):
        response=self.api.post('/api/register/',{'first_name':'Duplicate','last_name':'Person','email':'client@test.local','phone':'+77009999999','password':'StrongPass123!'},format='json')
        self.assertEqual(response.status_code,400)
    def test_duplicate_phone_ignores_formatting(self):
        response=self.api.post('/api/register/',{'first_name':'Duplicate','last_name':'Phone','email':'phone@test.local','phone':'7700-123-4567','password':'StrongPass123!'},format='json')
        self.assertEqual(response.status_code,400)
        self.assertFalse(User.objects.filter(email='phone@test.local').exists())
    def test_overlapping_trainer_slots_are_rejected(self):
        staff=User.objects.create_user(username='staff@test.local',email='staff@test.local',password='StrongPass123!',role='manager')
        self.api.force_authenticate(staff)
        response=self.api.post('/api/slots/create/',{'trainer':self.trainer.id,'start_at':(self.slot.start_at+timedelta(minutes=30)).isoformat(),'end_at':(self.slot.end_at+timedelta(minutes=30)).isoformat()},format='json')
        self.assertEqual(response.status_code,400)
        self.assertEqual(AvailabilitySlot.objects.filter(trainer=self.trainer).count(),1)
    @override_settings(EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend')
    def test_cancelled_booking_releases_slot_and_sends_confirmation_record(self):
        self.api.force_authenticate(self.client_user)
        first=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(first.status_code,201)
        appointment=Appointment.objects.get(pk=first.data['appointment']['id'])
        self.assertTrue(appointment.confirmations.exists())
        self.assertEqual(appointment.confirmations.first().message_status,'logged')
        appointment.booking_status='cancelled'; appointment.save(update_fields=['booking_status'])
        second=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(second.status_code,201)
    def test_only_clients_can_book(self):
        manager=User.objects.create_user(username='manager@test.local',email='manager@test.local',password='StrongPass123!',role='manager')
        self.api.force_authenticate(manager)
        response=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(response.status_code,403)
    def test_confirmed_booking_locks_slot_time(self):
        original_start=self.slot.start_at
        self.api.force_authenticate(self.client_user)
        booked=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(booked.status_code,201)
        manager=User.objects.create_user(username='manager@test.local',email='manager@test.local',password='StrongPass123!',role='manager')
        self.api.force_authenticate(manager)
        response=self.api.patch(f'/api/slots/{self.slot.id}/',{'start_at':(self.slot.start_at+timedelta(hours=2)).isoformat()},format='json')
        self.assertEqual(response.status_code,409)
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.start_at,original_start)
    def test_booking_conflict_is_rejected(self):
        self.api.force_authenticate(self.client_user)
        first=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(first.status_code,201)
        other=User.objects.create_user(username='other@test.local',email='other@test.local',password='StrongPass123!',role='client')
        self.api.force_authenticate(other)
        second=self.api.post('/api/bookings/',{'slot':self.slot.id},format='json')
        self.assertEqual(second.status_code,409)
        self.assertEqual(Appointment.objects.filter(slot=self.slot,booking_status='confirmed').count(),1)

    def test_trainer_cannot_move_slot_to_another_trainer(self):
        trainer_user=User.objects.create_user(username='t@test.local',email='t@test.local',password='StrongPass123!',role='trainer')
        self.trainer.user=trainer_user; self.trainer.save()
        other=PersonalTrainer.objects.create(name='Other Trainer')
        self.api.force_authenticate(trainer_user)
        response=self.api.patch(f'/api/slots/{self.slot.id}/',{'trainer':other.id},format='json')
        self.assertEqual(response.status_code,403)
        self.slot.refresh_from_db(); self.assertEqual(self.slot.trainer_id,self.trainer.id)
    def test_invalid_slot_id_returns_400(self):
        self.api.force_authenticate(self.client_user)
        self.assertEqual(self.api.post('/api/bookings/',{'slot':'abc'},format='json').status_code,400)
    def test_client_record_status_is_validated(self):
        record=ClientRecord.objects.create(user=self.client_user)
        staff=User.objects.create_user(username='r@test.local',email='r@test.local',password='StrongPass123!',role='receptionist')
        self.api.force_authenticate(staff)
        self.assertEqual(self.api.patch(f'/api/clients/{record.id}/',{'status':'hacked'},format='json').status_code,400)
        self.assertEqual(self.api.patch(f'/api/clients/{record.id}/',{'first_name':'  '},format='json').status_code,400)
        self.assertEqual(self.api.patch(f'/api/clients/{record.id}/',{'status':'inactive'},format='json').status_code,200)
