import os
import re
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.selectors import active_memberships
from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.scheduling.models import Appointment
from apps.triage.call_ops import (
    call_status,
    claim_handoff,
    get_agent_settings,
    invalidate_agent_settings_cache,
    release_handoff,
    resolve_handoff,
)
from apps.triage.models import AgentSettings, CallFacilityLink, TriageSession

DHAKA = ZoneInfo("Asia/Dhaka")
CARE_LINK_KINDS = ("booked", "referred", "handoff")


def _call_scope(user) -> tuple[bool, list[int]]:
    """Return (is_platform_admin, facility_ids)."""
    if not user or not user.is_authenticated:
        raise PermissionDeniedError("Authentication required.")
    memberships = list(active_memberships(user))
    if user.is_superuser or any(m.role == "platform_admin" for m in memberships):
        return True, []
    fac_ids = [
        m.facility_id
        for m in memberships
        if m.facility_id
        and (
            m.role == "facility_admin"
            or (m.role == "facility_staff" and "calls.view" in (m.permissions or []))
        )
    ]
    if not fac_ids:
        raise PermissionDeniedError("Call console access required.")
    return False, fac_ids


class PublicAgentSettingsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        s = get_agent_settings()
        return Response(
            {
                "service_name": s.service_name,
                "agent_name": s.agent_name,
                "greeting_bn": s.greeting_bn,
                "greeting_en": s.greeting_en,
                "front_desk_number": s.front_desk_number,
                "front_desk_extension": s.front_desk_extension,
            }
        )


class AgentSettingsUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentSettings
        fields = [
            "service_name",
            "agent_name",
            "greeting_bn",
            "greeting_en",
            "extra_rules",
            "front_desk_number",
            "front_desk_extension",
        ]

    def validate_front_desk_extension(self, value: str) -> str:
        v = (value or "").strip()
        if v and not v.isdigit():
            raise serializers.ValidationError("Extension must contain digits only.")
        return v


class AdminAgentSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_plat, _ = _call_scope(request.user)
        if not is_plat:
            raise PermissionDeniedError("Platform admin required.")
        return Response(AgentSettingsUpdateSerializer(get_agent_settings()).data)

    def patch(self, request):
        is_plat, _ = _call_scope(request.user)
        if not is_plat:
            raise PermissionDeniedError("Platform admin required.")
        s = get_agent_settings()
        ser = AgentSettingsUpdateSerializer(s, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        invalidate_agent_settings_cache()
        return Response(ser.data)


def _has_care_link(session: TriageSession, fac_ids: list[int]) -> bool:
    return session.facility_links.filter(facility_id__in=fac_ids, kind__in=CARE_LINK_KINDS).exists()


def _serialize_call_row(session: TriageSession, *, restricted: bool) -> dict:
    duration = None
    if session.started_at and session.ended_at:
        duration = max(0, int((session.ended_at - session.started_at).total_seconds()))
    return {
        "id": str(session.public_id),
        "status": call_status(session),
        "mode": session.mode,
        "language": session.language,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
        "duration_seconds": duration,
        "needs_human": session.needs_human,
        "handoff_reason": session.handoff_reason if not restricted else "",
        "claimed_by": str(session.claimed_by.public_id) if (session.claimed_by_id and not restricted) else None,
        "resolved_at": session.resolved_at,
        "restricted": restricted,
    }


class AdminOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_plat, fac_ids = _call_scope(request.user)
        qs = TriageSession.objects.all().prefetch_related("turns", "facility_links")
        if not is_plat:
            qs = qs.filter(facility_links__facility_id__in=fac_ids).distinct()

        today = timezone.now().astimezone(DHAKA).date()
        sessions = list(qs[:200])
        today_sessions = [s for s in sessions if s.started_at.astimezone(DHAKA).date() == today]

        # 7-day Dhaka calendar trend (zero-filled)
        trend = []
        for offset in range(6, -1, -1):
            d = today - timedelta(days=offset)
            day_list = [s for s in sessions if s.started_at.astimezone(DHAKA).date() == d]
            trend.append(
                {
                    "date": d.isoformat(),
                    "calls": len(day_list),
                    "needs_person": sum(1 for s in day_list if call_status(s) == "needs_person"),
                }
            )

        serials_today = Appointment.objects.filter(slot__slot_date=today)
        if not is_plat:
            serials_today = serials_today.filter(facility_id__in=fac_ids)

        return Response(
            {
                "live": sum(1 for s in sessions if call_status(s) == "live"),
                "calls_today": len(today_sessions),
                "booked_today": serials_today.count(),
                "needs_person_open": sum(1 for s in sessions if call_status(s) == "needs_person"),
                "trend_7d": trend,
                "latest": [
                    _serialize_call_row(s, restricted=(not is_plat and not _has_care_link(s, fac_ids)))
                    for s in sessions[:8]
                ],
            }
        )


class AdminCallsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_plat, fac_ids = _call_scope(request.user)
        qs = TriageSession.objects.all().prefetch_related("turns", "facility_links").order_by("-started_at")
        if not is_plat:
            qs = qs.filter(facility_links__facility_id__in=fac_ids).distinct()
        status_filter = request.query_params.get("status")
        rows = []
        for s in qs[:100]:
            st = call_status(s)
            if status_filter and st != status_filter:
                continue
            restricted = not is_plat and not _has_care_link(s, fac_ids)
            rows.append(_serialize_call_row(s, restricted=restricted))
        return Response({"results": rows})


class AdminCallDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, public_id):
        is_plat, fac_ids = _call_scope(request.user)
        session = (
            TriageSession.objects.prefetch_related("turns", "events", "facility_links")
            .filter(public_id=public_id)
            .first()
        )
        if not session:
            raise NotFoundError("Call not found.")
        if not is_plat and not session.facility_links.filter(facility_id__in=fac_ids).exists():
            raise NotFoundError("Call not found.")

        restricted = not is_plat and not _has_care_link(session, fac_ids)
        record_audit_event(
            actor_user=request.user,
            action="read",
            object_type="triage_session",
            object_id=str(session.public_id),
            reason=f"restricted={restricted}",
        )

        data = _serialize_call_row(session, restricted=restricted)
        if restricted:
            data.update(
                {
                    "staff_summary": None,
                    "transcript": None,
                    "events": None,
                    "recording": None,
                    "voice_stack": None,
                }
            )
        else:
            data.update(
                {
                    "staff_summary": session.staff_summary,
                    "voice_stack": session.voice_stack,
                    "recording": (
                        {"key": session.recording_key, "seconds": session.recording_seconds}
                        if session.recording_consent and session.recording_key
                        else None
                    ),
                    "transcript": [
                        {
                            "id": str(t.public_id),
                            "role": t.role,
                            "text": t.text,
                            "at": t.at,
                            "llm_model": t.llm_model or None,
                            "stt_model": t.stt_model,
                            "tts_model": t.tts_model,
                            "latency_ms": t.latency_ms,
                        }
                        for t in session.turns.all()
                    ],
                    "events": [
                        {"kind": e.kind, "detail": e.detail, "at": e.at}
                        for e in session.events.all()
                    ],
                }
            )
        return Response(data)


class AdminCallActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, public_id, action):
        is_plat, fac_ids = _call_scope(request.user)
        session = TriageSession.objects.filter(public_id=public_id).first()
        if not session:
            raise NotFoundError("Call not found.")
        if not is_plat and not _has_care_link(session, fac_ids):
            raise PermissionDeniedError("Care link required to manage handoff.")

        if action == "claim":
            session = claim_handoff(session, request.user)
        elif action == "release":
            session = release_handoff(session, request.user)
        elif action == "resolve":
            session = resolve_handoff(session, request.user)
        else:
            raise ValidationError("Unsupported action. Use claim, release, or resolve.")

        return Response(_serialize_call_row(session, restricted=False))


_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


class AdminCallRecordingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, public_id):
        is_plat, fac_ids = _call_scope(request.user)
        session = TriageSession.objects.prefetch_related("facility_links").filter(public_id=public_id).first()
        if not session:
            raise NotFoundError("Call not found.")
        if not is_plat and not _has_care_link(session, fac_ids):
            raise PermissionDeniedError("Care link required to access call recording.")
        if not session.recording_consent or not session.recording_key:
            raise NotFoundError("Recording not available.")

        base_dir = Path(getattr(settings, "CALL_RECORDINGS_DIR", Path(settings.BASE_DIR) / "var" / "recordings")).resolve()
        target = (base_dir / session.recording_key).resolve()
        if not str(target).startswith(str(base_dir)) or not target.is_file():
            raise NotFoundError("Recording file not found.")

        record_audit_event(
            actor_user=request.user,
            action="download",
            object_type="triage_session_recording",
            object_id=str(session.public_id),
        )

        size = os.path.getsize(target)
        ext = target.suffix.lower()
        content_type = "audio/wav" if ext == ".wav" else "audio/mpeg" if ext == ".mp3" else "audio/ogg"
        range_header = request.headers.get("Range", "").strip()

        if range_header:
            m = _RANGE_RE.match(range_header)
            if not m:
                resp = HttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{size}"
                resp["Cache-Control"] = "private, no-store"
                return resp
            start_s, end_s = m.groups()
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
            if start >= size or end < start or end >= size:
                resp = HttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{size}"
                resp["Cache-Control"] = "private, no-store"
                return resp
            with open(target, "rb") as f:
                f.seek(start)
                chunk = f.read(end - start + 1)
            resp = HttpResponse(chunk, status=206, content_type=content_type)
            resp["Content-Range"] = f"bytes {start}-{end}/{size}"
            resp["Content-Length"] = str(len(chunk))
        else:
            with open(target, "rb") as f:
                data = f.read()
            resp = HttpResponse(data, status=200, content_type=content_type)
            resp["Content-Length"] = str(size)

        resp["Accept-Ranges"] = "bytes"
        resp["Cache-Control"] = "private, no-store"
        return resp
