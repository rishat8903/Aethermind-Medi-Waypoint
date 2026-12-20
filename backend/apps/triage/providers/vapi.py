"""
Vapi VoiceProvider (Q-05, D-08, D-22; SECURITY §8.1).

Only a random `session_ref` ever reaches Vapi: the browser passes it as call
metadata so webhooks can be matched back to a triage session. No name, phone
or record ID is sent. The orchestrator stays in the backend: Vapi transcribes
and speaks; our `process_patient_turn` decides what is said (D-08).

Assistant setup required in the Vapi dashboard: server URL pointing to
`POST /api/v1/triage/provider-events` with the same secret as VAPI_WEBHOOK_SECRET,
`monitorPlan.controlEnabled = true` (gives us the control URL used by `speak`),
and no model-generated replies (our backend supplies every sentence).
"""
import hmac
import logging
from datetime import timedelta
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.common.exceptions import NotAuthenticatedError, ProviderUnavailableError
from .base import ProviderCredentials, ProviderEvent

logger = logging.getLogger(__name__)

API_BASE = "https://api.vapi.ai"
CONTROL_TTL = 60 * 60


def build_vapi_assistant_config(
    *,
    server_url: str,
    webhook_secret: str,
    stt_provider: str = "11labs",
    stt_model: str = "scribe_v2_live",
    tts_provider: str = "cartesia",
    tts_model: str = "sonic-3",
    tts_voice_id: str = "",
    recording_enabled_default: bool = False,
) -> dict:
    """Build verified Vapi assistant configuration with recording off by default (Plan D Task 7)."""
    return {
        "server": {"url": server_url, "secret": webhook_secret},
        "transcriber": {"provider": stt_provider, "model": stt_model, "language": "bn"},
        "voice": {"provider": tts_provider, "model": tts_model, "voiceId": tts_voice_id},
        "monitorPlan": {"controlEnabled": True},
        "artifactPlan": {"recordingEnabled": bool(recording_enabled_default)},
    }


VOICE_FIRST_MESSAGES = {
    "en": (
        "Hello, welcome to Medi-Waypoint. I am your automated health guide, not a doctor. "
        "What symptoms are you experiencing today?"
    ),
    "bn": (
        "আসসালামু আলাইকুম, মেডি-ওয়েপয়েন্টে স্বাগতম। আমি আপনার স্বাস্থ্য নির্দেশিকা, ডাক্তার নই। "
        "আপনার কী সমস্যা হচ্ছে? একটু বিস্তারিত বলুন।"
    ),
}


def build_voice_call_overrides(session_ref: str, language: str) -> dict:
    """Build PII-free Vapi assistantOverrides so each call uses the selected language's STT and opening."""
    lang = "en" if language == "en" else "bn"
    return {
        "metadata": {"session_ref": str(session_ref)},
        "firstMessage": VOICE_FIRST_MESSAGES[lang],
        "transcriber": {
            "provider": "11labs",
            "model": "scribe_v2_realtime",
            "language": lang,
        },
        "variableValues": {
            "language": "English" if lang == "en" else "Bangla",
        },
    }


def _control_key(session_ref: str) -> str:
    return f"vapi:control:{session_ref}"


class VapiVoiceProvider:
    provider_name = "vapi"

    def create_session(self, session_ref: str, language: str) -> ProviderCredentials:
        # Without the webhook secret, public key, or assistant ID a web call cannot work. Offer text instead.
        if not settings.VAPI_WEBHOOK_SECRET or not settings.VAPI_PUBLIC_KEY or not settings.VAPI_ASSISTANT_ID:
            raise ProviderUnavailableError("Voice calls are not available right now. You can type your answers instead.")
        # Vapi web calls use the public key (safe to expose, restricted by allowed origins in Vapi).
        return ProviderCredentials(
            session_ref=session_ref,
            provider=self.provider_name,
            token=settings.VAPI_PUBLIC_KEY,
            expires_at=(timezone.now() + timedelta(minutes=5)).isoformat(),
            metadata={
                "assistant_id": settings.VAPI_ASSISTANT_ID,
                "language": language,
                "assistant_overrides": build_voice_call_overrides(session_ref, language),
            },
        )

    def verify_webhook(self, request: Any) -> ProviderEvent:
        secret = settings.VAPI_WEBHOOK_SECRET
        supplied = request.headers.get("x-vapi-secret", "")
        if not secret or not hmac.compare_digest(supplied, secret):
            raise NotAuthenticatedError("Invalid provider signature.")

        message = (getattr(request, "data", None) or {}).get("message") or {}
        call = message.get("call") or {}
        session_ref = str(
            ((call.get("assistantOverrides") or {}).get("metadata") or {}).get("session_ref")
            or (call.get("metadata") or {}).get("session_ref")
            or ""
        )
        control_url = (call.get("monitor") or {}).get("controlUrl")
        if session_ref and control_url:
            cache.set(_control_key(session_ref), control_url, CONTROL_TTL)

        mtype = str(message.get("type", "noop"))
        is_patient_final = (
            mtype.startswith("transcript")
            and message.get("role") == "user"
            and message.get("transcriptType", "final") == "final"
        )
        return ProviderEvent(
            event_type="transcript" if is_patient_final else mtype,
            session_ref=session_ref,
            transcript=str(message.get("transcript", "")) if is_patient_final else "",
            language=str(message.get("language", "")),
            raw={"type": mtype},  # never keep the full payload
        )

    def speak(self, session_ref: str, text: str, language: str, end_after: bool = False) -> bool:
        """Say `text` on the call; with `end_after` Vapi hangs up once it has been spoken in full. Returns whether it was sent."""
        url = cache.get(_control_key(session_ref))
        if not url:
            logger.warning("vapi speak: no control URL for session")
            return False
        body = {"type": "say", "content": text}
        if end_after:
            body["endCallAfterSpoken"] = True
        try:
            requests.post(url, json=body, timeout=10).raise_for_status()
            return True
        except requests.RequestException as exc:
            logger.error("vapi speak failed: %s", exc)
            return False

    def end_session(self, session_ref: str) -> None:
        url = cache.get(_control_key(session_ref))
        if not url:
            return
        try:
            requests.post(url, json={"type": "end-call"}, timeout=10).raise_for_status()
        except requests.RequestException as exc:
            logger.error("vapi end_session failed: %s", exc)
        cache.delete(_control_key(session_ref))
