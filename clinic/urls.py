from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("qidiruv/tavsiyalar/", views.symptom_suggestions, name="symptom_suggestions"),
    path("malumotlar/", views.remedy_catalog, name="remedy_catalog"),
    path("navbat/jonli/", views.live_queue, name="live_queue"),
    path("qabul/<int:doctor_id>/", views.book_appointment, name="book_appointment"),
    path("talon/<str:token>/", views.verify_ticket, name="ticket_verify"),
    path("qabul/<int:doctor_id>/vaqtlar/", views.available_slots, name="available_slots"),
    path("bemor/royxatdan-otish/", views.patient_register, name="patient_register"),
    path("bemor/kirish/", views.patient_login, name="patient_login"),
    path("bemor/chiqish/", LogoutView.as_view(next_page="home"), name="patient_logout"),
    path("mening-qabullarim/", views.patient_appointments, name="patient_appointments"),
    path(
        "mening-qabullarim/<int:appointment_id>/",
        views.update_patient_appointment,
        name="update_patient_appointment",
    ),
    path("shifokor/kirish/", views.doctor_login, name="doctor_login"),
    path("shifokor/chiqish/", LogoutView.as_view(), name="doctor_logout"),
    path("shifokor/kabinet/", views.doctor_dashboard, name="doctor_dashboard"),
    path(
        "shifokor/qabul/<int:appointment_id>/",
        views.update_doctor_appointment,
        name="update_doctor_appointment",
    ),
]
