from django.urls import path
from .views import (
    BillingWebhookView,
    PatientSubscriptionCancelView,
    PatientSubscriptionListCreateView,
    PlanListView,
)

urlpatterns = [
    path("plans", PlanListView.as_view(), name="billing-plan-list"),
    path("subscriptions", PatientSubscriptionListCreateView.as_view(), name="billing-subscription-list-create"),
    path("subscriptions/<uuid:public_id>/cancel", PatientSubscriptionCancelView.as_view(), name="billing-subscription-cancel"),
    path("webhooks/provider", BillingWebhookView.as_view(), name="billing-webhook-provider"),
]
