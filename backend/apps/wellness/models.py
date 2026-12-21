from django.db import models
from django.db.models import Q
from apps.common.models import TimeStamped

GOAL_CHOICES = [
    ("", "Not selected"),
    ("sleep", "Sleep routine"),
    ("activity", "Daily activity"),
    ("nutrition", "Balanced meals"),
    ("hydration", "Hydration"),
    ("routine", "Everyday routine"),
]

SOURCE_CHOICES = [
    ("patient_manual", "Patient manual"),
]


class WellnessProfile(TimeStamped):
    patient = models.OneToOneField(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="wellness_profile",
    )
    opted_in = models.BooleanField(default=False)
    opted_in_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    primary_goal = models.CharField(max_length=32, choices=GOAL_CHOICES, blank=True, default="")
    preferred_locale = models.CharField(
        max_length=5,
        choices=[("bn", "Bangla"), ("en", "English")],
        default="bn",
    )

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"WellnessProfile(patient={self.patient_id}, opted_in={self.opted_in})"


class WellnessCheckIn(TimeStamped):
    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="wellness_checkins",
    )
    observed_date = models.DateField(db_index=True)
    sleep_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    activity_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    goal_focus = models.CharField(max_length=32, choices=GOAL_CHOICES, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")
    source = models.CharField(max_length=32, choices=SOURCE_CHOICES, default="patient_manual")
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-observed_date", "-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "observed_date"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_wellness_checkin_per_day",
            )
        ]

    def __str__(self):
        return f"WellnessCheckIn(patient={self.patient_id}, date={self.observed_date})"


MEAL_TYPE_CHOICES = [
    ("breakfast", "Breakfast"),
    ("lunch", "Lunch"),
    ("dinner", "Dinner"),
    ("snack", "Snack"),
]

PORTION_CERTAINTY_CHOICES = [
    ("confirmed", "Confirmed"),
    ("uncertain", "Uncertain"),
]


class MealEntry(TimeStamped):
    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="wellness_meals",
    )
    observed_date = models.DateField(db_index=True)
    meal_type = models.CharField(max_length=16, choices=MEAL_TYPE_CHOICES, default="lunch")
    description = models.CharField(max_length=300)
    portion_note = models.CharField(max_length=120, blank=True, default="")
    portion_certainty = models.CharField(
        max_length=16,
        choices=PORTION_CERTAINTY_CHOICES,
        default="uncertain",
    )
    source = models.CharField(max_length=32, choices=SOURCE_CHOICES, default="patient_manual")
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-observed_date", "-created_at"]

    def __str__(self):
        return f"MealEntry(patient={self.patient_id}, date={self.observed_date}, type={self.meal_type})"


class WellnessShareGrant(TimeStamped):
    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="wellness_shares",
    )
    practitioner = models.ForeignKey(
        "organizations.Practitioner",
        on_delete=models.CASCADE,
        related_name="received_wellness_shares",
    )
    include_summary = models.BooleanField(default=True)
    include_meals = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"WellnessShareGrant(patient={self.patient_id}, practitioner={self.practitioner_id})"


class ProfessionalWellnessPlan(TimeStamped):
    REVIEW_STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
    ]

    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="professional_wellness_plans",
    )
    author = models.ForeignKey(
        "organizations.Practitioner",
        on_delete=models.PROTECT,
        related_name="authored_wellness_plans",
    )
    title = models.CharField(max_length=160)
    guidance = models.TextField()
    review_status = models.CharField(max_length=24, choices=REVIEW_STATUS_CHOICES, default="published")
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return f"ProfessionalWellnessPlan(patient={self.patient_id}, author={self.author_id})"
