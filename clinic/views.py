import base64
from datetime import datetime, timedelta
from io import BytesIO
import logging
import re
import unicodedata
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core import signing
from django.core.signing import BadSignature
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render, reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
import qrcode
from requests.exceptions import RequestException

from mednavbat.settings import notify_doctor

from .forms import AppointmentForm, PatientAuthenticationForm, PatientRegistrationForm
from .models import Appointment, Doctor, Remedy, Specialty


FAMOUS_DOCTORS = [
    {
        "name": "Abu Ali ibn Sino",
        "field": "Tabobat olimi · faylasuf",
        "years": "980–1037",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/Portrait_of_Avicenna_Wellcome_M0000768.jpg/960px-Portrait_of_Avicenna_Wellcome_M0000768.jpg",
        "image_alt": "Wellcome Collection arxividagi Abu Ali ibn Sino portreti",
        "thought": "Ilmga sadoqat va kuzatuvchanlik — tabobatning mustahkam poydevori.",
        "credit": "Wellcome Collection · CC BY 4.0 · Wikimedia Commons",
        "source": "https://commons.wikimedia.org/wiki/File:Portrait_of_Avicenna_Wellcome_M0000768.jpg",
    },
    {
        "name": "Nikolay Pirogov",
        "field": "Jarroh · anatomiya olimi",
        "years": "1810–1881",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/43/Ilya_Repin_Portrait_of_the_Surgeon_Nikolay_Pirogov_1881.jpg/960px-Ilya_Repin_Portrait_of_the_Surgeon_Nikolay_Pirogov_1881.jpg",
        "image_alt": "Nikolay Pirogovning Ilya Repin chizgan portreti",
        "thought": "Puxta tayyorgarlik va aniq kuzatuv bemor xavfsizligiga xizmat qiladi.",
        "credit": "Wikimedia Commons · Public domain",
        "source": "https://commons.wikimedia.org/wiki/File:Ilya_Repin_Portrait_of_the_Surgeon_Nikolay_Pirogov_1881.jpg",
    },
    {
        "name": "Florence Nightingale",
        "field": "Hamshiralik ishi · sog‘liqni saqlash",
        "years": "1820–1910",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/44/1910-8-26_Florence_Nightingale.png/960px-1910-8-26_Florence_Nightingale.png",
        "image_alt": "Florence Nightingale portreti",
        "thought": "Mehr va e’tibor — insonparvar tibbiy xizmatning ajralmas qismi.",
        "credit": "Xenophon · CC BY-SA 4.0 · Wikimedia Commons",
        "source": "https://commons.wikimedia.org/wiki/File:1910-8-26_Florence_Nightingale.png",
    },
    {
        "name": "Leo Bokeriya",
        "field": "Kardiojarroh · yurak jarrohligi",
        "years": "1939–",
        "image": "https://upload.wikimedia.org/wikipedia/commons/e/ef/Leo_Bokeria_%282017-06-20%29_2.jpg",
        "image_alt": "Leo Bokeriyaning 2017-yildagi portreti",
        "thought": "Aniq mahorat, jamoaviy mehnat va izlanish hayotni asrashga xizmat qiladi.",
        "credit": "Kremlin.ru · CC BY 4.0 · Wikimedia Commons",
        "source": "https://commons.wikimedia.org/wiki/File:Leo_Bokeria_(2017-06-20)_2.jpg",
    },
    {
        "name": "William Osler",
        "field": "Shifokor · tibbiy ta’lim islohotchisi",
        "years": "1849–1919",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9a/Dr._William_Osler%2C_Montreal%2C_QC%2C_1874_%28age_25%29.jpg/960px-Dr._William_Osler%2C_Montreal%2C_QC%2C_1874_%28age_25%29.jpg",
        "image_alt": "William Oslerning 1874-yildagi portreti",
        "thought": "Har bir bemor bilan yangi bilim va mas’uliyat boshlanadi.",
        "credit": "Scribe2023 · CC BY-SA 4.0 · Wikimedia Commons",
        "source": "https://commons.wikimedia.org/wiki/File:Dr._William_Osler,_Montreal,_QC,_1874_(age_25).jpg",
    },
]


logger = logging.getLogger(__name__)

CYRILLIC_TO_LATIN = str.maketrans(
    {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
        "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k",
        "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
        "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts",
        "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "'", "ы": "i", "ь": "",
        "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'",
        "ҳ": "h",
    }
)
APOSTROPHES = str.maketrans({"’": "'", "ʻ": "'", "`": "'", "ʼ": "'", "‘": "'"})
WEEKDAYS_UZ = (
    "Dushanba",
    "Seshanba",
    "Chorshanba",
    "Payshanba",
    "Juma",
    "Shanba",
    "Yakshanba",
)
WEEKDAYS_SHORT_UZ = ("Du", "Se", "Cho", "Pay", "Ju", "Sha", "Yak")
MONTHS_SHORT_UZ = (
    "Yan", "Fev", "Mar", "Apr", "May", "Iyun",
    "Iyul", "Avg", "Sen", "Okt", "Noy", "Dek",
)
POPULAR_SPECIALTIES = (
    ("Kardiolog", "Yurak sanchishi", "heart"),
    ("Terapevt", "Shamollash va isitma", "stethoscope"),
    ("Stomatolog", "Tish og‘rig‘i", "tooth"),
    ("Travmatolog", "Jarohat yoki yiqilish", "xray"),
    ("Pulmonolog", "Nafas qisishi", "lungs"),
    ("Ortoped", "Bel va bo‘g‘im og‘rig‘i", "spine"),
    ("Nevrolog", "Bosh og‘rig‘i", "brain"),
    ("Pediatr", "Boladagi alomatlar", "child"),
)
SPECIALTY_ICON_KEYS = {
    **{name: icon for name, _, icon in POPULAR_SPECIALTIES},
    "Dermatolog": "skin",
}


def _normalize_search_text(value):
    normalized = unicodedata.normalize("NFKC", value).casefold().translate(CYRILLIC_TO_LATIN)
    normalized = normalized.translate(APOSTROPHES)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9']+", " ", normalized)).strip()


def _keyword_score(complaint, keywords):
    normalized = _normalize_search_text(complaint)
    if not normalized:
        return 0
    words = normalized.split()
    best_score = 0
    for raw_keyword in keywords:
        keyword = _normalize_search_text(raw_keyword)
        if not keyword:
            continue
        if " {} ".format(keyword) in " {} ".format(normalized):
            best_score = max(best_score, len(keyword) + 10)
            continue
        for word in words:
            if word.startswith(keyword) or (len(word) >= 3 and keyword.startswith(word)):
                best_score = max(best_score, len(keyword))
    return best_score


def _keyword_matches(complaint, keywords):
    return _keyword_score(complaint, keywords) > 0


def _matching_specialties(complaint):
    matches = []
    for specialty in Specialty.objects.all():
        score = _keyword_score(
            complaint,
            [specialty.name, specialty.name + "iya"] + specialty.keyword_list(),
        )
        if score:
            matches.append((score, specialty.pk))
    if not matches:
        return []
    return [max(matches)[1]]


def _matching_remedy(complaint):
    matches = []
    remedies = Remedy.objects.filter(
        content_type=Remedy.ContentType.FIRST_AID
    ).select_related("specialty")
    for remedy in remedies:
        score = _keyword_score(complaint, remedy.symptom_keyword_list())
        if score:
            matches.append((score, remedy.pk, remedy))
    return max(matches, default=(0, 0, None))[2]


def _quick_slot_shortcuts(doctor):
    if doctor is None:
        return []
    preferred_times = {"09:30", "11:00", "14:30"}
    for day_offset in range(14):
        appointment_date = timezone.localdate() + timedelta(days=day_offset)
        form = AppointmentForm(doctor=doctor, initial={"appointment_date": appointment_date})
        available = form.available_times(appointment_date)
        if available:
            preferred = [
                value for value in available if value.strftime("%H:%M") in preferred_times
            ]
            selected = (preferred + [value for value in available if value not in preferred])[:3]
            return [
                {
                    "date": appointment_date.isoformat(),
                    "time": value.strftime("%H:%M"),
                    "url": "{}?appointment_date={}&appointment_time={}".format(
                        reverse("book_appointment", args=[doctor.pk]),
                        appointment_date.isoformat(),
                        value.strftime("%H:%M"),
                    ),
                }
                for value in selected
            ]
    return []


def _schedule_day_data(doctor, appointment_date, booked_times=()):
    now = timezone.localtime()
    is_working_day = doctor.works_on(appointment_date)
    booked = {value.strftime("%H:%M") for value in booked_times}
    all_slots = []
    current = datetime.combine(appointment_date, doctor.work_start)
    closing = datetime.combine(appointment_date, doctor.work_end)

    while current + timedelta(minutes=30) <= closing:
        slot = current.strftime("%H:%M")
        is_past = appointment_date < now.date() or (
            appointment_date == now.date()
            and current.time() <= now.time().replace(tzinfo=None)
        )
        if not is_working_day:
            reason = "closed"
        elif slot in booked:
            reason = "booked"
        elif is_past:
            reason = "past"
        else:
            reason = ""
        all_slots.append(
            {"time": slot, "available": not reason, "reason": reason}
        )
        current += timedelta(minutes=30)

    available_slots = [slot["time"] for slot in all_slots if slot["available"]]
    day_full = is_working_day and not available_slots
    date_offset = (appointment_date - now.date()).days
    if date_offset == 0:
        label = "Bugun"
    elif date_offset == 1:
        label = "Ertaga"
    else:
        label = WEEKDAYS_SHORT_UZ[appointment_date.weekday()]

    return {
        "date": appointment_date.isoformat(),
        "label": label,
        "weekday": WEEKDAYS_UZ[appointment_date.weekday()],
        "day_number": appointment_date.strftime("%d"),
        "month": MONTHS_SHORT_UZ[appointment_date.month - 1],
        "is_working_day": is_working_day,
        "day_full": day_full,
        "available_count": len(available_slots),
        "slots": all_slots,
        "available_slots": available_slots,
        "booked_slots": sorted(booked),
    }


def _attach_week_schedules(doctors):
    if not doctors:
        return
    today = timezone.localdate()
    week_end = today + timedelta(days=6)
    booked_by_day = {}
    appointments = (
        Appointment.objects.filter(
            doctor_id__in=[doctor.pk for doctor in doctors],
            appointment_date__range=(today, week_end),
        )
        .exclude(status=Appointment.Status.CANCELLED)
        .values_list("doctor_id", "appointment_date", "appointment_time")
    )
    for doctor_id, appointment_date, appointment_time in appointments:
        booked_by_day.setdefault((doctor_id, appointment_date), set()).add(appointment_time)

    for doctor in doctors:
        days = [
            _schedule_day_data(
                doctor,
                today + timedelta(days=offset),
                booked_by_day.get((doctor.pk, today + timedelta(days=offset)), ()),
            )
            for offset in range(7)
        ]
        selected_day = next(
            (
                day for day in days
                if day["is_working_day"] and not day["day_full"]
            ),
            next((day for day in days if day["is_working_day"]), days[0]),
        )
        selected_day["selected"] = True
        doctor.schedule_days = days
        doctor.initial_schedule_day = selected_day


def home(request):
    complaint = request.GET.get("q", "").strip()
    selected_specialty = request.GET.get("specialty", "").strip()
    selected_region = request.GET.get("region", "").strip()
    selected_clinic_type = request.GET.get("clinic_type", "").strip()
    specialties = list(Specialty.objects.annotate(
        active_doctor_count=Count("doctors", filter=Q(doctors__is_active=True), distinct=True)
    ).order_by("name"))
    for specialty in specialties:
        specialty.icon_key = SPECIALTY_ICON_KEYS.get(specialty.name, "stethoscope")
    specialty_by_name = {specialty.name: specialty for specialty in specialties}
    popular_specialties = []
    for name, search_query, icon_key in POPULAR_SPECIALTIES:
        specialty = specialty_by_name.get(name)
        if specialty is not None:
            specialty.search_query = search_query
            specialty.icon_key = icon_key
            popular_specialties.append(specialty)
    doctors = Doctor.objects.filter(is_active=True).select_related("specialty")
    matched_remedy = _matching_remedy(complaint) if complaint else None
    matching_ids = (
        [matched_remedy.specialty_id]
        if matched_remedy
        else _matching_specialties(complaint) if complaint else []
    )

    if complaint:
        doctors = doctors.filter(specialty_id__in=matching_ids)
    if selected_specialty.isdigit():
        doctors = doctors.filter(specialty_id=int(selected_specialty))
    if selected_region in dict(Doctor.REGION_CHOICES):
        doctors = doctors.filter(region=selected_region)
    if selected_clinic_type in dict(Doctor.ClinicType.choices):
        doctors = doctors.filter(clinic_type=selected_clinic_type)
    featured_doctor = Doctor.objects.filter(is_active=True).select_related("specialty").first()
    doctors = list(doctors)
    _attach_week_schedules(doctors)
    recommended_doctor = doctors[0] if complaint and doctors else featured_doctor

    return render(
        request,
        "clinic/home.html",
        {
            "doctors": doctors,
            "specialties": specialties,
            "popular_specialties": popular_specialties,
            "query": complaint,
            "matched_remedy": matched_remedy,
            "matched_remedy_steps": matched_remedy.action_step_list if matched_remedy else [],
            "remedies": Remedy.objects.filter(
                content_type=Remedy.ContentType.FIRST_AID
            ).select_related("specialty"),
            "recommended_doctor": recommended_doctor,
            "recommended_doctor_slots": _quick_slot_shortcuts(recommended_doctor),
            "featured_doctor": featured_doctor,
            "featured_doctor_slots": _quick_slot_shortcuts(featured_doctor),
            "selected_specialty": selected_specialty,
            "selected_region": selected_region,
            "selected_clinic_type": selected_clinic_type,
            "regions": Doctor.REGION_CHOICES,
            "clinic_types": Doctor.ClinicType.choices,
            "famous_doctors": FAMOUS_DOCTORS,
            "live_queue": _live_queue_data(),
            "clinic_region_stats": _clinic_region_stats(),
        },
    )


@require_GET
def symptom_suggestions(request):
    query = request.GET.get("q", "").strip()
    if len(_normalize_search_text(query)) < 2:
        return JsonResponse({"suggestions": []})

    suggestions = []
    remedies = Remedy.objects.filter(
        content_type=Remedy.ContentType.FIRST_AID
    ).select_related("specialty")
    for remedy in remedies:
        score = _keyword_score(query, remedy.symptom_keyword_list())
        if score:
            suggestions.append(
                {
                    "label": remedy.name,
                    "query": remedy.symptom_keyword_list()[0],
                    "specialty": remedy.specialty.name,
                    "score": score,
                }
            )
    suggestions.sort(key=lambda suggestion: (-suggestion["score"], suggestion["label"]))
    return JsonResponse({"suggestions": suggestions[:5]})


@require_GET
def remedy_catalog(request):
    return render(
        request,
        "clinic/remedy_catalog.html",
        {
            "remedies": Remedy.objects.filter(
                content_type=Remedy.ContentType.FIRST_AID
            ).select_related("specialty")
        },
    )


def _live_queue_data():
    today = timezone.localdate()
    now = timezone.localtime().time().replace(tzinfo=None)
    todays_appointments = (
        Appointment.objects.filter(
            appointment_date=today,
            status__in=[
                Appointment.Status.NEW,
                Appointment.Status.CONFIRMED,
                Appointment.Status.IN_PROGRESS,
            ],
            doctor__is_active=True,
        )
        .select_related("doctor", "doctor__specialty")
        .order_by("appointment_time")
    )
    current = (
        todays_appointments.filter(
            status=Appointment.Status.IN_PROGRESS,
        )
        .order_by("appointment_time")
        .first()
    )
    upcoming = todays_appointments.filter(appointment_time__gte=now)
    if current:
        upcoming = upcoming.exclude(pk=current.pk)
    next_appointment = upcoming.first()
    if next_appointment is None:
        next_appointment = todays_appointments.filter(
            status=Appointment.Status.NEW,
            appointment_time__lt=now,
        ).first()
    next_wait_minutes = None
    if next_appointment:
        next_time = datetime.combine(today, next_appointment.appointment_time)
        current_time = datetime.combine(today, now)
        next_wait_minutes = max(0, int((next_time - current_time).total_seconds() // 60))
    return {
        "current": current,
        "next": next_appointment,
        "next_wait_minutes": next_wait_minutes,
        "updated_at": timezone.localtime().strftime("%H:%M"),
    }


def _clinic_region_stats():
    today = timezone.localdate()
    rows = Doctor.objects.filter(is_active=True).values("region").annotate(
        active_doctors=Count("pk", distinct=True),
        today_appointments=Count(
            "appointments",
            filter=Q(appointments__appointment_date=today)
            & ~Q(appointments__status=Appointment.Status.CANCELLED),
            distinct=True,
        ),
    )
    stats_by_region = {row["region"]: row for row in rows}
    return [
        {
            "region": region,
            "label": label,
            "active_doctors": stats_by_region.get(region, {}).get("active_doctors", 0),
            "today_appointments": stats_by_region.get(region, {}).get("today_appointments", 0),
        }
        for region, label in Doctor.REGION_CHOICES
    ]


@require_GET
def live_queue(request):
    queue = _live_queue_data()
    return JsonResponse(
        {
            "current": {
                "queue_id": queue["current"].queue_id,
                "doctor": queue["current"].doctor.full_name,
                "specialty": queue["current"].doctor.specialty.name,
                "clinic": queue["current"].doctor.clinic_name,
            }
            if queue["current"]
            else None,
            "next": {
                "queue_id": queue["next"].queue_id,
                "doctor": queue["next"].doctor.full_name,
                "time": queue["next"].appointment_time.strftime("%H:%M"),
                "wait_minutes": queue["next_wait_minutes"],
            }
            if queue["next"]
            else None,
            "regions": _clinic_region_stats(),
            "updated_at": queue["updated_at"],
        }
    )


def book_appointment(request, doctor_id):
    doctor = get_object_or_404(Doctor.objects.select_related("specialty"), pk=doctor_id, is_active=True)
    initial = {"appointment_date": timezone.localdate()}
    requested_date = request.GET.get("appointment_date", "")
    requested_time = request.GET.get("appointment_time", "")
    if requested_date:
        try:
            initial["appointment_date"] = datetime.strptime(requested_date, "%Y-%m-%d").date()
        except ValueError:
            pass
    if requested_time:
        initial["appointment_time"] = requested_time
    patient = None
    if request.user.is_authenticated and not Doctor.objects.filter(user=request.user).exists():
        patient = request.user

    if request.method == "POST":
        form = AppointmentForm(request.POST, doctor=doctor, patient=patient)
        if form.is_valid():
            try:
                with transaction.atomic():
                    appointment = form.save()
            except IntegrityError:
                form.add_error("appointment_time", "Ushbu vaqt hozirgina band qilindi. Boshqa vaqt tanlang.")
            else:
                notification = (
                    "Yangi qabul: {} | {} | {} {} | {} | {} | {}"
                ).format(
                    appointment.queue_id,
                    doctor.full_name,
                    appointment.appointment_date,
                    appointment.appointment_time.strftime("%H:%M"),
                    appointment.patient_name,
                    appointment.phone,
                    appointment.complaint,
                )
                notification_failed = False
                try:
                    notified = notify_doctor(notification)
                except RequestException:
                    notification_failed = True
                    logger.exception("Telegram notification failed for appointment %s", appointment.queue_id)
                    notified = False
                    messages.warning(
                        request,
                        "Qabul saqlandi, lekin Telegram xabarini yuborib bo'lmadi. "
                        "Klinika bilan telefon orqali bog'laning.",
                    )
                if not notified and not notification_failed:
                    messages.info(
                        request,
                        "Telegram xabarnomasi sozlanmagan; klinika qabulni admin panelidan ko'radi.",
                    )
                elif notified:
                    messages.success(request, "Shifokorga Telegram orqali xabar yuborildi.")
                ticket_token = signing.dumps(
                    appointment.queue_id,
                    salt="clinic.queue-ticket",
                )
                ticket_url = request.build_absolute_uri(
                    reverse("ticket_verify", kwargs={"token": ticket_token})
                )
                qr_buffer = BytesIO()
                qrcode.make(ticket_url).save(qr_buffer, format="PNG")
                return render(
                    request,
                    "clinic/appointment_success.html",
                    {
                        "appointment": appointment,
                        "doctor": doctor,
                        "qr_code": base64.b64encode(qr_buffer.getvalue()).decode("ascii"),
                        "ticket_url": ticket_url,
                    },
                )
    else:
        form = AppointmentForm(doctor=doctor, initial=initial, patient=patient)

    return render(request, "clinic/appointment_form.html", {"doctor": doctor, "form": form})


def verify_ticket(request, token):
    try:
        queue_id = signing.loads(
            token,
            salt="clinic.queue-ticket",
            max_age=60 * 60 * 24 * 365,
        )
    except BadSignature:
        raise Http404("QR-talon yaroqsiz yoki muddati o'tgan.")

    appointment = get_object_or_404(
        Appointment.objects.select_related("doctor", "doctor__specialty"),
        queue_id=queue_id,
    )
    return render(request, "clinic/ticket_verify.html", {"appointment": appointment})


@require_GET
def available_slots(request, doctor_id):
    doctor = get_object_or_404(Doctor, pk=doctor_id, is_active=True)
    date_text = request.GET.get("date", "")
    try:
        appointment_date = timezone.datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        return JsonResponse({"error": "Sana YYYY-MM-DD formatida bo'lishi kerak."}, status=400)

    appointments = Appointment.objects.filter(
        doctor=doctor,
        appointment_date=appointment_date,
    ).exclude(status=Appointment.Status.CANCELLED)
    booked_times = set(appointments.values_list("appointment_time", flat=True))
    day = _schedule_day_data(doctor, appointment_date, booked_times)
    return JsonResponse(
        {
            "slots": day["available_slots"],
            "all_slots": day["slots"],
            "booked_slots": day["booked_slots"],
            "is_working_day": day["is_working_day"],
            "day_full": day["day_full"],
            "date": day["date"],
        }
    )


@login_required(login_url="patient_login")
def patient_appointments(request):
    if Doctor.objects.filter(user=request.user).exists():
        return redirect("doctor_dashboard")
    appointments = (
        Appointment.objects.filter(patient=request.user)
        .select_related("doctor", "doctor__specialty")
    )
    return render(
        request,
        "clinic/patient_appointments.html",
        {"appointments": appointments},
    )


def _patient_appointments_redirect():
    return redirect("patient_appointments")


def _link_unclaimed_appointments(user):
    return Appointment.objects.filter(
        phone=user.username,
        patient__isnull=True,
    ).update(patient=user)


@login_required(login_url="patient_login")
@require_POST
def update_patient_appointment(request, appointment_id):
    if Doctor.objects.filter(user=request.user).exists():
        return HttpResponseForbidden("Bemor hisobidan foydalanish kerak.")
    appointment = get_object_or_404(Appointment, pk=appointment_id, patient=request.user)
    if appointment.status not in {Appointment.Status.NEW, Appointment.Status.CONFIRMED}:
        messages.error(request, "Faqat yangi yoki tasdiqlangan qabulni o'zgartirish mumkin.")
        return _patient_appointments_redirect()

    action = request.POST.get("action")
    if action == "cancel":
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status"])
        messages.success(request, "Qabul bekor qilindi.")
    elif action == "reschedule":
        try:
            doctor = appointment.doctor
            form = AppointmentForm(
                {
                    "patient_name": appointment.patient_name,
                    "phone": appointment.phone,
                    "complaint": appointment.complaint,
                    "appointment_date": request.POST.get("appointment_date", ""),
                    "appointment_time": request.POST.get("appointment_time", ""),
                },
                doctor=doctor,
                exclude_appointment_id=appointment.pk,
            )
            if form.is_valid():
                with transaction.atomic():
                    appointment.appointment_date = form.cleaned_data["appointment_date"]
                    appointment.appointment_time = form.cleaned_data["appointment_time"]
                    appointment.status = Appointment.Status.NEW
                    appointment.save(
                        update_fields=["appointment_date", "appointment_time", "status"]
                    )
                messages.success(request, "Qabul vaqti o'zgartirildi.")
            else:
                messages.error(request, "Yangi sana yoki vaqt noto'g'ri, yoxud band.")
        except IntegrityError:
            messages.error(request, "Bu vaqt hozirgina band qilindi. Boshqa vaqt tanlang.")
    else:
        messages.error(request, "Noma'lum amal.")
    return _patient_appointments_redirect()


def patient_register(request):
    if request.user.is_authenticated:
        destination = "doctor_dashboard" if Doctor.objects.filter(user=request.user).exists() else "patient_appointments"
        return redirect(destination)

    form = PatientRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
                _link_unclaimed_appointments(user)
        except IntegrityError:
            form.add_error("phone", "Bu telefon raqami bilan hisob allaqachon mavjud.")
        else:
            login(request, user)
            messages.success(request, "✓ Ro‘yxatdan o‘tdingiz. Hisobingizga muvaffaqiyatli kirdingiz.")
            return redirect("patient_appointments")
    return render(request, "clinic/patient_register.html", {"form": form})


def patient_login(request):
    if request.user.is_authenticated:
        destination = "doctor_dashboard" if Doctor.objects.filter(user=request.user).exists() else "patient_appointments"
        return redirect(destination)

    form = PatientAuthenticationForm(request, data=request.POST or None)
    form.fields["username"].label = "Telefon raqami"
    form.fields["username"].widget.attrs.update(
        {"type": "tel", "autocomplete": "tel", "placeholder": "+998 90 123 45 67"}
    )
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if Doctor.objects.filter(user=user).exists():
            form.add_error(None, "Bu hisob shifokor kabinetiga tegishli. Shifokorlar uchun kirishdan foydalaning.")
        else:
            _link_unclaimed_appointments(user)
            login(request, user)
            messages.success(request, "✓ Tizimga muvaffaqiyatli kirdingiz.")
            next_url = request.POST.get("next") or request.GET.get("next", "")
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("patient_appointments")
    next_url = request.POST.get("next", request.GET.get("next", ""))
    return render(request, "clinic/patient_login.html", {"form": form, "next": next_url})


def doctor_login(request):
    if request.user.is_authenticated:
        destination = "doctor_dashboard" if Doctor.objects.filter(user=request.user).exists() else "home"
        return redirect(destination)
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if not hasattr(user, "doctor_profile"):
            form.add_error(None, "Bu hisobga shifokor kabineti biriktirilmagan.")
        else:
            login(request, user)
            return redirect("doctor_dashboard")
    return render(request, "clinic/doctor_login.html", {"form": form})


@login_required
def doctor_dashboard(request):
    try:
        doctor = request.user.doctor_profile
    except Doctor.DoesNotExist:
        return HttpResponseForbidden("Ushbu hisobga shifokor profili biriktirilmagan.")

    appointments = doctor.appointments.exclude(
        status=Appointment.Status.CANCELLED
    ).order_by("appointment_date", "appointment_time")
    return render(
        request,
        "clinic/doctor_dashboard.html",
        {"doctor": doctor, "appointments": appointments},
    )


@login_required
@require_POST
def update_doctor_appointment(request, appointment_id):
    try:
        doctor = request.user.doctor_profile
    except Doctor.DoesNotExist:
        return HttpResponseForbidden("Ushbu hisobga shifokor profili biriktirilmagan.")
    appointment = get_object_or_404(Appointment, pk=appointment_id, doctor=doctor)
    action = request.POST.get("action")
    transitions = {
        ("confirm", Appointment.Status.NEW): Appointment.Status.CONFIRMED,
        ("start", Appointment.Status.CONFIRMED): Appointment.Status.IN_PROGRESS,
        ("complete", Appointment.Status.IN_PROGRESS): Appointment.Status.COMPLETED,
    }
    new_status = transitions.get((action, appointment.status))
    if new_status is None:
        messages.error(request, "Qabul holatini bu amalda o'zgartirib bo'lmaydi.")
    else:
        appointment.status = new_status
        appointment.save(update_fields=["status"])
        messages.success(request, "Qabul holati yangilandi.")
    return redirect("doctor_dashboard")
