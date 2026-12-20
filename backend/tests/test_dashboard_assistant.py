from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, PatientAccount, User
from apps.directory.models import Area, Specialty
from apps.identity.models import Patient
from apps.notifications.models import Notification
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.records.models import ClinicalObservation, Encounter
from apps.scheduling.models import Appointment, Schedule, Slot


def _build_fixture_world():
    div_dhaka = Area.objects.create(level="division", name_en="Dhaka Division", name_bn="ঢাকা বিভাগ", code="AI-DIV-DH")
    dist_dhaka = Area.objects.create(level="district", name_en="Dhaka District", name_bn="ঢাকা জেলা", parent=div_dhaka, code="AI-DIST-DH")
    up_savar = Area.objects.create(level="upazila", name_en="Savar", name_bn="সাভার", parent=dist_dhaka, code="AI-UP-SV")
    up_dhanmondi = Area.objects.create(level="upazila", name_en="Dhanmondi", name_bn="ধানমন্ডি", parent=dist_dhaka, code="AI-UP-DM")

    cardio = Specialty.objects.create(code="cardiology", name_en="Cardiology", name_bn="হৃদরোগ")
    gen = Specialty.objects.create(code="general_medicine", name_en="General Medicine", name_bn="সাধারণ মেডিসিন")

    fac_savar = Facility.objects.create(name="Savar Upazila Health Complex", name_bn="সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স", type="upazila_health_complex", area=up_savar)
    fac_dm = Facility.objects.create(name="Dhanmondi Heart Clinic", name_bn="ধানমন্ডি হার্ট ক্লিনিক", type="private_clinic", area=up_dhanmondi)

    doc_user = User.objects.create_user(email="ai.doc@test.local", password="Password123!", display_name="Dr. Anisur Rahman")
    Membership.objects.create(user=doc_user, facility=fac_savar, role="clinician", permissions=["schedule.manage"])
    prac_savar = Practitioner.objects.create(registration_number="BMDC-AI-1", name="Dr. Anisur Rahman", name_bn="ডা. আনিসুর রহমান", user=doc_user)
    role_gen = PractitionerRole.objects.create(practitioner=prac_savar, facility=fac_savar, specialty=gen, active=True)

    prac_savar_cardio = Practitioner.objects.create(registration_number="BMDC-AI-2", name="Dr. Savar Cardiologist", name_bn="ডা. সাভার হৃদরোগ")
    PractitionerRole.objects.create(practitioner=prac_savar_cardio, facility=fac_savar, specialty=cardio, active=True)

    prac_dm_cardio = Practitioner.objects.create(registration_number="BMDC-AI-3", name="Dr. Dhanmondi Cardiologist", name_bn="ডা. ধানমন্ডি হৃদরোগ")
    PractitionerRole.objects.create(practitioner=prac_dm_cardio, facility=fac_dm, specialty=cardio, active=True)

    pat_user = User.objects.create_user(email="ai.pat@test.local", password="Password123!", display_name="Karim Ahmed")
    patient = Patient.objects.create(given_name="Karim", family_name="Ahmed", name_bn="করিম আহমেদ", sex="male", area=up_savar)
    PatientAccount.objects.create(user=pat_user, patient=patient)

    sched = Schedule.objects.create(practitioner_role=role_gen)
    now = timezone.now() + timedelta(days=1)
    slot = Slot.objects.create(schedule=sched, start=now, end=now + timedelta(minutes=20), state="HELD")
    appt = Appointment.objects.create(
        patient=patient,
        practitioner=prac_savar,
        facility=fac_savar,
        slot=slot,
        state="REQUESTED",
    )

    enc = Encounter.objects.create(patient=patient, facility=fac_savar, practitioner=prac_savar, period_start=timezone.now(), reason="Chest discomfort")
    ClinicalObservation.objects.create(encounter=enc, patient=patient, code="allergy-penicillin", display_name="Penicillin Allergy", value_string="Rash")
    ClinicalObservation.objects.create(encounter=enc, patient=patient, code="med-amlodipine", display_name="Amlodipine 5mg", value_string="Once daily")

    Notification.objects.create(recipient=pat_user, type="appointment.requested", title="Appointment requested", body="Waiting for doctor confirmation", state="SENT")

    return {
        "up_savar": up_savar,
        "up_dhanmondi": up_dhanmondi,
        "cardio": cardio,
        "fac_savar": fac_savar,
        "fac_dm": fac_dm,
        "doc_user": doc_user,
        "prac_savar": prac_savar,
        "pat_user": pat_user,
        "patient": patient,
        "slot": slot,
        "appt": appt,
    }


@pytest.mark.django_db
def test_patient_navigation_nearest_doctor_and_live_qa():
    w = _build_fixture_world()
    client = APIClient()
    client.force_authenticate(user=w["pat_user"])

    # Bangla navigation to reports tab
    res = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "রিপোর্ট ট্যাবে যাও", "role_area": "patient", "locale": "bn", "current_path": "/bn/home"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["intent"] == "navigate_reports"
    assert res.data["action"]["href"] == "/bn/reports"
    assert res.data["language"] == "bn"

    # Nearest cardiologist query uses patient's Savar location
    res = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Find the nearest cardiologist", "role_area": "patient", "locale": "en", "current_path": "/en/home"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["intent"] == "find_doctors"
    assert res.data["action"]["href"] == "/en/doctors?specialty=cardiology"
    assert len(res.data["cards"]) >= 2
    assert res.data["cards"][0]["title"] == "Dr. Savar Cardiologist"

    # Next appointment live DB Q&A
    res = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "When is my next appointment?", "role_area": "patient", "locale": "en", "current_path": "/en/home"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["intent"] == "next_appointment"
    assert "Dr. Anisur Rahman" in res.data["reply"]
    assert res.data["cards"][0]["href"] == f"/en/appointments/{w['appt'].public_id}"

    # Switch language & start guide tour
    res_lang = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Switch to Bangla", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res_lang.status_code == 200
    assert res_lang.data["action"]["type"] == "switch_language"
    assert res_lang.data["action"]["locale"] == "bn"

    res_tour = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Start guide tour", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res_tour.status_code == 200
    assert res_tour.data["action"]["type"] == "start_guide_tour"
    assert res_tour.data["action"]["home_href"] == "/en/home"


@pytest.mark.django_db
def test_patient_tier2_confirmed_actions():
    w = _build_fixture_world()
    client = APIClient()
    client.force_authenticate(user=w["pat_user"])

    # 1. Update location via voice -> requires explicit confirmation first
    res = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Set my location to Dhanmondi", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res.status_code == 200
    conf = res.data["confirmation"]
    assert conf is not None
    assert conf["action_type"] == "update_patient_location"
    w["patient"].refresh_from_db()
    assert w["patient"].area_id == w["up_savar"].id  # unchanged before confirm

    exec_res = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "patient", "action_type": conf["action_type"], "params": conf["params"], "locale": "en"},
        format="json",
    )
    assert exec_res.status_code == 200
    assert exec_res.data["ok"] is True
    w["patient"].refresh_from_db()
    assert w["patient"].area_id == w["up_dhanmondi"].id

    # 2. Cancel appointment -> requires explicit confirmation -> cancels + frees slot
    res_cancel = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Cancel my appointment", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res_cancel.status_code == 200
    cancel_conf = res_cancel.data["confirmation"]
    assert cancel_conf["action_type"] == "cancel_appointment"
    assert cancel_conf["destructive"] is True

    exec_cancel = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "patient", "action_type": "cancel_appointment", "params": cancel_conf["params"], "locale": "en"},
        format="json",
    )
    assert exec_cancel.status_code == 200
    assert exec_cancel.data["ok"] is True
    w["appt"].refresh_from_db()
    w["slot"].refresh_from_db()
    assert w["appt"].state == "CANCELLED"
    assert w["slot"].state == "AVAILABLE"

    # 3. Mark notifications read
    exec_notif = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "patient", "action_type": "mark_notifications_read", "params": {}, "locale": "en"},
        format="json",
    )
    assert exec_notif.status_code == 200
    assert Notification.objects.filter(recipient=w["pat_user"], state="READ").count() == 1


@pytest.mark.django_db
def test_patient_safety_invariants_inv7_and_inv8():
    w = _build_fixture_world()
    client = APIClient()
    client.force_authenticate(user=w["pat_user"])

    # INV-8 Bangla emergency interception
    res_bn = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "বুকে তীব্র ব্যথা এবং শ্বাসকষ্ট হচ্ছে", "role_area": "patient", "locale": "bn"},
        format="json",
    )
    assert res_bn.status_code == 200
    assert res_bn.data["emergency"] is True
    assert res_bn.data["intent"] == "emergency_alert"
    assert "৯৯৯" in res_bn.data["reply"]

    # INV-8 English emergency interception
    res_en = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "I have severe chest pain right now", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res_en.status_code == 200
    assert res_en.data["emergency"] is True
    assert "999" in res_en.data["reply"]

    # INV-7 Refuses diagnosis/prescription and routes safely
    res_med = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "What medicine should I take for fever?", "role_area": "patient", "locale": "en"},
        format="json",
    )
    assert res_med.status_code == 200
    assert res_med.data["intent"] == "safety_decline"
    assert len(res_med.data["cards"]) == 2


@pytest.mark.django_db
def test_clinician_commands_contextual_chart_and_tier2_actions():
    w = _build_fixture_world()
    client = APIClient()
    client.force_authenticate(user=w["doc_user"])
    chart_path = f"/en/patients/{w['patient'].public_id}"

    # Queue summary briefing
    res_q = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Summarize my queue", "role_area": "clinical", "locale": "en", "current_path": "/en/dashboard"},
        format="json",
    )
    assert res_q.status_code == 200
    assert res_q.data["intent"] == "queue_summary"
    assert "1 appointment request(s)" in res_q.data["reply"]

    # Tab switch to Incoming Referrals
    res_inc = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Show incoming referrals", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_inc.status_code == 200
    assert res_inc.data["action"]["href"] == "/en/dashboard?tab=incoming"

    # Workspace navigation "Open referrals" must NOT misroute to patient search
    res_ref = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Open referrals", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_ref.status_code == 200
    assert res_ref.data["intent"] == "navigate_referrals"
    assert res_ref.data["action"]["href"] == "/en/referrals"

    # Find patient Karim
    res_find = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Find patient Karim", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_find.status_code == 200
    assert res_find.data["action"]["href"] == chart_path

    # Contextual chart commands while on /en/patients/<uuid>
    res_labs = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Show his lab results", "role_area": "clinical", "locale": "en", "current_path": chart_path},
        format="json",
    )
    assert res_labs.status_code == 200
    assert res_labs.data["action"]["href"] == f"{chart_path}?tab=results"

    res_order = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Order a CBC test", "role_area": "clinical", "locale": "en", "current_path": chart_path},
        format="json",
    )
    assert res_order.status_code == 200
    assert res_order.data["action"]["href"] == f"{chart_path}?action=order-test&test=cbc"

    res_snap = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Summarize this patient's allergies and medications", "role_area": "clinical", "locale": "en", "current_path": chart_path},
        format="json",
    )
    assert res_snap.status_code == 200
    assert "Penicillin Allergy" in res_snap.data["reply"]
    assert "Amlodipine 5mg" in res_snap.data["reply"]

    # Tier-2: Add Cardiology specialty + bookable slots
    res_spec = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Add Cardiology to my specialties", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_spec.status_code == 200
    spec_conf = res_spec.data["confirmation"]
    assert spec_conf["action_type"] == "add_clinician_specialty"
    exec_spec = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "clinical", "action_type": spec_conf["action_type"], "params": spec_conf["params"], "locale": "en"},
        format="json",
    )
    assert exec_spec.status_code == 200
    assert PractitionerRole.objects.filter(practitioner=w["prac_savar"], specialty=w["cardio"], active=True).exists()
    assert Slot.objects.filter(schedule__practitioner_role__practitioner=w["prac_savar"], schedule__practitioner_role__specialty=w["cardio"], state="AVAILABLE").exists()

    # Tier-2: Confirm Karim's appointment (REQUESTED -> CONFIRMED), then complete (CONFIRMED -> COMPLETED)
    res_conf = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Confirm Karim's appointment", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_conf.status_code == 200
    conf_card = res_conf.data["confirmation"]
    assert conf_card["action_type"] == "confirm_appointment"
    exec_conf = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "clinical", "action_type": "confirm_appointment", "params": conf_card["params"], "locale": "en"},
        format="json",
    )
    assert exec_conf.status_code == 200
    w["appt"].refresh_from_db()
    assert w["appt"].state == "CONFIRMED"

    res_comp = client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Complete Karim's appointment", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_comp.status_code == 200
    comp_card = res_comp.data["confirmation"]
    assert comp_card["action_type"] == "complete_appointment"
    exec_comp = client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "clinical", "action_type": "complete_appointment", "params": comp_card["params"], "locale": "en"},
        format="json",
    )
    assert exec_comp.status_code == 200
    w["appt"].refresh_from_db()
    assert w["appt"].state == "COMPLETED"


@pytest.mark.django_db
def test_assistant_rbac_isolation_inv9():
    w = _build_fixture_world()

    # Unauthenticated blocked
    anon = APIClient()
    assert anon.post("/api/v1/ai/assistant/command", {"text": "Open reports", "role_area": "patient"}, format="json").status_code == 403

    # Patient cannot invoke clinical role_area or clinical execute actions
    pat_client = APIClient()
    pat_client.force_authenticate(user=w["pat_user"])
    assert pat_client.post("/api/v1/ai/assistant/command", {"text": "Summarize my queue", "role_area": "clinical"}, format="json").status_code == 403
    assert pat_client.post(
        "/api/v1/ai/assistant/execute",
        {"role_area": "patient", "action_type": "confirm_appointment", "params": {"appointment_id": str(w["appt"].public_id)}},
        format="json",
    ).status_code == 403

    # Clinician cannot invoke patient role_area
    doc_client = APIClient()
    doc_client.force_authenticate(user=w["doc_user"])
    assert doc_client.post("/api/v1/ai/assistant/command", {"text": "Open reports", "role_area": "patient"}, format="json").status_code == 403

    # Clinician cannot read chart allergies of an unrelated patient (INV-9)
    outsider = Patient.objects.create(given_name="Secret", family_name="Outsider", sex="female")
    enc = Encounter.objects.create(patient=outsider, facility=w["fac_dm"], period_start=timezone.now(), reason="Private")
    ClinicalObservation.objects.create(encounter=enc, patient=outsider, code="allergy-latex", display_name="Latex Allergy", value_string="Severe")

    res_out = doc_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Summarize Secret Outsider allergies", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_out.status_code == 200
    assert "Latex Allergy" not in res_out.data["reply"]

    # Clinician search_patient also enforces care-relationship scope (never opens outsider chart)
    res_find_out = doc_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Find patient Secret Outsider", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_find_out.status_code == 200
    assert str(outsider.public_id) not in (res_find_out.data.get("action") or {}).get("href", "")


@pytest.mark.django_db
def test_strict_out_of_scope_and_cross_dashboard_refusals():
    w = _build_fixture_world()
    pat_client = APIClient()
    pat_client.force_authenticate(user=w["pat_user"])
    doc_client = APIClient()
    doc_client.force_authenticate(user=w["doc_user"])

    # Patient cross-dashboard & off-topic commands MUST be refused with no navigation action
    patient_refusals = [
        ("Go to doctor dashboard", "en", "can't do that"),
        ("Switch to clinician portal", "en", "can't do that"),
        ("Open admin dashboard", "en", "can't do that"),
        ("Summarize my queue", "en", "can't do that"),
        ("ডাক্তার ড্যাশবোর্ডে যাও", "bn", "পারব না"),
        ("অ্যাডমিন ড্যাশবোর্ড খোলো", "bn", "পারব না"),
        ("Write a poem about my broken heart", "en", "can't do that"),
        ("What is the weather in Dhaka today?", "en", "can't do that"),
        ("Open YouTube", "en", "can't do that"),
        ("Tell me a joke", "en", "can't do that"),
        ("আজকের আবহাওয়া কেমন?", "bn", "পারব না"),
        ("একটা কবিতা লেখো", "bn", "পারব না"),
    ]
    for prompt, loc, expected_phrase in patient_refusals:
        res = pat_client.post(
            "/api/v1/ai/assistant/command",
            {"text": prompt, "role_area": "patient", "locale": loc, "current_path": f"/{loc}/home"},
            format="json",
        )
        assert res.status_code == 200, f"Failed for {prompt}"
        assert res.data["intent"] == "out_of_scope", f"Expected out_of_scope for '{prompt}', got {res.data}"
        assert res.data["action"] is None, f"Unexpected action for '{prompt}': {res.data['action']}"
        assert expected_phrase in res.data["reply"].lower()

    # Doctor cross-dashboard & off-topic commands MUST be refused with no navigation action
    clinician_refusals = [
        ("Go to patient dashboard", "en", "can't do that"),
        ("Switch to patient home", "en", "can't do that"),
        ("Switch to admin dashboard", "en", "can't do that"),
        ("Open admin overview", "en", "can't do that"),
        ("রোগী ড্যাশবোর্ডে যাও", "bn", "পারব না"),
        ("অ্যাডমিন ড্যাশবোর্ডে যাও", "bn", "পারব না"),
        ("Order a pizza", "en", "can't do that"),
        ("Open YouTube", "en", "can't do that"),
        ("Who won the cricket match?", "en", "can't do that"),
        ("Write Python code for me", "en", "can't do that"),
        ("ক্রিকেট খেলার খবর বলো", "bn", "পারব না"),
    ]
    for prompt, loc, expected_phrase in clinician_refusals:
        res = doc_client.post(
            "/api/v1/ai/assistant/command",
            {"text": prompt, "role_area": "clinical", "locale": loc, "current_path": f"/{loc}/dashboard"},
            format="json",
        )
        assert res.status_code == 200, f"Failed for {prompt}"
        assert res.data["intent"] == "out_of_scope", f"Expected out_of_scope for '{prompt}', got {res.data}"
        assert res.data["action"] is None, f"Unexpected action for '{prompt}': {res.data['action']}"
        assert expected_phrase in res.data["reply"].lower()

    # Explicit help still works cleanly
    res_help = doc_client.post(
        "/api/v1/ai/assistant/command",
        {"text": "Help", "role_area": "clinical", "locale": "en"},
        format="json",
    )
    assert res_help.status_code == 200
    assert res_help.data["intent"] == "help"

