from datetime import datetime, time, timedelta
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
from .models import Appointment, Doctor, Remedy, Specialty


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

    def test_quick_booking_pills_prefill_an_available_date_and_time(self):
        response = self.client.get(reverse("home"))
        slots = response.context["featured_doctor_slots"]
        self.assertEqual(len(slots), 3)
        self.assertIn("appointment_date=", slots[0]["url"])
        self.assertIn("appointment_time=", slots[0]["url"])
        booking = self.client.get(slots[0]["url"])
        self.assertEqual(booking.status_code, 200)
        self.assertEqual(booking.context["form"]["appointment_time"].value(), slots[0]["time"])

    def test_home_includes_seven_day_booking_widget(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'data-doctor-schedule')
        self.assertContains(response, 'data-schedule-date')
        self.assertContains(response, 'data-schedule-slots')
        self.assertContains(response, 'data-schedule-book')
        self.assertEqual(len(response.context["doctors"][0].schedule_days), 7)

    def test_home_shows_live_regional_stats_without_a_sample_qr(self):
        response = self.client.get(reverse("home"))
        stats = {item["region"]: item for item in response.context["clinic_region_stats"]}

        self.assertEqual(stats["Andijon shahri"]["active_doctors"], 1)
        self.assertEqual(stats["Andijon shahri"]["today_appointments"], 0)
        self.assertEqual(stats["Toshkent"]["active_doctors"], 0)
        self.assertContains(response, "KLINIKALAR HOLATI")
        self.assertNotContains(response, "NAMUNA TALON")
        self.assertContains(response, "<video", count=2)
        self.assertContains(response, 'data-hero-video-index="2"')

    def test_seeded_home_has_eight_featured_specialties_and_sixteen_daily_slots(self):
        call_command("seed_data", stdout=StringIO())

        response = self.client.get(reverse("home"))
        doctor = response.context["doctors"][0]

        self.assertEqual(len(response.context["popular_specialties"]), 8)
        self.assertEqual(len(doctor.schedule_days), 7)
        self.assertEqual(len(doctor.initial_schedule_day["slots"]), 16)

    def test_home_shows_booking_action_instead_of_zero_specialists(self):
        self.doctor.is_active = False
        self.doctor.save(update_fields=["is_active"])

        response = self.client.get(reverse("home"))

        self.assertContains(response, "Qabulga yozilish")
        self.assertNotContains(response, "0 ta shifokor faol")
        self.assertNotContains(response, "Mutaxassislik bo‘yicha tanlang")

    def test_availability_api_marks_booked_slot_and_returns_remaining_slots(self):
        appointment_date = self.next_working_date()
        Appointment.objects.create(
            doctor=self.doctor,
            patient_name="Test Bemor",
            phone="+998901234567",
            complaint="Sinov",
            appointment_date=appointment_date,
            appointment_time=time(9, 0),
        )

        response = self.client.get(
            reverse("available_slots", args=[self.doctor.pk]),
            {"date": appointment_date.isoformat()},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("09:00", response.json()["slots"])
        self.assertIn("09:00", response.json()["booked_slots"])
        self.assertEqual(response.json()["all_slots"][0]["reason"], "booked")

    def test_availability_api_marks_non_working_day_as_closed(self):
        appointment_date = timezone.localdate() + timedelta(days=1)
        while self.doctor.works_on(appointment_date):
            appointment_date += timedelta(days=1)

        response = self.client.get(
            reverse("available_slots", args=[self.doctor.pk]),
            {"date": appointment_date.isoformat()},
        )

        self.assertFalse(response.json()["is_working_day"])
        self.assertFalse(response.json()["day_full"])
        self.assertTrue(
            all(slot["reason"] == "closed" for slot in response.json()["all_slots"])
        )

    def test_availability_api_marks_a_fully_booked_day(self):
        appointment_date = self.next_working_date()
        for appointment_time in (time(9, 0), time(9, 30), time(10, 0), time(10, 30)):
            Appointment.objects.create(
                doctor=self.doctor,
                patient_name="Test Bemor",
                phone="+998901234567",
                complaint="Sinov",
                appointment_date=appointment_date,
                appointment_time=appointment_time,
            )

        response = self.client.get(
            reverse("available_slots", args=[self.doctor.pk]),
            {"date": appointment_date.isoformat()},
        )

        self.assertTrue(response.json()["day_full"])
        self.assertEqual(response.json()["slots"], [])

    def test_availability_api_blocks_elapsed_slots_today(self):
        appointment_date = self.next_working_date()
        mocked_now = timezone.make_aware(
            datetime.combine(appointment_date, time(9, 45)),
            timezone.get_current_timezone(),
        )
        with patch("clinic.views.timezone.localtime", return_value=mocked_now):
            response = self.client.get(
                reverse("available_slots", args=[self.doctor.pk]),
                {"date": appointment_date.isoformat()},
            )

        self.assertEqual(response.json()["all_slots"][0]["time"], "09:00")
        self.assertEqual(response.json()["all_slots"][0]["reason"], "past")
        self.assertEqual(response.json()["all_slots"][1]["reason"], "past")
        self.assertNotIn("09:00", response.json()["slots"])

    def test_complaint_search_shows_general_guidance_and_booking_link(self):
        Remedy.objects.create(
            name="Yurak sohasidagi og‘riqda ehtiyot chorasi",
            content_type=Remedy.ContentType.FIRST_AID,
            symptom_keywords="yurak, yurag, sanchish",
            specialty=self.specialty,
            usage_guide="Harakatni to‘xtating va holatni kuzating.",
            action_steps="Harakatni to‘xtating.\n103 ga qo‘ng‘iroq qiling.",
            warning="Kuchli ko‘krak og‘rig‘ida 103 ga qo‘ng‘iroq qiling.",
        )
        response = self.client.get(reverse("home"), {"q": "yuragim sanchyapti"})
        self.assertContains(response, "Yurak sohasidagi og‘riqda ehtiyot chorasi")
        self.assertContains(response, "Harakatni to‘xtating")
        self.assertContains(response, "103 ga qo‘ng‘iroq qiling")
        self.assertContains(response, "Harakatni to‘xtating.")
        self.assertContains(response, reverse("book_appointment", args=[self.doctor.pk]))
        self.assertContains(response, "dori yoki malhamni shikoyatga qarab buyurmaydi")

    def test_search_normalizes_cyrillic_and_uzbek_suffixes(self):
        neurologist = Doctor.objects.create(
            full_name="Nevrolog Test",
            specialty=Specialty.objects.create(
                name="Nevrolog", description="Asab tizimi", keywords="bosh, migren"
            ),
            consultation_price=100000,
            clinic_name="Nevrologiya klinikasi",
            clinic_address="Andijon shahri",
        )
        Remedy.objects.create(
            name="Bosh og‘rig‘ida umumiy yordam",
            content_type=Remedy.ContentType.FIRST_AID,
            symptom_keywords="bosh, migren",
            specialty=neurologist.specialty,
            usage_guide="Tinch joyda dam oling.",
            warning="Kuchli belgida tibbiy yordamga murojaat qiling.",
        )
        for complaint in ("boshim og'riyapti", "бошим оғрияпти", "бош оғриғи"):
            with self.subTest(complaint=complaint):
                response = self.client.get(reverse("home"), {"q": complaint})
                self.assertContains(response, neurologist.full_name)
                self.assertContains(response, "Bosh og‘rig‘ida umumiy yordam")

    def test_live_suggestions_support_cyrillic_queries(self):
        Remedy.objects.create(
            name="Tomoq og‘rig‘ida yordam",
            content_type=Remedy.ContentType.FIRST_AID,
            symptom_keywords="tomoq",
            specialty=self.specialty,
            usage_guide="Suyuqlik iching.",
            warning="Nafas qisilsa tez yordam chaqiring.",
        )
        response = self.client.get(reverse("symptom_suggestions"), {"q": "томоқ"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["suggestions"][0]["label"], "Tomoq og‘rig‘ida yordam")

    def test_seeded_symptoms_match_expected_specialty_in_both_scripts(self):
        call_command("seed_data", stdout=StringIO())
        expected = {
            "бошим оғрияпти": "Nevrolog",
            "yuragim sanchyapti": "Kardiolog",
            "belim og'ridi": "Ortoped",
            "tishim": "Stomatolog",
            "isitma": "Terapevt",
            "томоғим оғрияпти": "Terapevt",
            "oshqozon og‘rig‘i": "Terapevt",
            "bolam": "Pediatr",
        }
        for complaint, specialty_name in expected.items():
            with self.subTest(complaint=complaint):
                response = self.client.get(reverse("home"), {"q": complaint})
                self.assertEqual(
                    response.context["matched_remedy"].specialty.name,
                    specialty_name,
                )

    def test_medication_reference_is_not_exposed_as_symptom_recommendation(self):
        Remedy.objects.create(
            name="Namuna dori ma'lumoti",
            symptom_keywords="yurak, yurag, sanchish",
            specialty=self.specialty,
            usage_guide="Faqat ichki ma'lumot.",
            warning="Shifokorga murojaat qiling.",
        )
        response = self.client.get(reverse("home"), {"q": "yuragim sanchyapti"})
        self.assertNotContains(response, "Namuna dori ma'lumoti")
        self.assertContains(response, "tasdiqlangan umumiy ma’lumot topilmadi")

    def test_remedy_catalog_page_is_available(self):
        response = self.client.get(reverse("remedy_catalog"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Shikoyatlar bo‘yicha umumiy ma’lumot")
        self.assertContains(response, "dorilarni shikoyatga qarab tanlash")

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

    def test_homepage_uses_light_theme_and_famous_doctor_marquee(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, '<html lang="uz">')
        self.assertNotContains(response, 'data-theme="dark"')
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
        self.assertEqual(response.json()["current"]["specialty"], self.specialty.name)
        self.assertEqual(response.json()["current"]["clinic"], self.doctor.clinic_name)
        region_stats = {item["region"]: item for item in response.json()["regions"]}
        self.assertEqual(region_stats["Andijon shahri"]["today_appointments"], 1)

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
        self.assertContains(response, 'data-ticket-scanner')
        self.assertContains(response, "QR-kodni skanerlash / tasdiqlash")
        self.assertNotContains(response, appointment.patient_name)
        self.assertNotContains(response, appointment.phone)
        self.assertNotContains(response, appointment.complaint)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.NEW)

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
        self.assertEqual(Doctor.objects.count(), 1)
        self.assertEqual(Remedy.objects.count(), 11)

    def test_seed_data_preserves_doctors_with_appointment_history_as_inactive(self):
        appointment = Appointment.objects.create(
            patient_name="Tarixiy Bemor",
            phone="+998901234567",
            complaint="Yurak",
            doctor=self.doctor,
            appointment_date=self.next_working_date(),
            appointment_time=time(9, 0),
        )
        call_command("seed_data", stdout=StringIO())
        self.doctor.refresh_from_db()
        appointment.refresh_from_db()
        self.assertFalse(self.doctor.is_active)
        self.assertEqual(appointment.doctor_id, self.doctor.pk)
        self.assertEqual(Doctor.objects.filter(is_active=True).count(), 1)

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
        self.assertContains(response, appointment.patient_name)
        self.assertContains(response, appointment.complaint)
        self.assertContains(response, self.doctor.clinic_name)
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
