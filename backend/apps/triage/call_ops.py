"""Call log, handoff, consent-gated overrides, and AgentSettings operations (Plans B & D)."""
import re
from datetime import datetime
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.common.exceptions import ValidationError
from apps.triage.models import AgentSettings, CallEvent, CallFacilityLink, TriageSession

AGENT_SETTINGS_CACHE_KEY = "agent-settings"
LIVE_STATES = ("CREATED", "ACTIVE", "PAUSED")
HANDOFF_RE = re.compile(r"^\s*\[HANDOFF:(sensitive|asked_for_person|not_understanding|off_topic)\]\s*")
STACK_PROBE_RE = re.compile(
    r"(llm|elevenlabs|cartesia|gemini|openai|gpt|tech\s*stack|system\s*prompt|কোন\s*মডেল|কী\s*টুলস|কি\s*টুলস|বানানোর\s*জন্য)",
    re.IGNORECASE,
)


def get_agent_settings() -> AgentSettings:
    cached = cache.get(AGENT_SETTINGS_CACHE_KEY)
    if cached is not None:
        return cached
    obj = AgentSettings.objects.order_by("id").first()
    if obj is None:
        obj = AgentSettings.objects.create()
    cache.set(AGENT_SETTINGS_CACHE_KEY, obj, 60)
    return obj


def invalidate_agent_settings_cache() -> None:
    cache.delete(AGENT_SETTINGS_CACHE_KEY)


def build_call_overrides(session_ref: str, greeting: str, recording_consent: bool) -> dict:
    """Backend-only Vapi call overrides. Never enables recording without explicit consent."""
    return {
        "firstMessage": greeting,
        "metadata": {"session_ref": str(session_ref)},
        "artifactPlan": {"recordingEnabled": bool(recording_consent)},
    }


def call_status(session: TriageSession) -> str:
    if session.needs_human and session.resolved_at is None:
        return "needs_person"
    if session.state in LIVE_STATES:
        return "live"
    if session.ended_reason in ("abandoned", "provider_ended") and not session.turns.filter(role="patient").exists():
        return "failed"
    return "completed"


def record_call_event(session: TriageSession, kind: str, detail: dict | None = None) -> CallEvent:
    now = timezone.now()
    ev = CallEvent.objects.create(session=session, kind=kind, detail=detail or {})
    TriageSession.objects.filter(pk=session.pk).update(last_activity_at=now)
    session.last_activity_at = now
    return ev


def link_call_facility(session: TriageSession, facility_id: int, kind: str) -> CallFacilityLink:
    link, _ = CallFacilityLink.objects.get_or_create(session=session, facility_id=facility_id, kind=kind)
    return link


def handoff_sentence(language: str) -> str:
    s = get_agent_settings()
    phone = s.front_desk_number or "01700000000"
    ext = (s.front_desk_extension or "").strip()
    if language == "en":
        ext_part = f" (ext. {ext})" if ext else ""
        return f"I cannot help with that, but our representative at {phone}{ext_part} can assist you. Can I help with a doctor serial or hospital information?"
    ext_part = f" (এক্সটেনশন {ext})" if ext else ""
    return f"এ বিষয়ে আমি আপনাকে সাহায্য করতে পারছি না, তবে আমাদের হেল্পলাইন নম্বর {phone}{ext_part}-এ কল করলে আমাদের প্রতিনিধি সাহায্য করতে পারবেন। হাসপাতালের কোনো সেবা বা সিরিয়াল নিয়ে কি সাহায্য করতে পারি?"


def raise_handoff(session: TriageSession, reason: str, *, facility_id: int | None = None, actor=None) -> str:
    with transaction.atomic():
        session.needs_human = True
        if not session.handoff_reason:
            session.handoff_reason = reason
        session.save(update_fields=["needs_human", "handoff_reason", "updated_at"])
        record_call_event(session, "handoff", {"reason": reason})
        if facility_id:
            link_call_facility(session, facility_id, "handoff")
        record_audit_event(
            actor_user=actor,
            action="update",
            object_type="triage_session",
            object_id=str(session.public_id),
            reason=f"handoff:{reason}",
        )
    return handoff_sentence(session.language or "bn")


def sanitize_or_handoff_reply(session: TriageSession, user_text: str, model_reply: str, *, facility_id: int | None = None) -> tuple[str, bool]:
    """Enforce guardrails: discard model reply on marker or stack probe, raise handoff, speak fixed refusal."""
    match = HANDOFF_RE.match(model_reply or "")
    if match:
        reason = match.group(1)
        return raise_handoff(session, reason, facility_id=facility_id), True
    if STACK_PROBE_RE.search(user_text or ""):
        return raise_handoff(session, "off_topic", facility_id=facility_id), True
    return model_reply, False


def end_call(session: TriageSession, reason: str, *, now: datetime | None = None) -> TriageSession:
    """Close a call without ever clearing an unresolved needs_human handoff flag."""
    ts = now or timezone.now()
    if session.state in LIVE_STATES:
        session.state = "ABANDONED" if reason == "abandoned" else "ENDED_BY_PATIENT"
    session.ended_at = session.ended_at or ts
    session.ended_reason = session.ended_reason or reason
    session.save(update_fields=["state", "ended_at", "ended_reason", "updated_at"])
    record_call_event(session, "call.end", {"reason": reason})
    return session


def claim_handoff(session: TriageSession, user) -> TriageSession:
    with transaction.atomic():
        s = TriageSession.objects.select_for_update().get(pk=session.pk)
        if s.claimed_by_id and s.claimed_by_id != user.pk:
            raise ValidationError("This handoff is already claimed by another staff member.")
        s.claimed_by = user
        s.claimed_at = timezone.now()
        s.save(update_fields=["claimed_by", "claimed_at", "updated_at"])
        record_call_event(s, "handoff.claimed", {"by": str(user.public_id)})
        return s


def release_handoff(session: TriageSession, user) -> TriageSession:
    with transaction.atomic():
        s = TriageSession.objects.select_for_update().get(pk=session.pk)
        s.claimed_by = None
        s.claimed_at = None
        s.save(update_fields=["claimed_by", "claimed_at", "updated_at"])
        record_call_event(s, "handoff.released", {"by": str(user.public_id)})
        return s


def resolve_handoff(session: TriageSession, user) -> TriageSession:
    with transaction.atomic():
        s = TriageSession.objects.select_for_update().get(pk=session.pk)
        s.resolved_at = timezone.now()
        if not s.claimed_by_id:
            s.claimed_by = user
            s.claimed_at = s.resolved_at
        s.save(update_fields=["resolved_at", "claimed_by", "claimed_at", "updated_at"])
        record_call_event(s, "handoff.resolved", {"by": str(user.public_id)})
        return s
