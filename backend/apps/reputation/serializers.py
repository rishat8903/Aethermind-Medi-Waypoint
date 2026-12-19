from rest_framework import serializers

from .models import AccountabilityEvent, ClinicalReviewCase, PatientReview


class PublicPatientReviewSerializer(serializers.ModelSerializer):
    """Public review serializer — never exposes patient identity or private doctor scores."""

    id = serializers.UUIDField(source="public_id", read_only=True)
    author_label = serializers.SerializerMethodField()
    practitioner_id = serializers.UUIDField(source="practitioner.public_id", read_only=True)
    practitioner_name = serializers.CharField(source="practitioner.name", read_only=True)

    class Meta:
        model = PatientReview
        fields = [
            "id",
            "practitioner_id",
            "practitioner_name",
            "rating",
            "comment",
            "author_label",
            "created_at",
            "updated_at",
        ]

    def get_author_label(self, obj) -> str:
        return "Verified Patient"


class MyPatientReviewSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    appointment_id = serializers.UUIDField(source="appointment.public_id", read_only=True)
    practitioner_id = serializers.UUIDField(source="practitioner.public_id", read_only=True)
    practitioner_name = serializers.CharField(source="practitioner.name", read_only=True)
    practitioner_name_bn = serializers.CharField(source="practitioner.name_bn", read_only=True)

    class Meta:
        model = PatientReview
        fields = [
            "id",
            "appointment_id",
            "practitioner_id",
            "practitioner_name",
            "practitioner_name_bn",
            "rating",
            "comment",
            "moderation_status",
            "created_at",
            "updated_at",
        ]


class CreatePatientReviewSerializer(serializers.Serializer):
    appointment_id = serializers.UUIDField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=2000, default="")


class UpdatePatientReviewSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class ReportPatientReviewSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=3, max_length=500)


class ClinicalReviewCaseSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    practitioner_id = serializers.UUIDField(source="practitioner.public_id", read_only=True)
    practitioner_name = serializers.CharField(source="practitioner.name", read_only=True)
    practitioner_registration = serializers.CharField(source="practitioner.registration_number", read_only=True)
    penalty_event_id = serializers.UUIDField(source="penalty_event.public_id", read_only=True, allow_null=True)

    class Meta:
        model = ClinicalReviewCase
        fields = [
            "id",
            "practitioner_id",
            "practitioner_name",
            "practitioner_registration",
            "reason",
            "status",
            "decision_note",
            "reviewed_at",
            "penalty_event_id",
            "created_at",
        ]


class FlagClinicalReviewSerializer(serializers.Serializer):
    practitioner_id = serializers.UUIDField()
    reason = serializers.CharField(min_length=5, max_length=2000)
    appointment_id = serializers.UUIDField(required=False, allow_null=True)
    referral_id = serializers.UUIDField(required=False, allow_null=True)


class ResolveClinicalReviewSerializer(serializers.Serializer):
    confirm = serializers.BooleanField()
    penalty_type = serializers.ChoiceField(
        choices=[
            "PENALTY_UNNECESSARY_REFERRAL",
            "PENALTY_OUTSIDE_SCOPE",
            "PENALTY_IGNORED_REFERRAL",
            "PENALTY_REPEATED_MISCONDUCT",
        ],
        required=False,
        default="PENALTY_OUTSIDE_SCOPE",
    )
    decision_note = serializers.CharField(required=False, allow_blank=True, max_length=2000, default="")


class ReverseEventSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=3, max_length=1000)


class AccountabilityEventAuditSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    practitioner_id = serializers.UUIDField(source="practitioner.public_id", read_only=True)
    reversed_event_id = serializers.UUIDField(source="reversed_event.public_id", read_only=True, allow_null=True)

    class Meta:
        model = AccountabilityEvent
        fields = [
            "id",
            "practitioner_id",
            "event_type",
            "reason",
            "reversed_event_id",
            "created_at",
        ]
