from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, PatientAccount, User
from apps.directory.models import Area, Specialty
from apps.identity.models import Patient
from apps.notifications.models import Notification
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.rides.models import RideBooking, RideDriver
from apps.scheduling.models import Appointment, Schedule, Slot


def _build_ride_world():
    div_dhaka = Area.objects.create(level="division", name_en="Dhaka Division", name_bn="ঢাকা বিভাগ", code="RD-DIV-DH")
    dist_dhaka = Area.objects.create(level="district", name_en="Dhaka District", name_bn="ঢাকা জেলা", parent=div_dhaka, code="RD-DIST-DH")
    up_savar = Area.objects.create(level="upazila", name_en="Savar", name_bn="সাভার", parent=dist_dhaka, code="RD-UP-SV")
    up_dhanmondi = Area.objects.create(level="upazila", name_en="Dhanmondi", name_bn="ধানমন্ডি", parent=dist_dhaka, code="RD-UP-DM")

    div_ctg = Area.objects.create(level="division", name_en="Chattogram Division", name_bn="চট্টগ্রাম বিভাগ", code="RD-DIV-CT")
    dist_ctg = Area.objects.create(level="district", name_en="Chattogram District", name_bn="চট্টগ্রাম জেলা", parent=div_ctg, code="RD-DIST-CT")

    spec = Specialty.objects.create(code="rd_cardio", name_en="Cardiology", name_bn="হৃদরোগ")
    fac_savar = Facility.objects.create(
        name="Savar Upazila Health Complex",
        name_bn="সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
        type="upazila_health_complex",
        area=up_savar,
        address="Savar Bus Stand Road, Dhaka",
    )
    fac_dm = Facility.objects.create(
        name="Dhanmondi Heart Clinic",
        name_bn="ধানমন্ডি হার্ট ক্লিনিক",
        type="private_clinic",
        area=up_dhanmondi,
        address="Road 7, Dhanmondi, Dhaka",
    )

    doc_user = User.objects.create_user(email="rd.doc@test.local", password="Password123!", display_name="Dr. Anisur Rahman")
    Membership.objects.create(user=doc_user, facility=fac_savar, role="clinician", permissions=["schedule.manage"])
    prac = Practitioner.objects.create(registration_number="BMDC-RD-1", name="Dr. Anisur Rahman", user=doc_user)
    role = PractitionerRole.objects.create(practitioner=prac, facility=fac_savar, specialty=spec, active=True)

    admin_user = User.objects.create_user(email="rd.admin@test.local", password="Password123!", display_name="Facility Admin")
    Membership.objects.create(user=admin_user, facility=fac_savar, role="facility_admin")

    pat_user = User.objects.create_user(email="rd.pat@test.local", password="Password123!", display_name="Rahim Mia", preferred_language="en")
    patient = Patient.objects.create(given_name="Rahim", family_name="Mia", name_bn="রহিম মিয়া", phone="+8801700001111", sex="male", area=up_savar)
    PatientAccount.objects.create(user=pat_user, patient=patient)

    other_user = User.objects.create_user(email="rd.other@test.local", password="Password123!", display_name="Other Patient")
    other_pat = Patient.objects.create(given_name="Other", family_name="Person", sex="female", area=up_dhanmondi)
    PatientAccount.objects.create(user=other_user, patient=other_pat)

    sched = Schedule.objects.create(practitioner_role=role)
    start = timezone.now() + timedelta(days=1)
    slot = Slot.objects.create(schedule=sched, start=start, end=start + timedelta(minutes=30), state="BOOKED")
    appt = Appointment.objects.create(
        patient=patient,
        practitioner=prac,
        facility=fac_savar,
        slot=slot,
        state="CONFIRMED",
    )

    drv_savar_cng = RideDriver.objects.create(
        name="Kamal Savar CNG",
        name_bn="কামাল সাভার সিএনজি",
        phone="+8801711111111",
        vehicle_type="cng",
        vehicle_model="Bajaj RE CNG",
        vehicle_plate="RD-SV-CNG-01",
        area=up_savar,
        verified=True,
        active=True,
        rating_avg=Decimal("4.90"),
        trips_completed=50,
    )
    drv_dm_cng = RideDriver.objects.create(
        name="Dhanmondi CNG",
        phone="+8801722222222",
        vehicle_type="cng",
        vehicle_model="Bajaj RE CNG",
        vehicle_plate="RD-DM-CNG-02",
        area=up_dhanmondi,
        verified=True,
        active=True,
        rating_avg=Decimal("4.95"),
        trips_completed=80,
    )
    drv_savar_car = RideDriver.objects.create(
        name="Rafiq AC Car",
        phone="+8801733333333",
        vehicle_type="car",
        vehicle_model="Toyota Axio AC",
        vehicle_plate="RD-SV-CAR-03",
        area=up_savar,
        wheelchair_accessible=True,
        verified=True,
        active=True,
        rating_avg=Decimal("4.92"),
        trips_completed=120,
    )
    drv_savar_amb = RideDriver.objects.create(
        name="Nurul Ambulance",
        phone="+8801744444444",
        vehicle_type="ambulance",
        vehicle_model="HiAce Medical Ambulance",
        vehicle_plate="RD-SV-AMB-04",
        area=up_savar,
        wheelchair_accessible=True,
        oxygen_equipped=True,
        verified=True,
        active=True,
        rating_avg=Decimal("4.97"),
        trips_completed=200,
    )

    return {
        "up_savar": up_savar,
        "up_dhanmondi": up_dhanmondi,
        "dist_ctg": dist_ctg,
        "fac_savar": fac_savar,
        "fac_dm": fac_dm,
        "doc_user": doc_user,
        "admin_user": admin_user,
        "pat_user": pat_user,
        "patient": patient,
        "other_user": other_user,
        "appt": appt,
        "drv_savar_cng": drv_savar_cng,
        "drv_dm_cng": drv_dm_cng,
        "drv_savar_car": drv_savar_car,
        "drv_savar_amb": drv_savar_amb,
    }


@pytest.mark.django_db
def test_ride_estimate_proximity_and_accessibility():
    w = _build_ride_world()
    client = APIClient()
    client.force_authenticate(user=w["pat_user"])

    # Same upazila (Savar -> Savar)
    r_local = client.post(
        "/api/v1/rides/estimate",
        {"appointment_id": str(w["appt"].public_id), "round_trip": False},
        format="json",
    )
    assert r_local.status_code == 200
    assert r_local.data["proximity"]["tier"] == 0
    assert r_local.data["recommended_vehicle"] == "cng"
    assert r_local.data["recommended_pickup_at"] is not None
    cng_local = next(o for o in r_local.data["options"] if o["vehicle_type"] == "cng")
    assert cng_local["estimated_fare_bdt"] == 150

    # Same district (Savar -> Dhanmondi) + round trip discount
    r_dist = client.post(
        "/api/v1/rides/estimate",
        {"facility_id": str(w["fac_dm"].public_id), "round_trip": True},
        format="json",
    )
    assert r_dist.status_code == 200
    assert r_dist.data["proximity"]["tier"] == 1
    assert r_dist.data["recommended_vehicle"] == "car"
    car_dist = next(o for o in r_dist.data["options"] if o["vehicle_type"] == "car")
    assert car_dist["estimated_fare_bdt"] > 530

    # Oxygen needed forces ambulance recommendation & marks non-oxygen vehicles incompatible
    r_ox = client.post(
        "/api/v1/rides/estimate",
        {"appointment_id": str(w["appt"].public_id), "needs_oxygen": True},
        format="json",
    )
    assert r_ox.status_code == 200
    assert r_ox.data["recommended_vehicle"] == "ambulance"
    cng_ox = next(o for o in r_ox.data["options"] if o["vehicle_type"] == "cng")
    amb_ox = next(o for o in r_ox.data["options"] if o["vehicle_type"] == "ambulance")
    assert cng_ox["compatible"] is False
    assert amb_ox["compatible"] is True


@pytest.mark.django_db
def test_ride_booking_nearest_driver_lifecycle_notifications_and_rating():
    w = _build_ride_world()
    client = APIClient()
    client.force_authenticate(user=w["pat_user"])

    res = client.post(
        "/api/v1/rides",
        {
            "appointment_id": str(w["appt"].public_id),
            "pickup_address": "House 12, Savar Bus Stand",
            "vehicle_type": "cng",
            "notes": "Wait near pharmacy gate",
        },
        format="json",
    )
    assert res.status_code == 201
    list_res = client.get("/api/v1/rides")
    assert list_res.status_code == 200
    assert len(list_res.data["results"]) == 1
    ride_id = res.data["id"]
    assert res.data["state"] == "DRIVER_ASSIGNED"
    # Same-upazila driver (Savar) must beat higher-rated Dhanmondi driver!
    assert res.data["driver"]["vehicle_plate"] == "RD-SV-CNG-01"
    assert len(res.data["pickup_pin"]) == 4

    # Duplicate active ride for same appointment is blocked
    dup = client.post(
        "/api/v1/rides/",
        {
            "appointment_id": str(w["appt"].public_id),
            "pickup_address": "Second attempt",
            "vehicle_type": "car",
        },
        format="json",
    )
    assert dup.status_code == 400

    # Appointment serializer exposes read-only active_ride summary for patient & doctor awareness
    appt_res = client.get(f"/api/v1/appointments/{w['appt'].public_id}")
    assert appt_res.status_code == 200
    assert appt_res.data["active_ride"]["id"] == ride_id
    assert appt_res.data["active_ride"]["state"] == "DRIVER_ASSIGNED"

    # Full lifecycle progression (DRIVER_ASSIGNED -> DRIVER_EN_ROUTE -> ARRIVED_AT_PICKUP -> IN_TRANSIT -> COMPLETED)
    for expected_state in ("DRIVER_EN_ROUTE", "ARRIVED_AT_PICKUP", "IN_TRANSIT", "COMPLETED"):
        step = client.post(f"/api/v1/rides/{ride_id}/actions/advance", {}, format="json")
        assert step.status_code == 200
        assert step.data["state"] == expected_state

    # Notifications emitted for key ride milestones without clinical PHI
    notif_types = set(Notification.objects.filter(recipient=w["pat_user"]).values_list("type", flat=True))
    assert {"ride.driver_assigned", "ride.driver_en_route", "ride.driver_arrived", "ride.completed"}.issubset(notif_types)

    # Rate driver after completion
    rate = client.post(
        f"/api/v1/rides/{ride_id}/rate",
        {"rating": 5, "feedback": "Very polite and arrived 10 minutes early!"},
        format="json",
    )
    assert rate.status_code == 200
    assert rate.data["driver_rating"] == 5

    w["drv_savar_cng"].refresh_from_db()
    assert w["drv_savar_cng"].trips_completed == 51


@pytest.mark.django_db
def test_ride_rbac_isolation_and_admin_dispatch():
    w = _build_ride_world()
    pat_client = APIClient()
    pat_client.force_authenticate(user=w["pat_user"])

    created = pat_client.post(
        "/api/v1/rides/",
        {
            "appointment_id": str(w["appt"].public_id),
            "pickup_address": "Savar Bazar",
            "vehicle_type": "car",
            "needs_wheelchair": True,
        },
        format="json",
    )
    assert created.status_code == 201
    ride_id = created.data["id"]

    # Another patient cannot view, cancel, advance, or access admin dispatch
    other_client = APIClient()
    other_client.force_authenticate(user=w["other_user"])
    assert other_client.get(f"/api/v1/rides/{ride_id}").status_code == 403
    assert other_client.post(f"/api/v1/rides/{ride_id}/actions/cancel", {}, format="json").status_code == 403
    assert other_client.get("/api/v1/rides/admin/overview").status_code == 403
    assert other_client.get("/api/v1/rides/admin/drivers").status_code == 403

    # Facility admin can inspect dispatch overview, advance ride, and toggle driver availability
    admin_client = APIClient()
    admin_client.force_authenticate(user=w["admin_user"])
    ov = admin_client.get("/api/v1/rides/admin/overview")
    assert ov.status_code == 200
    assert ov.data["stats"]["active"] == 1
    assert len(ov.data["results"]) == 1

    adv = admin_client.post(f"/api/v1/rides/{ride_id}/actions/en_route", {}, format="json")
    assert adv.status_code == 200
    assert adv.data["state"] == "DRIVER_EN_ROUTE"

    toggled = admin_client.patch(
        f"/api/v1/rides/admin/drivers/{w['drv_savar_car'].public_id}",
        {"active": False},
        format="json",
    )
    assert toggled.status_code == 200
    assert toggled.data["active"] is False


@pytest.mark.django_db
def test_musaid_ai_ride_commands_and_doctor_boundary():
    w = _build_ride_world()
    pat_client = APIClient()
    pat_client.force_authenticate(user=w["pat_user"])

    # 1. Patient asks to schedule a ride -> navigates pre-filled to linked appointment
    r1 = pat_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Schedule a ride for my next appointment", "role_area": "patient", "locale": "en", "current_path": "/en/home"},
        format="json",
    )
    assert r1.status_code == 200
    assert r1.data["intent"] == "schedule_ride"
    assert str(w["appt"].public_id) in r1.data["action"]["href"]

    # 2. Book ride, then ask in Bangla "আমার গাড়ি কোথায়?"
    created = pat_client.post(
        "/api/v1/rides/",
        {"appointment_id": str(w["appt"].public_id), "pickup_address": "Savar Town", "vehicle_type": "cng"},
        format="json",
    )
    assert created.status_code == 201
    pin = created.data["pickup_pin"]

    r2 = pat_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "আমার গাড়ি কোথায়?", "role_area": "patient", "locale": "bn", "current_path": "/bn/home"},
        format="json",
    )
    assert r2.status_code == 200
    assert r2.data["intent"] == "ride_status"
    assert pin in r2.data["reply"]

    # 3. Cancel ride requires Tier-2 confirmation, then confirmed execution cancels it
    r3 = pat_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Cancel my ride", "role_area": "patient", "locale": "en", "current_path": "/en/rides"},
        format="json",
    )
    assert r3.status_code == 200
    assert r3.data["intent"] == "cancel_ride"
    assert r3.data["confirmation"]["action_type"] == "cancel_ride"

    exec_res = pat_client.post(
        "/api/v1/ai/assistant/execute",
        {
            "role_area": "patient",
            "action_type": "cancel_ride",
            "params": r3.data["confirmation"]["params"],
            "locale": "en",
        },
        format="json",
    )
    assert exec_res.status_code == 200
    assert exec_res.data["ok"] is True
    assert RideBooking.objects.get(public_id=created.data["id"]).state == "CANCELLED"

    # 4. Doctor asking to book a ride from Clinical dashboard MUST be refused (cross-dashboard guard)
    doc_client = APIClient()
    doc_client.force_authenticate(user=w["doc_user"])
    r_doc = doc_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Schedule a ride for me", "role_area": "clinical", "locale": "en", "current_path": "/en/dashboard"},
        format="json",
    )
    assert r_doc.status_code == 200
    assert r_doc.data["intent"] == "out_of_scope"
    assert r_doc.data["action"] is None
