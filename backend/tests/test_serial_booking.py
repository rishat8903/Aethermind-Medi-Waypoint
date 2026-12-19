import pytest

from apps.scheduling.models import Slot
from apps.scheduling.serials import (
    CodeVerificationError,
    SlotUnavailableError,
    book_serial,
    cancel_serial,
    quote_serials,
    reschedule_serial,
    verify_code,
)
from tests.serial_fixtures import MON, NOW, THU, facility, practitioner, role, session_mon_5pm, session_thu_5pm, specialty_medicine  # noqa: F401


@pytest.mark.django_db
def test_book_exact_quoted_serials_in_order(role, session_mon_5pm):
    q1 = quote_serials(role, MON, now=NOW)[0]
    a1 = book_serial(quote=q1, contact_name="Saim", contact_phone="01515675571", source="voice", idempotency_key="k1", now=NOW)
    assert a1.slot.serial_number == 1
    assert a1.booking_code and len(a1.booking_code) == 6

    q2 = quote_serials(role, MON, now=NOW)[0]
    a2 = book_serial(quote=q2, contact_name="Karim", contact_phone="01716151567", source="voice", idempotency_key="k2", now=NOW)
    assert a2.slot.serial_number == 2


@pytest.mark.django_db
def test_idempotency_key_returns_same_appointment(role, session_mon_5pm):
    q1 = quote_serials(role, MON, now=NOW)[0]
    a1 = book_serial(quote=q1, contact_name="Saim", contact_phone="01515675571", source="voice", idempotency_key="dup-1", now=NOW)
    a2 = book_serial(quote=q1, contact_name="Saim", contact_phone="01515675571", source="voice", idempotency_key="dup-1", now=NOW)
    assert a1.pk == a2.pk


@pytest.mark.django_db
def test_taken_slot_raises_never_swaps(role, session_mon_5pm):
    q1 = quote_serials(role, MON, now=NOW)[0]
    book_serial(quote=q1, contact_name="First", contact_phone="01515675571", source="voice", idempotency_key="t1", now=NOW)
    with pytest.raises(SlotUnavailableError):
        book_serial(quote=q1, contact_name="Second", contact_phone="01716151567", source="voice", idempotency_key="t2", now=NOW)


@pytest.mark.django_db
def test_verify_reschedule_and_cancel(role, session_mon_5pm, session_thu_5pm):
    q_mon = quote_serials(role, MON, now=NOW)[0]
    appt = book_serial(quote=q_mon, contact_name="Saim", contact_phone="01515675571", source="voice", idempotency_key="r1", now=NOW)
    old_slot_id = appt.slot_id

    # Wrong phone fails
    with pytest.raises(CodeVerificationError):
        verify_code(appt.booking_code, "01700000000")

    # Matching code + phone succeeds
    found = verify_code(appt.booking_code, "০১৫১৫৬৭৫৫৭১")
    assert found.pk == appt.pk

    # Reschedule to Thursday releases Monday slot
    q_thu = quote_serials(role, THU, now=NOW)[0]
    moved = reschedule_serial(appt, q_thu, now=NOW)
    assert moved.slot_id == q_thu.slot_id
    assert Slot.objects.get(pk=old_slot_id).state == "AVAILABLE"
    assert Slot.objects.get(pk=q_thu.slot_id).state == "BOOKED"

    # Cancel releases Thursday slot
    cancelled = cancel_serial(moved, reason="patient_requested")
    assert cancelled.state == "CANCELLED"
    assert Slot.objects.get(pk=q_thu.slot_id).state == "AVAILABLE"
