from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, views
from rest_framework.response import Response

from apps.accounts.selectors import active_memberships
from apps.common.exceptions import PermissionDeniedError, TransitionNotAllowedError, ValidationError
from apps.organizations.models import Practitioner
from apps.referrals.models import Referral
from apps.scheduling.models import Appointment
from .models import AccountabilityEvent, ClinicalReviewCase, DoctorAccountability, PatientReview
from .serializers import (
    AccountabilityEventAuditSerializer,
    ClinicalReviewCaseSerializer,
    CreatePatientReviewSerializer,
    FlagClinicalReviewSerializer,
    MyPatientReviewSerializer,
    PublicPatientReviewSerializer,
    ReportPatientReviewSerializer,
    ResolveClinicalReviewSerializer,
    ReverseEventSerializer,
    UpdatePatientReviewSerializer,
)
from .services import (
    flag_clinical_review,
    get_public_rating_summary,
    resolve_clinical_review,
    reverse_accountability_event,
)


def _get_patient_for_user(user):
    if not user or not user.is_authenticated:
        raise PermissionDeniedError("Authentication required.")
    account = getattr(user, "patient_account", None)
    if account is None:
        raise PermissionDeniedError("Only verified patients can perform this action.")
    return account.patient


def _require_clinical_reviewer(user):
    if not user or not user.is_authenticated:
        raise PermissionDeniedError("Authentication required.")
    if user.is_superuser or user.is_staff or hasattr(user, "platform_admin"):
        return
    if active_memberships(user).filter(role="facility_admin").exists():
        return
    raise PermissionDeniedError("Authorized clinical reviewer role required.")


class PractitionerPublicReviewsView(views.APIView):
    """Public doctor rating summary and verified patient reviews (no private accountability score)."""

    permission_classes = [permissions.AllowAny]

    def get(self, request, practitioner_id):
        practitioner = get_object_or_404(Practitioner, public_id=practitioner_id)
        summary = get_public_rating_summary(practitioner)
        reviews = PatientReview.objects.filter(
            practitioner=practitioner,
            moderation_status="PUBLISHED",
        ).select_related("practitioner")[:50]
        return Response(
            {
                "practitioner_id": str(practitioner.public_id),
                "practitioner_name": practitioner.name,
                "practitioner_name_bn": practitioner.name_bn,
                **summary,
                "reviews": PublicPatientReviewSerializer(reviews, many=True).data,
            }
        )


class PatientReviewCreateView(views.APIView):
    """Authenticated patient submits a verified review for their own completed appointment."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        patient = _get_patient_for_user(request.user)
        ser = CreatePatientReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        appointment = get_object_or_404(
            Appointment.objects.select_related("practitioner", "patient"),
            public_id=data["appointment_id"],
        )
        if appointment.patient_id != patient.id:
            raise PermissionDeniedError("You can only review your own treatment.")
        if appointment.state != "COMPLETED":
            raise ValidationError("You can only review a doctor after treatment is completed.")
        if PatientReview.objects.filter(appointment=appointment).exists():
            raise TransitionNotAllowedError("A review has already been submitted for this appointment.")

        review = PatientReview.objects.create(
            patient=patient,
            practitioner=appointment.practitioner,
            appointment=appointment,
            rating=data["rating"],
            comment=data.get("comment", "").strip(),
        )
        return Response(MyPatientReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class MyPatientReviewsView(views.APIView):
    """Authenticated patient views their own submitted reviews."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _get_patient_for_user(request.user)
        reviews = PatientReview.objects.filter(patient=patient).select_related("practitioner", "appointment")
        return Response({"results": MyPatientReviewSerializer(reviews, many=True).data})


class PatientReviewDetailView(views.APIView):
    """Authenticated patient edits their own review. Doctors and other users cannot edit or delete."""

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, public_id):
        patient = _get_patient_for_user(request.user)
        review = get_object_or_404(PatientReview, public_id=public_id)
        if review.patient_id != patient.id:
            raise PermissionDeniedError("You can only edit your own review.")

        ser = UpdatePatientReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        if "rating" in data:
            review.rating = data["rating"]
        if "comment" in data:
            review.comment = data["comment"].strip()
        review.save(update_fields=["rating", "comment", "updated_at", "version"])
        return Response(MyPatientReviewSerializer(review).data)

    def delete(self, request, public_id):
        raise PermissionDeniedError("Patient reviews cannot be deleted.")


class PatientReviewReportView(views.APIView):
    """Report a public review for abuse or sensitive medical details."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        review = get_object_or_404(PatientReview, public_id=public_id)
        ser = ReportPatientReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        review.moderation_status = "FLAGGED"
        review.report_reason = ser.validated_data["reason"].strip()
        review.save(update_fields=["moderation_status", "report_reason", "updated_at", "version"])
        return Response({"id": str(review.public_id), "moderation_status": review.moderation_status})


class AdminClinicalReviewListCreateView(views.APIView):
    """Authorized clinical reviewers list and flag suspected referral misconduct cases."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        _require_clinical_reviewer(request.user)
        status_filter = request.query_params.get("status")
        qs = ClinicalReviewCase.objects.select_related("practitioner", "penalty_event")
        if status_filter in ("PENDING", "CONFIRMED", "DISMISSED"):
            qs = qs.filter(status=status_filter)
        return Response({"results": ClinicalReviewCaseSerializer(qs[:100], many=True).data})

    def post(self, request):
        _require_clinical_reviewer(request.user)
        ser = FlagClinicalReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        practitioner = get_object_or_404(Practitioner, public_id=data["practitioner_id"])
        appointment = (
            get_object_or_404(Appointment, public_id=data["appointment_id"])
            if data.get("appointment_id")
            else None
        )
        referral = (
            get_object_or_404(Referral, public_id=data["referral_id"])
            if data.get("referral_id")
            else None
        )
        case = flag_clinical_review(
            practitioner,
            reason=data["reason"],
            flagged_by=request.user,
            appointment=appointment,
            referral=referral,
        )
        return Response(ClinicalReviewCaseSerializer(case).data, status=status.HTTP_201_CREATED)


class AdminClinicalReviewResolveView(views.APIView):
    """Authorized clinical reviewer confirms (applies penalty) or dismisses a pending case."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        _require_clinical_reviewer(request.user)
        case = get_object_or_404(ClinicalReviewCase, public_id=public_id)
        ser = ResolveClinicalReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        resolved = resolve_clinical_review(
            case,
            reviewer=request.user,
            confirm=data["confirm"],
            penalty_type=data["penalty_type"],
            decision_note=data["decision_note"],
        )
        return Response(ClinicalReviewCaseSerializer(resolved).data)


class AdminAccountabilityEventReverseView(views.APIView):
    """Authorized clinical reviewer overturns a penalty event and restores points."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        _require_clinical_reviewer(request.user)
        event = get_object_or_404(AccountabilityEvent, public_id=public_id)
        ser = ReverseEventSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        reversal = reverse_accountability_event(
            event,
            reviewer=request.user,
            reason=ser.validated_data["reason"],
        )
        return Response(AccountabilityEventAuditSerializer(reversal).data)


class AdminAccountabilityScoresView(views.APIView):
    """Authorized clinical reviewers view private doctor accountability scores & recent audit events."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        _require_clinical_reviewer(request.user)
        practitioners = Practitioner.objects.all().order_by("name")[:100]
        rows = []
        for p in practitioners:
            acc, _ = DoctorAccountability.objects.get_or_create(practitioner=p)
            rating = get_public_rating_summary(p)
            events = AccountabilityEvent.objects.filter(practitioner=p).order_by("-created_at")[:10]
            rows.append(
                {
                    "practitioner_id": str(p.public_id),
                    "practitioner_name": p.name,
                    "practitioner_name_bn": p.name_bn,
                    "registration_number": p.registration_number,
                    "score": acc.score,
                    "internal_band": acc.internal_band,
                    "average_rating": rating["average_rating"],
                    "review_count": rating["review_count"],
                    "recent_events": [
                        {
                            "id": str(ev.public_id),
                            "event_type": ev.event_type,
                            "points_delta": ev.points_delta,
                            "score_after": ev.score_after,
                            "reason": ev.reason,
                            "created_at": ev.created_at.isoformat(),
                            "is_reversed": hasattr(ev, "reversal") and ev.reversal is not None,
                        }
                        for ev in events
                    ],
                }
            )
        return Response({"results": rows})
