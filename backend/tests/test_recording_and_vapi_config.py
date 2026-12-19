import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, User
from apps.audit.models import AuditEvent
from apps.organizations.models import Facility
from apps.triage.call_ops import link_call_facility
from apps.triage.models import TriageSession
from apps.triage.providers.vapi import build_vapi_assistant_config


def test_vapi_assistant_config_defaults_recording_off():
    cfg = build_vapi_assistant_config(
        server_url="https://api.example.com/api/v1/triage/provider-events",
        webhook_secret="sec-123",
    )
    assert cfg["transcriber"]["model"] == "scribe_v2_live"
    assert cfg["voice"]["model"] == "sonic-3"
    assert cfg["monitorPlan"]["controlEnabled"] is True
    assert cfg["artifactPlan"]["recordingEnabled"] is False


@pytest.mark.django_db
def test_recording_range_playback_and_access_control(tmp_path, settings):
    settings.CALL_RECORDINGS_DIR = str(tmp_path)
    wav_bytes = b"RIFF" + b"\x00" * 40 + b"WAVEfmt " + b"\x01\x02\x03\x04" * 20
    (tmp_path / "call-1.wav").write_bytes(wav_bytes)

    fac = Facility.objects.create(name="Shefa", name_bn="শেফা", type="specialized_hospital")
    fadmin = User.objects.create_user(email="rec-admin@shefa.bd", password="password")
    Membership.objects.create(user=fadmin, facility=fac, role="facility_admin")

    session = TriageSession.objects.create(
        language="bn",
        mode="voice",
        state="ENDED_BY_PATIENT",
        recording_consent=True,
        recording_key="call-1.wav",
        recording_seconds=12,
        triage_disclosure_version="1.0",
        triage_disclosure_accepted_at=timezone.now(),
    )
    link_call_facility(session, fac.pk, "offered")

    client = APIClient()
    client.force_authenticate(user=fadmin)

    # Offered-only -> 403
    assert client.get(f"/api/v1/triage/admin/calls/{session.public_id}/recording").status_code == 403

    # Add care link -> 200 full + 206 partial + 416 out-of-range
    link_call_facility(session, fac.pk, "booked")
    full = client.get(f"/api/v1/triage/admin/calls/{session.public_id}/recording")
    assert full.status_code == 200
    assert full["Content-Type"] == "audio/wav"
    assert full["Accept-Ranges"] == "bytes"
    assert full["Cache-Control"] == "private, no-store"
    assert full.content == wav_bytes

    partial = client.get(
        f"/api/v1/triage/admin/calls/{session.public_id}/recording",
        HTTP_RANGE="bytes=0-15",
    )
    assert partial.status_code == 206
    assert partial["Content-Range"] == f"bytes 0-15/{len(wav_bytes)}"
    assert partial.content == wav_bytes[:16]

    oob = client.get(
        f"/api/v1/triage/admin/calls/{session.public_id}/recording",
        HTTP_RANGE=f"bytes={len(wav_bytes) + 10}-{len(wav_bytes) + 20}",
    )
    assert oob.status_code == 416

    assert AuditEvent.objects.filter(action="download", object_type="triage_session_recording").exists()

    # Revoking consent blocks playback
    session.recording_consent = False
    session.save(update_fields=["recording_consent"])
    assert client.get(f"/api/v1/triage/admin/calls/{session.public_id}/recording").status_code == 404
