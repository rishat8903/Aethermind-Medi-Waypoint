from django.db import models
from django.db.models import Q
from apps.common.models import TimeStamped

AUDIENCE_CHOICES = [
    ("patient", "Patient"),
    ("facility", "Facility"),
]

SUBSCRIPTION_STATUS_CHOICES = [
    ("pending", "Pending"),
    ("active", "Active"),
    ("expired", "Expired"),
    ("refunded", "Refunded"),
]

PAYMENT_STATUS_CHOICES = [
    ("pending", "Pending"),
    ("verified", "Verified"),
    ("failed", "Failed"),
    ("refunded", "Refunded"),
]


class Plan(TimeStamped):
    code = models.CharField(max_length=64, unique=True, db_index=True)
    audience = models.CharField(max_length=16, choices=AUDIENCE_CHOICES)
    name_en = models.CharField(max_length=120)
    name_bn = models.CharField(max_length=120)
    amount_bdt = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="BDT")
    duration_days = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["audience", "amount_bdt"]

    def __str__(self):
        return f"Plan({self.code}, {self.amount_bdt} {self.currency})"


class Subscription(TimeStamped):
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    patient = models.ForeignKey(
        "identity.Patient",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    facility = models.ForeignKey(
        "organizations.Facility",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    status = models.CharField(max_length=16, choices=SUBSCRIPTION_STATUS_CHOICES, default="pending", db_index=True)
    cancel_at_period_end = models.BooleanField(default=False)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True, db_index=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(patient__isnull=False) & Q(facility__isnull=True))
                    | (Q(patient__isnull=True) & Q(facility__isnull=False))
                ),
                name="subscription_exactly_one_owner",
            )
        ]

    def __str__(self):
        return f"Subscription({self.public_id}, {self.plan.code}, {self.status})"


class PaymentLedger(TimeStamped):
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="payments")
    provider = models.CharField(max_length=32, default="sandbox")
    provider_event_id = models.CharField(max_length=128, unique=True, null=True, blank=True)
    provider_txn_id = models.CharField(max_length=128, unique=True, null=True, blank=True)
    amount_bdt = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="BDT")
    status = models.CharField(max_length=16, choices=PAYMENT_STATUS_CHOICES, default="pending", db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"PaymentLedger({self.public_id}, {self.amount_bdt} {self.currency}, {self.status})"
