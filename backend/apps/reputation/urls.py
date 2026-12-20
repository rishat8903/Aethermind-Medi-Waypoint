from django.urls import path

from .views import (
    AdminAccountabilityEventReverseView,
    AdminAccountabilityScoresView,
    AdminClinicalReviewListCreateView,
    AdminClinicalReviewResolveView,
    MyPatientReviewsView,
    PatientReviewCreateView,
    PatientReviewDetailView,
    PatientReviewReportView,
    PractitionerPublicReviewsView,
)

urlpatterns = [
    path(
        "practitioners/<uuid:practitioner_id>/reviews",
        PractitionerPublicReviewsView.as_view(),
        name="reputation-practitioner-reviews",
    ),
    path("reviews", PatientReviewCreateView.as_view(), name="reputation-review-create"),
    path("reviews/mine", MyPatientReviewsView.as_view(), name="reputation-review-mine"),
    path("reviews/<uuid:public_id>", PatientReviewDetailView.as_view(), name="reputation-review-detail"),
    path("reviews/<uuid:public_id>/report", PatientReviewReportView.as_view(), name="reputation-review-report"),
    path(
        "admin/clinical-reviews",
        AdminClinicalReviewListCreateView.as_view(),
        name="reputation-admin-clinical-reviews",
    ),
    path(
        "admin/clinical-reviews/<uuid:public_id>/resolve",
        AdminClinicalReviewResolveView.as_view(),
        name="reputation-admin-clinical-review-resolve",
    ),
    path(
        "admin/events/<uuid:public_id>/reverse",
        AdminAccountabilityEventReverseView.as_view(),
        name="reputation-admin-event-reverse",
    ),
    path(
        "admin/scores",
        AdminAccountabilityScoresView.as_view(),
        name="reputation-admin-scores",
    ),
]
