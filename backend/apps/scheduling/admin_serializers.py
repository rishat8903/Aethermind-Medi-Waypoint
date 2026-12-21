from rest_framework import serializers

from apps.organizations.models import Practitioner, PractitionerRole
from apps.scheduling.models import Appointment, ChamberSession, DoctorLeave


class ChamberSessionInputSerializer(serializers.Serializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    max_serials = serializers.IntegerField(min_value=1, max_value=200, default=25)

    def validate(self, attrs):
        if attrs["end_time"] <= attrs["start_time"]:
            raise serializers.ValidationError("end_time must be after start_time.")
        return attrs


class ChamberSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChamberSession
        fields = ["id", "weekday", "start_time", "end_time", "max_serials", "active"]


class DoctorLeaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = DoctorLeave
        fields = ["id", "date", "reason"]


class AdminDoctorRoleSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    name = serializers.CharField(source="practitioner.name", read_only=True)
    name_bn = serializers.CharField(source="practitioner.name_bn", read_only=True)
    registration_number = serializers.CharField(source="practitioner.registration_number", read_only=True)
    designation = serializers.CharField(source="practitioner.designation", read_only=True)
    qualifications = serializers.CharField(source="practitioner.qualifications", read_only=True)
    tier = serializers.CharField(source="practitioner.tier", read_only=True)
    specialty_id = serializers.UUIDField(source="specialty.public_id", read_only=True)
    specialty_name = serializers.CharField(source="specialty.name_en", read_only=True)
    specialty_name_bn = serializers.CharField(source="specialty.name_bn", read_only=True)
    facility_id = serializers.UUIDField(source="facility.public_id", read_only=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    sessions = serializers.SerializerMethodField()
    leave_days = DoctorLeaveSerializer(many=True, read_only=True)

    class Meta:
        model = PractitionerRole
        fields = [
            "id",
            "name",
            "name_bn",
            "registration_number",
            "designation",
            "qualifications",
            "tier",
            "specialty_id",
            "specialty_name",
            "specialty_name_bn",
            "facility_id",
            "facility_name",
            "consultation_fee",
            "minutes_per_patient",
            "taking_serials",
            "active",
            "sessions",
            "leave_days",
        ]

    def get_sessions(self, obj) -> list[dict]:
        return ChamberSessionSerializer(obj.chamber_sessions.filter(active=True).order_by("weekday", "start_time"), many=True).data


class AdminDoctorCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    name_bn = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    registration_number = serializers.CharField(max_length=100)
    designation = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    qualifications = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    tier = serializers.ChoiceField(choices=Practitioner.TIER_CHOICES, default="specialist")
    specialty_id = serializers.UUIDField()
    facility_id = serializers.UUIDField(required=False)
    consultation_fee = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    minutes_per_patient = serializers.IntegerField(min_value=5, max_value=60, default=10)
    taking_serials = serializers.BooleanField(default=True)
    sessions = ChamberSessionInputSerializer(many=True, required=False, default=list)


class AdminDoctorUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    name_bn = serializers.CharField(max_length=255, required=False, allow_blank=True)
    designation = serializers.CharField(max_length=255, required=False, allow_blank=True)
    qualifications = serializers.CharField(max_length=255, required=False, allow_blank=True)
    tier = serializers.ChoiceField(choices=Practitioner.TIER_CHOICES, required=False)
    consultation_fee = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    minutes_per_patient = serializers.IntegerField(min_value=5, max_value=60, required=False)
    taking_serials = serializers.BooleanField(required=False)
    sessions = ChamberSessionInputSerializer(many=True, required=False)
    leave_dates = serializers.ListField(child=serializers.DateField(), required=False)


class SerialRowSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    serial_number = serializers.IntegerField(source="slot.serial_number", read_only=True)
    slot_date = serializers.DateField(source="slot.slot_date", read_only=True)
    estimated_time = serializers.DateTimeField(source="slot.start", read_only=True)
    doctor_name = serializers.CharField(source="practitioner.name", read_only=True)
    doctor_name_bn = serializers.CharField(source="practitioner.name_bn", read_only=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    patient_name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "serial_number",
            "slot_date",
            "estimated_time",
            "doctor_name",
            "doctor_name_bn",
            "facility_name",
            "patient_name",
            "phone",
            "booking_code",
            "source",
            "state",
            "created_at",
        ]

    def get_patient_name(self, obj) -> str:
        return obj.contact_name or obj.patient.given_name

    def get_phone(self, obj) -> str:
        return obj.contact_phone or obj.patient.phone


class DeskBookSerialSerializer(serializers.Serializer):
    role_id = serializers.UUIDField()
    day = serializers.DateField()
    contact_name = serializers.CharField(max_length=150)
    contact_phone = serializers.CharField(max_length=30)
