from datetime import time, timedelta
from io import StringIO
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.core import signing
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import AppointmentForm
from .models import Appointment, Doctor, Specialty


class AppointmentFlowTests(TestCase):
    def setUp(self):
        self.specialty = Specialty.objects.create(
            name="Kardiolog", description="Yurak shifokori", keywords="yurak, yurag, bosim"
        )
        self.doctor = Doctor.objects.create(
            full_name="Test Shifokor",
            specialty=self.specialty,
            experience_years=5,
            consultation_price=100000,
            work_start=time(9, 0),
            work_end=time(11, 0),
            working_days="Dushanba-Juma",
            clinic_name="Test klinika",
            clinic_address="Toshkent",
        )

    def next_working_date(self):
        date = timezone.localdate() + timedelta(days=1)
        while not self.doctor.works_on(date):
            date += timedelta(days=1)
        return date

    def test_complaint_search_recommends_matching_specialty(self):
        response = self.client.get(reverse("home"), {"q": "yuragim sanchyapti"})
        self.assertContains(response, self.doctor.full_name)

    def test_quick_search_phrases_find_the_matching_specialty(self):
        neurologist = Doctor.objects.create(
            full_name="Nevrolog Mutaxassisi",
            specialty=Specialty.objects.create(
                name="Nevrolog", description="Asab tizimi", keywords="bosh, migren"
            ),
            consultation_price=100000,
            clinic_name="Nevrologiya klinikasi",
            clinic_address="Andijon shahri",
        )
        dentist = Doctor.objects.create(
            full_name="Stomatolog Mutaxassisi",
            specialty=Specialty.objects.create(
                name="Stomatolog", description="Tish shifokori", keywords="tish, milk"
            ),
            consultation_price=100000,
            clinic_name="Stomatologiya klinikasi",
            clinic_address="Andijon shahri",
        )
        for phrase, expected in (
            ("Yuragim sanchyapti", self.doctor.full_name),
            ("Boshim og‘riyapti", neurologist.full_name),
            ("Tish og‘rig‘i", dentist.full_name),
        ):
            with self.subTest(phrase=phrase):
                response = self.client.get(reverse("home"), {"q": phrase})
                self.assertContains(response, expected)

    def test_static_css_is_served_and_linked_from_homepage(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'href="/static/clinic/css/style.css"')
        self.assertIsNotNone(finders.find("clinic/css/style.css"))

    def test_homepage_uses_dark_theme_and_famous_doctor_marquee(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'data-theme="dark"')
        self.assertNotContains(response, "theme-toggle")
        self.assertNotContains(response, "PLATFORMA KO‘RSATKICHLARI")
        self.assertContains(response, "Abu Ali ibn Sino")
        self.assertContains(response, "Nikolay Pirogov")
        self.assertContains(response, "Leo Bokeriya")
        self.assertEqual(len(response.context["famous_doctors"]), 5)
        self.assertEqual(
            [value for value, _ in Doctor.REGION_CHOICES],
            ["Andijon shahri", "Toshkent"],
        )
        self.assertNotContains(response, "hero-photo-two")
        self.assertContains(response, "Ro‘yxatdan o‘tish")

    def test_region_and_clinic_filters_narrow_doctor_results(self):
        other_doctor = Doctor.objects.create(
            full_name="Toshkent Klinikasi Mutaxassisi",
            specialty=self.specialty,
            experience_years=8,
            consultation_price=80000,
            work_start=time(9, 0),
            work_end=time(17, 0),
            working_days="Dushanba-Juma",
            clinic_name="Toshkent klinikasi",
            clinic_address="Toshkent",
            region="Toshkent",
            clinic_type=Doctor.ClinicType.PRIVATE,
        )
        response = self.client.get(
            reverse("home"), {"region": "Toshkent", "clinic_type": Doctor.ClinicType.PRIVATE}
        )
        self.assertContains(response, other_doctor.full_name)
        self.assertNotContains(response, self.doctor.full_name)

    def test_live_queue_monitor_returns_real_queue_records(self):
        appointment = Appointment.objects.create(
            patient_name="Test Bemor",
            phone="+998901234567",
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=timezone.localdate(),
            appointment_time=time(0, 0),
            status=Appointment.Status.IN_PROGRESS,
        )
        response = self.client.get(reverse("live_queue"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["current"]["queue_id"], appointment.queue_id)

    def test_signed_ticket_verification_hides_patient_private_details(self):
        appointment = Appointment.objects.create(
            patient_name="Maxfiy Bemor",
            phone="+998901234567",
            complaint="Maxfiy shikoyat",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
        )
        token = signing.dumps(appointment.queue_id, salt="clinic.queue-ticket")
        response = self.client.get(reverse("ticket_verify", kwargs={"token": token}))
        self.assertContains(response, appointment.queue_id)
        self.assertContains(response, "Navbat ma’lumoti haqiqiy")
        self.assertNotContains(response, appointment.phone)
        self.assertNotContains(response, appointment.complaint)

    def test_seed_data_removes_legacy_demo_doctors_and_is_repeatable(self):
        for name in ("Dilshod Karimov", "Shahnoza Akbarova"):
            Doctor.objects.create(
                full_name=name,
                specialty=self.specialty,
                experience_years=3,
                consultation_price=100000,
                clinic_name="Eski demo klinika",
                clinic_address="Andijon",
            )
        call_command("seed_data", stdout=StringIO())
        call_command("seed_data", stdout=StringIO())
        self.assertFalse(Doctor.objects.filter(full_name="Dilshod Karimov").exists())
        self.assertFalse(Doctor.objects.filter(full_name="Shahnoza Akbarova").exists())
        self.assertEqual(Doctor.objects.filter(qualification__contains="taqdimot profili").count(), 1)

    def test_cancelled_appointment_releases_slot(self):
        date = self.next_working_date()
        appointment = Appointment.objects.create(
            patient_name="Test Bemor",
            phone="+998901234567",
            complaint="Yurak og'rig'i",
            doctor=self.doctor,
            appointment_date=date,
            appointment_time=time(9, 0),
        )
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status"])

        form = AppointmentForm(doctor=self.doctor, initial={"appointment_date": date})
        self.assertIn(time(9, 0), form.available_times(date))

    def test_active_appointment_slot_is_unique(self):
        date = self.next_working_date()
        Appointment.objects.create(
            patient_name="Bemor 1",
            phone="+998901234567",
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=date,
            appointment_time=time(9, 0),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Appointment.objects.create(
                    patient_name="Bemor 2",
                    phone="+998901234568",
                    complaint="Yurak",
                    doctor=self.doctor,
                    appointment_date=date,
                    appointment_time=time(9, 0),
                )

    def test_booking_and_patient_reschedule(self):
        date = self.next_working_date()
        patient = get_user_model().objects.create_user(
            username="+998901234567",
            first_name="Test",
            last_name="Bemor",
            password="Safe-test-password-2026",
        )
        self.client.force_login(patient)
        with patch("clinic.views.notify_doctor", return_value=False):
            response = self.client.post(
                reverse("book_appointment", args=[self.doctor.pk]),
                {
                    "patient_name": "Test Bemor",
                    "phone": "+998901234567",
                    "complaint": "Yuragim sanchyapti",
                    "appointment_date": date.isoformat(),
                    "appointment_time": "09:00",
                },
            )
        self.assertEqual(response.status_code, 200)
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.patient, patient)
        self.assertContains(response, appointment.queue_id)
        self.assertContains(response, "data:image/png;base64,")
        self.assertContains(response, "medical-permit-card")
        self.assertContains(response, "QR orqali tasdiqlash")
        ticket_url = response.context["ticket_url"]
        ticket_response = self.client.get(urlsplit(ticket_url).path)
        self.assertContains(ticket_response, "Navbat ma’lumoti haqiqiy")

        response = self.client.post(
            reverse("update_patient_appointment", args=[appointment.pk]),
            {
                "phone": appointment.phone,
                "action": "reschedule",
                "appointment_date": date.isoformat(),
                "appointment_time": "09:30",
            },
        )
        appointment.refresh_from_db()
        self.assertRedirects(
            response,
            reverse("patient_appointments"),
        )
        self.assertEqual(appointment.appointment_time, time(9, 30))

    def test_patient_registration_links_matching_legacy_appointments(self):
        appointment = Appointment.objects.create(
            patient_name="Oldingi Bemor",
            phone="+998901234500",
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
        )
        response = self.client.post(
            reverse("patient_register"),
            {
                "first_name": "Ali",
                "last_name": "Valiyev",
                "phone": "+998 90 123 45 00",
                "password": "Safe-test-password-2026",
            },
        )
        self.assertRedirects(response, reverse("patient_appointments"))
        user = get_user_model().objects.get(username="+998901234500")
        appointment.refresh_from_db()
        self.assertEqual(appointment.patient, user)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertTrue(admin.site.is_registered(get_user_model()))

    def test_patient_login_and_appointments_are_account_scoped(self):
        user_model = get_user_model()
        owner = user_model.objects.create_user(
            username="+998901234501",
            first_name="Bemor",
            last_name="Bir",
            password="Safe-test-password-2026",
        )
        other = user_model.objects.create_user(
            username="+998901234502",
            first_name="Bemor",
            last_name="Ikki",
            password="Safe-test-password-2026",
        )
        own_appointment = Appointment.objects.create(
            patient_name="Bemor Bir",
            phone=owner.username,
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
            status=Appointment.Status.CANCELLED,
        )
        Appointment.objects.create(
            patient=other,
            patient_name="Bemor Ikki",
            phone=other.username,
            complaint="Bosh",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 30),
        )

        response = self.client.get(reverse("patient_appointments"))
        self.assertRedirects(
            response,
            "{}?next={}".format(reverse("patient_login"), reverse("patient_appointments")),
        )
        response = self.client.post(
            reverse("patient_login"),
            {"username": "+998 90 123 45 01", "password": "Safe-test-password-2026"},
        )
        self.assertRedirects(response, reverse("patient_appointments"))
        own_appointment.refresh_from_db()
        self.assertEqual(own_appointment.patient, owner)
        response = self.client.get(reverse("patient_appointments"))
        self.assertContains(response, own_appointment.queue_id)
        self.assertNotContains(response, "Bemor Ikki")

    def test_authenticated_booking_prefills_and_locks_patient_identity(self):
        user = get_user_model().objects.create_user(
            username="+998901234505",
            first_name="Dilnoza",
            last_name="Karimova",
            password="Safe-test-password-2026",
        )
        self.client.force_login(user)
        response = self.client.get(reverse("book_appointment", args=[self.doctor.pk]))
        self.assertContains(response, 'value="Dilnoza Karimova"')
        self.assertContains(response, 'value="+998901234505"')
        self.assertContains(response, "disabled")

    def test_patient_cannot_change_another_accounts_appointment(self):
        user_model = get_user_model()
        owner = user_model.objects.create_user(
            username="+998901234503",
            first_name="Bemor",
            last_name="Ega",
            password="Safe-test-password-2026",
        )
        other = user_model.objects.create_user(
            username="+998901234504",
            first_name="Bemor",
            last_name="Begona",
            password="Safe-test-password-2026",
        )
        appointment = Appointment.objects.create(
            patient=other,
            patient_name="Bemor Begona",
            phone=other.username,
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
        )
        self.client.force_login(owner)
        response = self.client.post(
            reverse("update_patient_appointment", args=[appointment.pk]),
            {"action": "cancel"},
        )
        self.assertEqual(response.status_code, 404)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.NEW)

    def test_doctor_dashboard_only_updates_own_appointments(self):
        User = get_user_model()
        user = User.objects.create_user(username="doctor", password="safe-test-password")
        self.doctor.user = user
        self.doctor.save(update_fields=["user"])
        appointment = Appointment.objects.create(
            patient_name="Test Bemor",
            phone="+998901234567",
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
        )
        self.client.force_login(user)

        response = self.client.get(reverse("doctor_dashboard"))
        self.assertContains(response, appointment.patient_name)
        response = self.client.post(
            reverse("update_doctor_appointment", args=[appointment.pk]),
            {"action": "confirm"},
        )
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.CONFIRMED)
        self.assertRedirects(response, reverse("doctor_dashboard"))

        self.client.post(
            reverse("update_doctor_appointment", args=[appointment.pk]),
            {"action": "start"},
        )
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.IN_PROGRESS)
