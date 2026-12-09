from django.contrib import admin

from .models import Appointment, Doctor, Remedy, Specialty


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name", "description", "keywords")
    ordering = ("name",)


@admin.register(Remedy)
class RemedyAdmin(admin.ModelAdmin):
    list_display = ("name", "content_type", "specialty", "severity")
    list_filter = ("content_type", "specialty")
    search_fields = ("name", "symptom_keywords", "specialty__name", "usage_guide")
    list_select_related = ("specialty",)
    ordering = ("name",)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "specialty",
        "experience_years",
        "qualification",
        "rating",
        "patients_seen",
        "work_hours",
        "clinic_name",
        "clinic_phone",
        "region",
        "clinic_type",
        "is_active",
    )
    list_filter = ("specialty", "is_active", "working_days", "region", "clinic_type")
    search_fields = (
        "full_name",
        "specialty__name",
        "clinic_name",
        "clinic_address",
        "clinic_phone",
        "region",
    )
    list_select_related = ("specialty", "user")
    ordering = ("full_name",)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "queue_id",
        "patient",
        "patient_name",
        "phone",
        "doctor",
        "appointment_date",
        "appointment_time",
        "status",
        "created_at",
    )
    list_filter = ("status", "appointment_date", "doctor__specialty")
    search_fields = (
        "queue_id",
        "patient__username",
        "patient__first_name",
        "patient__last_name",
        "patient_name",
        "phone",
        "doctor__full_name",
        "complaint",
    )
    list_select_related = ("patient", "doctor", "doctor__specialty")
    date_hierarchy = "appointment_date"
    ordering = ("-created_at",)
    readonly_fields = ("queue_id", "created_at")
