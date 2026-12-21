"""REST API views for Medi-Ride scheduling, tracking, rating, and admin dispatch."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, views
from rest_framework.response import Response
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from .models import RideDriver
from .selectors import (
    get_admin_rides_overview,
    get_ride_by_public_id,
    list_drivers,
    list_rides,
)
from .serializers import (
    RideActionSerializer,
    RideBookingSerializer,
    RideCreateSerializer,
    RideDriverSerializer,
    RideDriverToggleSerializer,
    RideEstimateRequestSerializer,
    RideRateSerializer,
)
from .services import (
    create_ride_booking,
    estimate_ride,
    execute_ride_transition,
    rate_ride_driver,
    reassign_ride_driver,
)
from .transitions import is_dispatch_admin


class RideEstimateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = RideEstimateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = estimate_ride(user=request.user, **serializer.validated_data)
        return Response(result)


class RideListCreateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def get(self, request):
        state = request.query_params.get("state")
        appointment_id = request.query_params.get("appointment")
        facility_id = request.query_params.get("facility")
        scope = request.query_params.get("scope")
        qs = list_rides(
            request.user,
            state=state,
            appointment_id=appointment_id,
            facility_id=facility_id,
            scope=scope,
        )
        data = RideBookingSerializer(qs[:100], many=True, context={"request": request}).data
        return Response({"results": data})

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = RideCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_id = getattr(request, "request_id", "")
        booking = create_ride_booking(
            user=request.user,
            data=serializer.validated_data,
            request_id=request_id,
        )
        return Response(
            RideBookingSerializer(booking, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class RideDetailView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def get(self, request, public_id):
        ride = get_ride_by_public_id(request.user, public_id)
        return Response(RideBookingSerializer(ride, context={"request": request}).data)


class RideActionView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request, public_id, action):
        serializer = RideActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if_match_header = request.headers.get("If-Match")
        if_match = None
        if if_match_header:
            try:
                if_match = int(if_match_header.strip('"'))
            except ValueError:
                raise ValidationError("Invalid If-Match version header.")

        request_id = getattr(request, "request_id", "")
        if action == "reassign":
            driver_id = serializer.validated_data.get("driver_id")
            if not driver_id:
                raise ValidationError("driver_id is required to reassign a driver.")
            ride = reassign_ride_driver(
                user=request.user,
                ride_public_id=public_id,
                driver_public_id=driver_id,
                request_id=request_id,
            )
            return Response(RideBookingSerializer(ride, context={"request": request}).data)

        ride, _ = execute_ride_transition(
            user=request.user,
            ride_public_id=public_id,
            action=action,
            payload=serializer.validated_data,
            if_match=if_match,
            request_id=request_id,
        )
        return Response(RideBookingSerializer(ride, context={"request": request}).data)


class RideRateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request, public_id):
        serializer = RideRateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_id = getattr(request, "request_id", "")
        ride = rate_ride_driver(
            user=request.user,
            ride_public_id=public_id,
            rating=serializer.validated_data["rating"],
            feedback=serializer.validated_data.get("feedback", ""),
            request_id=request_id,
        )
        return Response(RideBookingSerializer(ride, context={"request": request}).data)


class AdminRidesOverviewView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def get(self, request):
        overview = get_admin_rides_overview(request.user)
        return Response(
            {
                "stats": overview["stats"],
                "results": RideBookingSerializer(
                    overview["rides"], many=True, context={"request": request}
                ).data,
            }
        )


class AdminDriversListView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def get(self, request):
        vehicle_type = request.query_params.get("vehicle_type")
        active_only = request.query_params.get("active") == "true"
        qs = list_drivers(request.user, vehicle_type=vehicle_type, active_only=active_only)
        return Response({"results": RideDriverSerializer(qs, many=True).data})


class AdminDriverToggleView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Rides"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def patch(self, request, public_id):
        if not is_dispatch_admin(request.user, None, {}):
            raise PermissionDeniedError("Admin access is required to update driver availability.")
        serializer = RideDriverToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        driver = RideDriver.objects.filter(public_id=public_id).first()
        if not driver:
            raise NotFoundError("Driver not found.")
        driver.active = serializer.validated_data["active"]
        driver.save(update_fields=["active", "updated_at"])
        return Response(RideDriverSerializer(driver).data)
