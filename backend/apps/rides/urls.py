from django.urls import path
from .views import (
    AdminDriversListView,
    AdminDriverToggleView,
    AdminRidesOverviewView,
    RideActionView,
    RideDetailView,
    RideEstimateView,
    RideListCreateView,
    RideRateView,
)

urlpatterns = [
    path("", RideListCreateView.as_view(), name="ride-list-create"),
    path("estimate", RideEstimateView.as_view(), name="ride-estimate"),
    path("admin/overview", AdminRidesOverviewView.as_view(), name="ride-admin-overview"),
    path("admin/drivers", AdminDriversListView.as_view(), name="ride-admin-drivers"),
    path("admin/drivers/<uuid:public_id>", AdminDriverToggleView.as_view(), name="ride-admin-driver-toggle"),
    path("<uuid:public_id>", RideDetailView.as_view(), name="ride-detail"),
    path("<uuid:public_id>/actions/<str:action>", RideActionView.as_view(), name="ride-action"),
    path("<uuid:public_id>/rate", RideRateView.as_view(), name="ride-rate"),
]
