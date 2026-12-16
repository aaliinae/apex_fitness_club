from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, ClientRecord, PersonalTrainer, AvailabilitySlot, Appointment, Confirmation
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets=UserAdmin.fieldsets+(('Apex profile',{'fields':('role','phone')}),)
admin.site.register([ClientRecord,PersonalTrainer,AvailabilitySlot,Appointment,Confirmation])
