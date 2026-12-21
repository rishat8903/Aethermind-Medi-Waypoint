from django.urls import path
from .views import (
    WellnessAuditView,
    MealEntryDetailView,
    MealEntryListCreateView,
    ProfessionalWellnessPlanListCreateView,
    WellnessCheckInDetailView,
    WellnessCheckInListCreateView,
    WellnessProfileView,
    WellnessShareListCreateView,
    WellnessSharePreviewView,
    WellnessShareRevokeView,
    WellnessWeeklySummaryView,
)

urlpatterns = [
    path("audit", WellnessAuditView.as_view(), name="wellness-audit"),
    path("profile", WellnessProfileView.as_view(), name="wellness-profile"),
    path("check-ins", WellnessCheckInListCreateView.as_view(), name="wellness-checkin-list-create"),
    path("check-ins/<uuid:public_id>", WellnessCheckInDetailView.as_view(), name="wellness-checkin-detail"),
    path("weekly-summary", WellnessWeeklySummaryView.as_view(), name="wellness-weekly-summary"),
    path("meals", MealEntryListCreateView.as_view(), name="wellness-meal-list-create"),
    path("meals/<uuid:public_id>", MealEntryDetailView.as_view(), name="wellness-meal-detail"),
    path("shares", WellnessShareListCreateView.as_view(), name="wellness-share-list-create"),
    path("shares/<uuid:public_id>/revoke", WellnessShareRevokeView.as_view(), name="wellness-share-revoke"),
    path("shares/<uuid:public_id>/preview", WellnessSharePreviewView.as_view(), name="wellness-share-preview"),
    path("plans", ProfessionalWellnessPlanListCreateView.as_view(), name="wellness-plan-list-create"),
]
