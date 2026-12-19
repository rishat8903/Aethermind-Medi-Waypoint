"""
Core business logic for the Clinical Accountability & Trust System:
- Private accountability scoring (rewards, confirmed penalties, reversals)
- Public verified patient rating summaries & internal Bayesian rating
- Private deterministic weighted doctor recommendation score
"""
from __future__ import annotations

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from django.utils import timezone

from apps.common.exceptions import TransitionNotAllowedError, ValidationError
from apps.organizations.models import Practitioner
from .models import (
    AccountabilityEvent,
    ClinicalReviewCase,
    DoctorAccountability,
    INITIAL_ACCOUNTABILITY_SCORE,
    MAX_ACCOUNTABILITY_SCORE,
    MIN_ACCOUNTABILITY_SCORE,
    PatientReview,
)

# Proposed initial scoring weights (configurable via code/clinical policy)
POINTS_APPROPRIATE_REFERRAL = 5
POINTS_URGENT_REFERRAL = 8
PENALTY_POINTS_BY_TYPE = {
    "PENALTY_UNNECESSARY_REFERRAL": -5,
    "PENALTY_OUTSIDE_SCOPE": -15,
    "PENALTY_IGNORED_REFERRAL": -20,
    "PENALTY_REPEATED_MISCONDUCT": -30,
}

# Bayesian prior for internal ranking (neutral prior so new doctors aren't penalized)
BAYESIAN_PRIOR_COUNT = 5
BAYESIAN_PRIOR_MEAN = 4.0

# Recommendation ranking weights (sum = 1.0)
WEIGHT_ACCOUNTABILITY = 0.45
WEIGHT_RATING = 0.25
WEIGHT_AVAILABILITY = 0.20
WEIGHT_LOCATION = 0.10


def _clamp_score(value: int) -> int:
    return max(MIN_ACCOUNTABILITY_SCORE, min(MAX_ACCOUNTABILITY_SCORE, value))


def get_or_create_accountability(practitioner: Practitioner) -> DoctorAccountability:
    obj, _ = DoctorAccountability.objects.get_or_create(
        practitioner=practitioner,
        defaults={"score": INITIAL_ACCOUNTABILITY_SCORE},
    )
    return obj


@transaction.atomic
def apply_accountability_event(
    practitioner: Practitioner,
    *,
    event_type: str,
    points_delta: int,
    reason: str,
    idempotency_key: str | None = None,
    referral=None,
    appointment=None,
    encounter=None,
    reviewed_by=None,
    reversed_event: AccountabilityEvent | None = None,
) -> AccountabilityEvent:
    """
    Atomically adjust a practitioner's private accountability score and append an audit event.
    If `idempotency_key` already exists, returns the existing event without double-applying.
    """
    if idempotency_key:
        existing = AccountabilityEvent.objects.filter(idempotency_key=idempotency_key).first()
        if existing is not None:
            return existing

    # Lock the accountability row for concurrency safety
    accountability, _ = DoctorAccountability.objects.get_or_create(
        practitioner=practitioner,
        defaults={"score": INITIAL_ACCOUNTABILITY_SCORE},
    )
    accountability = DoctorAccountability.objects.select_for_update().get(pk=accountability.pk)

    new_score = _clamp_score(accountability.score + points_delta)
    accountability.score = new_score
    accountability.save(update_fields=["score", "updated_at", "version"])

    try:
        event = AccountabilityEvent.objects.create(
            practitioner=practitioner,
            event_type=event_type,
            points_delta=points_delta,
            score_after=new_score,
            reason=reason,
            idempotency_key=idempotency_key,
            referral=referral,
            appointment=appointment,
            encounter=encounter,
            reviewed_by=reviewed_by,
            reversed_event=reversed_event,
        )
    except IntegrityError:
        if idempotency_key:
            return AccountabilityEvent.objects.get(idempotency_key=idempotency_key)
        raise
    return event


def reward_appropriate_referral(referral, *, urgent: bool = False) -> AccountabilityEvent | None:
    """
    Reward the sending practitioner for a verified appropriate referral.
    Idempotent per referral so repeated transitions never double-reward.
    """
    practitioner = getattr(referral, "sender_practitioner", None)
    if practitioner is None:
        return None
    is_urgent = urgent or getattr(referral, "urgency", "") in ("urgent", "emergency")
    event_type = "REWARD_URGENT_REFERRAL" if is_urgent else "REWARD_REFERRAL"
    delta = POINTS_URGENT_REFERRAL if is_urgent else POINTS_APPROPRIATE_REFERRAL
    return apply_accountability_event(
        practitioner,
        event_type=event_type,
        points_delta=delta,
        reason=f"Verified appropriate {'urgent ' if is_urgent else ''}referral ({referral.public_id}).",
        idempotency_key=f"referral_reward:{referral.pk}",
        referral=referral,
    )


def flag_clinical_review(
    practitioner: Practitioner,
    *,
    reason: str,
    flagged_by=None,
    appointment=None,
    encounter=None,
    referral=None,
) -> ClinicalReviewCase:
    """Create a pending clinical review case without deducting any points."""
    if not reason or not reason.strip():
        raise ValidationError("A clinical reason is required to flag a review case.")
    return ClinicalReviewCase.objects.create(
        practitioner=practitioner,
        reason=reason.strip(),
        flagged_by=flagged_by,
        appointment=appointment,
        encounter=encounter,
        referral=referral,
        status="PENDING",
    )


@transaction.atomic
def resolve_clinical_review(
    case: ClinicalReviewCase,
    *,
    reviewer,
    confirm: bool,
    penalty_type: str = "PENALTY_OUTSIDE_SCOPE",
    decision_note: str = "",
) -> ClinicalReviewCase:
    """
    Resolve a pending clinical review case.
    - confirm=True: marks CONFIRMED and applies the corresponding penalty atomically.
    - confirm=False: marks DISMISSED with no score deduction.
    """
    case = ClinicalReviewCase.objects.select_for_update().get(pk=case.pk)
    if case.status != "PENDING":
        raise TransitionNotAllowedError("Clinical review case has already been resolved.")

    case.reviewer = reviewer
    case.decision_note = decision_note.strip()
    case.reviewed_at = timezone.now()

    if confirm:
        if penalty_type not in PENALTY_POINTS_BY_TYPE:
            raise ValidationError(f"Unsupported penalty_type: {penalty_type}")
        delta = PENALTY_POINTS_BY_TYPE[penalty_type]
        event = apply_accountability_event(
            case.practitioner,
            event_type=penalty_type,
            points_delta=delta,
            reason=case.decision_note or case.reason,
            idempotency_key=f"clinical_review_penalty:{case.pk}",
            referral=case.referral,
            appointment=case.appointment,
            encounter=case.encounter,
            reviewed_by=reviewer,
        )
        case.status = "CONFIRMED"
        case.penalty_event = event
    else:
        case.status = "DISMISSED"

    case.save(update_fields=["status", "reviewer", "decision_note", "reviewed_at", "penalty_event", "updated_at", "version"])
    return case


@transaction.atomic
def reverse_accountability_event(
    event: AccountabilityEvent,
    *,
    reviewer,
    reason: str,
) -> AccountabilityEvent:
    """Overturn a previously applied penalty and restore the deducted points."""
    if event.points_delta >= 0:
        raise ValidationError("Only penalty events (negative points) can be reversed.")
    if hasattr(event, "reversal") and event.reversal is not None:
        return event.reversal
    return apply_accountability_event(
        event.practitioner,
        event_type="REVERSAL",
        points_delta=-event.points_delta,
        reason=reason.strip() or f"Overturned penalty event {event.public_id}.",
        idempotency_key=f"reversal:{event.pk}",
        referral=event.referral,
        appointment=event.appointment,
        encounter=event.encounter,
        reviewed_by=reviewer,
        reversed_event=event,
    )


def get_public_rating_summary(practitioner: Practitioner) -> dict:
    """Public arithmetic rating summary (never includes private accountability score)."""
    published = PatientReview.objects.filter(
        practitioner=practitioner,
        moderation_status="PUBLISHED",
    )
    agg = published.aggregate(avg=Avg("rating"), total=Count("id"))
    counts = {str(star): 0 for star in range(1, 6)}
    for row in published.values("rating").annotate(c=Count("id")):
        counts[str(row["rating"])] = row["c"]
    total = agg["total"] or 0
    avg = round(float(agg["avg"]), 2) if total > 0 and agg["avg"] is not None else None
    return {
        "average_rating": avg,
        "review_count": total,
        "distribution": counts,
    }


def get_bayesian_rating(practitioner: Practitioner) -> float:
    """Internal Bayesian weighted rating in [1.0, 5.0] for fair ranking."""
    published = PatientReview.objects.filter(
        practitioner=practitioner,
        moderation_status="PUBLISHED",
    )
    agg = published.aggregate(avg=Avg("rating"), total=Count("id"))
    n = agg["total"] or 0
    if n == 0 or agg["avg"] is None:
        return BAYESIAN_PRIOR_MEAN
    total_sum = float(agg["avg"]) * n
    return (BAYESIAN_PRIOR_COUNT * BAYESIAN_PRIOR_MEAN + total_sum) / (BAYESIAN_PRIOR_COUNT + n)


def compute_recommendation_score(
    practitioner: Practitioner,
    *,
    accountability_score: int | None = None,
    bayesian_rating: float | None = None,
    has_quote: bool = False,
    quote_days_away: int | None = None,
    same_area: bool = False,
) -> float:
    """
    Private deterministic weighted ranking score in [0.0, 1.0].
    - Accountability: 45% (normalized from [0, 150])
    - Patient satisfaction (Bayesian): 25% (normalized from [1, 5])
    - Availability: 20% (1.0 if today, decays over 7 days, 0.0 if no quote)
    - Location convenience: 10% (1.0 if same area, 0.5 otherwise)
    """
    if accountability_score is None:
        acc = getattr(practitioner, "accountability", None)
        accountability_score = acc.score if acc is not None else INITIAL_ACCOUNTABILITY_SCORE
    if bayesian_rating is None:
        bayesian_rating = get_bayesian_rating(practitioner)

    norm_acc = max(0.0, min(1.0, accountability_score / float(MAX_ACCOUNTABILITY_SCORE)))
    norm_rating = max(0.0, min(1.0, (bayesian_rating - 1.0) / 4.0))

    if not has_quote:
        norm_avail = 0.0
    elif quote_days_away is None or quote_days_away <= 0:
        norm_avail = 1.0
    else:
        norm_avail = max(0.2, 1.0 - (min(quote_days_away, 7) / 10.0))

    norm_loc = 1.0 if same_area else 0.5

    return round(
        norm_acc * WEIGHT_ACCOUNTABILITY
        + norm_rating * WEIGHT_RATING
        + norm_avail * WEIGHT_AVAILABILITY
        + norm_loc * WEIGHT_LOCATION,
        6,
    )
