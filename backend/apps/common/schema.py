"""OpenAPI schema helpers for drf-spectacular."""
import re

from drf_spectacular.openapi import AutoSchema as SpectacularAutoSchema
from rest_framework.generics import GenericAPIView


APP_TAGS = {
    "accounts": "Authentication",
    "common": "Health",
    "identity": "Patients",
    "records": "Clinical records",
    "documents": "Documents",
    "consent": "Consent",
    "scheduling": "Scheduling",
    "referrals": "Referrals",
    "directory": "Directory",
    "triage": "Triage",
    "wellness": "Wellness",
    "billing": "Billing",
    "ai": "AI assistant",
    "audit": "Audit",
    "notifications": "Notifications",
    "organizations": "Admin",
    "knowledge": "Knowledge base",
    "reputation": "Reviews",
    "emergency_dept": "Emergency department",
}


class AutoSchema(SpectacularAutoSchema):
    """Give plain APIViews distinct operationIds for list and detail paths.

    Plain APIViews tell spectacular nothing about whether they are lists, so
    `/things` and `/things/{id}` both came out as `*_retrieve` and collided.
    The path parameters are added to the operationId to keep them apart.
    """

    def get_tags(self):
        parts = type(self.view).__module__.split(".")
        if len(parts) > 1 and parts[0] == "apps" and parts[1] in APP_TAGS:
            return [APP_TAGS[parts[1]]]
        return super().get_tags()

    def get_description(self):
        description = super().get_description() or ""
        if "**Account to use:**" in description:
            return description
        from rest_framework.permissions import AllowAny

        if any(p is AllowAny for p in getattr(self.view, "permission_classes", [])):
            role = "none, this endpoint is public."
        elif "/admin/" in self.path:
            role = "admin."
        elif self.path.startswith("/api/v1/wellness/") or self.path.startswith("/api/v1/billing/subscriptions"):
            role = "patient."
        else:
            role = "any signed-in account; access is checked for each record."
        return (description + "\n\n" if description else "") + f"**Account to use:** {role}"

    def get_operation_id(self):
        operation_id = super().get_operation_id()
        if self.path == "/api/v1/rides":  # canonical no-slash alias of /api/v1/rides/
            operation_id = f"{operation_id}_canonical"
        if isinstance(self.view, GenericAPIView):
            return operation_id
        params = re.findall(r"\{(\w+)\}", self.path)
        if params:
            operation_id = f"{operation_id}_by_{'_'.join(params)}"
        return operation_id


# ---- Shared pieces for the hand-written docs in each app's openapi.py ----
# Docs only: nothing here validates request data.
from drf_spectacular.utils import OpenApiResponse, inline_serializer  # noqa: E402
from rest_framework import serializers  # noqa: E402

ErrorEnvelope = inline_serializer(
    name="ErrorEnvelope",
    fields={
        "error": inline_serializer(
            name="ErrorBody",
            fields={
                "code": serializers.CharField(help_text="Machine-readable code, e.g. validation_error, permission_denied."),
                "message": serializers.CharField(),
                "field_errors": serializers.DictField(allow_null=True, help_text="Per-field messages for 400 responses."),
                "request_id": serializers.CharField(allow_null=True),
            },
        )
    },
)

_ERROR_TEXT = {
    400: "Validation error.",
    401: "Not signed in. Call POST /api/v1/auth/login first.",
    403: "Signed in, but this account's role is not allowed.",
    404: "Not found, or not visible to this account.",
}


def errors(*codes):
    return {code: OpenApiResponse(ErrorEnvelope, description=_ERROR_TEXT[code]) for code in codes}


# ---- Intro text and demo login examples, added when the schema is generated ----
DEMO_ACCOUNTS = [
    ("patient", "patient0001@seed.medi-waypoint.test", "Patient views: own records, appointments, consents, wellness, billing."),
    ("doctor", "doctor0001@seed.medi-waypoint.test", "Clinician views: patients, encounters, referrals, serials."),
    ("staff", "staff0001@seed.medi-waypoint.test", "Facility staff (front desk): patient registration, scheduling."),
    ("admin", "admin@demo.com", "Admin endpoints under /admin/ (staff, facilities, schedules, triage calls)."),
]


def _demo_password():
    from django.conf import settings

    return getattr(settings, "API_DOCS_DEMO_PASSWORD", "")


def docs_intro_hook(result, generator, request, public):
    """Write the sign-in guide into info.description and fill the login examples."""
    from django.conf import settings

    show_demo = bool(getattr(settings, "API_DOCS_DEMO_ACCOUNTS", False)) and _demo_password()
    lines = [
        result["info"].get("description", ""),
        "",
        "## How to try the API from this page",
        "1. Open **Authentication > POST /api/v1/auth/login**, click *Try it out*, pick a demo account from the "
        "*Examples* list and click *Execute*.",
        "2. The response sets the `sessionid` cookie in this browser. Swagger UI sends it with every later request, "
        "plus the `X-CSRFToken` header that POST, PUT, PATCH and DELETE need. There is nothing to paste into *Authorize*.",
        "3. Every other endpoint now runs as that account. Check with **GET /api/v1/auth/me**.",
        "4. To switch role, call **POST /api/v1/auth/logout**, then log in again with another account.",
        "",
        "Each operation says which account to use. In short: patient for Wellness, Billing subscriptions and the "
        "patient's own data; doctor or staff for clinical work (Patients, Clinical records, Referrals, Scheduling "
        "serials); admin for everything under `/admin/` (Admin, Knowledge base, triage call review). Directory, "
        "Health and the billing plans list are public.",
        "",
    ]
    if show_demo:
        lines += [
            "### Demo accounts (seed data only)",
            "| Role | Email | Use it for |",
            "|---|---|---|",
        ]
        lines += [f"| {role} | `{email}` | {use} |" for role, email, use in DEMO_ACCOUNTS]
        lines += ["", f"All of them use the password `{_demo_password()}`. They exist only in the demo database."]
    else:
        lines += ["### Demo accounts", "Ask the team for demo credentials."]
    result["info"]["description"] = "\n".join(lines)

    login = result.get("paths", {}).get("/api/v1/auth/login", {}).get("post")
    if login:
        content = login.get("requestBody", {}).get("content", {})
        if show_demo:
            examples = {
                f"{role}": {"summary": f"{role}: {email}", "value": {"email": email, "password": _demo_password()}}
                for role, email, _ in DEMO_ACCOUNTS
            }
        else:
            examples = {"credentials": {"summary": "Your account", "value": {"email": "you@example.com", "password": "ask the team"}}}
        for media in content.values():
            media["examples"] = examples
    return result


# ---- Swagger UI view ----
from django.conf import settings as _settings  # noqa: E402
from drf_spectacular.utils import extend_schema  # noqa: E402
from drf_spectacular.views import SpectacularSwaggerView  # noqa: E402


class SwaggerView(SpectacularSwaggerView):
    """Swagger UI that reads the CSRF token from the cookie, so it keeps working after login."""

    template_name_js = "common/swagger_ui.js"

    @extend_schema(exclude=True)
    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        response.data["csrf_cookie_name"] = _settings.CSRF_COOKIE_NAME
        return response
