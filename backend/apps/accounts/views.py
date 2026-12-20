from django.contrib.auth import logout
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from rest_framework import views, status, permissions
from rest_framework.response import Response
from .serializers import (
    UserMeSerializer,
    LoginSerializer,
    MfaVerifySerializer,
    ActiveFacilitySerializer,
    RegisterSerializer,
    ProfileUpdateSerializer,
)
from .services import (
    authenticate_and_login,
    register_patient,
    verify_mfa_code,
)
from .selectors import active_memberships, get_user_roles, get_user_permissions
from apps.audit.services import record_audit_event
from apps.common.exceptions import ValidationError, NotFoundError
from apps.directory.models import Area, Specialty
from apps.directory.utils import area_hierarchy, ensure_default_schedule_and_slots
from apps.organizations.models import Practitioner, PractitionerRole

@method_decorator(csrf_exempt, name="dispatch")
class LoginView(views.APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_and_login(
            request,
            username=serializer.validated_data.get("username"),
            email=serializer.validated_data.get("email"),
            phone=serializer.validated_data.get("phone"),
            password=serializer.validated_data["password"],
        )
        return Response({"message": "Login successful.", "user_id": str(user.public_id)})


@method_decorator(csrf_exempt, name="dispatch")
class AdminLoginView(views.APIView):
    """Separate admin entrance (MASTERPLAN D-17). Not linked from the UI; MFA is mandatory."""
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_and_login(
            request,
            username=serializer.validated_data.get("username"),
            email=serializer.validated_data.get("email"),
            phone=serializer.validated_data.get("phone"),
            password=serializer.validated_data["password"],
            admin=True,
        )
        return Response({"message": "Login successful.", "user_id": str(user.public_id)})


@method_decorator(csrf_exempt, name="dispatch")
class MfaVerifyView(views.APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = MfaVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_mfa_code(request, serializer.validated_data["code"])
        return Response({"message": "MFA verification successful.", "user_id": str(user.public_id)})


@method_decorator(csrf_exempt, name="dispatch")
class RegisterView(views.APIView):
    """Patient self-registration with email or username and a password."""
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = register_patient(request, **serializer.validated_data)
        return Response({"message": "Account created.", "user_id": str(user.public_id)}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_exempt, name="dispatch")
class LogoutView(views.APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        logout(request)
        return Response({"message": "Logged out successfully."})


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MeView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        roles = get_user_roles(user)
        active_facility_id = request.session.get("active_facility_id")

        if not active_facility_id:
            first_membership = user.memberships.select_related("facility").first()
            if first_membership:
                active_facility_id = str(first_membership.facility.public_id)
                request.session["active_facility_id"] = active_facility_id

        active_facility_data = None
        if active_facility_id:
            membership = user.memberships.filter(facility__public_id=active_facility_id).select_related("facility").first()
            if membership:
                active_facility_data = {
                    "id": str(membership.facility.public_id),
                    "name": membership.facility.name,
                    "name_bn": membership.facility.name_bn,
                    "role": membership.role,
                }

        memberships_data = [
            {
                "facility_id": str(m.facility.public_id),
                "facility_name": m.facility.name,
                "facility_name_bn": m.facility.name_bn,
                "role": m.role,
            }
            for m in user.memberships.select_related("facility").all()
        ]

        permissions_list = get_user_permissions(user, active_facility_id)

        patient_account = getattr(user, "patient_account", None)
        patient_obj = None
        if patient_account and patient_account.patient_id:
            from apps.identity.models import Patient
            patient_obj = Patient.objects.select_related("area__parent__parent").filter(pk=patient_account.patient_id).first()

        practitioner_obj = Practitioner.objects.filter(user=user).first()
        data = {
            "id": user.public_id,
            "patient_id": patient_obj.public_id if patient_obj else None,
            "patient_area": area_hierarchy(patient_obj.area) if patient_obj and patient_obj.area else None,
            "practitioner_id": practitioner_obj.public_id if practitioner_obj else None,
            "email": user.email,
            "phone": user.phone,
            "display_name": user.display_name,
            "preferred_language": user.preferred_language,
            "roles": roles,
            "active_facility": active_facility_data,
            "permissions": permissions_list,
            "is_platform_admin": hasattr(user, "platform_admin"),
            "memberships": memberships_data,
        }
        serializer = UserMeSerializer(data)
        return Response(serializer.data)


def _serialize_profile(user, request) -> dict:
    from apps.identity.models import Patient

    patient_data = None
    patient_account = getattr(user, "patient_account", None)
    if patient_account and patient_account.patient_id:
        p = Patient.objects.select_related("area__parent__parent").filter(pk=patient_account.patient_id).first()
        if p:
            patient_data = {
                "id": str(p.public_id),
                "given_name": p.given_name,
                "family_name": p.family_name,
                "name_bn": p.name_bn,
                "phone": p.phone or "",
                "sex": p.sex,
                "birth_date": p.birth_date.isoformat() if p.birth_date else None,
                "estimated_age": p.estimated_age,
                "area": area_hierarchy(p.area),
            }

    practitioner_data = None
    prac = Practitioner.objects.filter(user=user).first()
    if prac:
        active_facility_id = request.session.get("active_facility_id")
        target_facility = None
        if active_facility_id:
            m = active_memberships(user).filter(facility__public_id=active_facility_id).select_related("facility__area__parent__parent").first()
            if m:
                target_facility = m.facility
        if target_facility is None:
            m = active_memberships(user).filter(role="clinician").select_related("facility__area__parent__parent").first()
            if m:
                target_facility = m.facility
        active_roles = list(
            prac.roles.filter(active=True).select_related("specialty", "facility__area__parent__parent")
        )
        if target_facility is None and active_roles:
            target_facility = active_roles[0].facility

        fac_roles = [r for r in active_roles if target_facility and r.facility_id == target_facility.id]
        if not fac_roles:
            fac_roles = active_roles

        practitioner_data = {
            "id": str(prac.public_id),
            "registration_number": prac.registration_number,
            "name": prac.name,
            "name_bn": prac.name_bn,
            "designation": prac.designation,
            "qualifications": prac.qualifications,
            "tier": prac.tier,
            "facility": (
                {
                    "id": str(target_facility.public_id),
                    "name": target_facility.name,
                    "name_bn": target_facility.name_bn,
                    "area": area_hierarchy(target_facility.area),
                }
                if target_facility
                else None
            ),
            "specialty_codes": list(dict.fromkeys(r.specialty.code for r in fac_roles if r.specialty)),
            "specialties": [
                {
                    "id": str(r.specialty.public_id),
                    "code": r.specialty.code,
                    "name_en": r.specialty.name_en,
                    "name_bn": r.specialty.name_bn,
                }
                for r in fac_roles
                if r.specialty
            ],
        }

    return {
        "user": {
            "id": str(user.public_id),
            "email": user.email,
            "username": user.username,
            "phone": user.phone,
            "display_name": user.display_name,
            "preferred_language": user.preferred_language,
            "roles": get_user_roles(user),
        },
        "patient": patient_data,
        "practitioner": practitioner_data,
    }


class ProfileView(views.APIView):
    """Self-service profile view/update for patients (demographics & location) and clinicians (bio & specialties)."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(_serialize_profile(request.user, request))

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user

        with transaction.atomic():
            if "preferred_language" in data:
                user.preferred_language = data["preferred_language"]
                user.save(update_fields=["preferred_language", "updated_at"])

            # Patient self-profile update
            patient_account = getattr(user, "patient_account", None)
            if patient_account and patient_account.patient_id:
                from apps.identity.models import Patient
                patient = Patient.objects.select_for_update().filter(pk=patient_account.patient_id).first()
                if patient:
                    patient_fields_changed = False
                    for fld in ("given_name", "family_name", "name_bn", "sex", "birth_date", "estimated_age"):
                        if fld in data:
                            setattr(patient, fld, data[fld])
                            patient_fields_changed = True
                    if "phone" in data:
                        phone_val = (data["phone"] or "").strip() or None
                        patient.phone = phone_val
                        patient_fields_changed = True
                    if "area_id" in data:
                        area_val = data["area_id"]
                        if area_val is None:
                            patient.area = None
                        else:
                            area = Area.objects.filter(public_id=area_val).first()
                            if not area:
                                raise ValidationError("Selected location was not found.", field_errors={"area_id": ["Invalid location."]})
                            patient.area = area
                        patient_fields_changed = True
                    if patient_fields_changed:
                        patient.save()
                        full_name = f"{patient.given_name} {patient.family_name}".strip()
                        if full_name and full_name != user.display_name and not Practitioner.objects.filter(user=user).exists():
                            user.display_name = full_name
                            user.save(update_fields=["display_name", "updated_at"])
                        record_audit_event(
                            action="update",
                            object_type="patient_profile",
                            object_id=str(patient.public_id),
                            actor_user=user,
                            patient_id=str(patient.public_id),
                            reason="patient updated profile",
                            request_id=getattr(request, "request_id", ""),
                        )

            # Clinician self-profile & specialties update
            prac = Practitioner.objects.select_for_update().filter(user=user).first()
            if prac:
                prac_changed = False
                if "practitioner_name" in data and data["practitioner_name"].strip():
                    prac.name = data["practitioner_name"].strip()
                    user.display_name = prac.name
                    user.save(update_fields=["display_name", "updated_at"])
                    prac_changed = True
                if "practitioner_name_bn" in data:
                    prac.name_bn = data["practitioner_name_bn"].strip()
                    prac_changed = True
                if "designation" in data:
                    prac.designation = data["designation"].strip()
                    prac_changed = True
                if "qualifications" in data:
                    prac.qualifications = data["qualifications"].strip()
                    prac_changed = True
                if "tier" in data:
                    prac.tier = data["tier"]
                    prac_changed = True
                if prac_changed:
                    prac.save()

                if "specialty_codes" in data:
                    codes = list(dict.fromkeys(c.strip() for c in data["specialty_codes"] if c.strip()))
                    specs = {s.code: s for s in Specialty.objects.filter(code__in=codes)}
                    missing = [c for c in codes if c not in specs]
                    if missing:
                        raise ValidationError(
                            f"Unknown specialty code(s): {', '.join(missing)}",
                            field_errors={"specialty_codes": ["Select valid specialties from the catalog."]},
                        )

                    active_facility_id = request.session.get("active_facility_id")
                    target_facility = None
                    if active_facility_id:
                        m = active_memberships(user).filter(facility__public_id=active_facility_id).select_related("facility").first()
                        if m:
                            target_facility = m.facility
                    if target_facility is None:
                        m = active_memberships(user).filter(role="clinician").select_related("facility").first()
                        if m:
                            target_facility = m.facility
                    if target_facility is None:
                        existing_role = prac.roles.select_related("facility").first()
                        if existing_role:
                            target_facility = existing_role.facility
                    if target_facility is None:
                        raise ValidationError("No active facility is linked to your clinician profile.")

                    # Deactivate unselected roles at this facility (never delete to preserve appointment history)
                    prac.roles.filter(facility=target_facility).exclude(specialty__code__in=codes).update(active=False)

                    # Activate/create selected specialties and ensure bookable slots exist
                    for code in codes:
                        pr_role, _ = PractitionerRole.objects.update_or_create(
                            practitioner=prac,
                            facility=target_facility,
                            specialty=specs[code],
                            defaults={"active": True, "taking_serials": True},
                        )
                        ensure_default_schedule_and_slots(pr_role)
                    prac_changed = True

                if prac_changed:
                    record_audit_event(
                        action="update",
                        object_type="practitioner_profile",
                        object_id=str(prac.public_id),
                        actor_user=user,
                        reason="clinician updated profile/specialties",
                        request_id=getattr(request, "request_id", ""),
                    )

        return Response(_serialize_profile(request.user, request))


class ActiveFacilityView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ActiveFacilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        facility_id = str(serializer.validated_data["facility_id"])

        # Validate that the user is a member of this facility
        membership = request.user.memberships.filter(facility__public_id=facility_id).first()
        if not membership and not hasattr(request.user, "platform_admin"):
            raise ValidationError("You are not a member of the requested facility.")

        request.session["active_facility_id"] = facility_id
        return Response({
            "message": "Active facility updated.",
            "active_facility_id": facility_id,
        })

