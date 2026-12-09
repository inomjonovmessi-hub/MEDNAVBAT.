import secrets
import string

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


WEEKDAY_NAMES = {
    "dushanba": 0,
    "seshanba": 1,
    "chorshanba": 2,
    "payshanba": 3,
    "juma": 4,
    "shanba": 5,
    "yakshanba": 6,
}


class Specialty(models.Model):
    name = models.CharField("Mutaxassislik nomi", max_length=100, unique=True)
    description = models.TextField("Tavsif", blank=True)
    keywords = models.TextField(
        "Shikoyat kalit so'zlari",
        help_text="Vergul bilan ajrating. Masalan: yurak, sanchish, bosim",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Mutaxassislik"
        verbose_name_plural = "Mutaxassisliklar"

    def __str__(self):
        return self.name

    def keyword_list(self):
        return [word.strip().casefold() for word in self.keywords.split(",") if word.strip()]


class Remedy(models.Model):
    class ContentType(models.TextChoices):
        FIRST_AID = "first_aid", "Umumiy birinchi yordam"
        MEDICATION_REFERENCE = "medication_reference", "Dori ma'lumoti (saytda tavsiya qilinmaydi)"

    class Severity(models.TextChoices):
        LOW = "low", "Past"
        MODERATE = "moderate", "O'rta"
        HIGH = "high", "Yuqori e'tibor"

    name = models.CharField("Malham yoki yordam nomi", max_length=150)
    content_type = models.CharField(
        "Ma'lumot turi",
        max_length=24,
        choices=ContentType.choices,
        default=ContentType.MEDICATION_REFERENCE,
        help_text="Dori ma'lumotlari shikoyat qidiruvida yoki ommaviy katalogda ko'rsatilmaydi.",
    )
    symptom_keywords = models.TextField(
        "Shikoyat kalit so'zlari",
        help_text="Vergul bilan ajrating. Dori tavsiyasi emas, umumiy ma'lumot uchun ishlatiladi.",
    )
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.PROTECT,
        related_name="remedies",
        verbose_name="Bog'langan mutaxassislik",
    )
    usage_guide = models.TextField(
        "Umumiy yordam ma'lumoti",
        help_text="Dori dozasi yoki shaxsiy davolash rejasini kiritmang.",
    )
    action_steps = models.TextField(
        "1-2-3 umumiy harakatlar",
        blank=True,
        help_text="Har bir qadamni yangi satrda yozing. Shoshilinch yordam belgilarini albatta kiriting.",
    )
    severity = models.CharField(
        "E'tibor darajasi",
        max_length=10,
        choices=Severity.choices,
        default=Severity.MODERATE,
    )
    warning = models.TextField(
        "Ogohlantirish",
        help_text="Bemorni mutaxassis bilan maslahatlashishga yo'naltiring.",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Yordam yoki dori ma'lumoti"
        verbose_name_plural = "Yordam va dori ma'lumotlari"

    def __str__(self):
        return self.name

    def symptom_keyword_list(self):
        return [word.strip().casefold() for word in self.symptom_keywords.split(",") if word.strip()]

    @property
    def action_step_list(self):
        return [step.strip() for step in self.action_steps.splitlines() if step.strip()]


class Doctor(models.Model):
    class ClinicType(models.TextChoices):
        PUBLIC = "public", "Davlat shifoxonasi"
        PRIVATE = "private", "Xususiy klinika"

    REGION_CHOICES = [
        ("Andijon shahri", "Andijon shahri"),
        ("Toshkent", "Toshkent"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doctor_profile",
        verbose_name="Kabinet foydalanuvchisi",
    )
    full_name = models.CharField("Ism-familiyasi", max_length=150)
    specialty = models.ForeignKey(
        Specialty, on_delete=models.PROTECT, related_name="doctors", verbose_name="Mutaxassisligi"
    )
    experience_years = models.PositiveSmallIntegerField("Ish tajribasi (yil)", default=0)
    qualification = models.CharField("Malaka toifasi", max_length=100, blank=True)
    photo = models.ImageField("Rasm", upload_to="doctors/", blank=True)
    consultation_price = models.DecimalField(
        "Qabul narxi (so'm)", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    work_start = models.TimeField("Ish boshlanishi", default="09:00")
    work_end = models.TimeField("Ish tugashi", default="17:00")
    working_days = models.CharField(
        "Qabul kunlari",
        max_length=100,
        default="Dushanba-Juma",
        help_text="Masalan: Dushanba-Juma yoki Dushanba,Chorshanba,Juma",
    )
    clinic_name = models.CharField("Klinika nomi", max_length=150)
    clinic_address = models.CharField("Klinika manzili", max_length=255)
    clinic_phone = models.CharField("Klinika telefoni", max_length=30, blank=True)
    consultation_languages = models.CharField(
        "Qabul tillari", max_length=100, default="O‘zbek, Rus"
    )
    region = models.CharField(
        "Hudud", max_length=80, choices=REGION_CHOICES, default="Andijon shahri"
    )
    clinic_type = models.CharField(
        "Klinika turi", max_length=10, choices=ClinicType.choices, default=ClinicType.PUBLIC
    )
    rating = models.DecimalField(
        "Reyting", max_digits=3, decimal_places=2, default=4.90,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    patients_seen = models.PositiveIntegerField("Qabul qilingan bemorlar", default=0)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ["full_name"]
        verbose_name = "Shifokor"
        verbose_name_plural = "Shifokorlar"

    def __str__(self):
        return self.full_name

    @property
    def work_hours(self):
        return "{} - {}".format(self.work_start.strftime("%H:%M"), self.work_end.strftime("%H:%M"))

    def working_weekdays(self):
        days = set()
        for item in self.working_days.casefold().split(","):
            names = [name.strip() for name in item.split("-") if name.strip()]
            indices = [WEEKDAY_NAMES[name] for name in names if name in WEEKDAY_NAMES]
            if len(names) == 2 and len(indices) == 2:
                first, last = indices
                days.update(range(first, last + 1) if first <= last else range(first, 7))
                if first > last:
                    days.update(range(0, last + 1))
            else:
                days.update(indices)
        return days

    def works_on(self, date):
        return date.weekday() in self.working_weekdays()


class Appointment(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        CONFIRMED = "confirmed", "Tasdiqlangan"
        IN_PROGRESS = "in_progress", "Qabulda"
        COMPLETED = "completed", "Yakunlangan"
        CANCELLED = "cancelled", "Bekor qilingan"

    queue_id = models.CharField("Navbat ID", max_length=12, unique=True, editable=False)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_appointments",
        verbose_name="Bemor hisobi",
    )
    patient_name = models.CharField("Bemor ism-familiyasi", max_length=150)
    phone = models.CharField("Telefon raqami", max_length=20, db_index=True)
    complaint = models.TextField("Shikoyati / og'riq tavsifi")
    doctor = models.ForeignKey(
        Doctor, on_delete=models.PROTECT, related_name="appointments", verbose_name="Shifokor"
    )
    appointment_date = models.DateField("Qabul sanasi")
    appointment_time = models.TimeField("Qabul vaqti")
    status = models.CharField(
        "Holati", max_length=12, choices=Status.choices, default=Status.NEW, db_index=True
    )
    created_at = models.DateTimeField("Yaratilgan vaqti", auto_now_add=True)

    class Meta:
        ordering = ["appointment_date", "appointment_time"]
        verbose_name = "Qabul"
        verbose_name_plural = "Qabullar"
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "appointment_date", "appointment_time"],
                condition=~Q(status="cancelled"),
                name="unique_active_doctor_appointment_slot",
            )
        ]

    def __str__(self):
        return "{} — {} ({})".format(self.queue_id, self.patient_name, self.appointment_date)

    def save(self, *args, **kwargs):
        if not self.queue_id:
            alphabet = string.ascii_uppercase + string.digits
            while True:
                candidate = "MN-" + "".join(secrets.choice(alphabet) for _ in range(8))
                if not Appointment.objects.filter(queue_id=candidate).exists():
                    self.queue_id = candidate
                    break
        super().save(*args, **kwargs)
