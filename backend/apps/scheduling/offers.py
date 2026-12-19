"""Live doctor offers for the voice triage agent (spec D5: always read live from DB)."""
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

from apps.organizations.models import PractitionerRole
from apps.scheduling.serials import Quote, quote_serials

DHAKA = ZoneInfo("Asia/Dhaka")


@dataclass(frozen=True)
class DoctorOffer:
    role_id: int
    role_public_id: str
    name_bn: str
    name_en: str
    designation: str
    qualifications: str
    tier: str
    specialty_bn: str
    specialty_en: str
    facility_id: int
    facility_name: str
    facility_address: str
    fee: int | None
    quote: Quote | None


def recommend_doctors(
    specialty_query: str | None = None,
    *,
    facility_id: int | None = None,
    from_day: date | None = None,
    days: int = 7,
    limit: int = 3,
    now: datetime | None = None,
) -> list[DoctorOffer]:
    current = now if now is not None else timezone.now()
    start_day = from_day or current.astimezone(DHAKA).date()

    qs = (
        PractitionerRole.objects.filter(active=True, taking_serials=True)
        .select_related("practitioner", "facility", "specialty")
        .order_by("id")
    )
    if facility_id is not None:
        qs = qs.filter(facility_id=facility_id)
    if specialty_query:
        q = specialty_query.strip()
        qs = qs.filter(
            Q(specialty__code__iexact=q)
            | Q(specialty__name_en__icontains=q)
            | Q(specialty__name_bn__icontains=q)
        )

    offers: list[DoctorOffer] = []
    for role in qs:
        quotes = quote_serials(role, start_day, now=current, days=days, limit=1)
        quote = quotes[0] if quotes else None
        offers.append(
            DoctorOffer(
                role_id=role.pk,
                role_public_id=str(role.public_id),
                name_bn=role.practitioner.name_bn or role.practitioner.name,
                name_en=role.practitioner.name,
                designation=role.practitioner.designation,
                qualifications=role.practitioner.qualifications,
                tier=role.practitioner.tier,
                specialty_bn=role.specialty.name_bn or role.specialty.name_en,
                specialty_en=role.specialty.name_en,
                facility_id=role.facility_id,
                facility_name=role.facility.name_bn or role.facility.name,
                facility_address=role.facility.address,
                fee=role.consultation_fee,
                quote=quote,
            )
        )
        if len(offers) >= limit:
            break
    return offers
