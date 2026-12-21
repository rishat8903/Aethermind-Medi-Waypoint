from datetime import timedelta
from django.utils import timezone
from rest_framework import serializers
from .models import (
    GOAL_CHOICES,
    MEAL_TYPE_CHOICES,
    PORTION_CERTAINTY_CHOICES,
    MealEntry,
    WellnessCheckIn,
    WellnessProfile,
)

VALID_GOALS = {choice[0] for choice in GOAL_CHOICES}
VALID_MEAL_TYPES = {choice[0] for choice in MEAL_TYPE_CHOICES}
VALID_PORTION_CERTAINTY = {choice[0] for choice in PORTION_CERTAINTY_CHOICES}

AUDIT_OPENINGS = {
    "routine": {"bn": "ঘুম থেকে ওঠার পর আপনার দিনের প্রথম ঘণ্টাটা সাধারণত কীভাবে কাটে?",
                "en": "How do you usually spend the first hour after waking up?"},
    "sleep": {"bn": "গত রাতে কখন ঘুমিয়েছিলেন, আর সকালে কখন উঠেছেন?",
              "en": "When did you fall asleep last night, and when did you wake up?"},
    "activity": {"bn": "সাধারণত দিনের কোন সময়ে হাঁটা বা ব্যায়ামের সুযোগ পান?",
                 "en": "When do you usually find time to walk or exercise?"},
    "nutrition": {"bn": "আজ প্রথম বেলায় কী কী খেয়েছেন?",
                  "en": "What did you have for your first meal today?"},
    "hydration": {"bn": "আজ সকাল থেকে এখন পর্যন্ত আনুমানিক কত গ্লাস পানি পান করেছেন?",
                  "en": "About how many glasses of water have you had since waking up?"},
    "": {"bn": "আজ কোন অভ্যাস নিয়ে কথা বলতে চান?", "en": "Which habit would you like to talk about today?"},
}


class WellnessProfileSerializer(serializers.ModelSerializer):
    opening = serializers.SerializerMethodField()

    def get_opening(self, obj) -> dict:
        return AUDIT_OPENINGS[obj.primary_goal]

    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = WellnessProfile
        fields = [
            "id",
            "opted_in",
            "opted_in_at",
            "withdrawn_at",
            "primary_goal",
            "opening",
            "preferred_locale",
            "version",
            "updated_at",
        ]
        read_only_fields = ["id", "opted_in_at", "withdrawn_at", "version", "updated_at"]


class WellnessProfileWriteSerializer(serializers.Serializer):
    opted_in = serializers.BooleanField(required=False)
    primary_goal = serializers.ChoiceField(choices=list(VALID_GOALS), required=False)
    preferred_locale = serializers.ChoiceField(choices=["bn", "en"], required=False)
    expected_version = serializers.IntegerField(min_value=1, required=False)


class WellnessCheckInSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = WellnessCheckIn
        fields = [
            "id",
            "observed_date",
            "sleep_minutes",
            "activity_minutes",
            "goal_focus",
            "note",
            "source",
            "version",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "source", "version", "created_at", "updated_at"]


class WellnessCheckInWriteSerializer(serializers.Serializer):
    observed_date = serializers.DateField(required=False)
    sleep_minutes = serializers.IntegerField(min_value=0, max_value=1440, required=False, allow_null=True)
    activity_minutes = serializers.IntegerField(min_value=0, max_value=1440, required=False, allow_null=True)
    goal_focus = serializers.ChoiceField(choices=list(VALID_GOALS), required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
    expected_version = serializers.IntegerField(min_value=1, required=False)

    def validate_observed_date(self, value):
        today = timezone.localdate()
        if value > today + timedelta(days=1):
            raise serializers.ValidationError("Observed date cannot be in the future.")
        if value < today - timedelta(days=365):
            raise serializers.ValidationError("Observed date cannot be older than 365 days.")
        return value


class MealEntrySerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = MealEntry
        fields = [
            "id",
            "observed_date",
            "meal_type",
            "description",
            "portion_note",
            "portion_certainty",
            "source",
            "version",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "source", "version", "created_at", "updated_at"]


class MealEntryWriteSerializer(serializers.Serializer):
    observed_date = serializers.DateField(required=False)
    meal_type = serializers.ChoiceField(choices=list(VALID_MEAL_TYPES), required=False, default="lunch")
    description = serializers.CharField(min_length=1, max_length=300, required=True)
    portion_note = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    portion_certainty = serializers.ChoiceField(
        choices=list(VALID_PORTION_CERTAINTY),
        required=False,
        default="uncertain",
    )
    expected_version = serializers.IntegerField(min_value=1, required=False)

    def validate_observed_date(self, value):
        today = timezone.localdate()
        if value > today + timedelta(days=1):
            raise serializers.ValidationError("Observed date cannot be in the future.")
        if value < today - timedelta(days=365):
            raise serializers.ValidationError("Observed date cannot be older than 365 days.")
        return value
