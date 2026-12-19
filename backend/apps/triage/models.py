import uuid
from django.conf import settings
from django.db import models
from apps.common.models import TimeStamped


class AgentSettings(TimeStamped):
    service_name = models.CharField(max_length=150, default="Medi Waypoint")
    agent_name = models.CharField(max_length=80, default="সাথী")
    greeting_bn = models.TextField(
        default="আসসালামু আলাইকুম, স্বাগতম। ডাক্তারের সিরিয়াল বা হাসপাতালের যেকোনো তথ্যের জন্য বলুন আমি কীভাবে সাহায্য করতে পারি?"
    )
    greeting_en = models.TextField(
        default="Assalamu Alaikum, welcome. How can I help you with doctor serials or hospital information today?"
    )
    extra_rules = models.TextField(blank=True)
    front_desk_number = models.CharField(max_length=30, blank=True, default="01700000000")
    front_desk_extension = models.CharField(max_length=16, blank=True, default="")

    def __str__(self):
        return f"AgentSettings({self.service_name} / {self.agent_name})"

class RuleSet(TimeStamped):
    version = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, default="approved")  # draft | approved | retired
    approved_by = models.CharField(max_length=255, default="Clinician Review Board")
    approved_at = models.DateTimeField(auto_now_add=True)
    rules = models.JSONField(default=list)

    def __str__(self):
        return f"RuleSet(v{self.version}, {self.status})"


class TriageSession(TimeStamped):
    """
    TriageSession model per MASTERPLAN §5.3 / BACKEND §4.5, §8.
    """
    STATE_CHOICES = [
        ("CREATED", "Created"),
        ("ACTIVE", "Active"),
        ("PAUSED", "Paused"),
        ("EMERGENCY_PATHWAY", "Emergency Pathway"),
        ("SUMMARY_PENDING_REVIEW", "Summary Pending Review"),
        ("CONFIRMED_BY_PATIENT", "Confirmed by Patient"),
        ("ENDED_BY_PATIENT", "Ended by Patient"),
        ("ABANDONED", "Abandoned"),
    ]

    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triage_sessions",
    )
    language = models.CharField(max_length=5, default="bn")  # bn | en
    mode = models.CharField(max_length=10, default="text")   # voice | text
    triage_disclosure_version = models.CharField(max_length=50)
    triage_disclosure_accepted_at = models.DateTimeField()
    state = models.CharField(max_length=30, choices=STATE_CHOICES, default="CREATED", db_index=True)
    ruleset_version = models.CharField(max_length=50, default="1.0.0")
    kb_version = models.CharField(max_length=50, default="1.0.0")
    model_version = models.CharField(max_length=50, default="v1")
    provider = models.CharField(max_length=50, default="internal")
    provider_session_ref = models.CharField(max_length=100, default=uuid.uuid4)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    ended_reason = models.CharField(max_length=40, blank=True, default="")
    last_activity_at = models.DateTimeField(null=True, blank=True, db_index=True)
    booking_state = models.JSONField(default=dict, blank=True)
    needs_human = models.BooleanField(default=False, db_index=True)
    handoff_reason = models.CharField(max_length=40, blank=True, default="")
    claimed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="claimed_calls",
    )
    claimed_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    staff_summary = models.TextField(blank=True, default="")
    recording_consent = models.BooleanField(default=False)
    recording_key = models.CharField(max_length=255, blank=True, default="")
    recording_seconds = models.PositiveIntegerField(null=True, blank=True)
    voice_stack = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"TriageSession({self.public_id}, {self.state}, {self.language})"


class Turn(TimeStamped):
    session = models.ForeignKey(TriageSession, on_delete=models.CASCADE, related_name="turns")
    role = models.CharField(max_length=20)  # patient | assistant | system
    text = models.TextField()
    language_detected = models.CharField(max_length=10, default="bn")
    red_flag_hits = models.JSONField(default=list, blank=True)
    passage_ids = models.JSONField(default=list, blank=True)  # knowledge passages shown to the model for this reply (BACKEND §4.5)
    response_policy = models.CharField(max_length=30, default="question")  # grounded | declined | emergency | question
    provider_event_id = models.CharField(max_length=120, null=True, blank=True, unique=True)
    llm_model = models.CharField(max_length=80, blank=True, default="")
    stt_model = models.CharField(max_length=80, null=True, blank=True)
    tts_model = models.CharField(max_length=80, null=True, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["at"]

    def __str__(self):
        return f"Turn({self.role} in {self.session_id})"


class TriageSummary(TimeStamped):
    session = models.OneToOneField(TriageSession, on_delete=models.CASCADE, related_name="summary")
    patient_words = models.TextField(blank=True)
    structured_fields = models.JSONField(default=dict)
    guidance_given = models.TextField(blank=True)
    patient_confirmed_at = models.DateTimeField(null=True, blank=True)
    patient_edits = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"TriageSummary for {self.session_id}"


class CallEvent(models.Model):
    session = models.ForeignKey(TriageSession, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=60, db_index=True)
    detail = models.JSONField(default=dict, blank=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["at", "id"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("CallEvent is append-only and cannot be updated.")
        super().save(*args, **kwargs)


class CallFacilityLink(TimeStamped):
    KIND_CHOICES = [
        ("offered", "Offered"),
        ("booked", "Booked"),
        ("referred", "Referred"),
        ("handoff", "Handoff"),
    ]
    session = models.ForeignKey(TriageSession, on_delete=models.CASCADE, related_name="facility_links")
    facility = models.ForeignKey("organizations.Facility", on_delete=models.CASCADE, related_name="call_links")
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["session", "facility", "kind"], name="unique_call_facility_link_kind")
        ]

