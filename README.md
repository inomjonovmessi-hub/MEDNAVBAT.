# MEDNAVBAT

Onlayn shifokor qabul platformasi (Django).

## Ishga tushirish

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser
python manage.py runserver
```

Loyiha ildizidagi `.env` fayl avtomatik o‘qiladi. Lokal rejimda loyiha SQLite va `MEDIA_ROOT`dan foydalanadi. Cloudinary uchun `CLOUDINARY_URL` yoki `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` qiymatlari kerak. Telegram xabarlari `TELEGRAM_BOT_TOKEN` va `TELEGRAM_CHAT_ID` berilganda yuboriladi.

## Render.com deploy

Render Web Service uchun Build Command sifatida `bash build.sh`, Start Command sifatida `gunicorn mednavbat.wsgi:application` kiriting. `SECRET_KEY` qiymatini maxfiy muhit o‘zgaruvchisi sifatida belgilang; `DEBUG=False` qoldiring. Render PostgreSQL bazasini ulaganda uning `DATABASE_URL` qiymati avtomatik ishlatiladi. Rasmlarni Cloudinary’da saqlash uchun `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` va `CLOUDINARY_API_SECRET` qiymatlarini belgilang; aks holda media lokal fayl tizimiga yoziladi.

`seed_data` taqdimot uchun bitta namunaviy Andijon kardiolog profilini qo‘shadi va avvalgi seed yaratgan demo profillarni tozalaydi. Uchrashuv tarixi bor eski demo shifokorlar o‘chirilmay, nofaol qilinadi. Namuna shifokor nomi, ko‘rsatkichlari va manzili haqiqiy klinika ma’lumoti emas — ommaviy taqdimotdan oldin admin panelida tasdiqlangan ma’lumot bilan almashtiring. Qidiruv hududlari Andijon shahri va Toshkent.

Bosh sahifadagi tarixiy shifokorlar galereyasi Wikimedia Commons portretlaridan foydalanadi; har bir kartada manba va litsenziya ko‘rsatilgan. Abu Ali ibn Sino portreti Wellcome Collection’dan, CC BY 4.0 litsenziyasida. Iqtibos ko‘rinishidagi jumlalar tarixiy shaxslarga so‘zma-so‘z nisbat berilmagan, tahririy ilhomlantiruvchi fikrlardir.

Jonli navbat jadvali shifokor kabinetida qabul `Qabulni boshlash` holatiga o‘tkazilganda yangilanadi va har 30 soniyada qayta yuklanadi. Elektron QR-talon imzolangan tekshiruv havolasini o‘z ichiga oladi va bemorning telefon raqami yoki shikoyatini ko‘rsatmaydi. Portal talonni tekshiradi; jismoniy eshik yoki turniket bilan integratsiya alohida talab qilinadi.

Shifokor kabinetini faollashtirish uchun admin panelda shifokor profiliga Django foydalanuvchisini biriktiring. Shifokor login-parolini `createsuperuser` yoki admin orqali boshqariladigan foydalanuvchi hisobidan belgilang.

## Asosiy manzillar

- `/` — shifokorlar va shikoyat bo‘yicha qidiruv
- `/bemor/royxatdan-otish/` va `/bemor/kirish/` — bemor hisobi (telefon raqami login sifatida)
- `/mening-qabullarim/` — tizimga kirgan bemorning qabullari
- `/shifokor/kirish/` — shifokor kabineti
- `/admin/` — admin paneli

Bemor hisobi Django `User` modelida saqlanadi va admin panelidagi **Foydalanuvchilar** bo‘limida ko‘rinadi. Hisob bilan yaratilgan qabullar shu foydalanuvchiga biriktiriladi; avval mehmon sifatida yozilgan, telefon raqami mos qabullar ro‘yxatdan o‘tganda hisobga ulanadi.

Bosh sahifadagi yurak, bosh va tish og‘rig‘i chiplaridan biri bosilganda `Specialty.keywords` bo‘yicha qidiruv avtomatik yuboriladi. Natijada faqat faol shifokorlar chiqadi; hozirgi namuna bazasida bitta kardiolog bor, qolgan yo‘nalishlarga shifokorlarni admin panelidan qo‘shish kerak.

Navbat vaqti ma’lumotlar bazasida noyob constraint bilan himoyalangan; bekor qilingan qabul uning vaqtini yana band qilishga imkon beradi.
