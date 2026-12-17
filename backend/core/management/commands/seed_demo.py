from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone
import os
from datetime import timedelta
from core.models import PersonalTrainer, AvailabilitySlot, ClientRecord
User=get_user_model()
class Command(BaseCommand):
    help='Create fictional Apex Fitness demo users, trainers and slots.'
    def handle(self,*args,**kwargs):
        password=os.environ.get('APEX_DEMO_PASSWORD')
        if not password:
            raise CommandError('Set APEX_DEMO_PASSWORD to a strong demo-only password before seeding accounts.')
        demo=[('manager@apex.test','Casey','Manager','manager'),('reception@apex.test','Taylor','Reception','receptionist'),('client@apex.test','Jordan','Lee','client'),('trainer@apex.test','Aruzhan','Trainer','trainer')]
        for email,first,last,role in demo:
            u,_=User.objects.get_or_create(username=email,defaults={'email':email,'first_name':first,'last_name':last,'role':role,'phone':'+77010000001' if role=='client' else ''})
            if role=='manager': u.is_staff=True; u.is_superuser=True  # Django Admin: show stored data in the demo
            u.set_password(password); u.save()
            if role=='client': ClientRecord.objects.get_or_create(user=u)
        trainers=[('Aruzhan S.','Strength & Conditioning'),('Timur K.','Functional Training'),('Dana M.','Personal Training')]
        for name,specialty in trainers:
            t,_=PersonalTrainer.objects.get_or_create(name=name,defaults={'specialty':specialty})
            if name=='Aruzhan S.':
                u=User.objects.get(username='trainer@apex.test'); t.user=u; t.save(update_fields=['user'])
            for day in range(1,8):
                start=(timezone.now()+timedelta(days=day)).replace(hour=9,minute=0,second=0,microsecond=0)
                for hour in (9,11,14,16):
                    s=start.replace(hour=hour); AvailabilitySlot.objects.get_or_create(trainer=t,start_at=s,defaults={'end_at':s+timedelta(hours=1),'is_available':True})
        self.stdout.write(self.style.SUCCESS('Demo data ready. Demo password was read from APEX_DEMO_PASSWORD.'))
