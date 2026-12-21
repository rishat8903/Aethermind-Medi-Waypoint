"""Medi-Ride domain services: fare estimation, nearest-driver matching, booking, transitions & rating."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Optional

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.directory.models import Area
from apps.directory.utils import proximity_for_area
from apps.identity.models import Patient
from apps.notifications.services import notify, patient_user
from apps.organizations.models import Facility
from apps.scheduling.models import Appointment
from apps.workflow.engine import execute_transition
from .models import RideBooking, RideDriver
from .selectors import get_ride_by_public_id
from .transitions import NEXT_DEMO_ACTION, RIDE_TRANSITIONS, is_dispatch_admin, is_ride_patient_owner

# Bangladesh-authentic medical transport pricing & travel estimates indexed by proximity tier 0..3:
#   0 = Same Upazila, 1 = Same District, 2 = Same Division, 3 = Other Division
VEHICLE_SPECS: dict[str, dict[str, Any]] = {
    "cng": {
        "code": "cng",
        "name_en": "CNG Auto-Rickshaw",
        "name_bn": "সিএনজি অটোরিকশা",
        "subtitle_en": "Quick & affordable for local clinic visits",
        "subtitle_bn": "কাছাকাছি ক্লিনিকের জন্য দ্রুত ও সাশ্রয়ী",
        "base_fare": 80,
        "tier_add": [70, 220, 550, 950],
        "km": [4.5, 14.0, 42.0, 95.0],
        "mins": [20, 40, 85, 160],
        "max_passengers": 3,
        "wheelchair_surcharge": 0,
        "supports_wheelchair": False,
        "supports_oxygen": False,
    },
    "car": {
        "code": "car",
        "name_en": "Medical AC Car",
        "name_bn": "এসি কার",
        "subtitle_en": "Smooth & comfortable for elderly or follow-ups",
        "subtitle_bn": "বয়স্ক, গর্ভবতী বা আরামদায়ক যাতায়াতের জন্য",
        "base_fare": 150,
        "tier_add": [130, 380, 950, 1700],
        "km": [4.5, 14.0, 42.0, 95.0],
        "mins": [18, 35, 75, 145],
        "max_passengers": 4,
        "wheelchair_surcharge": 50,
        "supports_wheelchair": True,
        "supports_oxygen": False,
    },
    "microbus": {
        "code": "microbus",
        "name_en": "Family Microbus",
        "name_bn": "ফ্যামিলি মাইক্রোবাস",
        "subtitle_en": "Room for family attendants & inter-district trips",
        "subtitle_bn": "পরিবারের সঙ্গী ও দূরপাল্লার রেফারেলের জন্য",
        "base_fare": 300,
        "tier_add": [200, 600, 1600, 2800],
        "km": [4.5, 14.0, 42.0, 95.0],
        "mins": [20, 38, 80, 155],
        "max_passengers": 7,
        "wheelchair_surcharge": 50,
        "supports_wheelchair": True,
        "supports_oxygen": False,
    },
    "ambulance": {
        "code": "ambulance",
        "name_en": "Non-Emergency Ambulance",
        "name_bn": "অ্যাম্বুলেন্স (মেডিকেল)",
        "subtitle_en": "Stretcher, wheelchair ramp & oxygen support",
        "subtitle_bn": "স্ট্রেচার, হুইলচেয়ার ও অক্সিজেন সুবিধাসহ",
        "base_fare": 500,
        "tier_add": [350, 900, 2200, 3600],
        "km": [4.5, 14.0, 42.0, 95.0],
        "mins": [15, 30, 65, 130],
        "max_passengers": 3,
        "wheelchair_surcharge": 0,
        "supports_wheelchair": True,
        "supports_oxygen": True,
    },
}

LEAD_BUFFER_MINUTES = [45, 65, 110, 180]  # Recommended minutes before appointment slot start
ACTIVE_APPT_STATES = ("REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED")

TRANSITION_NOTIFICATION_MAP = {
    "assign_driver": "ride.driver_assigned",
    "en_route": "ride.driver_en_route",
    "arrived": "ride.driver_arrived",
    "complete": "ride.completed",
    "cancel": "ride.cancelled",
}


def _generate_pickup_pin() -> str:
    return f"{secrets.randbelow(9000) + 1000:04d}"


def _resolve_proximity(pickup_area: Optional[Area], facility: Facility) -> dict:
    if pickup_area and facility.area:
        prox = proximity_for_area(facility.area, pickup_area)
        if prox:
            return prox
    return {
        "tier": 0,
        "match": "same_upazila",
        "label_en": "Local Area",
        "label_bn": "স্থানীয় এলাকা",
    }


def compute_vehicle_quote(
    *,
    vehicle_type: str,
    tier: int,
    round_trip: bool = False,
    needs_wheelchair: bool = False,
    needs_oxygen: bool = False,
) -> dict[str, Any]:
    spec = VEHICLE_SPECS.get(vehicle_type) or VEHICLE_SPECS["cng"]
    clamped = max(0, min(3, int(tier)))
    fare = spec["base_fare"] + spec["tier_add"][clamped]
    if needs_wheelchair and spec["wheelchair_surcharge"]:
        fare += spec["wheelchair_surcharge"]
    if round_trip:
        fare = int(round((fare * 1.85) / 10.0) * 10)  # 15% return-trip patient discount, rounded to 10 BDT
    compatible = True
    if needs_oxygen and not spec["supports_oxygen"]:
        compatible = False
    if needs_wheelchair and not spec["supports_wheelchair"]:
        compatible = False
    return {
        "vehicle_type": spec["code"],
        "name_en": spec["name_en"],
        "name_bn": spec["name_bn"],
        "subtitle_en": spec["subtitle_en"],
        "subtitle_bn": spec["subtitle_bn"],
        "estimated_fare_bdt": fare,
        "estimated_distance_km": spec["km"][clamped],
        "estimated_duration_min": spec["mins"][clamped],
        "max_passengers": spec["max_passengers"],
        "supports_wheelchair": spec["supports_wheelchair"],
        "supports_oxygen": spec["supports_oxygen"],
        "compatible": compatible,
    }


def estimate_ride(
    *,
    user,
    appointment_id: Optional[str] = None,
    facility_id: Optional[str] = None,
    pickup_area_id: Optional[str] = None,
    round_trip: bool = False,
    needs_wheelchair: bool = False,
    needs_oxygen: bool = False,
    attendant_count: int = 1,
) -> dict[str, Any]:
    acct = getattr(user, "patient_account", None)
    patient = (
        Patient.objects.select_related("area__parent__parent").filter(pk=acct.patient_id).first()
        if acct and acct.patient_id
        else None
    )

    appointment: Optional[Appointment] = None
    if appointment_id:
        appointment = (
            Appointment.objects.select_related("facility__area__parent__parent", "slot", "practitioner")
            .filter(public_id=appointment_id)
            .first()
        )
        if not appointment:
            raise NotFoundError("Appointment not found.")
        if patient and appointment.patient_id != patient.pk:
            raise PermissionDeniedError("Appointment does not belong to this patient.")

    facility: Optional[Facility] = None
    if appointment:
        facility = appointment.facility
    elif facility_id:
        facility = Facility.objects.select_related("area__parent__parent").filter(public_id=facility_id).first()
    if not facility:
        raise ValidationError("A destination facility or appointment_id is required to estimate a ride.")

    pickup_area: Optional[Area] = None
    if pickup_area_id:
        pickup_area = Area.objects.select_related("parent__parent").filter(public_id=pickup_area_id).first()
    elif patient and patient.area:
        pickup_area = patient.area

    prox = _resolve_proximity(pickup_area, facility)
    tier = prox["tier"]

    options = [
        compute_vehicle_quote(
            vehicle_type=code,
            tier=tier,
            round_trip=round_trip,
            needs_wheelchair=needs_wheelchair,
            needs_oxygen=needs_oxygen,
        )
        for code in ("cng", "car", "microbus", "ambulance")
    ]

    if needs_oxygen or (appointment and appointment.triage_level == "EMERGENCY"):
        recommended_vehicle = "ambulance"
    elif needs_wheelchair:
        recommended_vehicle = "car" if attendant_count <= 2 else "microbus"
    elif attendant_count >= 3:
        recommended_vehicle = "microbus"
    elif tier >= 1:
        recommended_vehicle = "car"
    else:
        recommended_vehicle = "cng"

    recommended_pickup_at: Optional[datetime] = None
    if appointment and appointment.slot and appointment.slot.start:
        lead = LEAD_BUFFER_MINUTES[max(0, min(3, tier))]
        candidate = appointment.slot.start - timedelta(minutes=lead)
        min_future = timezone.now() + timedelta(minutes=15)
        recommended_pickup_at = candidate if candidate > min_future else min_future

    return {
        "facility_id": str(facility.public_id),
        "facility_name": facility.name,
        "facility_name_bn": facility.name_bn,
        "proximity": prox,
        "recommended_vehicle": recommended_vehicle,
        "recommended_pickup_at": recommended_pickup_at.isoformat() if recommended_pickup_at else None,
        "options": options,
    }


def match_best_driver(
    *,
    vehicle_type: str,
    pickup_area: Optional[Area],
    facility_area: Optional[Area],
    needs_wheelchair: bool = False,
    needs_oxygen: bool = False,
) -> Optional[RideDriver]:
    """Select the nearest active, verified driver matching vehicle & accessibility requirements."""
    base_qs = RideDriver.objects.select_related("area__parent__parent").filter(
        active=True,
        verified=True,
        vehicle_type=vehicle_type,
    )
    strict_qs = base_qs
    if needs_wheelchair:
        strict_qs = strict_qs.filter(wheelchair_accessible=True)
    if needs_oxygen:
        strict_qs = strict_qs.filter(oxygen_equipped=True)

    candidates = list(strict_qs)
    if not candidates:
        candidates = list(base_qs)
    if not candidates:
        return None

    ref_area = pickup_area or facility_area

    def rank(driver: RideDriver):
        if ref_area and driver.area:
            p = proximity_for_area(driver.area, ref_area)
            tier = p["tier"] if p else 3
        else:
            tier = 2
        return (tier, -float(driver.rating_avg), driver.trips_completed)

    candidates.sort(key=rank)
    return candidates[0]


@transaction.atomic
def create_ride_booking(
    *,
    user,
    data: dict[str, Any],
    request_id: str = "",
) -> RideBooking:
    acct = getattr(user, "patient_account", None)
    if not acct or not acct.patient_id:
        raise PermissionDeniedError("A signed-in patient account is required to schedule a medical ride.")
    patient = Patient.objects.select_related("area__parent__parent").get(pk=acct.patient_id)

    appointment: Optional[Appointment] = None
    appt_id = data.get("appointment_id")
    if appt_id:
        appointment = (
            Appointment.objects.select_related("facility__area__parent__parent", "slot", "practitioner")
            .filter(public_id=appt_id)
            .first()
        )
        if not appointment:
            raise NotFoundError("Linked appointment not found.")
        if appointment.patient_id != patient.pk:
            raise PermissionDeniedError("You can only schedule rides for your own appointments.")
        if appointment.state not in ACTIVE_APPT_STATES:
            raise ValidationError("Rides can only be linked to active upcoming appointments.")
        if RideBooking.objects.filter(appointment=appointment, state__in=RideBooking.ACTIVE_STATES).exists():
            raise ValidationError("An active ride is already scheduled for this appointment.")

    facility: Optional[Facility] = None
    if appointment:
        facility = appointment.facility
    elif data.get("facility_id"):
        facility = Facility.objects.select_related("area__parent__parent").filter(public_id=data["facility_id"]).first()
    if not facility:
        raise ValidationError("Please select a destination hospital or clinic.")

    pickup_area: Optional[Area] = None
    if data.get("pickup_area_id"):
        pickup_area = Area.objects.select_related("parent__parent").filter(public_id=data["pickup_area_id"]).first()
        if not pickup_area:
            raise ValidationError("Selected pickup area was not found.")
    elif patient.area:
        pickup_area = patient.area

    pickup_address = (data.get("pickup_address") or "").strip()
    if not pickup_address:
        raise ValidationError("Please provide your pickup address or nearest landmark.")

    pickup_phone = (data.get("pickup_phone") or patient.phone or getattr(user, "phone", "") or "").strip()

    vehicle_type = data.get("vehicle_type") or "cng"
    if vehicle_type not in VEHICLE_SPECS:
        raise ValidationError("Unsupported vehicle type.")
    needs_wheelchair = bool(data.get("needs_wheelchair", False))
    needs_oxygen = bool(data.get("needs_oxygen", False))
    round_trip = bool(data.get("round_trip", False))
    attendant_count = int(data.get("attendant_count") or 1)
    notes = (data.get("notes") or "").strip()[:300]

    # Auto-upgrade to ambulance if oxygen is required and user left default
    if needs_oxygen and vehicle_type != "ambulance":
        raise ValidationError("Oxygen support requires selecting the Non-Emergency Ambulance vehicle.")
    if needs_wheelchair and vehicle_type == "cng":
        raise ValidationError("Wheelchair accessibility requires Medical AC Car, Family Microbus, or Ambulance.")

    prox = _resolve_proximity(pickup_area, facility)
    tier = prox["tier"]
    quote = compute_vehicle_quote(
        vehicle_type=vehicle_type,
        tier=tier,
        round_trip=round_trip,
        needs_wheelchair=needs_wheelchair,
        needs_oxygen=needs_oxygen,
    )

    scheduled_pickup_at = data.get("scheduled_pickup_at")
    if not scheduled_pickup_at:
        if appointment and appointment.slot and appointment.slot.start:
            lead = LEAD_BUFFER_MINUTES[max(0, min(3, tier))]
            candidate = appointment.slot.start - timedelta(minutes=lead)
            min_future = timezone.now() + timedelta(minutes=15)
            scheduled_pickup_at = candidate if candidate > min_future else min_future
        else:
            scheduled_pickup_at = timezone.now() + timedelta(minutes=45)

    driver = match_best_driver(
        vehicle_type=vehicle_type,
        pickup_area=pickup_area,
        facility_area=facility.area,
        needs_wheelchair=needs_wheelchair,
        needs_oxygen=needs_oxygen,
    )
    initial_state = "DRIVER_ASSIGNED" if driver else "SCHEDULED"

    booking = RideBooking.objects.create(
        patient=patient,
        appointment=appointment,
        destination_facility=facility,
        pickup_area=pickup_area,
        pickup_address=pickup_address,
        pickup_phone=pickup_phone,
        scheduled_pickup_at=scheduled_pickup_at,
        vehicle_type=vehicle_type,
        round_trip=round_trip,
        needs_wheelchair=needs_wheelchair,
        needs_oxygen=needs_oxygen,
        attendant_count=max(1, min(6, attendant_count)),
        notes=notes,
        driver=driver,
        pickup_pin=_generate_pickup_pin(),
        estimated_distance_km=Decimal(str(quote["estimated_distance_km"])),
        estimated_duration_min=quote["estimated_duration_min"],
        estimated_fare_bdt=quote["estimated_fare_bdt"],
        proximity_tier=tier,
        state=initial_state,
    )

    record_audit_event(
        action="create",
        object_type="ridebooking",
        object_id=str(booking.public_id),
        actor_user=user,
        patient_id=str(patient.public_id),
        outcome="success",
        reason=f"scheduled {vehicle_type} ride to {facility.name}",
        request_id=request_id,
    )

    p_user = patient_user(patient)
    if p_user:
        notify(
            [p_user],
            "ride.driver_assigned" if driver else "ride.scheduled",
            object_ref=booking.public_id,
        )

    return booking


@transaction.atomic
def execute_ride_transition(
    *,
    user,
    ride_public_id,
    action: str,
    payload: Optional[dict[str, Any]] = None,
    if_match: Optional[int] = None,
    request_id: str = "",
) -> tuple[RideBooking, list[str]]:
    payload = {
        k: str(v) if hasattr(v, "hex") else v
        for k, v in (payload or {}).items()
    }
    ride = get_ride_by_public_id(user, ride_public_id)
    ride = RideBooking.objects.select_for_update(of=("self",)).select_related(
        "patient",
        "driver",
        "destination_facility",
    ).get(pk=ride.pk)

    resolved_action = action
    if action == "advance":
        resolved_action = NEXT_DEMO_ACTION.get(ride.state, "")
        if not resolved_action:
            raise ValidationError(f"Ride in state '{ride.state}' cannot be advanced further.")

    if resolved_action == "assign_driver" and not ride.driver:
        driver_id = payload.get("driver_id")
        if driver_id:
            drv = RideDriver.objects.filter(public_id=driver_id, active=True).first()
            if not drv:
                raise NotFoundError("Selected driver not found.")
            ride.driver = drv
        else:
            ride.driver = match_best_driver(
                vehicle_type=ride.vehicle_type,
                pickup_area=ride.pickup_area,
                facility_area=ride.destination_facility.area,
                needs_wheelchair=ride.needs_wheelchair,
                needs_oxygen=ride.needs_oxygen,
            )

    if resolved_action == "cancel" and payload.get("reason"):
        ride.cancel_reason = str(payload["reason"])[:300]

    ride.TRANSITIONS = RIDE_TRANSITIONS
    updated_ride, allowed = execute_transition(
        ride,
        resolved_action,
        user,
        payload=payload,
        expected_version=if_match,
        request_id=request_id,
    )

    if resolved_action == "complete" and updated_ride.driver_id:
        drv = RideDriver.objects.select_for_update().get(pk=updated_ride.driver_id)
        drv.trips_completed = (drv.trips_completed or 0) + 1
        drv.save(update_fields=["trips_completed", "updated_at"])

    notif_type = TRANSITION_NOTIFICATION_MAP.get(resolved_action)
    if notif_type:
        p_user = patient_user(updated_ride.patient)
        if p_user:
            notify([p_user], notif_type, object_ref=updated_ride.public_id)

    return updated_ride, allowed


@transaction.atomic
def reassign_ride_driver(
    *,
    user,
    ride_public_id,
    driver_public_id,
    request_id: str = "",
) -> RideBooking:
    ride = get_ride_by_public_id(user, ride_public_id)
    if not is_dispatch_admin(user, ride, {}):
        raise PermissionDeniedError("Only facility or platform admins can reassign a ride driver.")
    if ride.state in ("COMPLETED", "CANCELLED"):
        raise ValidationError("Cannot reassign a driver for a completed or cancelled ride.")

    driver = RideDriver.objects.filter(public_id=driver_public_id, active=True).first()
    if not driver:
        raise NotFoundError("Selected active driver not found.")

    ride.driver = driver
    if ride.state == "SCHEDULED":
        ride.state = "DRIVER_ASSIGNED"
    ride.save(increment_version=True)

    record_audit_event(
        action="update",
        object_type="ridebooking",
        object_id=str(ride.public_id),
        actor_user=user,
        patient_id=str(ride.patient.public_id),
        outcome="success",
        reason=f"reassigned driver to {driver.name}",
        request_id=request_id,
    )

    p_user = patient_user(ride.patient)
    if p_user:
        notify([p_user], "ride.driver_assigned", object_ref=ride.public_id)

    return ride


@transaction.atomic
def rate_ride_driver(
    *,
    user,
    ride_public_id,
    rating: int,
    feedback: str = "",
    request_id: str = "",
) -> RideBooking:
    ride = get_ride_by_public_id(user, ride_public_id)
    if not is_ride_patient_owner(user, ride, {}):
        raise PermissionDeniedError("Only the patient who took this ride can rate the driver.")
    if ride.state != "COMPLETED":
        raise ValidationError("You can rate your driver once the ride is completed.")
    if rating < 1 or rating > 5:
        raise ValidationError("Rating must be between 1 and 5 stars.")

    ride = RideBooking.objects.select_for_update(of=("self",)).select_related("driver", "patient").get(pk=ride.pk)
    ride.driver_rating = rating
    ride.driver_feedback = (feedback or "").strip()[:1000]
    ride.rated_at = timezone.now()
    ride.save(increment_version=True)

    if ride.driver_id:
        drv = RideDriver.objects.select_for_update().get(pk=ride.driver_id)
        rated_qs = RideBooking.objects.filter(driver=drv, driver_rating__isnull=False)
        ratings = list(rated_qs.values_list("driver_rating", flat=True))
        # Blend seeded prior reputation (weight 5) with verified patient ride ratings
        prior_sum = Decimal("4.80") * 5
        new_avg = (prior_sum + sum(Decimal(r) for r in ratings)) / Decimal(5 + len(ratings))
        drv.rating_avg = new_avg.quantize(Decimal("0.01"))
        drv.save(update_fields=["rating_avg", "updated_at"])

    record_audit_event(
        action="rate",
        object_type="ridebooking",
        object_id=str(ride.public_id),
        actor_user=user,
        patient_id=str(ride.patient.public_id),
        outcome="success",
        reason=f"driver rated {rating}/5",
        request_id=request_id,
    )
    return ride
