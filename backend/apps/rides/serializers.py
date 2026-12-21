"""DRF serializers for Medi-Ride bookings, quotes, drivers, and read-only appointment arrival badge."""
from rest_framework import serializers

from apps.directory.utils import area_hierarchy
from apps.workflow.engine import compute_allowed_actions
from .models import RideBooking, RideDriver, VEHICLE_TYPE_CHOICES
from .transitions import NEXT_DEMO_ACTION, RIDE_TRANSITIONS


class RideDriverSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    area = serializers.SerializerMethodField()

    class Meta:
        model = RideDriver
        fields = [
            "id",
            "name",
            "name_bn",
            "phone",
            "vehicle_type",
            "vehicle_model",
            "vehicle_plate",
            "area",
            "wheelchair_accessible",
            "oxygen_equipped",
            "verified",
            "active",
            "rating_avg",
            "trips_completed",
        ]

    def get_area(self, obj):
        return area_hierarchy(obj.area)


class RideSummarySerializer(serializers.ModelSerializer):
    """Compact privacy-safe ride status badge embedded on AppointmentSerializer for patient/clinician awareness."""

    id = serializers.UUIDField(source="public_id", read_only=True)
    driver_name = serializers.CharField(source="driver.name", read_only=True, allow_null=True)
    driver_name_bn = serializers.CharField(source="driver.name_bn", read_only=True, allow_null=True)
    vehicle_plate = serializers.CharField(source="driver.vehicle_plate", read_only=True, allow_null=True)

    class Meta:
        model = RideBooking
        fields = [
            "id",
            "state",
            "vehicle_type",
            "scheduled_pickup_at",
            "estimated_fare_bdt",
            "round_trip",
            "driver_name",
            "driver_name_bn",
            "vehicle_plate",
        ]


class RideBookingSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    patient_id = serializers.UUIDField(source="patient.public_id", read_only=True)
    patient_name = serializers.SerializerMethodField()
    appointment_id = serializers.UUIDField(source="appointment.public_id", read_only=True, allow_null=True)
    appointment_start = serializers.DateTimeField(source="appointment.slot.start", read_only=True, allow_null=True)
    appointment_state = serializers.CharField(source="appointment.state", read_only=True, allow_null=True)
    practitioner_name = serializers.CharField(source="appointment.practitioner.name", read_only=True, allow_null=True)
    facility_id = serializers.UUIDField(source="destination_facility.public_id", read_only=True)
    facility_name = serializers.CharField(source="destination_facility.name", read_only=True)
    facility_name_bn = serializers.CharField(source="destination_facility.name_bn", read_only=True)
    facility_address = serializers.CharField(source="destination_facility.address", read_only=True)
    facility_area = serializers.SerializerMethodField()
    pickup_area = serializers.SerializerMethodField()
    driver = RideDriverSerializer(read_only=True, allow_null=True)
    allowed_actions = serializers.SerializerMethodField()
    next_demo_action = serializers.SerializerMethodField()

    class Meta:
        model = RideBooking
        fields = [
            "id",
            "state",
            "patient_id",
            "patient_name",
            "appointment_id",
            "appointment_start",
            "appointment_state",
            "practitioner_name",
            "facility_id",
            "facility_name",
            "facility_name_bn",
            "facility_address",
            "facility_area",
            "pickup_area",
            "pickup_address",
            "pickup_phone",
            "scheduled_pickup_at",
            "vehicle_type",
            "round_trip",
            "needs_wheelchair",
            "needs_oxygen",
            "attendant_count",
            "notes",
            "driver",
            "pickup_pin",
            "estimated_distance_km",
            "estimated_duration_min",
            "estimated_fare_bdt",
            "proximity_tier",
            "cancel_reason",
            "driver_rating",
            "driver_feedback",
            "rated_at",
            "allowed_actions",
            "next_demo_action",
            "version",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj):
        return f"{obj.patient.given_name} {obj.patient.family_name}".strip()

    def get_facility_area(self, obj):
        return area_hierarchy(obj.destination_facility.area)

    def get_pickup_area(self, obj):
        return area_hierarchy(obj.pickup_area)

    def get_allowed_actions(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        obj.TRANSITIONS = RIDE_TRANSITIONS
        return compute_allowed_actions(obj, user)

    def get_next_demo_action(self, obj):
        next_act = NEXT_DEMO_ACTION.get(obj.state)
        if not next_act:
            return None
        allowed = self.get_allowed_actions(obj)
        return next_act if next_act in allowed else None


class RideEstimateRequestSerializer(serializers.Serializer):
    appointment_id = serializers.UUIDField(required=False, allow_null=True)
    facility_id = serializers.UUIDField(required=False, allow_null=True)
    pickup_area_id = serializers.UUIDField(required=False, allow_null=True)
    round_trip = serializers.BooleanField(required=False, default=False)
    needs_wheelchair = serializers.BooleanField(required=False, default=False)
    needs_oxygen = serializers.BooleanField(required=False, default=False)
    attendant_count = serializers.IntegerField(required=False, default=1, min_value=1, max_value=6)


class RideCreateSerializer(serializers.Serializer):
    appointment_id = serializers.UUIDField(required=False, allow_null=True)
    facility_id = serializers.UUIDField(required=False, allow_null=True)
    pickup_area_id = serializers.UUIDField(required=False, allow_null=True)
    pickup_address = serializers.CharField(max_length=500)
    pickup_phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    scheduled_pickup_at = serializers.DateTimeField(required=False, allow_null=True)
    vehicle_type = serializers.ChoiceField(choices=[c[0] for c in VEHICLE_TYPE_CHOICES], default="cng")
    round_trip = serializers.BooleanField(required=False, default=False)
    needs_wheelchair = serializers.BooleanField(required=False, default=False)
    needs_oxygen = serializers.BooleanField(required=False, default=False)
    attendant_count = serializers.IntegerField(required=False, default=1, min_value=1, max_value=6)
    notes = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class RideActionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    driver_id = serializers.UUIDField(required=False, allow_null=True)


class RideRateSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    feedback = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class RideDriverToggleSerializer(serializers.Serializer):
    active = serializers.BooleanField()
