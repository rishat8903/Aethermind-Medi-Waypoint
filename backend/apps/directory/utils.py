"""Area hierarchy helpers, nearest-location proximity ranking, and default slot provisioning."""
from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.directory.models import Area

DHAKA = ZoneInfo("Asia/Dhaka")
WORKDAYS = (6, 0, 1, 2, 3)  # Sun–Thu


def resolve_area_ancestors(area: Optional[Area]) -> tuple[Optional[int], Optional[int], Optional[int]]:
    """Return (upazila_pk, district_pk, division_pk) for any Area level."""
    if not area:
        return None, None, None
    upazila_id = None
    district_id = None
    division_id = None
    cur = area
    depth = 0
    while cur is not None and depth < 4:
        if cur.level == "upazila":
            upazila_id = cur.pk
        elif cur.level == "district":
            district_id = cur.pk
        elif cur.level == "division":
            division_id = cur.pk
        cur = cur.parent
        depth += 1
    return upazila_id, district_id, division_id


def area_hierarchy(area: Optional[Area]) -> Optional[dict]:
    """Serialize an Area together with its full division -> district -> upazila UUID path."""
    if not area:
        return None
    division = None
    district = None
    upazila = None
    cur = area
    depth = 0
    while cur is not None and depth < 4:
        if cur.level == "upazila":
            upazila = cur
        elif cur.level == "district":
            district = cur
        elif cur.level == "division":
            division = cur
        cur = cur.parent
        depth += 1

    parts_en = [p.name_en for p in (upazila, district, division) if p]
    parts_bn = [p.name_bn or p.name_en for p in (upazila, district, division) if p]
    return {
        "id": str(area.public_id),
        "level": area.level,
        "name_en": area.name_en,
        "name_bn": area.name_bn,
        "division_id": str(division.public_id) if division else None,
        "district_id": str(district.public_id) if district else None,
        "upazila_id": str(upazila.public_id) if upazila else None,
        "label_en": ", ".join(parts_en),
        "label_bn": ", ".join(parts_bn),
    }


def proximity_for_area(facility_area: Optional[Area], reference_area: Optional[Area]) -> Optional[dict]:
    """
    Compute proximity tier between a facility's area and the patient's reference area.
    Lower tier = geographically closer:
      0 -> Same Upazila (exact local match)
      1 -> Same District
      2 -> Same Division
      3 -> Other Division (national specialist fallback)
    """
    if not reference_area:
        return None
    ref_up, ref_dist, ref_div = resolve_area_ancestors(reference_area)
    fac_up, fac_dist, fac_div = resolve_area_ancestors(facility_area)

    if ref_up and fac_up and ref_up == fac_up:
        return {
            "tier": 0,
            "match": "same_upazila",
            "label_en": "Nearest · Same Upazila",
            "label_bn": "সবচেয়ে কাছে · একই উপজেলা",
        }
    if ref_dist and fac_dist and ref_dist == fac_dist:
        return {
            "tier": 1,
            "match": "same_district",
            "label_en": "Same District",
            "label_bn": "একই জেলা",
        }
    if ref_div and fac_div and ref_div == fac_div:
        return {
            "tier": 2,
            "match": "same_division",
            "label_en": "Same Division",
            "label_bn": "একই বিভাগ",
        }
    return {
        "tier": 3,
        "match": "national",
        "label_en": "Other Division",
        "label_bn": "অন্য বিভাগ",
    }


def best_practitioner_proximity(practitioner, reference_area: Optional[Area], specialty_code: Optional[str] = None) -> Optional[dict]:
    """Return the closest proximity match among a practitioner's active roles (optionally matching specialty)."""
    if not reference_area:
        return None
    roles = [r for r in practitioner.roles.all() if r.active]
    if specialty_code:
        spec_roles = [r for r in roles if r.specialty and r.specialty.code == specialty_code]
        if spec_roles:
            roles = spec_roles
    best: Optional[dict] = None
    for r in roles:
        fac_area = getattr(r.facility, "area", None) if r.facility else None
        prox = proximity_for_area(fac_area, reference_area)
        if prox and (best is None or prox["tier"] < best["tier"]):
            best = prox
    return best or proximity_for_area(None, reference_area)


def ensure_default_schedule_and_slots(role, *, days_ahead: int = 10, slots_per_day: int = 6) -> None:
    """
    Ensure a PractitionerRole has a Schedule and upcoming AVAILABLE slots so newly created
    or updated clinician specialties are immediately bookable in the directory.
    """
    from apps.scheduling.models import Schedule, Slot

    now = timezone.now()
    schedule = role.schedules.first()
    if schedule is None:
        schedule = Schedule.objects.create(
            practitioner_role=role,
            recurrence_rules={"days": ["Sun", "Mon", "Tue", "Wed", "Thu"], "hours": "10:00-13:00"},
        )
    if schedule.slots.filter(start__gte=now, state="AVAILABLE").exists():
        return

    today = datetime.now(DHAKA).date()
    new_slots = []
    for d in range(1, days_ahead + 1):
        day = today + timedelta(days=d)
        if day.weekday() not in WORKDAYS:
            continue
        for idx in range(slots_per_day):
            start = datetime.combine(day, time(10, 0), DHAKA) + timedelta(minutes=30 * idx)
            new_slots.append(
                Slot(
                    schedule=schedule,
                    start=start,
                    end=start + timedelta(minutes=30),
                    state="AVAILABLE",
                )
            )
    if new_slots:
        Slot.objects.bulk_create(new_slots, ignore_conflicts=True)
