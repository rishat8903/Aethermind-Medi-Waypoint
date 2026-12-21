"""RBAC-scoped query selectors for Medi-Ride bookings and drivers."""
from __future__ import annotations

from typing import Optional
from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts.selectors import active_memberships
from apps.common.exceptions import NotFoundError, PermissionDeniedError
from .models import RideBooking, RideDriver


def _user_is_platform_admin(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or active_memberships(user).filter(role="platform_admin").exists())
    )


def _user_facility_ids(user, roles: tuple[str, ...]) -> list[int]:
    if not user or not user.is_authenticated:
        return []
    return list(
        active_memberships(user)
        .filter(role__in=roles, facility_id__isnull=False)
        .values_list("facility_id", flat=True)
    )


def list_rides(
    user,
    *,
    state: Optional[str] = None,
    appointment_id: Optional[str] = None,
    facility_id: Optional[str] = None,
    scope: Optional[str] = None,
) -> QuerySet[RideBooking]:
    qs = RideBooking.objects.select_related(
        "patient",
        "appointment__slot",
        "appointment__practitioner",
        "destination_facility__area__parent__parent",
        "pickup_area__parent__parent",
        "driver__area__parent__parent",
    )

    if scope == "admin":
        if _user_is_platform_admin(user):
            pass
        else:
            admin_fac_ids = _user_facility_ids(user, ("facility_admin",))
            if not admin_fac_ids:
                raise PermissionDeniedError("Admin access is required to view transport dispatch.")
            qs = qs.filter(destination_facility_id__in=admin_fac_ids)
    else:
        acct = getattr(user, "patient_account", None)
        if acct and acct.patient_id and scope != "clinical":
            qs = qs.filter(patient_id=acct.patient_id)
        elif _user_is_platform_admin(user):
            pass
        else:
            fac_ids = _user_facility_ids(user, ("facility_admin", "clinician", "facility_staff"))
            if not fac_ids:
                return qs.none()
            qs = qs.filter(destination_facility_id__in=fac_ids)

    if state:
        states = [s.strip().upper() for s in state.split(",") if s.strip()]
        if states:
            qs = qs.filter(state__in=states)
    if appointment_id:
        qs = qs.filter(appointment__public_id=appointment_id)
    if facility_id:
        qs = qs.filter(destination_facility__public_id=facility_id)

    return qs.order_by("-scheduled_pickup_at", "-created_at")


def get_ride_by_public_id(user, public_id) -> RideBooking:
    ride = (
        RideBooking.objects.select_related(
            "patient",
            "appointment__slot",
            "appointment__practitioner",
            "destination_facility__area__parent__parent",
            "pickup_area__parent__parent",
            "driver__area__parent__parent",
        )
        .filter(public_id=public_id)
        .first()
    )
    if not ride:
        raise NotFoundError("Ride booking not found.")

    acct = getattr(user, "patient_account", None)
    if acct and acct.patient_id == ride.patient_id:
        return ride
    if _user_is_platform_admin(user):
        return ride
    fac_ids = _user_facility_ids(user, ("facility_admin", "clinician", "facility_staff"))
    if ride.destination_facility_id in fac_ids:
        return ride

    raise PermissionDeniedError("You do not have access to this ride booking.")


def list_drivers(
    user,
    *,
    vehicle_type: Optional[str] = None,
    active_only: bool = False,
) -> QuerySet[RideDriver]:
    is_admin = _user_is_platform_admin(user) or bool(_user_facility_ids(user, ("facility_admin",)))
    if not is_admin:
        raise PermissionDeniedError("Admin access is required to manage transport drivers.")

    qs = RideDriver.objects.select_related("area__parent__parent").all()
    if vehicle_type:
        qs = qs.filter(vehicle_type=vehicle_type)
    if active_only:
        qs = qs.filter(active=True, verified=True)
    return qs.order_by("-active", "-rating_avg", "name")


def get_admin_rides_overview(user) -> dict:
    qs = list_rides(user, scope="admin")
    today_start = timezone.localdate()
    active_count = qs.filter(state__in=RideBooking.ACTIVE_STATES).count()
    in_transit_count = qs.filter(state__in=("DRIVER_EN_ROUTE", "ARRIVED_AT_PICKUP", "IN_TRANSIT")).count()
    completed_today = qs.filter(state="COMPLETED", updated_at__date=today_start).count()
    total_rides = qs.count()
    drivers_qs = list_drivers(user)
    drivers_online = drivers_qs.filter(active=True, verified=True).count()
    return {
        "stats": {
            "active": active_count,
            "in_transit": in_transit_count,
            "completed_today": completed_today,
            "total_rides": total_rides,
            "drivers_online": drivers_online,
            "total_drivers": drivers_qs.count(),
        },
        "rides": list(qs[:50]),
    }
