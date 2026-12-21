import uuid
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import PatientAccount, User
from apps.audit.models import AuditEvent
from apps.identity.models import Patient


def _make_patient_client(phone: str, name: str):
    user = User.objects.create_user(username=phone, phone=phone, password="pw")
    patient = Patient.objects.create(given_name=name, phone=phone)
    PatientAccount.objects.create(user=user, patient=patient)
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user, patient


@pytest.mark.django_db
@pytest.mark.parametrize("goal,keyword,focus", [
    ("routine", "প্রথম ঘণ্টা", "Everyday routine"),
    ("sleep", "ঘুমিয়েছিলেন", "Sleep routine"),
    ("activity", "হাঁটা", "Daily activity"),
    ("nutrition", "খেয়েছেন", "Balanced meals"),
    ("hydration", "পানি", "Hydration"),
])
def test_topic_reaches_voice_and_followups(goal, keyword, focus, settings, monkeypatch):
    client, _, _ = _make_patient_client("01711000009", "Test")
    settings.VAPI_PUBLIC_KEY = "public"
    settings.VAPI_WELLNESS_ASSISTANT_ID = "wellness"
    profile = client.put("/api/v1/wellness/profile", {"opted_in": True, "primary_goal": goal}, format="json").data
    url = "/api/v1/wellness/audit"
    prompts = []

    def respond(messages, **kwargs):
        prompts.append(kwargs["system"])
        return '{"reply":"Thanks"}'

    monkeypatch.setattr("apps.wellness.views.generate_text", respond)
    assert keyword in profile["opening"]["bn"]
    for lang in ("bn", "en"):
        voice = client.post(url, {"voice": True, "language": lang}, format="json").data
        opening = profile["opening"][lang]
        assert voice["assistantOverrides"]["firstMessage"].endswith(opening)
        client.post(url, {"language": lang, "turns": [{"role": "user", "text": "8"}]}, format="json")
        assert opening in prompts[-1] and focus in prompts[-1]


@pytest.mark.django_db
def test_guided_audit_is_draft_only(monkeypatch, settings):
    client, _, _ = _make_patient_client("01711000008", "Test")
    url = "/api/v1/wellness/audit"
    turns = [{"role": "user", "text": "৭ ঘণ্টা ঘুমিয়েছি"}]
    data = {"language": "bn", "turns": turns}
    assert client.post(url, data, format="json").status_code == 403
    client.put("/api/v1/wellness/profile", {"opted_in": True}, format="json")
    settings.VAPI_PUBLIC_KEY = "test-public"
    settings.VAPI_WELLNESS_ASSISTANT_ID = ""
    settings.VAPI_ASSISTANT_ID = ""
    assert client.post(url, {"voice": True, "language": "bn"}, format="json").status_code == 503
    settings.VAPI_ASSISTANT_ID = "shared-speech"
    shared = client.post(url, {"voice": True, "language": "en"}, format="json").data
    assert shared["assistantId"] == "shared-speech"
    overrides = shared["assistantOverrides"]
    assert overrides["serverMessages"] == []
    assert "transcript" in overrides["clientMessages"]
    assert "wellness" in overrides["firstMessage"]
    settings.VAPI_WELLNESS_ASSISTANT_ID = "test-wellness"
    voice = client.post(url, {"voice": True, "language": "bn"}, format="json").data
    assert voice["assistantId"] == "test-wellness"
    assert voice["assistantOverrides"]["artifactPlan"]["recordingEnabled"] is False
    calls = []
    def respond(messages, **kwargs):
        calls.append(messages)
        return '{"reply":"কেমন লাগছে?", "sleep":420}'
    monkeypatch.setattr("apps.wellness.views.generate_text", respond)
    response = client.post(url, data, format="json").data
    assert response["draft"] == {"sleep": 420}
    turns.extend([{"role": "model", "text": response["reply"]}, {"role": "user", "text": "ভালো"}])
    client.post(url, data, format="json")
    assert calls[-1] == turns
    turns.append({"role": "user", "text": "rice and chest pain"})
    assert client.post(url, data, format="json").data["emergency"]
    assert len(calls) == 2
    monkeypatch.setattr("apps.wellness.views.generate_text",
                        lambda *a, **kw: '{"reply":"How did you feel?", "sleep":"unknown"}')
    assert client.post(url, {"language": "en", "turns": turns[:1]}, format="json").data == {
        "reply": "How did you feel?", "draft": {},
    }
    monkeypatch.setattr("apps.wellness.views.generate_text", lambda *a, **kw: "not JSON")
    assert client.post(url, {"language": "en", "turns": turns[:1]}, format="json").status_code == 503
    assert not client.get("/api/v1/wellness/check-ins").data["results"]
    assert not client.get("/api/v1/wellness/meals").data["results"]


@pytest.mark.django_db
def test_wellness_isolation_and_opt_in_gate():
    c1, _, p1 = _make_patient_client("01711000001", "Amina")
    c2, _, p2 = _make_patient_client("01711000002", "Rafiq")

    staff = User.objects.create_user(username="doc1", email="doc1@example.com", password="pw")
    staff_client = APIClient()
    staff_client.force_authenticate(user=staff)

    # Staff without patient account cannot access wellness endpoints
    assert staff_client.get("/api/v1/wellness/profile").status_code == 403
    assert staff_client.get("/api/v1/wellness/check-ins").status_code == 403

    # Cannot create check-in before opting in
    res = c1.post("/api/v1/wellness/check-ins", {"sleep_minutes": 420}, format="json")
    assert res.status_code == 403

    # Opt in and ignore any spoofed patient_id in payload
    prof = c1.put(
        "/api/v1/wellness/profile",
        {"opted_in": True, "primary_goal": "sleep", "patient_id": str(p2.public_id)},
        format="json",
    )
    assert prof.status_code == 200
    assert prof.data["opted_in"] is True
    assert prof.data["primary_goal"] == "sleep"

    # Create check-in with explicit 0 activity and null sleep (distinguish missing from zero)
    created = c1.post(
        "/api/v1/wellness/check-ins",
        {"sleep_minutes": None, "activity_minutes": 0, "note": "Private routine note"},
        format="json",
    )
    assert created.status_code == 201
    assert created.data["sleep_minutes"] is None
    assert created.data["activity_minutes"] == 0
    checkin_id = created.data["id"]

    # Another patient cannot view, edit, or delete p1's check-in
    assert c2.get(f"/api/v1/wellness/check-ins/{checkin_id}").status_code == 404
    assert c2.patch(
        f"/api/v1/wellness/check-ins/{checkin_id}",
        {"sleep_minutes": 300, "expected_version": 1},
        format="json",
    ).status_code == 404
    assert c2.delete(f"/api/v1/wellness/check-ins/{checkin_id}").status_code == 404

    # Audit log must not leak personal note content
    events = AuditEvent.objects.filter(object_id=str(checkin_id))
    assert events.exists()
    assert all("Private routine note" not in (e.reason or "") for e in events)


@pytest.mark.django_db
def test_wellness_validation_idempotency_concurrency_and_removal():
    client, _, _ = _make_patient_client("01711000003", "Nadia")
    assert client.put("/api/v1/wellness/profile", {"opted_in": True, "primary_goal": "activity"}, format="json").status_code == 200

    # Range & future date validation
    future = (timezone.localdate() + timedelta(days=5)).isoformat()
    assert client.post("/api/v1/wellness/check-ins", {"observed_date": future}, format="json").status_code == 400
    assert client.post("/api/v1/wellness/check-ins", {"sleep_minutes": 2000}, format="json").status_code == 400

    # Idempotent double save
    idem_key = str(uuid.uuid4())
    payload = {"sleep_minutes": 450, "activity_minutes": 30}
    r1 = client.post("/api/v1/wellness/check-ins", payload, format="json", HTTP_IDEMPOTENCY_KEY=idem_key)
    r2 = client.post("/api/v1/wellness/check-ins", payload, format="json", HTTP_IDEMPOTENCY_KEY=idem_key)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r2.headers.get("X-Idempotent-Replay") == "true"
    assert r1.data["id"] == r2.data["id"]

    checkin_id = r1.data["id"]
    version = r1.data["version"]

    # Stale tab conflict on PATCH
    stale = client.patch(
        f"/api/v1/wellness/check-ins/{checkin_id}",
        {"sleep_minutes": 480, "expected_version": version + 99},
        format="json",
    )
    assert stale.status_code == 409

    # Valid correction
    updated = client.patch(
        f"/api/v1/wellness/check-ins/{checkin_id}",
        {"sleep_minutes": 480, "expected_version": version},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.data["sleep_minutes"] == 480
    assert updated.data["version"] == version + 1

    # Withdraw profile removes active check-ins and blocks new writes
    assert client.delete("/api/v1/wellness/profile").status_code == 200
    listed = client.get("/api/v1/wellness/check-ins")
    assert listed.status_code == 200
    assert listed.data["results"] == []
    assert listed.data["profile"]["opted_in"] is False
    assert client.post("/api/v1/wellness/check-ins", {"sleep_minutes": 400}, format="json").status_code == 403


@pytest.mark.django_db
def test_weekly_summary_and_meal_diary():
    c1, _, _ = _make_patient_client("01711000004", "Tariq")
    c2, _, _ = _make_patient_client("01711000005", "Sadia")

    # Empty week summary
    empty = c1.get("/api/v1/wellness/weekly-summary")
    assert empty.status_code == 200
    assert empty.data["days_logged"] == 0
    assert empty.data["missing_days"] == 7
    assert empty.data["avg_sleep_minutes"] is None

    # Opt in and log two days + two Bangladeshi meals
    assert c1.put("/api/v1/wellness/profile", {"opted_in": True, "primary_goal": "nutrition"}, format="json").status_code == 200
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    assert c1.post("/api/v1/wellness/check-ins", {"observed_date": today.isoformat(), "sleep_minutes": 420, "activity_minutes": 30}, format="json").status_code == 201
    assert c1.post("/api/v1/wellness/check-ins", {"observed_date": yesterday.isoformat(), "sleep_minutes": None, "activity_minutes": 0}, format="json").status_code == 201

    m1 = c1.post(
        "/api/v1/wellness/meals",
        {"meal_type": "breakfast", "description": "২টা পরোটা ও ডিম", "portion_note": "home cooked", "portion_certainty": "confirmed"},
        format="json",
    )
    m2 = c1.post(
        "/api/v1/wellness/meals",
        {"meal_type": "lunch", "description": "1 plate bhaat, dal, rui fish", "portion_certainty": "uncertain"},
        format="json",
    )
    assert m1.status_code == 201
    assert m2.status_code == 201

    # Another patient cannot edit or delete m1
    assert c2.patch(f"/api/v1/wellness/meals/{m1.data['id']}", {"portion_certainty": "uncertain", "expected_version": 1}, format="json").status_code == 404
    assert c2.delete(f"/api/v1/wellness/meals/{m1.data['id']}").status_code == 404

    summary = c1.get("/api/v1/wellness/weekly-summary")
    assert summary.status_code == 200
    assert summary.data["days_logged"] == 2
    assert summary.data["missing_days"] == 5
    assert summary.data["avg_sleep_minutes"] == 420
    assert summary.data["sleep_days_reported"] == 1
    assert summary.data["total_activity_minutes"] == 30
    assert summary.data["activity_days_reported"] == 2
    assert summary.data["meal_entries_count"] == 2
    assert summary.data["uncertain_portions_count"] == 1

    # Profile withdrawal also removes active meal entries
    assert c1.delete("/api/v1/wellness/profile").status_code == 200
    assert c1.get("/api/v1/wellness/meals").data["results"] == []


@pytest.mark.django_db
def test_assistant_meal_draft_respects_emergency_and_confirmation():
    from apps.ai.assistant import execute_confirmed_action, process_assistant_command
    from apps.wellness.models import MealEntry

    client, user, patient = _make_patient_client("01711000006", "Karim")

    # Mixed meal + emergency symptom must trigger emergency alert, never meal draft
    urgent = process_assistant_command(
        user=user,
        text="I ate paratha for breakfast and now I have severe chest pain",
        role_area="patient",
        locale="en",
        current_path="/en/home",
    )
    assert urgent["intent"] == "emergency_alert"
    assert MealEntry.objects.filter(patient=patient).count() == 0

    # Meal request returns a confirmation draft without writing to DB
    draft = process_assistant_command(
        user=user,
        text="Log meal: দুপুরে ১ প্লেট ভাত ও ডাল খেয়েছি",
        role_area="patient",
        locale="bn",
        current_path="/bn/home",
    )
    assert draft["intent"] == "log_meal_draft"
    assert draft["confirmation"]["action_type"] == "log_wellness_meal"
    assert MealEntry.objects.filter(patient=patient).count() == 0

    # Opt in and execute confirmed action
    assert client.put("/api/v1/wellness/profile", {"opted_in": True}, format="json").status_code == 200
    confirmed = execute_confirmed_action(
        user=user,
        request=type("Req", (), {"request_id": "test-req"})(),
        role_area="patient",
        action_type="log_wellness_meal",
        params=draft["confirmation"]["params"],
        locale="bn",
    )
    assert confirmed["ok"] is True
    assert MealEntry.objects.filter(patient=patient, deleted_at__isnull=True).count() == 1


@pytest.mark.django_db
def test_consented_wellness_share_revocation_and_professional_plan():
    from apps.organizations.models import Practitioner

    p_client, _, patient = _make_patient_client("01711000007", "Mina")
    assert p_client.put("/api/v1/wellness/profile", {"opted_in": True, "primary_goal": "nutrition"}, format="json").status_code == 200
    assert p_client.post("/api/v1/wellness/check-ins", {"sleep_minutes": 430, "activity_minutes": 25}, format="json").status_code == 201
    assert p_client.post("/api/v1/wellness/meals", {"description": "1 plate bhaat, dal"}, format="json").status_code == 201

    u_doc_a = User.objects.create_user(username="diet_a", email="dieta@example.com", password="pw")
    doc_a = Practitioner.objects.create(user=u_doc_a, name="Anika Jahin", registration_number="NUT-1001")
    c_doc_a = APIClient()
    c_doc_a.force_authenticate(user=u_doc_a)

    u_doc_b = User.objects.create_user(username="diet_b", email="dietb@example.com", password="pw")
    Practitioner.objects.create(user=u_doc_b, name="Other Clinician", registration_number="NUT-1002")
    c_doc_b = APIClient()
    c_doc_b.force_authenticate(user=u_doc_b)

    # Grant summary-only share to doc_a (meals excluded)
    share = p_client.post(
        "/api/v1/wellness/shares",
        {"practitioner_id": str(doc_a.public_id), "include_summary": True, "include_meals": False},
        format="json",
    )
    assert share.status_code == 201
    share_id = share.data["id"]

    # Wrong recipient gets 403
    assert c_doc_b.get(f"/api/v1/wellness/shares/{share_id}/preview").status_code == 403

    # Named practitioner sees summary only, meals is None
    preview = c_doc_a.get(f"/api/v1/wellness/shares/{share_id}/preview")
    assert preview.status_code == 200
    assert preview.data["summary"]["days_logged"] == 1
    assert preview.data["meals"] is None

    # Named practitioner can publish a professional-authored plan
    plan = c_doc_a.post(
        "/api/v1/wellness/plans",
        {
            "patient_id": str(patient.public_id),
            "title": "Balanced routine plan",
            "guidance": "Aim for regular meal timing and 20 minutes of walking.",
        },
        format="json",
    )
    assert plan.status_code == 201
    assert plan.data["author_name"] == "Anika Jahin"

    # Patient can read their published plan
    p_plans = p_client.get("/api/v1/wellness/plans")
    assert p_plans.status_code == 200
    assert len(p_plans.data["results"]) == 1

    # Patient revokes share -> doc_a immediately loses preview and plan-publish access
    assert p_client.post(f"/api/v1/wellness/shares/{share_id}/revoke").status_code == 200
    assert c_doc_a.get(f"/api/v1/wellness/shares/{share_id}/preview").status_code == 403
    assert c_doc_a.post(
        "/api/v1/wellness/plans",
        {"patient_id": str(patient.public_id), "title": "After revoke", "guidance": "Should fail"},
        format="json",
    ).status_code == 403
