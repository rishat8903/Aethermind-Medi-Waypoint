from django.db import models
from django.conf import settings
from apps.common.models import TimeStamped

class ChamberSession(TimeStamped):
    practitioner_role = models.ForeignKey(
        "organizations.PractitionerRole",
        on_delete=models.CASCADE,
        related_name="chamber_sessions",
    )
    weekday = models.PositiveSmallIntegerField(db_index=True)  # 0=Mon .. 6=Sun
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_serials = models.PositiveSmallIntegerField(default=25)
    active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="chamber_session_end_after_start",
            ),
            models.CheckConstraint(
                condition=models.Q(max_serials__gte=1),
                name="chamber_session_max_serials_gte_1",
            ),
        ]

    def __str__(self):
        return f"ChamberSession({self.practitioner_role_id}, wd={self.weekday}, {self.start_time}-{self.end_time})"


class DoctorLeave(TimeStamped):
    practitioner_role = models.ForeignKey(
        "organizations.PractitionerRole",
        on_delete=models.CASCADE,
        related_name="leave_days",
    )
    date = models.DateField(db_index=True)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["date"]
        constraints = [
            models.UniqueConstraint(
                fields=["practitioner_role", "date"],
                name="unique_leave_per_role_date",
            )
        ]

    def __str__(self):
        return f"DoctorLeave({self.practitioner_role_id}, {self.date})"


class Schedule(TimeStamped):
    practitioner_role = models.ForeignKey(
        "organizations.PractitionerRole",
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    recurrence_rules = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["practitioner_role"],
                name="unique_schedule_per_role",
            )
        ]

    def __str__(self):
        return f"Schedule for {self.practitioner_role}"


class Slot(TimeStamped):
    """
    Slot model per MASTERPLAN §5.1 / BACKEND §4.4.
    States: AVAILABLE | HELD | BOOKED | BLOCKED
    """
    STATE_CHOICES = [
        ("AVAILABLE", "Available"),
        ("HELD", "Held"),
        ("BOOKED", "Booked"),
        ("BLOCKED", "Blocked"),
    ]

    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name="slots")
    chamber_session = models.ForeignKey(
        ChamberSession,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="slots",
    )
    slot_date = models.DateField(null=True, blank=True, db_index=True)
    serial_number = models.PositiveSmallIntegerField(null=True, blank=True)
    start = models.DateTimeField(db_index=True)
    end = models.DateTimeField(db_index=True)
    state = models.CharField(max_length=20, choices=STATE_CHOICES, default="AVAILABLE", db_index=True)

    class Meta:
        ordering = ["start"]
        constraints = [
            models.UniqueConstraint(
                fields=["chamber_session", "start"],
                condition=models.Q(chamber_session__isnull=False),
                name="unique_slot_per_session_start",
            ),
            models.UniqueConstraint(
                fields=["chamber_session", "slot_date", "serial_number"],
                condition=models.Q(chamber_session__isnull=False),
                name="unique_serial_per_session_day",
            ),
        ]

    def __str__(self):
        return f"Slot({self.start} - {self.end}, {self.state})"


class Appointment(TimeStamped):
    """
    Appointment model per MASTERPLAN §5.1 / BACKEND §4.4.
    Enforces partial unique index on slot for active appointments.
    """
    STATE_CHOICES = [
        ("REQUESTED", "Requested"),
        ("CONFIRMED", "Confirmed"),
        ("ALTERNATE_SLOT_PROPOSED", "Alternate Slot Proposed"),
        ("PATIENT_ACCEPTED", "Patient Accepted"),
        ("DECLINED", "Declined"),
        ("EXPIRED", "Expired"),
        ("CANCELLED", "Cancelled"),
        ("COMPLETED", "Completed"),
        ("NO_SHOW", "No Show"),
    ]

    SOURCE_CHOICES = [
        ("app", "App"),
        ("voice", "Voice"),
        ("desk", "Desk"),
        ("referral", "Referral"),
    ]

    patient = models.ForeignKey("identity.Patient", on_delete=models.CASCADE, related_name="appointments")
    practitioner = models.ForeignKey("organizations.Practitioner", on_delete=models.CASCADE, related_name="appointments")
    facility = models.ForeignKey("organizations.Facility", on_delete=models.CASCADE, related_name="appointments")
    slot = models.ForeignKey(Slot, on_delete=models.PROTECT, related_name="appointments")
    referral = models.ForeignKey(
        "referrals.Referral",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="appointments",
    )
    original_slot = models.ForeignKey(
        Slot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alternate_appointments",
    )
    state = models.CharField(max_length=30, choices=STATE_CHOICES, default="REQUESTED", db_index=True)
    booking_code = models.CharField(max_length=6, null=True, blank=True, unique=True)
    contact_name = models.CharField(max_length=150, blank=True)
    contact_phone = models.CharField(max_length=11, blank=True, db_index=True)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="app")
    idempotency_key = models.CharField(max_length=80, null=True, blank=True, unique=True)
    triage_session_id = models.UUIDField(null=True, blank=True)
    # Snapshot of the AI triage level when the request was made (an AI draft, never a diagnosis); null = not assessed.
    triage_level = models.CharField(max_length=10, null=True, blank=True)
    decline_reason = models.TextField(blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    fhir_id = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    fhir_sync_status = models.CharField(max_length=20, default="NOT_REQUIRED")
    pending_action = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["slot"],
                condition=models.Q(state__in=["REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED"]),
                name="unique_active_appointment_per_slot",
            ),
            models.UniqueConstraint(
                fields=["referral"],
                condition=models.Q(referral__isnull=False) & ~models.Q(state__in=["DECLINED", "CANCELLED", "EXPIRED"]),
                name="one_active_appointment_per_referral",
            ),
        ]

    def __str__(self):
        return f"Appointment({self.public_id}, {self.state}, patient={self.patient_id})"

