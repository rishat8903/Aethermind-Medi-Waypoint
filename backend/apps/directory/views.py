import uuid
from rest_framework import views, permissions
from rest_framework.response import Response
from .models import Area
from .serializers import (
    AreaSerializer,
    SpecialtySerializer,
    FacilityDirectorySerializer,
    PractitionerDirectorySerializer,
)
from .selectors import list_areas, list_specialties, list_facilities, list_practitioners
from .utils import best_practitioner_proximity
from apps.common.pagination import CursorPagination

class AreaListView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        level = request.query_params.get("level")
        parent_id = request.query_params.get("parent")
        queryset = list_areas(level=level, parent_id=parent_id)
        serializer = AreaSerializer(queryset, many=True)
        return Response(serializer.data)


class SpecialtyListView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        queryset = list_specialties()
        serializer = SpecialtySerializer(queryset, many=True)
        return Response(serializer.data)


class FacilityDiscoveryView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        area_id = request.query_params.get("area")
        service_code = request.query_params.get("service")
        queryset = list_facilities(area_id=area_id, service_code=service_code)
        paginator = CursorPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = FacilityDirectorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


def _resolve_reference_area(request):
    near_param = (request.query_params.get("near_area") or "").strip()
    if near_param == "none":
        return None
    if near_param and near_param != "me":
        try:
            parsed = uuid.UUID(near_param)
        except ValueError:
            return None
        return Area.objects.select_related("parent__parent").filter(public_id=parsed).first()

    # Default or explicit near_area=me: use authenticated patient's saved location if set
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        pa = getattr(user, "patient_account", None)
        if pa and pa.patient_id:
            from apps.identity.models import Patient
            patient = Patient.objects.select_related("area__parent__parent").filter(pk=pa.patient_id).first()
            if patient and patient.area:
                return patient.area
    return None


class PractitionerDiscoveryView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        area_id = request.query_params.get("area")
        specialty_code = request.query_params.get("specialty")
        facility_id = request.query_params.get("facility")
        queryset = list_practitioners(area_id=area_id, specialty_code=specialty_code, facility_id=facility_id)

        reference_area = _resolve_reference_area(request)
        if reference_area is not None:
            practitioners = list(queryset)
            practitioners.sort(
                key=lambda p: (
                    (best_practitioner_proximity(p, reference_area, specialty_code=specialty_code) or {}).get("tier", 99),
                    (p.name or "").lower(),
                    p.pk,
                )
            )
            try:
                limit = min(100, max(1, int(request.query_params.get("limit", 20))))
            except (TypeError, ValueError):
                limit = 20
            raw_cursor = (request.query_params.get("cursor") or "").strip()
            offset = 0
            if raw_cursor.startswith("offset:"):
                try:
                    offset = max(0, int(raw_cursor.split(":", 1)[1]))
                except ValueError:
                    offset = 0
            page = practitioners[offset : offset + limit]
            next_cursor = f"offset:{offset + limit}" if offset + limit < len(practitioners) else None
            serializer = PractitionerDirectorySerializer(
                page,
                many=True,
                context={"reference_area": reference_area, "specialty_code": specialty_code},
            )
            return Response({"results": serializer.data, "next_cursor": next_cursor})

        paginator = CursorPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = PractitionerDirectorySerializer(
            page,
            many=True,
            context={"reference_area": None, "specialty_code": specialty_code},
        )
        return paginator.get_paginated_response(serializer.data)

