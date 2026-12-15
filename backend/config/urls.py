from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from apps.common.views import HealthCheckView
from apps.organizations.views import (
    DeviceEnrollView,
    DeviceRevokeView,
    AdminFacilitiesView,
    AdminPractitionersView,
    AdminSchedulesView,
    AdminCapacityReportsView,
    AdminStaffView,
    AdminStaffDetailView,
    AdminStaffActionView,
    AdminPermissionsView,
    FhirIntegrationBoundaryView,
    AccessRequestCreateView,
    AdminAccessRequestListView,
    AdminAccessRequestApproveView,
    AdminAccessRequestRejectView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", HealthCheckView.as_view(), name="health-check-root"),
    path("api/v1/health", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/devices/enroll", DeviceEnrollView.as_view(), name="device-enroll"),
    path("api/v1/devices/<uuid:public_id>/revoke", DeviceRevokeView.as_view(), name="device-revoke"),
    path("api/v1/admin/facilities", AdminFacilitiesView.as_view(), name="admin-facilities"),
    path("api/v1/admin/practitioners", AdminPractitionersView.as_view(), name="admin-practitioners"),
    path("api/v1/admin/schedules", AdminSchedulesView.as_view(), name="admin-schedules"),
    path("api/v1/admin/capacity-reports", AdminCapacityReportsView.as_view(), name="admin-capacity-reports"),
    path("api/v1/admin/permissions", AdminPermissionsView.as_view(), name="admin-permissions"),
    path("api/v1/admin/staff", AdminStaffView.as_view(), name="admin-staff"),
    path("api/v1/admin/staff/<uuid:public_id>", AdminStaffDetailView.as_view(), name="admin-staff-detail"),
    path("api/v1/admin/staff/<uuid:public_id>/<str:action>", AdminStaffActionView.as_view(), name="admin-staff-action"),
    path("api/v1/access-requests", AccessRequestCreateView.as_view(), name="access-requests-create"),
    path("api/v1/admin/access-requests", AdminAccessRequestListView.as_view(), name="admin-access-requests-list"),
    path("api/v1/admin/access-requests/<uuid:public_id>/approve", AdminAccessRequestApproveView.as_view(), name="admin-access-requests-approve"),
    path("api/v1/admin/access-requests/<uuid:public_id>/reject", AdminAccessRequestRejectView.as_view(), name="admin-access-requests-reject"),
    path("api/v1/integrations/fhir/<path:resource_path>", FhirIntegrationBoundaryView.as_view(), name="fhir-boundary"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/patients/", include("apps.identity.urls")),
    path("api/v1/directory/", include("apps.directory.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
]
