from django.core.management.base import BaseCommand

from clinic.models import Doctor, Specialty


SPECIALTIES = [
    ("Terapevt", "Umumiy kasalliklar va dastlabki ko'rik.", "isitma, shamollash, yo'tal, holsizlik"),
    ("Kardiolog", "Yurak-qon tomir tizimi bo'yicha mutaxassis.", "yurak, yurag, sanchish, bosim, ko'krak"),
    ("Nevrolog", "Asab tizimi va bosh og'riqlari bo'yicha mutaxassis.", "bosh, migren, asab, uvishish, bel"),
    ("Stomatolog", "Tish va og'iz bo'shlig'i salomatligi.", "tish, milk, jag', og'iz"),
    ("Pediatr", "Bolalar salomatligi va rivojlanishi.", "bola, bolam, chaqaloq, pediatr"),
    ("Dermatolog", "Teri, soch va tirnoq kasalliklari.", "teri, toshma, qichishish, allergiya"),
]

LEGACY_DOCTOR_NAMES = (
    "Dilshod Karimov",
    "Malika Rahimova",
    "Azizbek Jo'rayev",
    "Nodira Ismoilova",
    "Sardor Qodirov",
    "Gulnoza Tursunova",
    "Kamola Ergasheva",
    "Rustam Aliyev",
    "Dilorom Qodirova",
    "Shahnoza Akbarova",
)

SHOWCASE_DOCTORS = [
    {
        "full_name": "Jasur Ahmedov",
        "specialty": "Kardiolog",
        "experience_years": 18,
        "qualification": "Oliy toifali · taqdimot profili",
        "work_start": "09:00",
        "work_end": "17:00",
        "working_days": "Dushanba-Juma",
        "clinic_name": "Andijon viloyati ko'p tarmoqli tibbiyot markazi",
        "clinic_address": "Andijon shahri — namunaviy manzil",
        "region": "Andijon shahri",
        "clinic_type": Doctor.ClinicType.PUBLIC,
        "rating": "4.90",
        "patients_seen": 1240,
        "consultation_price": 90000,
    },
]


class Command(BaseCommand):
    help = "MEDNAVBAT taqdimoti uchun namunaviy mutaxassis va bitta shifokor profilini sozlaydi."

    def handle(self, *args, **options):
        specialty_map = {}
        for name, description, keywords in SPECIALTIES:
            specialty, _ = Specialty.objects.update_or_create(
                name=name,
                defaults={"description": description, "keywords": keywords},
            )
            specialty_map[name] = specialty

        showcase_names = {doctor["full_name"] for doctor in SHOWCASE_DOCTORS}
        removed_count = 0
        retained_count = 0
        legacy_doctors = Doctor.objects.filter(full_name__in=LEGACY_DOCTOR_NAMES).exclude(
            full_name__in=showcase_names
        )
        for doctor in legacy_doctors:
            if doctor.appointments.exists():
                doctor.is_active = False
                doctor.save(update_fields=["is_active"])
                retained_count += 1
            else:
                doctor.delete()
                removed_count += 1

        for doctor_data in SHOWCASE_DOCTORS:
            defaults = doctor_data.copy()
            specialty_name = defaults.pop("specialty")
            defaults["specialty"] = specialty_map[specialty_name]
            Doctor.objects.update_or_create(
                full_name=doctor_data["full_name"],
                defaults=defaults,
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Tayyor: {} mutaxassislik, {} namunaviy shifokor, {} eski demo shifokor o'chirildi, "
                "{} qabul tarixi sabab nofaol qilindi.".format(
                    Specialty.objects.count(),
                    len(SHOWCASE_DOCTORS),
                    removed_count,
                    retained_count,
                )
            )
        )
