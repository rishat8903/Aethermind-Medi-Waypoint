import uuid
from datetime import date
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.selectors import active_memberships
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.directory.models import Specialty
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.scheduling.admin_serializers import (
    AdminDoctorCreateSerializer,
    AdminDoctorRoleSerializer,
    AdminDoctorUpdateSerializer,
    DeskBookSerialSerializer,
    SerialRowSerializer,
)
from apps.scheduling.models import Appointment, ChamberSession, DoctorLeave
from apps.scheduling.serials import apply_availability_change, book_serial, cancel_serial, quote_serials

DHAKA = ZoneInfo("Asia/Dhaka")


def _managed_facility_ids(user) -> list[int] | None:
    """Return None for platform_admin (all facilities), or list of facility_ids the user can manage."""
    if not user or not user.is_authenticated:
        raise PermissionDeniedError("Authentication required.")
    memberships = list(active_memberships(user))
    if any(m.role == "platform_admin" for m in memberships) or user.is_superuser:
        return None
    ids = [
        m.facility_id
        for m in memberships
        if m.facility_id and (
            m.role == "facility_admin"
            or (m.role == "facility_staff" and "schedule.manage" in (m.permissions or []))
        )
    ]
    if not ids:
        raise PermissionDeniedError("Schedule management permission required.")
    return ids


class AdminDoctorsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fac_ids = _managed_facility_ids(request.user)
        qs = (
            PractitionerRole.objects.select_related("practitioner", "facility", "specialty")
            .prefetch_related("chamber_sessions", "leave_days")
            .order_by("specialty__name_en", "practitioner__name")
        )
        if fac_ids is not None:
            qs = qs.filter(facility_id__in=fac_ids)
        return Response({"results": AdminDoctorRoleSerializer(qs, many=True).data})

    def post(self, request):
        fac_ids = _managed_facility_ids(request.user)
        ser = AdminDoctorCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        if d.get("facility_id"):
            facility = Facility.objects.filter(public_id=d["facility_id"]).first()
        elif fac_ids:
            facility = Facility.objects.filter(pk=fac_ids[0]).first()
        else:
            facility = None
        if not facility:
            raise ValidationError("A valid facility_id is required.")
        if fac_ids is not None and facility.pk not in fac_ids:
            raise PermissionDeniedError("Cannot manage doctors at another facility.")

        specialty = Specialty.objects.filter(public_id=d["specialty_id"]).first()
        if not specialty:
            raise ValidationError("Specialty not found.")

        with transaction.atomic():
            prac, _ = Practitioner.objects.update_or_create(
                registration_number=d["registration_number"],
                defaults={
                    "name": d["name"],
                    "name_bn": d.get("name_bn", ""),
                    "designation": d.get("designation", ""),
                    "qualifications": d.get("qualifications", ""),
                    "tier": d.get("tier", "specialist"),
                },
            )
            role, _ = PractitionerRole.objects.update_or_create(
                practitioner=prac,
                facility=facility,
                specialty=specialty,
                defaults={
                    "consultation_fee": d.get("consultation_fee"),
                    "minutes_per_patient": d.get("minutes_per_patient", 10),
                    "taking_serials": d.get("taking_serials", True),
                    "active": True,
                },
            )
            for s in d.get("sessions", []):
                ChamberSession.objects.create(
                    practitioner_role=role,
                    weekday=s["weekday"],
                    start_time=s["start_time"],
                    end_time=s["end_time"],
                    max_serials=s.get("max_serials", 25),
                    active=True,
                )
        return Response(AdminDoctorRoleSerializer(role).data, status=status.HTTP_201_CREATED)


class AdminDoctorDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, role_id):
        fac_ids = _managed_facility_ids(request.user)
        role = (
            PractitionerRole.objects.select_related("practitioner", "facility", "specialty")
            .filter(public_id=role_id)
            .first()
        )
        if not role:
            raise NotFoundError("Doctor role not found.")
        if fac_ids is not None and role.facility_id not in fac_ids:
            raise PermissionDeniedError("Cannot manage doctors at another facility.")

        ser = AdminDoctorUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        with transaction.atomic():
            prac = role.practitioner
            for field in ("name", "name_bn", "designation", "qualifications", "tier"):
                if field in d:
                    setattr(prac, field, d[field])
            prac.save()

            for field in ("consultation_fee", "minutes_per_patient", "taking_serials"):
                if field in d:
                    setattr(role, field, d[field])
            role.save()

            if "sessions" in d:
                ChamberSession.objects.filter(practitioner_role=role, active=True).update(active=False)
                for s in d["sessions"]:
                    ChamberSession.objects.create(
                        practitioner_role=role,
                        weekday=s["weekday"],
                        start_time=s["start_time"],
                        end_time=s["end_time"],
                        max_serials=s.get("max_serials", 25),
                        active=True,
                    )

            if "leave_dates" in d:
                new_dates = set(d["leave_dates"])
                DoctorLeave.objects.filter(practitioner_role=role).exclude(date__in=new_dates).delete()
                for ld in new_dates:
                    DoctorLeave.objects.get_or_create(practitioner_role=role, date=ld)

            needs_rebooking = apply_availability_change(role)

        data = AdminDoctorRoleSerializer(role).data
        data["needs_rebooking"] = SerialRowSerializer(needs_rebooking, many=True).data
        return Response(data)


class AdminSerialsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fac_ids = _managed_facility_ids(request.user)
        qs = (
            Appointment.objects.select_related("slot", "practitioner", "facility", "patient")
            .filter(slot__chamber_session__isnull=False)
            .order_by("slot__slot_date", "slot__serial_number", "slot__start")
        )
        if fac_ids is not None:
            qs = qs.filter(facility_id__in=fac_ids)
        day_param = request.query_params.get("date")
        if day_param:
            qs = qs.filter(slot__slot_date=day_param)
        status_param = request.query_params.get("status")
        if status_param:
            qs = qs.filter(state=status_param)
        doctor_param = request.query_params.get("doctor")
        if doctor_param:
            qs = qs.filter(slot__schedule__practitioner_role__public_id=doctor_param)
        return Response({"results": SerialRowSerializer(qs, many=True).data})

    def post(self, request):
        fac_ids = _managed_facility_ids(request.user)
        ser = DeskBookSerialSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        role = PractitionerRole.objects.select_related("practitioner", "facility").filter(public_id=d["role_id"]).first()
        if not role:
            raise NotFoundError("Doctor role not found.")
        if fac_ids is not None and role.facility_id not in fac_ids:
            raise PermissionDeniedError("Cannot book at another facility.")

        quotes = quote_serials(role, d["day"], days=1, limit=1)
        if not quotes:
            raise ValidationError("No available serial on that date.")

        idem = request.headers.get("Idempotency-Key") or f"desk:{uuid.uuid4()}"
        appt = book_serial(
            quote=quotes[0],
            contact_name=d["contact_name"],
            contact_phone=d["contact_phone"],
            source="desk",
            idempotency_key=idem,
            actor=request.user,
        )
        return Response(SerialRowSerializer(appt).data, status=status.HTTP_201_CREATED)


class AdminSerialActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id, action):
        fac_ids = _managed_facility_ids(request.user)
        appt = Appointment.objects.select_related("slot", "practitioner", "facility", "patient").filter(public_id=appointment_id).first()
        if not appt:
            raise NotFoundError("Appointment not found.")
        if fac_ids is not None and appt.facility_id not in fac_ids:
            raise PermissionDeniedError("Cannot modify appointment at another facility.")

        if action == "seen":
            appt.state = "COMPLETED"
            appt.save(update_fields=["state", "updated_at"])
        elif action == "no_show":
            appt.state = "NO_SHOW"
            appt.save(update_fields=["state", "updated_at"])
        elif action == "cancel":
            appt = cancel_serial(appt, actor=request.user, reason="desk_cancelled")
        else:
            raise ValidationError("Unsupported action. Use seen, no_show, or cancel.")

        return Response(SerialRowSerializer(appt).data)


class ClinicianSerialsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prac = Practitioner.objects.filter(user=request.user).first()
        if not prac:
            return Response({"results": []})
        day_param = request.query_params.get("date") or timezone.now().astimezone(DHAKA).date().isoformat()
        qs = (
            Appointment.objects.select_related("slot", "practitioner", "facility", "patient")
            .filter(practitioner=prac, slot__slot_date=day_param)
            .exclude(state__in=["CANCELLED", "DECLINED", "EXPIRED"])
            .order_by("slot__serial_number", "slot__start")
        )
        return Response({"results": SerialRowSerializer(qs, many=True).data})
