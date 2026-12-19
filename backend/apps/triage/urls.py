from django.urls import path
from .admin_views import (
    AdminAgentSettingsView,
    AdminCallActionView,
    AdminCallDetailView,
    AdminCallRecordingView,
    AdminCallsListView,
    AdminOverviewView,
    PublicAgentSettingsView,
)
from .views import (
    TriageSessionCreateView,
    TriageSessionDetailView,
    TriageVoiceCredentialsView,
    TriageTurnCreateView,
    TriagePauseView,
    TriageResumeView,
    TriageSummaryConfirmView,
    TriageEndView,
    TriageFinishView,
    TriageProviderEventsView,
    TriageCaptionTranslateView,
)

urlpatterns = [
    path("sessions", TriageSessionCreateView.as_view(), name="triage-session-create"),
    path("sessions/<uuid:public_id>", TriageSessionDetailView.as_view(), name="triage-session-detail"),
    path("sessions/<uuid:public_id>/voice-credentials", TriageVoiceCredentialsView.as_view(), name="triage-voice-credentials"),
    path("sessions/<uuid:public_id>/turns", TriageTurnCreateView.as_view(), name="triage-turn-create"),
    path("sessions/<uuid:public_id>/pause", TriagePauseView.as_view(), name="triage-pause"),
    path("sessions/<uuid:public_id>/resume", TriageResumeView.as_view(), name="triage-resume"),
    path("sessions/<uuid:public_id>/summary/confirm", TriageSummaryConfirmView.as_view(), name="triage-summary-confirm"),
    path("sessions/<uuid:public_id>/finish", TriageFinishView.as_view(), name="triage-finish"),
    path("sessions/<uuid:public_id>/end", TriageEndView.as_view(), name="triage-end"),
    path("sessions/<uuid:public_id>/translate", TriageCaptionTranslateView.as_view(), name="triage-caption-translate"),
    path("provider-events", TriageProviderEventsView.as_view(), name="triage-provider-events"),
    path("agent-settings/public", PublicAgentSettingsView.as_view(), name="agent-settings-public"),
    path("admin/agent-settings", AdminAgentSettingsView.as_view(), name="admin-agent-settings"),
    path("admin/overview", AdminOverviewView.as_view(), name="admin-overview"),
    path("admin/calls", AdminCallsListView.as_view(), name="admin-calls-list"),
    path("admin/calls/<uuid:public_id>", AdminCallDetailView.as_view(), name="admin-call-detail"),
    path("admin/calls/<uuid:public_id>/recording", AdminCallRecordingView.as_view(), name="admin-call-recording"),
    path("admin/calls/<uuid:public_id>/<str:action>", AdminCallActionView.as_view(), name="admin-call-action"),
]
