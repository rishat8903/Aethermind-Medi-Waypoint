"""Single writer for chamber serial slot generation, quoting, booking, rescheduling, and cancellation."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, SlotUnavailableError, ValidationError
from apps.identity.models import Patient
from apps.organizations.models import PractitionerRole
from apps.scheduling.codes import new_booking_code, normalise_phone, valid_booking_code
from apps.scheduling.models import Appointment, ChamberSession, DoctorLeave, Schedule, Slot
from apps.scheduling.tasks import send_booking_sms

DHAKA = ZoneInfo("Asia/Dhaka")
ACTIVE_APPOINTMENT_STATES = ("REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED")
LEAD_TIME_MINUTES = 60
MAX_CODE_RETRIES = 5
VERIFY_FAIL_LIMIT = 5
VERIFY_FAIL_WINDOW_SECONDS = 3600


class CodeVerificationError(ValidationError):
    pass


@dataclass(frozen=True)
class Quote:
    slot_id: int
    role_id: int
    day: date
    serial_number: int
    start: datetime
    session_label: str


def _now(now: datetime | None) -> datetime:
    return now if now is not None else timezone.now()


def _aware(day: date, t: time) -> datetime:
    return datetime.combine(day, t, tzinfo=DHAKA)


def _session_label(session: ChamberSession) -> str:
    s = session.start_time.strftime("%I:%M %p").lstrip("0")
    e = session.end_time.strftime("%I:%M %p").lstrip("0")
    return f"{s}–{e}"


def schedule_for(role: PractitionerRole) -> Schedule:
    sched, _ = Schedule.objects.get_or_create(practitioner_role=role)
    return sched


def ensure_slots(role: PractitionerRole, day: date) -> list[Slot]:
    if not role.active or not role.taking_serials:
        return list(Slot.objects.filter(schedule__practitioner_role=role, slot_date=day, chamber_session__isnull=False).order_by("start"))
    if DoctorLeave.objects.filter(practitioner_role=role, date=day).exists():
        return list(Slot.objects.filter(schedule__practitioner_role=role, slot_date=day, chamber_session__isnull=False).order_by("start"))

    sessions = list(
        ChamberSession.objects.filter(practitioner_role=role, weekday=day.weekday(), active=True).order_by("start_time")
    )
    if not sessions:
        return list(Slot.objects.filter(schedule__practitioner_role=role, slot_date=day, chamber_session__isnull=False).order_by("start"))

    sched = schedule_for(role)
    minutes = role.minutes_per_patient
    for session in sessions:
        if Slot.objects.filter(chamber_session=session, slot_date=day).exists():
            continue
        start_dt = _aware(day, session.start_time)
        end_dt = _aware(day, session.end_time)
        total_minutes = int((end_dt - start_dt).total_seconds() // 60)
        count = min(session.max_serials, total_minutes // minutes)
        if count <= 0:
            continue
        to_create = [
            Slot(
                schedule=sched,
                chamber_session=session,
                slot_date=day,
                serial_number=n,
                start=start_dt + timedelta(minutes=(n - 1) * minutes),
                end=start_dt + timedelta(minutes=n * minutes),
                state="AVAILABLE",
            )
            for n in range(1, count + 1)
        ]
        try:
            with transaction.atomic():
                Slot.objects.bulk_create(to_create)
        except IntegrityError:
            # Another worker generated the grid concurrently; never fill a partial grid.
            pass

    return list(
        Slot.objects.filter(schedule=sched, slot_date=day, chamber_session__isnull=False).order_by("start")
    )


def bookable_slots(role: PractitionerRole, day: date, now: datetime | None = None) -> QuerySet[Slot]:
    cutoff = _now(now) + timedelta(minutes=LEAD_TIME_MINUTES)
    leave_exists = DoctorLeave.objects.filter(practitioner_role=role, date=OuterRef("slot_date"))
    return (
        Slot.objects.filter(
            schedule__practitioner_role=role,
            schedule__practitioner_role__active=True,
            schedule__practitioner_role__taking_serials=True,
            slot_date=day,
            state="AVAILABLE",
            start__gte=cutoff,
            chamber_session__active=True,
        )
        .annotate(_on_leave=Exists(leave_exists))
        .filter(_on_leave=False)
        .order_by("start")
    )


def apply_availability_change(role: PractitionerRole, *, now: datetime | None = None) -> list[Appointment]:
    current = _now(now)
    leave_dates = set(DoctorLeave.objects.filter(practitioner_role=role).values_list("date", flat=True))
    future_slots = Slot.objects.filter(
        schedule__practitioner_role=role,
        chamber_session__isnull=False,
        start__gte=current,
    ).select_related("chamber_session")

    to_block = []
    to_unblock = []
    invalid_slot_ids = []
    for slot in future_slots:
        valid = (
            role.active
            and role.taking_serials
            and slot.chamber_session.active
            and (slot.slot_date not in leave_dates)
        )
        if not valid:
            invalid_slot_ids.append(slot.pk)
            if slot.state == "AVAILABLE":
                to_block.append(slot.pk)
        else:
            if slot.state == "BLOCKED":
                to_unblock.append(slot.pk)

    if to_block:
        Slot.objects.filter(pk__in=to_block).update(state="BLOCKED")
    if to_unblock:
        Slot.objects.filter(pk__in=to_unblock).update(state="AVAILABLE")

    if not invalid_slot_ids:
        return []
    return list(
        Appointment.objects.filter(
            slot_id__in=invalid_slot_ids,
            state__in=ACTIVE_APPOINTMENT_STATES,
        ).select_related("patient", "slot", "practitioner", "facility")
    )


def quote_serials(
    role: PractitionerRole,
    from_day: date,
    *,
    now: datetime | None = None,
    days: int = 1,
    limit: int = 1,
) -> list[Quote]:
    current = _now(now)
    quotes: list[Quote] = []
    for offset in range(days):
        day = from_day + timedelta(days=offset)
        ensure_slots(role, day)
        slot = bookable_slots(role, day, now=current).select_related("chamber_session").first()
        if slot:
            quotes.append(
                Quote(
                    slot_id=slot.pk,
                    role_id=role.pk,
                    day=day,
                    serial_number=slot.serial_number or 1,
                    start=slot.start,
                    session_label=_session_label(slot.chamber_session) if slot.chamber_session else "",
                )
            )
            if len(quotes) >= limit:
                break
    return quotes


def _create_appointment_with_code(**kwargs) -> Appointment:
    for _ in range(MAX_CODE_RETRIES):
        code = new_booking_code()
        try:
            with transaction.atomic():
                return Appointment.objects.create(booking_code=code, **kwargs)
        except IntegrityError as exc:
            if "booking_code" in str(exc):
                continue
            raise
    raise SlotUnavailableError("Could not allocate a unique booking code. Please retry.")


def book_serial(
    *,
    quote: Quote,
    contact_name: str,
    contact_phone: str,
    source: str,
    idempotency_key: str,
    patient=None,
    triage_session=None,
    actor=None,
    now: datetime | None = None,
    request_id: str = "",
) -> Appointment:
    current = _now(now)
    with transaction.atomic():
        if idempotency_key:
            existing = Appointment.objects.filter(idempotency_key=idempotency_key).select_related("slot", "practitioner", "facility").first()
            if existing:
                return existing

        name = (contact_name or "").strip()
        if not name:
            raise ValidationError("Patient name is required.")
        phone = normalise_phone(contact_phone)
        if not phone:
            raise ValidationError("A valid Bangladesh mobile number is required.")

        role = PractitionerRole.objects.select_related("practitioner", "facility").get(pk=quote.role_id)
        slot = (
            bookable_slots(role, quote.day, now=current)
            .select_for_update(of=("self",))
            .filter(pk=quote.slot_id)
            .first()
        )
        if not slot:
            raise SlotUnavailableError("taken")

        resolved_patient = patient or (triage_session.patient if triage_session and triage_session.patient_id else None)
        if resolved_patient is None:
            resolved_patient = Patient.objects.create(given_name=name, phone=phone)
            try:
                from apps.identity.services import assign_system_patient_id, check_potential_duplicates
                assign_system_patient_id(resolved_patient)
                check_potential_duplicates(resolved_patient)
            except Exception:
                pass

        appt = _create_appointment_with_code(
            patient=resolved_patient,
            practitioner=role.practitioner,
            facility=role.facility,
            slot=slot,
            state="CONFIRMED",
            contact_name=name,
            contact_phone=phone,
            source=source,
            idempotency_key=idempotency_key or None,
            triage_session_id=triage_session.public_id if triage_session else None,
        )
        slot.state = "BOOKED"
        slot.save(update_fields=["state", "updated_at"])

        record_audit_event(
            actor_user=actor,
            action="create",
            object_type="appointment",
            object_id=str(appt.public_id),
            patient_id=str(resolved_patient.public_id),
            reason=f"source={source},serial={slot.serial_number},code={appt.booking_code}",
            request_id=request_id,
        )
        lang = getattr(triage_session, "language", "bn") if triage_session else "bn"
        transaction.on_commit(lambda: send_booking_sms.delay(str(appt.public_id), lang, "booked"))
        return appt


def verify_code(code: str, phone: str, *, actor=None, request_id: str = "") -> Appointment:
    norm_phone = normalise_phone(phone) or ""
    clean_code = (code or "").strip()
    rate_key = f"serial-verify-fail:{norm_phone or 'unknown'}"
    fails = cache.get(rate_key, 0)
    if fails >= VERIFY_FAIL_LIMIT:
        raise CodeVerificationError("Too many failed attempts. Please try again later.")

    appt = None
    if valid_booking_code(clean_code) and norm_phone:
        appt = (
            Appointment.objects.select_related("slot", "slot__chamber_session", "practitioner", "facility", "patient")
            .filter(booking_code=clean_code, contact_phone=norm_phone, state__in=ACTIVE_APPOINTMENT_STATES)
            .first()
        )

    if not appt:
        cache.set(rate_key, fails + 1, VERIFY_FAIL_WINDOW_SECONDS)
        record_audit_event(
            actor_user=actor,
            action="read",
            object_type="booking_code_verify_failed",
            object_id=clean_code[:6] or "empty",
            outcome="failure",
            reason=f"phone_present={bool(norm_phone)}",
            request_id=request_id,
        )
        raise CodeVerificationError("Booking code and phone number did not match an active appointment.")

    cache.delete(rate_key)
    return appt


def cancel_serial(appointment: Appointment, *, actor=None, reason: str = "", request_id: str = "") -> Appointment:
    with transaction.atomic():
        appt = Appointment.objects.select_for_update().select_related("slot").get(pk=appointment.pk)
        if appt.state == "CANCELLED":
            return appt
        appt.state = "CANCELLED"
        if reason:
            appt.decline_reason = reason
        appt.save(update_fields=["state", "decline_reason", "updated_at"])

        slot = Slot.objects.select_for_update().get(pk=appt.slot_id)
        if slot.state == "BOOKED":
            slot.state = "AVAILABLE"
            slot.save(update_fields=["state", "updated_at"])

        record_audit_event(
            actor_user=actor,
            action="update",
            object_type="appointment",
            object_id=str(appt.public_id),
            reason=f"cancel:{reason}",
            request_id=request_id,
        )
        transaction.on_commit(lambda: send_booking_sms.delay(str(appt.public_id), "bn", "cancelled"))
        return appt


def reschedule_serial(
    appointment: Appointment,
    new_quote: Quote,
    *,
    actor=None,
    now: datetime | None = None,
    request_id: str = "",
) -> Appointment:
    current = _now(now)
    with transaction.atomic():
        appt = Appointment.objects.select_for_update().select_related("slot").get(pk=appointment.pk)
        role = PractitionerRole.objects.select_related("practitioner", "facility").get(pk=new_quote.role_id)
        new_slot = (
            bookable_slots(role, new_quote.day, now=current)
            .select_for_update(of=("self",))
            .filter(pk=new_quote.slot_id)
            .first()
        )
        if not new_slot:
            raise SlotUnavailableError("taken")

        old_slot = Slot.objects.select_for_update().get(pk=appt.slot_id)
        if old_slot.state == "BOOKED":
            old_slot.state = "AVAILABLE"
            old_slot.save(update_fields=["state", "updated_at"])

        new_slot.state = "BOOKED"
        new_slot.save(update_fields=["state", "updated_at"])

        appt.original_slot = old_slot
        appt.slot = new_slot
        appt.practitioner = role.practitioner
        appt.facility = role.facility
        appt.save(update_fields=["original_slot", "slot", "practitioner", "facility", "updated_at"])

        record_audit_event(
            actor_user=actor,
            action="update",
            object_type="appointment",
            object_id=str(appt.public_id),
            reason=f"reschedule:slot={new_slot.pk},serial={new_slot.serial_number}",
            request_id=request_id,
        )
        transaction.on_commit(lambda: send_booking_sms.delay(str(appt.public_id), "bn", "booked"))
        return appt
