from rest_framework import serializers
from .models import Area, Specialty, Service, CapacityReport
from .utils import area_hierarchy, best_practitioner_proximity
from apps.organizations.models import Facility, Practitioner, PractitionerRole

class AreaSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    parent_id = serializers.UUIDField(source="parent.public_id", read_only=True, allow_null=True)

    class Meta:
        model = Area
        fields = ["id", "level", "parent_id", "name_en", "name_bn", "code"]


class SpecialtySerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Specialty
        fields = ["id", "code", "name_en", "name_bn"]


class ServiceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Service
        fields = ["id", "code", "name", "name_bn"]


class CapacityReportSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    facility_id = serializers.UUIDField(source="facility.public_id", read_only=True, allow_null=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True, allow_null=True)
    facility_name_bn = serializers.CharField(source="facility.name_bn", read_only=True, allow_null=True)
    service_code = serializers.CharField(source="service.code", read_only=True, allow_null=True)
    service_name = serializers.CharField(source="service.name", read_only=True, allow_null=True)
    is_stale = serializers.BooleanField(read_only=True)

    class Meta:
        model = CapacityReport
        fields = [
            "id",
            "facility_id",
            "facility_name",
            "facility_name_bn",
            "service_code",
            "service_name",
            "reported_value",
            "reported_at",
            "source",
            "is_stale",
        ]


class FacilityDirectorySerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    area_name = serializers.CharField(source="area.name_en", read_only=True, allow_null=True)
    area_name_bn = serializers.CharField(source="area.name_bn", read_only=True, allow_null=True)
    services = ServiceSerializer(many=True, read_only=True)
    latest_capacity = serializers.SerializerMethodField()

    class Meta:
        model = Facility
        fields = ["id", "name", "name_bn", "type", "area_name", "area_name_bn", "address", "phone", "services", "latest_capacity"]

    def get_latest_capacity(self, obj) -> dict | None:
        latest = obj.capacity_reports.first()
        if latest:
            return CapacityReportSerializer(latest).data
        return None


class PractitionerDirectorySerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    specialties = serializers.SerializerMethodField()
    facilities = serializers.SerializerMethodField()
    proximity = serializers.SerializerMethodField()

    class Meta:
        model = Practitioner
        fields = [
            "id",
            "registration_number",
            "name",
            "name_bn",
            "designation",
            "qualifications",
            "tier",
            "specialties",
            "facilities",
            "proximity",
        ]

    def get_specialties(self, obj) -> list[dict]:
        roles = [r for r in obj.roles.all() if r.active and r.specialty_id]
        seen = set()
        out = []
        for r in roles:
            if r.specialty.code in seen:
                continue
            seen.add(r.specialty.code)
            out.append(
                {
                    "id": str(r.specialty.public_id),
                    "code": r.specialty.code,
                    "name_en": r.specialty.name_en,
                    "name_bn": r.specialty.name_bn,
                }
            )
        return out

    def get_facilities(self, obj) -> list[dict]:
        roles = [r for r in obj.roles.all() if r.active and r.facility_id]
        seen = set()
        out = []
        for r in roles:
            fac = r.facility
            if fac.pk in seen:
                continue
            seen.add(fac.pk)
            h = area_hierarchy(fac.area) if fac.area_id else None
            out.append(
                {
                    "id": str(fac.public_id),
                    "name": fac.name,
                    "name_bn": fac.name_bn,
                    "type": fac.type,
                    "area_name": h["label_en"] if h else None,
                    "area_name_bn": h["label_bn"] if h else None,
                }
            )
        return out

    def get_proximity(self, obj) -> dict | None:
        reference_area = self.context.get("reference_area")
        if not reference_area:
            return None
        specialty_code = self.context.get("specialty_code")
        return best_practitioner_proximity(obj, reference_area, specialty_code=specialty_code)

