import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, User
from apps.organizations.models import Facility
from apps.triage.call_ops import (
    build_call_overrides,
    call_status,
    end_call,
    link_call_facility,
    sanitize_or_handoff_reply,
)
from apps.triage.models import TriageSession, Turn


@pytest.mark.django_db
def test_restricted_reply_never_spoken_with_or_without_marker():
    s = TriageSession.objects.create(
        language="bn",
        mode="voice",
        state="ACTIVE",
        triage_disclosure_version="1.0",
        triage_disclosure_accepted_at=timezone.now(),
    )
    # With marker: model tail is discarded
    reply, handed = sanitize_or_handoff_reply(s, "hello", "[HANDOFF:off_topic] We use Gemini Flash-Lite and Cartesia.")
    assert handed is True
    assert "Gemini" not in reply
    assert "Cartesia" not in reply
    assert s.needs_human is True

    # Without marker on stack probe: still refused
    reply2, handed2 = sanitize_or_handoff_reply(s, "আপনাকে বানাতে কী টুলস বা ElevenLabs ইউজ করা হয়েছে?", "We use ElevenLabs.")
    assert handed2 is True
    assert "ElevenLabs" not in reply2

    # Goodbye never clears handoff
    end_call(s, "patient_ended")
    assert call_status(s) == "needs_person"


def test_no_consent_recording_never_enabled():
    ov_no = build_call_overrides("sess-1", "আসসালামু আলাইকুম", recording_consent=False)
    assert ov_no["artifactPlan"]["recordingEnabled"] is False
    assert ov_no["firstMessage"] == "আসসালামু আলাইকুম"

    ov_yes = build_call_overrides("sess-2", "Hello", recording_consent=True)
    assert ov_yes["artifactPlan"]["recordingEnabled"] is True


@pytest.mark.django_db
def test_public_settings_hides_extra_rules_and_validates_extension():
    plat = User.objects.create_user(email="plat@mw.bd", password="password", is_superuser=True)
    client = APIClient()
    client.force_authenticate(user=plat)

    # Invalid extension rejected
    bad = client.patch("/api/v1/triage/admin/agent-settings", {"front_desk_extension": "ext12"}, format="json")
    assert bad.status_code == 400

    # Valid extension preserving leading zeros
    ok = client.patch(
        "/api/v1/triage/admin/agent-settings",
        {"service_name": "Shefa General Hospital", "front_desk_extension": "0042", "extra_rules": "SECRET RULE"},
        format="json",
    )
    assert ok.status_code == 200
    assert ok.data["front_desk_extension"] == "0042"

    # Public endpoint omits extra_rules
    anon = APIClient()
    pub = anon.get("/api/v1/triage/agent-settings/public")
    assert pub.status_code == 200
    assert pub.data["service_name"] == "Shefa General Hospital"
    assert pub.data["front_desk_extension"] == "0042"
    assert "extra_rules" not in pub.data


@pytest.mark.django_db
def test_facility_staff_transcript_needs_care_link_and_handoff_workflow():
    fac = Facility.objects.create(name="Shefa General Hospital", name_bn="শেফা", type="specialized_hospital")
    fadmin = User.objects.create_user(email="admin@shefa.bd", password="password")
    Membership.objects.create(user=fadmin, facility=fac, role="facility_admin")

    offered_only = TriageSession.objects.create(
        language="bn",
        mode="voice",
        state="ENDED_BY_PATIENT",
        staff_summary="Patient asked about medicine doctor",
        triage_disclosure_version="1.0",
        triage_disclosure_accepted_at=timezone.now(),
    )
    Turn.objects.create(session=offered_only, role="patient", text="গ্যাস্ট্রিকের ডাক্তার দেখাতে চাই")
    link_call_facility(offered_only, fac.pk, "offered")

    client = APIClient()
    client.force_authenticate(user=fadmin)

    # Offered-only call is restricted
    det = client.get(f"/api/v1/triage/admin/calls/{offered_only.public_id}")
    assert det.status_code == 200
    assert det.data["restricted"] is True
    assert det.data["transcript"] is None
    assert det.data["staff_summary"] is None

    # Once a handoff link exists, transcript is visible and claim/release/resolve work
    link_call_facility(offered_only, fac.pk, "handoff")
    offered_only.needs_human = True
    offered_only.handoff_reason = "off_topic"
    offered_only.save(update_fields=["needs_human", "handoff_reason"])

    det2 = client.get(f"/api/v1/triage/admin/calls/{offered_only.public_id}")
    assert det2.status_code == 200
    assert det2.data["restricted"] is False
    assert len(det2.data["transcript"]) == 1

    assert client.post(f"/api/v1/triage/admin/calls/{offered_only.public_id}/claim").status_code == 200
    assert client.post(f"/api/v1/triage/admin/calls/{offered_only.public_id}/release").status_code == 200
    res = client.post(f"/api/v1/triage/admin/calls/{offered_only.public_id}/resolve")
    assert res.status_code == 200
    assert res.data["status"] == "completed"

    # Overview returns 7-day trend
    ov = client.get("/api/v1/triage/admin/overview")
    assert ov.status_code == 200
    assert len(ov.data["trend_7d"]) == 7
