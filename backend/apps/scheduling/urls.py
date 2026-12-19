from django.urls import path
from .admin_views import (
    AdminDoctorDetailView,
    AdminDoctorsView,
    AdminSerialActionView,
    AdminSerialsView,
    ClinicianSerialsView,
)
from .views import (
    PractitionerSlotsView,
    AppointmentListCreateView,
    AppointmentDetailView,
    AppointmentActionView,
)

urlpatterns = [
    path("practitioners/<uuid:practitioner_id>/slots", PractitionerSlotsView.as_view(), name="practitioner-slots"),
    path("appointments", AppointmentListCreateView.as_view(), name="appointment-list-create"),
    path("appointments/<uuid:public_id>", AppointmentDetailView.as_view(), name="appointment-detail"),
    path("appointments/<uuid:public_id>/actions/<str:action>", AppointmentActionView.as_view(), name="appointment-action"),
    path("admin/doctors", AdminDoctorsView.as_view(), name="admin-doctors"),
    path("admin/doctors/<uuid:role_id>", AdminDoctorDetailView.as_view(), name="admin-doctor-detail"),
    path("admin/serials", AdminSerialsView.as_view(), name="admin-serials"),
    path("admin/serials/<uuid:appointment_id>/<str:action>", AdminSerialActionView.as_view(), name="admin-serial-action"),
    path("clinician/serials", ClinicianSerialsView.as_view(), name="clinician-serials"),
]

