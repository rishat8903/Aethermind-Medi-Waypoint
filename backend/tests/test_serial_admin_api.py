import pytest
from datetime import timedelta
from zoneinfo import ZoneInfo
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, User
from apps.scheduling.models import Appointment
from tests.serial_fixtures import facility, practitioner, role, session_mon_5pm, specialty_medicine  # noqa: F401

DHAKA = ZoneInfo("Asia/Dhaka")


@pytest.mark.django_db
def test_admin_doctors_and_serials_lifecycle(facility, specialty_medicine):
    admin = User.objects.create_user(email="fadmin@shefa.bd", password="password")
    Membership.objects.create(user=admin, facility=facility, role="facility_admin")
    client = APIClient()
    client.force_authenticate(user=admin)

    # Create doctor with session for tomorrow's weekday
    tomorrow = (timezone.now().astimezone(DHAKA) + timedelta(days=1)).date()
    res = client.post(
        "/api/v1/scheduling/admin/doctors",
        {
            "name": "Farhana Rahman",
            "name_bn": "ফারহানা রহমান",
            "registration_number": "BMDC-9991",
            "designation": "Consultant",
            "qualifications": "MBBS, FCPS",
            "tier": "specialist",
            "specialty_id": str(specialty_medicine.public_id),
            "consultation_fee": 800,
            "minutes_per_patient": 10,
            "sessions": [{"weekday": tomorrow.weekday(), "start_time": "17:00", "end_time": "21:00", "max_serials": 20}],
        },
        format="json",
    )
    assert res.status_code == 201
    role_id = res.data["id"]

    # Desk books a serial
    book_res = client.post(
        "/api/v1/scheduling/admin/serials",
        {
            "role_id": role_id,
            "day": tomorrow.isoformat(),
            "contact_name": "Saim",
            "contact_phone": "01515675571",
        },
        format="json",
    )
    assert book_res.status_code == 201
    assert book_res.data["serial_number"] == 1
    appt_id = book_res.data["id"]

    # List serials
    list_res = client.get(f"/api/v1/scheduling/admin/serials?date={tomorrow.isoformat()}")
    assert list_res.status_code == 200
    assert len(list_res.data["results"]) == 1

    # Mark seen
    seen_res = client.post(f"/api/v1/scheduling/admin/serials/{appt_id}/seen")
    assert seen_res.status_code == 200
    assert seen_res.data["state"] == "COMPLETED"
    assert Appointment.objects.get(public_id=appt_id).state == "COMPLETED"
