from datetime import date, datetime, time
from zoneinfo import ZoneInfo
import pytest

from apps.directory.models import Specialty
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.scheduling.models import ChamberSession

DHAKA = ZoneInfo("Asia/Dhaka")


def aware(d: date, t: time) -> datetime:
    return datetime.combine(d, t, tzinfo=DHAKA)


MON = date(2026, 12, 21)
THU = date(2026, 12, 24)
NOW = aware(date(2026, 12, 20), time(10, 0))


@pytest.fixture
def facility(db):
    return Facility.objects.create(
        name="Shefa General Hospital",
        name_bn="শেফা জেনারেল হাসপাতাল",
        type="specialized_hospital",
        address="House 12, Road 5, Dhanmondi, Dhaka 1205",
        phone="01700000000",
    )


@pytest.fixture
def specialty_medicine(db):
    return Specialty.objects.create(code="MED", name_en="Medicine", name_bn="মেডিসিন")


@pytest.fixture
def practitioner(db):
    return Practitioner.objects.create(
        name="Farhana Rahman",
        name_bn="ফারহানা রহমান",
        designation="Consultant, Medicine",
        qualifications="MBBS, FCPS (Medicine)",
        tier="specialist",
        registration_number="BMDC-FARHANA-01",
    )


@pytest.fixture
def role(db, facility, practitioner, specialty_medicine):
    return PractitionerRole.objects.create(
        practitioner=practitioner,
        facility=facility,
        specialty=specialty_medicine,
        consultation_fee=800,
        minutes_per_patient=10,
        taking_serials=True,
    )


@pytest.fixture
def session_mon_5pm(db, role):
    return ChamberSession.objects.create(
        practitioner_role=role,
        weekday=0,  # Monday
        start_time=time(17, 0),
        end_time=time(21, 0),
        max_serials=25,
        active=True,
    )


@pytest.fixture
def session_thu_5pm(db, role):
    return ChamberSession.objects.create(
        practitioner_role=role,
        weekday=3,  # Thursday
        start_time=time(17, 0),
        end_time=time(21, 0),
        max_serials=25,
        active=True,
    )
