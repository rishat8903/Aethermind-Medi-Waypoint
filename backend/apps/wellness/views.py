import json
import uuid

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.ai.chat import generate_text
from apps.common.exceptions import ProviderUnavailableError
from apps.triage.policy import validate_assistant_output
from apps.triage.providers.vapi import build_voice_call_overrides
from apps.common.exceptions import (
    ConsentRequiredError,
    NotFoundError,
    PermissionDeniedError,
    TransitionNotAllowedError,
    ValidationError,
)
from apps.common.idempotency import persist_idempotent_response, resolve_idempotent_replay
from apps.organizations.models import Practitioner
from apps.triage.rules.engine import evaluate_session_red_flags
from .models import (
    MealEntry,
    ProfessionalWellnessPlan,
    WellnessCheckIn,
    WellnessProfile,
    WellnessShareGrant,
)
from .serializers import (
    MealEntrySerializer,
    MealEntryWriteSerializer,
    WellnessCheckInSerializer,
    WellnessCheckInWriteSerializer,
    WellnessProfileSerializer,
    WellnessProfileWriteSerializer,
)
from .summaries import compute_weekly_summary


def _require_patient(request):
    account = getattr(request.user, "patient_account", None)
    if account is None or getattr(account, "patient", None) is None:
        raise PermissionDeniedError("Only the patient account owner can access personal wellness records.")
    return account.patient


def _parse_expected_version(request, validated_data):
    raw_if_match = request.headers.get("If-Match")
    if raw_if_match:
        cleaned = raw_if_match.strip().strip('"').removeprefix("W/").strip('"')
        try:
            return int(cleaned)
        except ValueError:
            raise ValidationError("Invalid If-Match version header.")
    return validated_data.get("expected_version")


def _check_version(instance, expected_version):
    if expected_version is not None and instance.version != expected_version:
        raise TransitionNotAllowedError(
            "This record was updated elsewhere. Reload and try again.",
            code="version_conflict",
        )


class AuditTurn(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "model"])
    text = serializers.CharField(max_length=1500)


class AuditAnswers(serializers.Serializer):
    language = serializers.ChoiceField(choices=["bn", "en"])
    turns = AuditTurn(many=True, min_length=1, max_length=60)


class AuditReply(serializers.Serializer):
    reply = serializers.CharField(max_length=1000)
    sleep = serializers.IntegerField(min_value=0, max_value=1440, required=False, allow_null=True)
    activity = serializers.IntegerField(min_value=0, max_value=1440, required=False, allow_null=True)
    meal = serializers.CharField(max_length=300, required=False, allow_blank=True, allow_null=True)


AUDIT_PROMPT = """You are Medi Waypoint's automated wellness companion, not a clinician.
Have a warm, natural conversation in the user's language. Listen for what matters to them.
Reflect one concrete detail, then ask at most one relevant follow-up. Never run a checklist.
Stay within the selected focus. Don't repeat answered questions. Respect corrections
and a wish to stop. When asked,
summarize their own observations. Do not diagnose, prescribe, counsel, or infer disease.
Direct clinical concerns to a qualified professional. Never claim to save or share data.
Return only JSON: {"reply":"short spoken reply","sleep":null,"activity":null,"meal":null}.
Carry forward only explicitly reported last night's sleep and today's activity in minutes,
and one meal today in the user's words. Unknowns stay null. Never invent values."""


class WellnessAuditView(APIView):
    """Re-evaluate the short conversation without storing transcripts or creating clinical sessions."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        patient = _require_patient(request)
        profile = WellnessProfile.objects.filter(patient=patient, opted_in=True).first()
        if not profile:
            raise ConsentRequiredError()
        opening = WellnessProfileSerializer(profile).data["opening"]
        if not isinstance(request.data, dict):
            raise ValidationError("Expected a conversation object.")
        if request.data.get("voice") is True:
            language = request.data.get("language")
            if language not in ("bn", "en"):
                raise ValidationError("Choose Bangla or English.")
            # Both assistants are speech-only transports. Wellness turns go to
            # this endpoint via the web client, never the triage event handler.
            assistant = settings.VAPI_WELLNESS_ASSISTANT_ID or settings.VAPI_ASSISTANT_ID
            if not assistant or not settings.VAPI_PUBLIC_KEY:
                raise ProviderUnavailableError()
            ref = str(uuid.uuid4())
            overrides = build_voice_call_overrides(ref, language)
            overrides["serverMessages"] = []
            overrides["hooks"] = []
            overrides["clientMessages"] = ["transcript", "speech-update", "status-update"]
            overrides["firstMessageMode"] = "assistant-speaks-first"
            overrides["firstMessageInterruptionsEnabled"] = True
            overrides["firstMessage"] = (
                "আমি আপনার স্বয়ংক্রিয় স্বাস্থ্য সহায়ক। "
                if language == "bn" else "I'm your automated wellness companion. "
            ) + opening[language]
            overrides["artifactPlan"] = {"recordingEnabled": False}
            return Response({"token": settings.VAPI_PUBLIC_KEY, "assistantId": assistant,
                             "sessionRef": ref, "assistantOverrides": overrides})
        form = AuditAnswers(data=request.data)
        form.is_valid(raise_exception=True)
        turns = form.validated_data["turns"]
        if turns[-1]["role"] != "user":
            raise ValidationError("Expected a patient message.")
        answers = [t["text"] for t in turns if t["role"] == "user"]
        urgent, _, instruction = evaluate_session_red_flags(answers, form.validated_data["language"])
        if urgent:
            return Response({"emergency": instruction})

        language = "Bangla" if form.validated_data["language"] == "bn" else "English"
        focus = {
            "routine": "Everyday routine: sequence of daily tasks, time management, breaks and schedule consistency",
            "nutrition": "Balanced meals: food choices, meal composition, portions and meal timing",
            "sleep": "Sleep routine: bedtime, waking, sleep quality and sleep consistency",
            "activity": "Daily activity: movement, walking, exercise and barriers to activity",
            "hydration": "Hydration: water intake, frequency and reminders to drink",
            "": "Let the patient choose one habit, then stay with that habit",
        }[profile.primary_goal]
        system = (
            f"{AUDIT_PROMPT}\nDefault language: {language}.\nSelected focus: {focus}.\n"
            f"You already asked: {opening[form.validated_data['language']]}\n"
            "Interpret short answers in that context. Ask only about the selected focus, never a general "
            "wellness question. If other habits come up, gently return to the focus rather than exploring "
            "them. Safety and clinical referral take priority."
        )
        raw = generate_text(turns, system=system,
                            temperature=0.5, purpose="wellness_audit")
        try:
            payload = json.loads((raw or "").strip().removeprefix("```json").removesuffix("```"))
        except ValueError:
            raise ProviderUnavailableError()
        result = AuditReply(data=payload)
        # An unusable diary value must not suppress a valid spoken response.
        if not result.is_valid() and isinstance(payload, dict):
            result = AuditReply(data={"reply": payload.get("reply")})
        if not result.is_valid():
            raise ProviderUnavailableError()
        draft = result.validated_data
        reply, policy = validate_assistant_output(draft.pop("reply"), form.validated_data["language"])
        return Response({"reply": reply, "draft": {} if policy == "declined" else draft})


class WellnessProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        profile, _ = WellnessProfile.objects.get_or_create(patient=patient)
        return Response(WellnessProfileSerializer(profile).data)

    @transaction.atomic
    def put(self, request):
        replay = resolve_idempotent_replay(request)
        if replay is not None:
            return replay

        patient = _require_patient(request)
        serializer = WellnessProfileWriteSerializer(data=request.data)
        if not serializer.is_valid():
            raise ValidationError("Invalid wellness profile input.", field_errors=serializer.errors)
        data = serializer.validated_data

        profile, _ = WellnessProfile.objects.select_for_update().get_or_create(patient=patient)
        _check_version(profile, _parse_expected_version(request, data))

        now = timezone.now()
        if "opted_in" in data:
            if data["opted_in"] and not profile.opted_in:
                profile.opted_in = True
                profile.opted_in_at = now
                profile.withdrawn_at = None
            elif not data["opted_in"] and profile.opted_in:
                profile.opted_in = False
                profile.withdrawn_at = now
        if "primary_goal" in data:
            profile.primary_goal = data["primary_goal"]
        if "preferred_locale" in data:
            profile.preferred_locale = data["preferred_locale"]
        profile.save()

        record_audit_event(
            action="wellness.profile.updated",
            object_type="WellnessProfile",
            object_id=profile.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason="opt_in" if profile.opted_in else "withdrawn",
        )
        response = Response(WellnessProfileSerializer(profile).data, status=status.HTTP_200_OK)
        persist_idempotent_response(request, response)
        return response

    @transaction.atomic
    def delete(self, request):
        patient = _require_patient(request)
        profile = WellnessProfile.objects.select_for_update().filter(patient=patient).first()
        now = timezone.now()
        if profile:
            profile.opted_in = False
            profile.withdrawn_at = now
            profile.primary_goal = ""
            profile.save()
        WellnessCheckIn.objects.filter(patient=patient, deleted_at__isnull=True).update(
            deleted_at=now,
            updated_at=now,
        )
        MealEntry.objects.filter(patient=patient, deleted_at__isnull=True).update(
            deleted_at=now,
            updated_at=now,
        )
        record_audit_event(
            action="wellness.profile.removed",
            object_type="WellnessProfile",
            object_id=profile.public_id if profile else patient.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason="patient_withdrawal",
        )
        return Response({"status": "removed"}, status=status.HTTP_200_OK)


class WellnessCheckInListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        profile, _ = WellnessProfile.objects.get_or_create(patient=patient)
        checkins = WellnessCheckIn.objects.filter(patient=patient, deleted_at__isnull=True)[:30]
        return Response(
            {
                "profile": WellnessProfileSerializer(profile).data,
                "results": WellnessCheckInSerializer(checkins, many=True).data,
            }
        )

    @transaction.atomic
    def post(self, request):
        replay = resolve_idempotent_replay(request)
        if replay is not None:
            return replay

        patient = _require_patient(request)
        profile, _ = WellnessProfile.objects.select_for_update().get_or_create(patient=patient)
        if not profile.opted_in:
            raise ConsentRequiredError("Opt in to personal wellness check-ins before saving an entry.")

        serializer = WellnessCheckInWriteSerializer(data=request.data)
        if not serializer.is_valid():
            raise ValidationError("Invalid check-in input.", field_errors=serializer.errors)
        data = serializer.validated_data
        observed_date = data.get("observed_date") or timezone.localdate()
        expected_version = _parse_expected_version(request, data)

        existing = (
            WellnessCheckIn.objects.select_for_update()
            .filter(patient=patient, observed_date=observed_date, deleted_at__isnull=True)
            .first()
        )
        if existing:
            if expected_version is None or existing.version != expected_version:
                raise TransitionNotAllowedError(
                    "An entry for this date already exists or was updated elsewhere.",
                    code="version_conflict",
                )
            for field in ("sleep_minutes", "activity_minutes", "goal_focus", "note"):
                if field in data:
                    setattr(existing, field, data[field])
            existing.save()
            checkin = existing
            http_status = status.HTTP_200_OK
            action = "wellness.checkin.updated"
        else:
            checkin = WellnessCheckIn.objects.create(
                patient=patient,
                observed_date=observed_date,
                sleep_minutes=data.get("sleep_minutes"),
                activity_minutes=data.get("activity_minutes"),
                goal_focus=data.get("goal_focus", profile.primary_goal),
                note=data.get("note", ""),
                source="patient_manual",
            )
            http_status = status.HTTP_201_CREATED
            action = "wellness.checkin.created"

        record_audit_event(
            action=action,
            object_type="WellnessCheckIn",
            object_id=checkin.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        response = Response(WellnessCheckInSerializer(checkin).data, status=http_status)
        persist_idempotent_response(request, response)
        return response


class WellnessCheckInDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _get_owned(self, request, public_id):
        patient = _require_patient(request)
        checkin = WellnessCheckIn.objects.filter(
            public_id=public_id,
            patient=patient,
            deleted_at__isnull=True,
        ).first()
        if not checkin:
            raise NotFoundError("Wellness check-in not found.")
        return patient, checkin

    def get(self, request, public_id):
        _, checkin = self._get_owned(request, public_id)
        return Response(WellnessCheckInSerializer(checkin).data)

    @transaction.atomic
    def patch(self, request, public_id):
        replay = resolve_idempotent_replay(request)
        if replay is not None:
            return replay

        patient, checkin = self._get_owned(request, public_id)
        checkin = WellnessCheckIn.objects.select_for_update().get(pk=checkin.pk)
        serializer = WellnessCheckInWriteSerializer(data=request.data)
        if not serializer.is_valid():
            raise ValidationError("Invalid check-in update.", field_errors=serializer.errors)
        data = serializer.validated_data
        expected_version = _parse_expected_version(request, data)
        if expected_version is None or checkin.version != expected_version:
            raise TransitionNotAllowedError(
                "This check-in was updated elsewhere. Reload and try again.",
                code="version_conflict",
            )

        for field in ("sleep_minutes", "activity_minutes", "goal_focus", "note"):
            if field in data:
                setattr(checkin, field, data[field])
        checkin.save()

        record_audit_event(
            action="wellness.checkin.updated",
            object_type="WellnessCheckIn",
            object_id=checkin.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        response = Response(WellnessCheckInSerializer(checkin).data, status=status.HTTP_200_OK)
        persist_idempotent_response(request, response)
        return response

    @transaction.atomic
    def delete(self, request, public_id):
        patient, checkin = self._get_owned(request, public_id)
        checkin.deleted_at = timezone.now()
        checkin.save()
        record_audit_event(
            action="wellness.checkin.deleted",
            object_type="WellnessCheckIn",
            object_id=checkin.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason="patient_removal",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class WellnessWeeklySummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        return Response(compute_weekly_summary(patient))


class MealEntryListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        meals = MealEntry.objects.filter(patient=patient, deleted_at__isnull=True)[:30]
        return Response({"results": MealEntrySerializer(meals, many=True).data})

    @transaction.atomic
    def post(self, request):
        replay = resolve_idempotent_replay(request)
        if replay is not None:
            return replay

        patient = _require_patient(request)
        profile, _ = WellnessProfile.objects.select_for_update().get_or_create(patient=patient)
        if not profile.opted_in:
            raise ConsentRequiredError("Opt in to personal wellness check-ins before logging meals.")

        serializer = MealEntryWriteSerializer(data=request.data)
        if not serializer.is_valid():
            raise ValidationError("Invalid meal entry.", field_errors=serializer.errors)
        data = serializer.validated_data
        meal = MealEntry.objects.create(
            patient=patient,
            observed_date=data.get("observed_date") or timezone.localdate(),
            meal_type=data.get("meal_type", "lunch"),
            description=data["description"].strip(),
            portion_note=data.get("portion_note", "").strip(),
            portion_certainty=data.get("portion_certainty", "uncertain"),
            source="patient_manual",
        )
        record_audit_event(
            action="wellness.meal.created",
            object_type="MealEntry",
            object_id=meal.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        response = Response(MealEntrySerializer(meal).data, status=status.HTTP_201_CREATED)
        persist_idempotent_response(request, response)
        return response


class MealEntryDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _get_owned(self, request, public_id):
        patient = _require_patient(request)
        meal = MealEntry.objects.filter(
            public_id=public_id,
            patient=patient,
            deleted_at__isnull=True,
        ).first()
        if not meal:
            raise NotFoundError("Meal entry not found.")
        return patient, meal

    @transaction.atomic
    def patch(self, request, public_id):
        patient, meal = self._get_owned(request, public_id)
        meal = MealEntry.objects.select_for_update().get(pk=meal.pk)
        serializer = MealEntryWriteSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            raise ValidationError("Invalid meal update.", field_errors=serializer.errors)
        data = serializer.validated_data
        expected_version = _parse_expected_version(request, data)
        if expected_version is None or meal.version != expected_version:
            raise TransitionNotAllowedError(
                "This meal entry was updated elsewhere. Reload and try again.",
                code="version_conflict",
            )
        for field in ("meal_type", "description", "portion_note", "portion_certainty"):
            if field in data:
                setattr(meal, field, data[field])
        meal.save()
        record_audit_event(
            action="wellness.meal.updated",
            object_type="MealEntry",
            object_id=meal.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        return Response(MealEntrySerializer(meal).data)

    @transaction.atomic
    def delete(self, request, public_id):
        patient, meal = self._get_owned(request, public_id)
        meal.deleted_at = timezone.now()
        meal.save()
        record_audit_event(
            action="wellness.meal.deleted",
            object_type="MealEntry",
            object_id=meal.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason="patient_removal",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


def _require_practitioner(request):
    practitioner = Practitioner.objects.filter(user=request.user).first()
    if practitioner is None:
        raise PermissionDeniedError("Verified practitioner account required.")
    return practitioner


def _serialize_share(grant: WellnessShareGrant) -> dict:
    return {
        "id": str(grant.public_id),
        "practitioner_id": str(grant.practitioner.public_id),
        "practitioner_name": grant.practitioner.name,
        "include_summary": grant.include_summary,
        "include_meals": grant.include_meals,
        "expires_at": grant.expires_at.isoformat() if grant.expires_at else None,
        "revoked_at": grant.revoked_at.isoformat() if grant.revoked_at else None,
        "created_at": grant.created_at.isoformat(),
    }


def _serialize_plan(plan: ProfessionalWellnessPlan) -> dict:
    return {
        "id": str(plan.public_id),
        "author_id": str(plan.author.public_id),
        "author_name": plan.author.name,
        "title": plan.title,
        "guidance": plan.guidance,
        "review_status": plan.review_status,
        "published_at": plan.published_at.isoformat() if plan.published_at else None,
    }


class WellnessShareListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        grants = WellnessShareGrant.objects.select_related("practitioner").filter(patient=patient)[:20]
        return Response({"results": [_serialize_share(g) for g in grants]})

    @transaction.atomic
    def post(self, request):
        patient = _require_patient(request)
        profile = WellnessProfile.objects.filter(patient=patient, opted_in=True).first()
        if not profile:
            raise ConsentRequiredError("Opt in to personal wellness check-ins before sharing.")

        practitioner_id = str(request.data.get("practitioner_id") or "").strip()
        practitioner = Practitioner.objects.filter(public_id=practitioner_id).first()
        if not practitioner:
            raise NotFoundError("Practitioner not found.")

        include_summary = bool(request.data.get("include_summary", True))
        include_meals = bool(request.data.get("include_meals", False))
        if not include_summary and not include_meals:
            raise ValidationError("Select at least one field to share.")

        grant = WellnessShareGrant.objects.create(
            patient=patient,
            practitioner=practitioner,
            include_summary=include_summary,
            include_meals=include_meals,
        )
        record_audit_event(
            action="wellness.share.granted",
            object_type="WellnessShareGrant",
            object_id=grant.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        return Response(_serialize_share(grant), status=status.HTTP_201_CREATED)


class WellnessShareRevokeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        patient = _require_patient(request)
        grant = WellnessShareGrant.objects.select_for_update().filter(public_id=public_id, patient=patient).first()
        if not grant:
            raise NotFoundError("Share grant not found.")
        if not grant.revoked_at:
            grant.revoked_at = timezone.now()
            grant.save()
        record_audit_event(
            action="wellness.share.revoked",
            object_type="WellnessShareGrant",
            object_id=grant.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
        )
        return Response(_serialize_share(grant), status=status.HTTP_200_OK)


class WellnessSharePreviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        practitioner = _require_practitioner(request)
        now = timezone.now()
        grant = (
            WellnessShareGrant.objects.select_related("patient", "practitioner")
            .filter(public_id=public_id, practitioner=practitioner, revoked_at__isnull=True)
            .first()
        )
        if not grant or (grant.expires_at and grant.expires_at <= now):
            raise PermissionDeniedError("Active patient consent is required to view this wellness summary.")

        payload = {
            "share_id": str(grant.public_id),
            "patient_id": str(grant.patient.public_id),
            "summary": compute_weekly_summary(grant.patient) if grant.include_summary else None,
            "meals": (
                MealEntrySerializer(
                    MealEntry.objects.filter(patient=grant.patient, deleted_at__isnull=True)[:14],
                    many=True,
                ).data
                if grant.include_meals
                else None
            ),
        }
        record_audit_event(
            action="wellness.share.viewed",
            object_type="WellnessShareGrant",
            object_id=grant.public_id,
            actor_user=request.user,
            actor_role="practitioner",
            patient_id=grant.patient.public_id,
        )
        return Response(payload)


class ProfessionalWellnessPlanListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        plans = (
            ProfessionalWellnessPlan.objects.select_related("author")
            .filter(patient=patient, review_status="published")[:20]
        )
        return Response({"results": [_serialize_plan(p) for p in plans]})

    @transaction.atomic
    def post(self, request):
        practitioner = _require_practitioner(request)
        patient_id = str(request.data.get("patient_id") or "").strip()
        title = str(request.data.get("title") or "").strip()[:160]
        guidance = str(request.data.get("guidance") or "").strip()
        if not patient_id or not title or not guidance:
            raise ValidationError("patient_id, title, and guidance are required.")

        now = timezone.now()
        grant = (
            WellnessShareGrant.objects.select_related("patient")
            .filter(patient__public_id=patient_id, practitioner=practitioner, revoked_at__isnull=True)
            .first()
        )
        if not grant or (grant.expires_at and grant.expires_at <= now):
            raise PermissionDeniedError("Active patient consent is required to publish a wellness plan.")

        plan = ProfessionalWellnessPlan.objects.create(
            patient=grant.patient,
            author=practitioner,
            title=title,
            guidance=guidance,
            review_status="published",
            published_at=now,
        )
        record_audit_event(
            action="wellness.plan.published",
            object_type="ProfessionalWellnessPlan",
            object_id=plan.public_id,
            actor_user=request.user,
            actor_role="practitioner",
            patient_id=grant.patient.public_id,
        )
        return Response(_serialize_plan(plan), status=status.HTTP_201_CREATED)
