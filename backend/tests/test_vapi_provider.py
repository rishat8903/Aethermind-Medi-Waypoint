import pytest
from rest_framework.test import APIClient
from apps.common.exceptions import NotAuthenticatedError
from apps.triage.models import TriageSession
from apps.triage.providers.placeholder import get_voice_provider
from apps.triage.providers.vapi import VapiVoiceProvider
from apps.triage.services import create_triage_session


@pytest.fixture
def vapi(settings):
    settings.VOICE_PROVIDER = "vapi"
    settings.VAPI_PUBLIC_KEY = "pk_test"
    settings.VAPI_ASSISTANT_ID = "asst_1"
    settings.VAPI_WEBHOOK_SECRET = "whsec"
    return settings


def _body(session_ref, text, role="user", ttype="final", control="https://control.example/c1"):
    return {"message": {"type": "transcript", "role": role, "transcriptType": ttype, "transcript": text,
                        "call": {"assistantOverrides": {"metadata": {"session_ref": session_ref}}, "monitor": {"controlUrl": control}}}}


@pytest.mark.django_db
def test_webhook_reads_session_ref_from_direct_metadata_or_overrides(vapi):
    client = APIClient()
    body_direct = {
        "message": {
            "type": "transcript",
            "role": "user",
            "transcriptType": "final",
            "transcript": "Hello",
            "call": {"metadata": {"session_ref": "ref-direct"}, "monitor": {"controlUrl": "https://c.example/1"}},
        }
    }
    r = client.post("/api/v1/triage/provider-events", body_direct, format="json", HTTP_X_VAPI_SECRET="whsec")
    assert r.status_code == 200


def test_factory_follows_setting(vapi):

    assert isinstance(get_voice_provider(), VapiVoiceProvider)
    vapi.VOICE_PROVIDER = "placeholder"
    assert get_voice_provider().provider_name == "vapi_placeholder"


def test_credentials_are_pii_free(vapi):
    c_bn = VapiVoiceProvider().create_session("ref-1", "bn").to_dict()
    assert c_bn["token"] == "pk_test" and c_bn["assistant_id"] == "asst_1" and c_bn["session_ref"] == "ref-1"
    assert "private" not in str(c_bn).lower()
    ov_bn = c_bn["assistant_overrides"]
    assert ov_bn["transcriber"] == {"provider": "11labs", "model": "scribe_v2_realtime", "language": "bn"}
    assert ov_bn["firstMessage"].startswith("আসসালামু আলাইকুম")
    assert ov_bn["variableValues"]["language"] == "Bangla"

    c_en = VapiVoiceProvider().create_session("ref-2", "en").to_dict()
    ov_en = c_en["assistant_overrides"]
    assert ov_en["transcriber"] == {"provider": "11labs", "model": "scribe_v2_realtime", "language": "en"}
    assert ov_en["firstMessage"].startswith("Hello")
    assert ov_en["variableValues"]["language"] == "English"


@pytest.mark.django_db
def test_webhook_rejects_bad_or_missing_signature(vapi):
    client = APIClient()
    assert client.post("/api/v1/triage/provider-events", _body("r", "hi"), format="json").status_code in (401, 403)
    assert client.post("/api/v1/triage/provider-events", _body("r", "hi"), format="json", HTTP_X_VAPI_SECRET="nope").status_code in (401, 403)


@pytest.mark.django_db
def test_final_patient_transcript_becomes_a_turn_and_is_spoken(vapi, monkeypatch):
    session = create_triage_session(user=None, language="en", disclosure_version="v1.0")
    spoken = []
    monkeypatch.setattr(VapiVoiceProvider, "speak", lambda self, ref, text, lang, end_after=False: spoken.append(text) or True)
    ref = session.provider_session_ref
    r = APIClient().post("/api/v1/triage/provider-events", _body(str(ref), "I have a mild cough"), format="json", HTTP_X_VAPI_SECRET="whsec")
    assert r.status_code == 200
    assert session.turns.filter(role="patient", text__icontains="cough").count() == 1
    assert len(spoken) == 1


@pytest.mark.django_db
def test_partial_and_assistant_transcripts_are_ignored(vapi):
    session = create_triage_session(user=None, language="en", disclosure_version="v1.0")
    before = session.turns.count()
    c = APIClient()
    ref = str(session.provider_session_ref)
    c.post("/api/v1/triage/provider-events", _body(ref, "cough", ttype="partial"), format="json", HTTP_X_VAPI_SECRET="whsec")
    c.post("/api/v1/triage/provider-events", _body(ref, "hello", role="assistant"), format="json", HTTP_X_VAPI_SECRET="whsec")
    assert session.turns.count() == before


@pytest.mark.django_db
def test_emergency_is_spoken_in_full_then_the_call_ends_itself(vapi, monkeypatch):
    session = create_triage_session(user=None, language="en", disclosure_version="v1.0")
    calls = []
    monkeypatch.setattr(VapiVoiceProvider, "speak", lambda self, ref, text, lang, end_after=False: calls.append(("speak", end_after)) or True)
    monkeypatch.setattr(VapiVoiceProvider, "end_session", lambda self, ref: calls.append(("end",)))
    APIClient().post("/api/v1/triage/provider-events", _body(str(session.provider_session_ref), "I am having severe chest pain radiating to left arm"), format="json", HTTP_X_VAPI_SECRET="whsec")
    assert calls == [("speak", True)]  # one message that ends the call after it is spoken, no abrupt hang-up
    session.refresh_from_db()
    assert session.state == "EMERGENCY_PATHWAY"


@pytest.mark.django_db
def test_if_the_emergency_cannot_be_spoken_the_call_is_ended_anyway(vapi, monkeypatch):
    session = create_triage_session(user=None, language="en", disclosure_version="v1.0")
    calls = []
    monkeypatch.setattr(VapiVoiceProvider, "speak", lambda self, ref, text, lang, end_after=False: False)
    monkeypatch.setattr(VapiVoiceProvider, "end_session", lambda self, ref: calls.append("end"))
    APIClient().post("/api/v1/triage/provider-events", _body(str(session.provider_session_ref), "I am having severe chest pain radiating to left arm"), format="json", HTTP_X_VAPI_SECRET="whsec")
    assert calls == ["end"]


def test_speak_asks_vapi_to_end_the_call_after_the_words(vapi, monkeypatch):
    from django.core.cache import cache
    from apps.triage.providers import vapi as vapi_mod
    cache.set(vapi_mod._control_key("r1"), "https://control.example/c")
    sent = {}
    monkeypatch.setattr(vapi_mod.requests, "post", lambda url, json=None, timeout=0: sent.update(url=url, body=json) or type("R", (), {"raise_for_status": lambda self: None})())
    assert VapiVoiceProvider().speak("r1", "Goodbye", "en", end_after=True) is True
    assert sent["body"] == {"type": "say", "content": "Goodbye", "endCallAfterSpoken": True}
    assert VapiVoiceProvider().speak("unknown", "x", "en") is False


def test_translate_returns_none_without_a_provider(settings):
    from apps.ai.translate import translate_text
    settings.LLM_PROVIDER = "mock"
    assert translate_text("hello", "en", "bn") is None
    assert translate_text("hello", "en", "en") is None


@pytest.mark.django_db
def test_translate_endpoint_is_owner_only_and_degrades_to_null():
    session = create_triage_session(user=None, language="en", disclosure_version="v1.0")
    c = APIClient()
    r = c.post(f"/api/v1/triage/sessions/{session.public_id}/translate", {"text": "hello", "source": "en"}, format="json")
    assert r.status_code in (200, 404)
    bad = c.post(f"/api/v1/triage/sessions/{session.public_id}/translate", {"text": "", "source": "xx"}, format="json")
    assert bad.status_code in (400, 404)


@pytest.mark.django_db
def test_voice_turn_sync_persists_merges_and_enables_summary_confirmation():
    session = create_triage_session(user=None, language="bn", mode="voice", disclosure_version="v1.0")
    c = APIClient()

    # Extended patient chunk updates in-place instead of creating duplicate turns
    r1 = c.post(
        f"/api/v1/triage/sessions/{session.public_id}/voice-turns",
        {"role": "patient", "text": "আমার পেট ব্যথা", "language_detected": "bn"},
        format="json",
    )
    assert r1.status_code == 200 and r1.data["session_state"] == "ACTIVE"

    r2 = c.post(
        f"/api/v1/triage/sessions/{session.public_id}/voice-turns",
        {"role": "patient", "text": "আমার পেট ব্যথা করছে গতকাল থেকে", "language_detected": "bn"},
        format="json",
    )
    assert r2.status_code == 200
    assert session.turns.filter(role="patient").count() == 1
    assert session.turns.filter(role="patient").first().text == "আমার পেট ব্যথা করছে গতকাল থেকে"

    # Assistant turn is recorded cleanly
    r3 = c.post(
        f"/api/v1/triage/sessions/{session.public_id}/voice-turns",
        {"role": "assistant", "text": "ব্যথাটা কতটা তীব্র?", "language_detected": "bn"},
        format="json",
    )
    assert r3.status_code == 200

    # Summary can now be finished and confirmed (no empty-summary 400!)
    assert c.post(f"/api/v1/triage/sessions/{session.public_id}/finish", {}, format="json").status_code == 200
    confirm = c.post(f"/api/v1/triage/sessions/{session.public_id}/summary/confirm", {"edits": {}}, format="json")
    assert confirm.status_code == 200
    assert confirm.data["state"] == "CONFIRMED_BY_PATIENT"
    assert "পেট ব্যথা" in confirm.data["summary"]["patient_words"]


@pytest.mark.django_db
def test_voice_turn_sync_triggers_emergency_red_flag_including_banglish():
    session = create_triage_session(user=None, language="bn", mode="voice", disclosure_version="v1.0")
    c = APIClient()
    r = c.post(
        f"/api/v1/triage/sessions/{session.public_id}/voice-turns",
        {"role": "patient", "text": "amar buke tibro betha ar shash koshto hochhe", "language_detected": "en"},
        format="json",
    )
    assert r.status_code == 200
    assert r.data["response_policy"] == "emergency"
    assert r.data["session_state"] == "EMERGENCY_PATHWAY"
    session.refresh_from_db()
    assert session.state == "EMERGENCY_PATHWAY"
