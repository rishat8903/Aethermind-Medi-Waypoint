import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)
DHAKA = ZoneInfo("Asia/Dhaka")


@shared_task(name="scheduling.generate_upcoming_slots")
def generate_upcoming_slots(days: int = 14) -> int:
    from apps.organizations.models import PractitionerRole
    from apps.scheduling.serials import ensure_slots

    today = timezone.now().astimezone(DHAKA).date()
    created_total = 0
    for role in PractitionerRole.objects.filter(active=True, taking_serials=True).select_related("practitioner", "facility"):
        for offset in range(days + 1):
            slots = ensure_slots(role, today + timedelta(days=offset))
            created_total += len(slots)
    return created_total


@shared_task(name="scheduling.send_booking_sms")
def send_booking_sms(appointment_public_id: str, language: str = "bn", kind: str = "booked") -> bool:
    from apps.scheduling.models import Appointment
    from apps.notifications.sms import validate_sms_body_non_clinical

    appt = (
        Appointment.objects.select_related("practitioner", "facility", "slot")
        .filter(public_id=appointment_public_id)
        .first()
    )
    if not appt or not appt.contact_phone:
        return False

    start_local = appt.slot.start.astimezone(DHAKA)
    d = start_local.strftime("%d %b")
    t = start_local.strftime("%I:%M %p").lstrip("0")
    doctor = appt.practitioner.name
    n = appt.slot.serial_number or 1
    code = appt.booking_code or ""

    if kind == "cancelled":
        body = (
            f"Medi Waypoint: {doctor}, {d} {t} serial {n} batil hoyeche. Code {code}."
            if language == "bn"
            else f"Medi Waypoint: {doctor}, {d} {t}, serial {n} cancelled. Code {code}."
        )
    else:
        body = (
            f"Medi Waypoint: {doctor}, {d} {t}, serial {n}. Code {code}. 30 min age ashun."
            if language == "bn"
            else f"Medi Waypoint: {doctor}, {d} {t}, serial {n}. Code {code}. Please arrive 30 min early."
        )

    try:
        validate_sms_body_non_clinical(body)
        logger.info("booking_sms_simulated", extra={"appointment_id": str(appt.public_id), "phone": appt.contact_phone, "body": body})
        return True
    except Exception:
        logger.warning("booking_sms_failed", exc_info=True, extra={"appointment_id": str(appt.public_id)})
        return False
