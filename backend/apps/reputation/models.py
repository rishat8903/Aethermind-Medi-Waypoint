from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.models import TimeStamped

INITIAL_ACCOUNTABILITY_SCORE = 100
MIN_ACCOUNTABILITY_SCORE = 0
MAX_ACCOUNTABILITY_SCORE = 150


class DoctorAccountability(TimeStamped):
    """
    Private internal accountability score per Practitioner (never exposed publicly).
    Every new and existing doctor starts at 100 points, bounded to [0, 150].
    """

    practitioner = models.OneToOneField(
        "organizations.Practitioner",
        on_delete=models.CASCADE,
        related_name="accountability",
    )
    score = models.IntegerField(
        default=INITIAL_ACCOUNTABILITY_SCORE,
        validators=[
            MinValueValidator(MIN_ACCOUNTABILITY_SCORE),
            MaxValueValidator(MAX_ACCOUNTABILITY_SCORE),
        ],
    )

    class Meta:
        verbose_name_plural = "Doctor accountabilities"

    @property
    def internal_band(self) -> str:
        if self.score >= 130:
            return "excellent"
        if self.score >= 110:
            return "good"
        if self.score >= 90:
            return "standard"
        if self.score >= 70:
            return "concerning"
        if self.score >= 50:
            return "poor"
        return "critical"

    def __str__(self) -> str:
        return f"Accountability(practitioner={self.practitioner_id}, band={self.internal_band})"


class AccountabilityEvent(TimeStamped):
    """
    Append-only audit ledger of every reward, penalty, and reversal.
    Idempotency key prevents duplicate rewards or deductions for the same workflow event.
    """

    EVENT_TYPES = [
        ("REWARD_REFERRAL", "Appropriate referral reward"),
        ("REWARD_URGENT_REFERRAL", "Appropriate urgent referral reward"),
        ("PENALTY_UNNECESSARY_REFERRAL", "Unnecessary referral penalty"),
        ("PENALTY_OUTSIDE_SCOPE", "Treating outside expertise penalty"),
        ("PENALTY_IGNORED_REFERRAL", "Ignored clinically necessary referral penalty"),
        ("PENALTY_REPEATED_MISCONDUCT", "Repeated confirmed referral misconduct penalty"),
        ("REVERSAL", "Overturned penalty reversal"),
    ]

    practitioner = models.ForeignKey(
        "organizations.Practitioner",
        on_delete=models.CASCADE,
        related_name="accountability_events",
    )
    event_type = models.CharField(max_length=40, choices=EVENT_TYPES, db_index=True)
    points_delta = models.IntegerField()
    score_after = models.IntegerField()
    reason = models.TextField()
    idempotency_key = models.CharField(max_length=120, unique=True, null=True, blank=True)
    referral = models.ForeignKey(
        "referrals.Referral",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accountability_events",
    )
    appointment = models.ForeignKey(
        "scheduling.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accountability_events",
    )
    encounter = models.ForeignKey(
        "records.Encounter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accountability_events",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_accountability_events",
    )
    reversed_event = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversal",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"AccountabilityEvent({self.practitioner_id}, {self.event_type}, {self.points_delta:+d})"


class ClinicalReviewCase(TimeStamped):
    """
    Authorized clinical review case for suspected inappropriate treatment or referral misconduct.
    No points are deducted until a qualified reviewer confirms the case.
    """

    STATUS_CHOICES = [
        ("PENDING", "Pending clinical review"),
        ("CONFIRMED", "Confirmed misconduct"),
        ("DISMISSED", "Dismissed"),
    ]

    practitioner = models.ForeignKey(
        "organizations.Practitioner",
        on_delete=models.CASCADE,
        related_name="clinical_review_cases",
    )
    appointment = models.ForeignKey(
        "scheduling.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clinical_review_cases",
    )
    encounter = models.ForeignKey(
        "records.Encounter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clinical_review_cases",
    )
    referral = models.ForeignKey(
        "referrals.Referral",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clinical_review_cases",
    )
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING", db_index=True)
    flagged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flagged_clinical_review_cases",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_clinical_review_cases",
    )
    decision_note = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    penalty_event = models.OneToOneField(
        AccountabilityEvent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clinical_review_case",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"ClinicalReviewCase({self.public_id}, {self.status})"


class PatientReview(TimeStamped):
    """
    Public, verified patient rating & review for a completed appointment.
    Patient identity is kept private in public responses (shown as 'Verified Patient').
    """

    MODERATION_CHOICES = [
        ("PUBLISHED", "Published"),
        ("FLAGGED", "Flagged for moderation"),
        ("HIDDEN", "Hidden"),
    ]

    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="doctor_reviews",
    )
    practitioner = models.ForeignKey(
        "organizations.Practitioner",
        on_delete=models.CASCADE,
        related_name="patient_reviews",
    )
    appointment = models.OneToOneField(
        "scheduling.Appointment",
        on_delete=models.CASCADE,
        related_name="patient_review",
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True, max_length=2000)
    moderation_status = models.CharField(
        max_length=20,
        choices=MODERATION_CHOICES,
        default="PUBLISHED",
        db_index=True,
    )
    report_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"PatientReview(practitioner={self.practitioner_id}, rating={self.rating})"
