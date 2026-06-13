from django.contrib import admin
from .models import Patient, ClinicSettings


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('token_number', 'name', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'token_number')


@admin.register(ClinicSettings)
class ClinicSettingsAdmin(admin.ModelAdmin):
    list_display = ('average_consultation_time',)
