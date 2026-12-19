"""Validation and facility-scoped search for hospital KnowledgeArticles (Plan C)."""
import hashlib
import re

from apps.common.exceptions import ValidationError
from apps.organizations.models import Practitioner

DOSE_RE = re.compile(r"(\d+\s?(?:mg|ml|mcg|মিগ্রা|মিলি)|(?:দিনে\s*\d+\s*বার|বার/দিন))", re.IGNORECASE)

DRUG_TERMS = (
    "napa", "নাপা", "sergel", "সার্জেল", "seclo", "সেকলো", "omeprazole", "ওমিপ্রাজল",
    "paracetamol", "প্যারাসিটামল", "azithromycin", "অ্যাজিথ্রোমাইসিন", "amoxicillin",
    "ciprofloxacin", "metformin", "insulin", "ইনসুলিন", "losartan", "amlodipine",
    "montelukast", "cetirizine", "fexofenadine", "pantoprazole", "esomeprazole",
    "ace", "maxpro", "finadix", "monas", "alatrol", "tufnil", "histacin",
)


def compute_article_hash(title: str, answer: str) -> str:
    return hashlib.sha256(f"{title.strip()}\n{answer.strip()}".encode("utf-8")).hexdigest()


def validate_article_text(title: str, answer: str) -> None:
    if len(answer or "") > 1200:
        raise ValidationError("উত্তরটি ১২০০ অক্ষরের মধ্যে হতে হবে। (Answer must be at most 1200 characters.)")

    combined = f"{title or ''} {answer or ''}"
    if DOSE_RE.search(combined):
        raise ValidationError("ওষুধের মাত্রা বা ডোজ নলেজ বেজে লেখা যাবে না। (Medicine doses are not allowed.)")

    low = combined.lower()
    for term in DRUG_TERMS:
        if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", low):
            raise ValidationError(f"ওষুধের নাম ({term}) নলেজ বেজে লেখা যাবে না। (Medicine names are not allowed.)")

    for name, name_bn in Practitioner.objects.values_list("name", "name_bn"):
        for candidate in (name, name_bn):
            c = (candidate or "").strip()
            if len(c) >= 4 and c.lower() in low:
                raise ValidationError(
                    "ডাক্তারের নাম, ফি বা সময়সূচি নলেজ বেজে লেখা যাবে না; Doctors পেজ থেকে আপডেট করুন।"
                )


def search_facility_articles(query: str, *, facility_id: int | None = None, limit: int = 3) -> list[dict]:
    """Return enabled articles strictly scoped to facility_id. No facility_id -> no article candidates."""
    from apps.knowledge.models import KnowledgeArticle

    if facility_id is None or not (query or "").strip():
        return []

    tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9\u0980-\u09ff]+", query) if len(t) >= 2]
    if not tokens:
        return []

    articles = KnowledgeArticle.objects.filter(facility_id=facility_id, enabled=True).select_related("facility")
    scored = []
    for art in articles:
        hay = f"{art.title} {art.answer}".lower()
        hits = sum(1 for tok in tokens if tok in hay)
        if hits > 0:
            scored.append((hits, art))
    scored.sort(key=lambda x: (-x[0], -x[1].updated_at.timestamp()))
    return [
        {
            "id": f"article:{art.pk}",
            "kind": "article",
            "document_name": art.title,
            "facility_id": str(art.facility.public_id),
            "page_number": None,
            "section": art.category,
            "relevant_information": art.answer,
            "score": float(hits) / len(tokens),
        }
        for hits, art in scored[:limit]
    ]
