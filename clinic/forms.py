from datetime import datetime, timedelta
import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Appointment


def normalize_phone_number(value):
    return re.sub(r"[\s()-]", "", value)


class PatientAuthenticationForm(AuthenticationForm):
    def clean(self):
        phone = self.cleaned_data.get("username")
        if phone:
            self.cleaned_data["username"] = normalize_phone_number(phone)
        return super().clean()


class PatientRegistrationForm(forms.Form):
    first_name = forms.CharField(
        label="Ism",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        label="Familiya",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "family-name"}),
    )
    phone = forms.CharField(
        label="Telefon raqami",
        max_length=20,
        widget=forms.TextInput(
            attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+998 90 123 45 67"}
        ),
    )
    password = forms.CharField(
        label="Parol",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_phone(self):
        phone = normalize_phone_number(self.cleaned_data["phone"])
        if not re.fullmatch(r"\+?\d{9,15}", phone):
            raise forms.ValidationError("Telefon raqamini xalqaro formatda kiriting.")
        if get_user_model().objects.filter(username=phone).exists():
            raise forms.ValidationError("Bu telefon raqami bilan hisob allaqachon mavjud.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        phone = cleaned_data.get("phone")
        password = cleaned_data.get("password")
        if phone and password:
            user_model = get_user_model()
            candidate = user_model(
                username=phone,
                first_name=cleaned_data.get("first_name", ""),
                last_name=cleaned_data.get("last_name", ""),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data

    def save(self):
        user_model = get_user_model()
        return user_model.objects.create_user(
            username=self.cleaned_data["phone"],
            first_name=self.cleaned_data["first_name"],
            last_name=self.cleaned_data["last_name"],
            password=self.cleaned_data["password"],
        )


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("patient_name", "phone", "complaint", "appointment_date", "appointment_time")
        widgets = {
            "patient_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(
                attrs={"autocomplete": "tel", "placeholder": "+998 90 123 45 67"}
            ),
            "complaint": forms.Textarea(attrs={"rows": 4}),
            "appointment_date": forms.DateInput(attrs={"type": "date"}),
            "appointment_time": forms.Select(),
        }

    def __init__(self, *args, doctor, **kwargs):
        self.doctor = doctor
        self.patient = kwargs.pop("patient", None)
        self.exclude_appointment_id = kwargs.pop("exclude_appointment_id", None)
        if self.patient is not None:
            kwargs.setdefault("initial", {})
            kwargs["initial"].update(
                {
                    "patient_name": self.patient.get_full_name().strip(),
                    "phone": self.patient.username,
                }
            )
        super().__init__(*args, **kwargs)
        if self.patient is not None:
            self.fields["patient_name"].disabled = True
            self.fields["phone"].disabled = True
        self.fields["appointment_time"].choices = [("", "Avval sanani tanlang")]

        date_value = self.data.get("appointment_date") or self.initial.get("appointment_date")
        if date_value:
            try:
                appointment_date = (
                    date_value
                    if hasattr(date_value, "weekday")
                    else datetime.strptime(date_value, "%Y-%m-%d").date()
                )
            except (TypeError, ValueError):
                return
            self.fields["appointment_time"].choices = [
                (value.strftime("%H:%M"), value.strftime("%H:%M"))
                for value in self.available_times(appointment_date)
            ]

    def available_times(self, appointment_date):
        if not self.doctor.works_on(appointment_date):
            return []

        start = self.doctor.work_start
        end = self.doctor.work_end
        slots = []
        current = datetime.combine(appointment_date, start)
        closing = datetime.combine(appointment_date, end)
        now = timezone.localtime()
        occupied_appointments = Appointment.objects.filter(
            doctor=self.doctor,
            appointment_date=appointment_date,
        ).exclude(status=Appointment.Status.CANCELLED)
        if self.exclude_appointment_id:
            occupied_appointments = occupied_appointments.exclude(pk=self.exclude_appointment_id)
        occupied = set(occupied_appointments.values_list("appointment_time", flat=True))
        while current + timedelta(minutes=30) <= closing:
            slot = current.time()
            if (
                slot not in occupied
                and (
                    appointment_date > now.date()
                    or (appointment_date == now.date() and slot > now.time().replace(tzinfo=None))
                )
            ):
                slots.append(slot)
            current += timedelta(minutes=30)
        return slots

    def clean_appointment_date(self):
        appointment_date = self.cleaned_data["appointment_date"]
        if appointment_date < timezone.localdate():
            raise forms.ValidationError("O'tgan sanaga qabul tanlab bo'lmaydi.")
        if not self.doctor.works_on(appointment_date):
            raise forms.ValidationError("Tanlangan kunda shifokor qabul qilmaydi.")
        return appointment_date

    def clean_phone(self):
        phone = normalize_phone_number(self.cleaned_data["phone"])
        if not re.fullmatch(r"\+?\d{9,15}", phone):
            raise forms.ValidationError("Telefon raqamini xalqaro formatda kiriting.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        appointment_date = cleaned_data.get("appointment_date")
        appointment_time = cleaned_data.get("appointment_time")
        if appointment_date and appointment_time:
            if appointment_time not in self.available_times(appointment_date):
                self.add_error("appointment_time", "Bu vaqt band yoki qabul vaqtidan tashqarida.")
        return cleaned_data

    def save(self, commit=True):
        appointment = super().save(commit=False)
        appointment.doctor = self.doctor
        if self.patient is not None:
            appointment.patient = self.patient
        if commit:
            appointment.save()
        return appointment
