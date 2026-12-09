from django.core.management.base import BaseCommand

from clinic.models import Doctor, Remedy, Specialty


SPECIALTIES = [
    ("Terapevt", "Umumiy kasalliklar va dastlabki ko'rik.", "isitma, shamollash, yo'tal, holsizlik, tomoq, tomog', oshqozon, qorin"),
    ("Kardiolog", "Yurak-qon tomir tizimi bo'yicha mutaxassis.", "yurak, yurag, sanchish, bosim, ko'krak"),
    ("Nevrolog", "Asab tizimi va bosh og'riqlari bo'yicha mutaxassis.", "bosh, migren, asab, uvishish"),
    ("Stomatolog", "Tish va og'iz bo'shlig'i salomatligi.", "tish, milk, jag', og'iz"),
    ("Pediatr", "Bolalar salomatligi va rivojlanishi.", "bola, bolam, chaqaloq, pediatr"),
    ("Dermatolog", "Teri, soch va tirnoq kasalliklari.", "teri, toshma, qichishish, allergiya"),
    ("Travmatolog", "Jarohat, suyak va yumshoq to'qimalar shikastlanishlari.", "jarohat, yiqilish, lat yeyish, shikast, sinish"),
    ("Pulmonolog", "Nafas yo'llari va o'pka salomatligi.", "o'pka, nafas, hansirash, bronx"),
    ("Ortoped", "Suyak-bo'g'im va tayanch-harakat tizimi.", "bel, belim, bo'g'im, mushak, bo'yin, umurtqa"),
]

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
        "consultation_languages": "O‘zbek, Rus",
        "region": "Andijon shahri",
        "clinic_type": Doctor.ClinicType.PUBLIC,
        "rating": "4.90",
        "patients_seen": 1240,
        "consultation_price": 90000,
    },
]

FIRST_AID_GUIDES = [
    {
        "name": "Bosh og‘rig‘ida umumiy yordam",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "bosh, bosh og‘rig‘i, migren, headache",
        "specialty": "Nevrolog",
        "action_steps": "Og‘riq to‘satdan juda kuchli boshlanganmi yoki nutq/harakat buzildimi? 103 ga qo‘ng‘iroq qiling.\nAks holda tinch joyda dam oling va alomatlar qachon boshlanganini qayd qiling.\nOg‘riq davom etsa, takrorlansa yoki kuchaysa, nevrolog ko‘rigiga yoziling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Tinch va yorug‘ligi past joyda dam oling, holatni kuzating. Og‘riq kuchaysa yoki yangi belgilar qo‘shilsa, shifokorga murojaat qiling.",
        "warning": "Bu dori yoki tashxis tavsiyasi emas. To‘satdan boshlangan juda kuchli og‘riq, hushdan ketish yoki nutq/harakat buzilishida 103 ga qo‘ng‘iroq qiling.",
    },
    {
        "name": "Ko‘krak yoki yurak sohasidagi og‘riqda xavfsizlik",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "yurak, yurag, ko‘krak, ko‘krag, sanchish, siqilish, chest",
        "specialty": "Kardiolog",
        "action_steps": "Jismoniy harakatni to‘xtating va qulay holatda o‘tiring.\nKo‘krakda siqilish/og‘riq, nafas qisishi, sovuq ter yoki holsizlik bo‘lsa, darhol 103 ga qo‘ng‘iroq qiling.\nYolg‘iz qolmang; o‘zboshimchalik bilan dori qabul qilmang.",
        "severity": Remedy.Severity.HIGH,
        "usage_guide": "Jismoniy harakatni to‘xtating, xavfsiz joyda o‘tiring va yaqinlaringizni xabardor qiling. Og‘riq davom etsa yoki qaytalansa shoshilinch yordamga murojaat qiling.",
        "warning": "Ko‘krak siqilishi, nafas qisishi, sovuq ter yoki hushdan ketishda darhol 103 ga qo‘ng‘iroq qiling. O‘zboshimchalik bilan dori qabul qilmang.",
    },
    {
        "name": "Bel va bo‘g‘im og‘rig‘ida ehtiyot chorasi",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "bel, belim, bo‘g‘im, mushak, bo‘yin, back",
        "specialty": "Ortoped",
        "action_steps": "Og‘riq jarohat, yiqilish yoki og‘ir yukdan keyin boshlangan bo‘lsa, tibbiy ko‘rikdan o‘ting.\nOg‘riqni kuchaytiradigan yuklamani vaqtincha cheklab, qulay holatda dam oling.\nOyoq-qo‘lda kuchsizlik/uvishish yoki siydik tutolmaslik bo‘lsa, shoshilinch yordamga murojaat qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Og‘riqni kuchaytiradigan yuklamani vaqtincha cheklang va qulay holatda dam oling. Belgilar davom etsa, mutaxassis ko‘rigiga boring.",
        "warning": "Bu individual davolash rejasi emas. Jarohatdan keyingi kuchli og‘riq, oyoq-qo‘lda kuchsizlik yoki uvishishda tez tibbiy yordamga murojaat qiling.",
    },
    {
        "name": "Tish og‘rig‘ida vaqtinchalik parvarish",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "tish, tishim, milk, jag‘, dental",
        "specialty": "Stomatolog",
        "action_steps": "Tish va milkni ehtiyotkor tozalang, og‘izni iliq suv bilan chaying.\nOg‘riq qoldiruvchi, antibiotik yoki malhamni shifokor maslahatisiz qo‘llamang.\nStomatologga yoziling; yuz shishi yoki yutish/nafas olish qiyinlashsa, 103 ga qo‘ng‘iroq qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Og‘izni iliq suv bilan ehtiyotkor chaying va imkon qadar stomatolog ko‘rigini belgilang.",
        "warning": "Og‘riq qoldiruvchi yoki antibiotikni shifokor tavsiyasisiz tanlamang. Yuz shishi, isitma yoki yutish/nafas olish qiyinlashsa, zudlik bilan yordam so‘rang.",
    },
    {
        "name": "Shamollash va isitmada umumiy parvarish",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "shamollash, isitma, yo‘tal, tumov, tomoq, tomog', fever, throat",
        "specialty": "Terapevt",
        "action_steps": "Harorat va alomatlar boshlangan vaqtni kuzating, dam oling va suyuqlik iching.\nDori vositasini, ayniqsa bola yoki homilador bemor uchun, shifokor/farmatsevt bilan tekshiring.\nNafas olish qiyinlashsa, hushyorlik pasaysa yoki ahvol keskin yomonlashsa, 103 ga qo‘ng‘iroq qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Dam oling, yetarli suyuqlik iching va tana haroratini kuzatib boring. Belgilar og‘irlashsa, shifokor bilan bog‘laning.",
        "warning": "Dori tanlash va dozasini, ayniqsa bolalar, homiladorlar va surunkali kasalligi borlar uchun, shifokor belgilashi kerak. Nafas qisishida 103 ga qo‘ng‘iroq qiling.",
    },
    {
        "name": "Teri toshmasida ehtiyotkor yondashuv",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "toshma, qichishish, teri, allergiya",
        "specialty": "Dermatolog",
        "action_steps": "Yangi ishlatilgan kosmetika yoki mahsulotni vaqtincha to‘xtating.\nToshmani qashimang va noma'lum krem/dorini surtmang.\nYuz/tomoq shishi yoki nafas qisishida 103 ga qo‘ng‘iroq qiling; aks holda dermatolog ko‘rigiga yoziling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Yangi ishlatilgan kosmetika yoki mahsulotlarni vaqtincha to‘xtating va toshmani kuzating. Aniqlash va davolash uchun dermatologga murojaat qiling.",
        "warning": "Toshmaga sabab bo‘lgan omil noma’lum bo‘lsa, krem yoki dori vositasini o‘zboshimchalik bilan surtmang. Yuz yoki tomoq shishi, nafas qisilishida 103 ga qo‘ng‘iroq qiling.",
    },
    {
        "name": "Qorin yoki oshqozon bezovtaligida umumiy yordam",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "oshqozon, qorin, qorn, ko‘ngil aynishi, stomach",
        "specialty": "Terapevt",
        "action_steps": "Og‘riq qachon boshlanganini va boshqa alomatlarni qayd qiling.\nYengil ovqatlaning, suyuqlik iching; sabab noma'lum bo‘lsa dori yoki malham qabul qilmang.\nKuchli/to‘satdan og‘riq, qon ketish, hushdan ketish yoki tinimsiz qusishda 103 ga qo‘ng‘iroq qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Yengil bezovtalikda dam oling va alomatlarni kuzating. Og‘riq saqlansa yoki kuchaysa, terapevt ko‘rigiga boring.",
        "warning": "Bu tashxis yoki dori tavsiyasi emas. Kuchli yoki tez yomonlashuvchi holatda shoshilinch yordam chaqiring.",
    },
    {
        "name": "Tomoq og‘rig‘ida ehtiyot chorasi",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "tomoq, tomog', yutish, throat",
        "specialty": "Terapevt",
        "action_steps": "Harorat va yutish/nafas olish holatini kuzating.\nIliq suyuqlik iching; antibiotik yoki boshqa dorini o‘zboshimchalik bilan boshlamang.\nNafas olish/yutish qiyinlashsa yoki ahvol og‘irlashsa, zudlik bilan tibbiy yordamga murojaat qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Suyuqlik iching va alomatlar davom etsa shifokor bilan maslahatlashing.",
        "warning": "Antibiotik faqat shifokor ko‘rsatmasi bilan qo‘llanadi. Nafas yo‘li torayishi yoki keskin yomonlashishda 103 ga qo‘ng‘iroq qiling.",
    },
    {
        "name": "Boladagi alomatlarda xavfsiz yo‘naltirish",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "bola, bolam, chaqaloq, child",
        "specialty": "Pediatr",
        "action_steps": "Bolaning yoshi, harorati va alomatlar boshlangan vaqtni qayd qiling.\nSuyuqlik taklif qiling va bolani kuzating; kattalar uchun dori yoki dozani bermang.\nNafas qisilishi, hushyorlik pasayishi yoki ahvoli keskin yomonlashsa 103 ga qo‘ng‘iroq qiling.",
        "severity": Remedy.Severity.MODERATE,
        "usage_guide": "Bolalarda dori va dozani pediatr yoki farmatsevt bilan bolaning yoshi/vazniga moslab tekshiring.",
        "warning": "Bu bola uchun tashxis yoki davolash rejasi emas. Juda kichik chaqaloqdagi isitma yoki og‘ir alomatlarda zudlik bilan tibbiy yordamga murojaat qiling.",
    },
    {
        "name": "Jarohat yoki yiqilishdan keyingi ehtiyot choralari",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "jarohat, yiqilish, lat yeyish, shikast, sinish",
        "specialty": "Travmatolog",
        "action_steps": "Jarohat og‘ir bo‘lsa, ko‘p qon ketsa yoki suyak shikastidan shubha bo‘lsa 103 ga qo‘ng‘iroq qiling.\nJarohatlangan joyni zo‘riqtirmang va imkon qadar qimirlatmang.\nShish yoki og‘riq kuchaysa, travmatolog ko‘rigiga boring; malhamni shifokorsiz surtmang.",
        "severity": Remedy.Severity.HIGH,
        "usage_guide": "Shikastlangan joyni tinch tuting va tibbiy ko‘rikdan o‘ting.",
        "warning": "Suyakni o‘zingiz joyiga solmang va og‘ir jarohatda bemorni keraksiz ko‘chirmang.",
    },
    {
        "name": "Nafas yo‘llari alomatlarida xavfsizlik",
        "content_type": Remedy.ContentType.FIRST_AID,
        "symptom_keywords": "o‘pka, nafas qisishi, hansirash, bronx",
        "specialty": "Pulmonolog",
        "action_steps": "Nafas qisishi kuchli yoki to‘satdan boshlangan bo‘lsa 103 ga qo‘ng‘iroq qiling.\nJismoniy harakatni to‘xtating va tikroq, qulay holatda o‘tiring.\nYengilroq alomatlar davom etsa, pulmonolog ko‘rigiga yoziling; yangi dori yoki inhalyatorni shifokorsiz boshlamang.",
        "severity": Remedy.Severity.HIGH,
        "usage_guide": "Nafas alomatlari davom etsa mutaxassis ko‘rigini belgilang.",
        "warning": "Bu tashxis emas. Lab ko‘karishi, hushyorlik pasayishi yoki keskin hansirashda tez yordam chaqiring.",
    },
]


class Command(BaseCommand):
    help = "MEDNAVBAT uchun mutaxassisliklar, bitta demo shifokor va umumiy yordam ma'lumotlarini yuklaydi."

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
        for doctor in Doctor.objects.exclude(full_name__in=showcase_names):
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

        for guide_data in FIRST_AID_GUIDES:
            defaults = guide_data.copy()
            specialty_name = defaults.pop("specialty")
            defaults["specialty"] = specialty_map[specialty_name]
            Remedy.objects.update_or_create(name=guide_data["name"], defaults=defaults)

        self.stdout.write(
            self.style.SUCCESS(
                "Tayyor: {} mutaxassislik, {} namunaviy shifokor, {} umumiy yordam ma'lumoti; "
                "{} shifokor o'chirildi, {} qabul tarixi sabab nofaol qilindi.".format(
                    Specialty.objects.count(),
                    len(SHOWCASE_DOCTORS),
                    len(FIRST_AID_GUIDES),
                    removed_count,
                    retained_count,
                )
            )
        )
