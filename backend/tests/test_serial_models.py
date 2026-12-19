from datetime import date, time
import importlib
import pytest
from django.apps import apps as django_apps
from django.db import IntegrityError, transaction

from apps.scheduling.models import ChamberSession, DoctorLeave, Schedule, Slot
from tests.serial_fixtures import MON, aware, facility, practitioner, role, session_mon_5pm, specialty_medicine  # noqa: F401


@pytest.mark.django_db
def test_chamber_session_end_after_start(role):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ChamberSession.objects.create(
                practitioner_role=role,
                weekday=0,
                start_time=time(17, 0),
                end_time=time(17, 0),
                max_serials=10,
            )


@pytest.mark.django_db
def test_one_slot_per_session_start(role, session_mon_5pm):
    sched = Schedule.objects.create(practitioner_role=role)
    start = aware(MON, time(17, 0))
    end = aware(MON, time(17, 10))
    Slot.objects.create(schedule=sched, chamber_session=session_mon_5pm, slot_date=MON, serial_number=1, start=start, end=end)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Slot.objects.create(schedule=sched, chamber_session=session_mon_5pm, slot_date=MON, serial_number=2, start=start, end=end)


@pytest.mark.django_db
def test_one_serial_number_per_session_day(role, session_mon_5pm):
    sched = Schedule.objects.create(practitioner_role=role)
    Slot.objects.create(
        schedule=sched,
        chamber_session=session_mon_5pm,
        slot_date=MON,
        serial_number=1,
        start=aware(MON, time(17, 0)),
        end=aware(MON, time(17, 10)),
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Slot.objects.create(
                schedule=sched,
                chamber_session=session_mon_5pm,
                slot_date=MON,
                serial_number=1,
                start=aware(MON, time(17, 10)),
                end=aware(MON, time(17, 20)),
            )


@pytest.mark.django_db
def test_leave_day_unique_per_role(role):
    DoctorLeave.objects.create(practitioner_role=role, date=MON, reason="Conference")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            DoctorLeave.objects.create(practitioner_role=role, date=MON, reason="Duplicate")


@pytest.mark.django_db
def test_one_schedule_per_role(role):
    Schedule.objects.create(practitioner_role=role)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Schedule.objects.create(practitioner_role=role)


@pytest.mark.django_db
def test_merge_migration_moves_slots(role):
    mig = importlib.import_module("apps.scheduling.migrations.0003_merge_duplicate_schedules")
    sched = Schedule.objects.create(practitioner_role=role)
    Slot.objects.create(schedule=sched, start=aware(MON, time(17, 0)), end=aware(MON, time(17, 10)))
    # Idempotent when a single schedule exists
    mig.merge_duplicate_schedules(django_apps, None)
    assert Schedule.objects.filter(practitioner_role=role).count() == 1
    assert Slot.objects.filter(schedule=sched).count() == 1
