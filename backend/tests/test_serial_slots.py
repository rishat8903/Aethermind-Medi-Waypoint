from datetime import date, time
import pytest

from apps.scheduling.models import ChamberSession, DoctorLeave, Slot
from apps.scheduling.serials import apply_availability_change, book_serial, bookable_slots, ensure_slots, quote_serials
from tests.serial_fixtures import MON, NOW, THU, aware, facility, practitioner, role, session_mon_5pm, session_thu_5pm, specialty_medicine  # noqa: F401


@pytest.mark.django_db
def test_serials_follow_session_start_and_minutes(role, session_mon_5pm):
    slots = ensure_slots(role, MON)
    assert len(slots) == 24  # 4 hours / 10 min = 24 (< max_serials 25)
    assert [(s.serial_number, s.start) for s in slots[:3]] == [
        (1, aware(MON, time(17, 0))),
        (2, aware(MON, time(17, 10))),
        (3, aware(MON, time(17, 20))),
    ]


@pytest.mark.django_db
def test_fifteen_minute_doctor(role, session_mon_5pm):
    role.minutes_per_patient = 15
    role.save(update_fields=["minutes_per_patient"])
    slots = ensure_slots(role, MON)
    assert len(slots) == 16
    assert slots[1].start == aware(MON, time(17, 15))


@pytest.mark.django_db
def test_max_serials_caps_count(role, session_mon_5pm):
    session_mon_5pm.max_serials = 5
    session_mon_5pm.save(update_fields=["max_serials"])
    slots = ensure_slots(role, MON)
    assert len(slots) == 5


@pytest.mark.django_db
def test_idempotent_and_never_partial(role, session_mon_5pm):
    first = ensure_slots(role, MON)
    second = ensure_slots(role, MON)
    assert [s.pk for s in first] == [s.pk for s in second]


@pytest.mark.django_db
def test_wrong_weekday_gives_nothing(role, session_mon_5pm):
    tue = date(2026, 12, 22)
    assert ensure_slots(role, tue) == []


@pytest.mark.django_db
def test_bookable_excludes_leave_off_inactive_and_lead_time(role, session_mon_5pm):
    ensure_slots(role, MON)
    # Within 60 min lead time of 17:00 -> serial 1 excluded
    late_now = aware(MON, time(16, 5))
    avail = list(bookable_slots(role, MON, now=late_now))
    assert avail[0].serial_number == 2

    # Leave excludes all
    DoctorLeave.objects.create(practitioner_role=role, date=MON)
    assert bookable_slots(role, MON, now=NOW).count() == 0


@pytest.mark.django_db
def test_leave_blocks_free_slots_keeps_booked(role, session_mon_5pm):
    q = quote_serials(role, MON, now=NOW)[0]
    appt = book_serial(quote=q, contact_name="Saim", contact_phone="01515675571", source="voice", idempotency_key="lv-1", now=NOW)
    DoctorLeave.objects.create(practitioner_role=role, date=MON)
    needs_rebooking = apply_availability_change(role, now=NOW)
    assert [a.pk for a in needs_rebooking] == [appt.pk]
    assert Slot.objects.get(pk=appt.slot_id).state == "BOOKED"
    assert Slot.objects.filter(slot_date=MON, state="BLOCKED").count() == 23


@pytest.mark.django_db
def test_reenable_unblocks(role, session_mon_5pm):
    ensure_slots(role, MON)
    role.taking_serials = False
    role.save(update_fields=["taking_serials"])
    apply_availability_change(role, now=NOW)
    assert Slot.objects.filter(slot_date=MON, state="BLOCKED").count() == 24

    role.taking_serials = True
    role.save(update_fields=["taking_serials"])
    apply_availability_change(role, now=NOW)
    assert Slot.objects.filter(slot_date=MON, state="AVAILABLE").count() == 24
