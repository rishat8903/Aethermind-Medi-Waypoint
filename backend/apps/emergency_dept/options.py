"""Emergency options helper (Plan E Task 4): 999 instruction is always spoken first, even on DB failure."""
import logging

from apps.organizations.models import Facility

logger = logging.getLogger(__name__)

EMERGENCY_999_BN = "এটি জরুরি অবস্থা হতে পারে। অনুগ্রহ করে এখনই ৯৯৯ নম্বরে কল করুন অথবা নিকটস্থ হাসপাতালের জরুরি বিভাগে যান।"
EMERGENCY_999_EN = "This may be an emergency. Please call 999 immediately or go to the nearest hospital emergency department."


def emergency_options_text(language: str = "bn", limit: int = 3) -> str:
    """Return the unchanged 999 instruction followed by integrated emergency department names and phone numbers."""
    base = EMERGENCY_999_EN if language == "en" else EMERGENCY_999_BN
    try:
        facs = list(
            Facility.objects.filter(
                type__in=("district_hospital", "medical_college_hospital", "specialized_hospital")
            )
            .exclude(phone="")
            .order_by("name")[:limit]
        )
    except Exception:
        logger.warning("emergency_options_query_failed", exc_info=True)
        return base

    if not facs:
        return base
    items = "; ".join(f"{f.name_bn or f.name}: {f.phone}" if language == "bn" else f"{f.name}: {f.phone}" for f in facs)
    if language == "en":
        return f"{base} Integrated emergency departments: {items}."
    return f"{base} সংযুক্ত জরুরি বিভাগ: {items}।"
