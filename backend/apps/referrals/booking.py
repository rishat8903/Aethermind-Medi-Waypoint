"""Book the receiving doctor's serial from inside a referral (Plan E Task 1)."""
from datetime import date
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.selectors import active_memberships
from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, PermissionDeniedError, SlotUnavailableError, ValidationError
from apps.organizations.models import PractitionerRole
from apps.referrals.models import Referral
from apps.scheduling.codes import normalise_phone
from apps.scheduling.models import Appointment
from apps.scheduling.serials import Quote, book_serial, cancel_serial, quote_serials

DHAKA = ZoneInfo("Asia/Dhaka")
ALLOWED_BOOKING_STATES = (
    "APPROVED_BY_SENDER",
    "SENT",
    "ESCALATED",
    "ACKNOWLEDGED_BY_RECEIVER",
    "IN_PROGRESS",
)


def _check_booker_permission(user, referral: Referral) -> str:
    memberships = list(active_memberships(user))
    for m in memberships:
        if m.facility_id == referral.sender_facility_id and m.role == "clinician":
            return "sender_clinician"
        if m.facility_id == referral.receiver_facility_id and (
            m.role == "facility_admin"
            or (m.role == "facility_staff" and "schedule.manage" in (m.permissions or []))
        ):
            return "receiver_desk"
    raise PermissionDeniedError("Only the sending clinician or receiving desk can book a referral serial.")


def _receiver_role(referral: Referral) -> PractitionerRole:
    qs = PractitionerRole.objects.filter(
        facility=referral.receiver_facility,
        active=True,
        taking_serials=True,
    ).select_related("practitioner", "facility", "specialty")
    if referral.receiver_practitioner_id:
        qs = qs.filter(practitioner_id=referral.receiver_practitioner_id)
    role = qs.first()
    if not role:
        raise SlotUnavailableError("Receiving doctor has no active chamber sessions.")
    return role


def referral_quotes(user, referral_public_id, from_day: date | None = None, days: int = 7) -> list[Quote]:
    referral = Referral.objects.select_related("receiver_facility", "receiver_practitioner").filter(public_id=referral_public_id).first()
    if not referral:
        raise NotFoundError("Referral not found.")
    _check_booker_permission(user, referral)
    if referral.state not in ALLOWED_BOOKING_STATES:
        raise SlotUnavailableError("Referral is not in a bookable state.")
    role = _receiver_role(referral)
    start = from_day or timezone.now().astimezone(DHAKA).date()
    return quote_serials(role, start, days=days, limit=days)


def book_referral_serial(user, referral_public_id, quote: Quote, client_key: str, request_id: str = "") -> Appointment:
    if not (client_key or "").strip():
        raise ValidationError("Idempotency-Key is required.")

    with transaction.atomic():
        referral = (
            Referral.objects.select_for_update(of=("self",))
            .select_related("patient", "sender_facility", "receiver_facility", "receiver_practitioner")
            .filter(public_id=referral_public_id)
            .first()
        )
        if not referral:
            raise NotFoundError("Referral not found.")

        booked_by_role = _check_booker_permission(user, referral)
        if referral.state not in ALLOWED_BOOKING_STATES:
            raise SlotUnavailableError("Referral is not in a bookable state.")

        phone = normalise_phone(referral.patient.phone or "")
        if not phone:
            raise ValidationError("Patient must have a valid phone number before booking a referral serial.")

        idem = f"referral:{referral.public_id}:{client_key.strip()}"
        existing = Appointment.objects.filter(idempotency_key=idem).select_related("slot", "practitioner", "facility").first()
        if existing:
            return existing

        if Appointment.objects.filter(referral=referral).exclude(state__in=("DECLINED", "CANCELLED", "EXPIRED")).exists():
            raise SlotUnavailableError("This referral already has an active appointment.")

        appt = book_serial(
            quote=quote,
            contact_name=referral.patient.given_name,
            contact_phone=phone,
            source="referral",
            idempotency_key=idem,
            patient=referral.patient,
            actor=user,
            request_id=request_id,
        )
        try:
            appt.referral = referral
            appt.save(update_fields=["referral", "updated_at"])
        except IntegrityError:
            raise SlotUnavailableError("This referral already has an active appointment.")

        record_audit_event(
            actor_user=user,
            action="create",
            object_type="referral_serial",
            object_id=str(appt.public_id),
            patient_id=str(referral.patient.public_id),
            reason=f"booked_by={booked_by_role},tier_rule=skipped_referral",
            request_id=request_id,
        )
        return appt


def cancel_referral_bookings_on_consent_withdrawal(referral: Referral, *, actor=None) -> int:
    active = list(
        Appointment.objects.filter(referral=referral).exclude(state__in=("DECLINED", "CANCELLED", "EXPIRED"))
    )
    for appt in active:
        cancel_serial(appt, actor=actor, reason="consent_withdrawn")
    return len(active)
