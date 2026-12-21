"""Explicit state machine & RBAC permission predicates for Medi-Ride bookings."""
from django.conf import settings
from apps.accounts.selectors import active_memberships, is_admin_user
from apps.workflow.engine import Transition


def is_ride_patient_owner(actor, obj, payload) -> bool:
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    acct = getattr(actor, "patient_account", None)
    return bool(acct and acct.patient_id == obj.patient_id)


def is_dispatch_admin(actor, obj, payload) -> bool:
    """Platform admins or active facility_admin of the destination facility."""
    if not actor or not getattr(actor, "is_authenticated", False):
        return False
    if getattr(actor, "is_superuser", False):
        return True
    if active_memberships(actor).filter(role="platform_admin").exists():
        return True
    if obj and obj.destination_facility_id:
        return active_memberships(actor).filter(
            role="facility_admin",
            facility_id=obj.destination_facility_id,
        ).exists()
    return is_admin_user(actor)


def can_cancel_ride(actor, obj, payload) -> bool:
    return is_ride_patient_owner(actor, obj, payload) or is_dispatch_admin(actor, obj, payload)


def can_progress_ride(actor, obj, payload) -> bool:
    """Admins can always progress dispatch states; the owning patient can also step through
    their own ride in local/demo environments (DEV_FIXED_CODES / DEBUG) for live demos."""
    if is_dispatch_admin(actor, obj, payload):
        return True
    if getattr(settings, "DEV_FIXED_CODES", False) or getattr(settings, "DEBUG", False):
        return is_ride_patient_owner(actor, obj, payload)
    return False


RIDE_TRANSITIONS = {
    "assign_driver": Transition(
        source={"SCHEDULED"},
        target="DRIVER_ASSIGNED",
        permission=can_progress_ride,
    ),
    "en_route": Transition(
        source={"DRIVER_ASSIGNED"},
        target="DRIVER_EN_ROUTE",
        permission=can_progress_ride,
    ),
    "arrived": Transition(
        source={"DRIVER_EN_ROUTE"},
        target="ARRIVED_AT_PICKUP",
        permission=can_progress_ride,
    ),
    "start_trip": Transition(
        source={"ARRIVED_AT_PICKUP"},
        target="IN_TRANSIT",
        permission=can_progress_ride,
    ),
    "complete": Transition(
        source={"IN_TRANSIT"},
        target="COMPLETED",
        permission=can_progress_ride,
    ),
    "cancel": Transition(
        source={"SCHEDULED", "DRIVER_ASSIGNED", "DRIVER_EN_ROUTE", "ARRIVED_AT_PICKUP"},
        target="CANCELLED",
        permission=can_cancel_ride,
    ),
}

NEXT_DEMO_ACTION = {
    "SCHEDULED": "assign_driver",
    "DRIVER_ASSIGNED": "en_route",
    "DRIVER_EN_ROUTE": "arrived",
    "ARRIVED_AT_PICKUP": "start_trip",
    "IN_TRANSIT": "complete",
}
