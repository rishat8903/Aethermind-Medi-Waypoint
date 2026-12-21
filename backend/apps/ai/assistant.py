"""
Musa'id AI — Role-scoped bilingual (Bangla / English / Banglish) Voice & Text Copilot
for Medi-Waypoint Patient and Doctor/Clinician dashboards.

Safety & Privacy Rules:
- Strict server-side RBAC (INV-9): Patients can only access patient tools and their own records;
  clinicians can only access clinical tools within their active facility memberships.
- Deterministic Emergency Red-Flag Interception (INV-8) runs before LLM routing for patients.
- No diagnosis or medication prescribing (INV-7) validated via `validate_assistant_output`.
- Sensitive state-changing operations are strictly Tier-2 confirmation-gated (`execute_confirmed_action`).
"""
from __future__ import annotations

import json
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.selectors import active_memberships, is_admin_user
from apps.ai.chat import generate_text
from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.directory.models import Area, Specialty
from apps.directory.selectors import list_practitioners
from apps.directory.utils import area_hierarchy, best_practitioner_proximity, ensure_default_schedule_and_slots
from apps.triage.policy import validate_assistant_output

DHAKA = ZoneInfo("Asia/Dhaka")

# Colloquial EN + BN + Banglish synonyms -> canonical Specialty.code
SPECIALTY_SYNONYMS: List[Tuple[str, List[str]]] = [
    ("cardiology", ["cardiology", "cardiologist", "heart", "cardiac", "হৃদরোগ", "হার্ট", "হৃদযন্ত্র", "বুক ধড়ফড়", "hridrog"]),
    ("pediatrics", ["pediatrics", "pediatrician", "paediatric", "child", "baby", "kid", "infant", "শিশু", "বাচ্চা", "bachar", "shishu"]),
    ("gynecology", ["gynecology", "gynecologist", "obstetrics", "gynae", "gyne", "pregnancy", "pregnant", "women", "মাতৃ", "স্ত্রীরোগ", "প্রসূতি", "গর্ভ", "মাসিক", "meyeli"]),
    ("dermatology", ["dermatology", "dermatologist", "skin", "rash", "itch", "eczema", "acne", "চর্ম", "ত্বক", "চুলকানি", "র‍্যাশ", "chulkani", "charmo"]),
    ("orthopedics", ["orthopedics", "orthopaedic", "orthopedist", "bone", "joint", "fracture", "knee", "spine", "হাড়", "জয়েন্ট", "হাঁটু", "কোমর", "অর্থোপেডিক"]),
    ("neurology", ["neurology", "neurologist", "brain", "nerve", "migraine", "stroke", "seizure", "স্নায়ু", "নিউরো", "মস্তিষ্ক", "মাথাব্যথা"]),
    ("gastroenterology", ["gastroenterology", "gastroenterologist", "gastro", "stomach", "liver", "gastric", "acidity", "পরিপাক", "পেট", "লিভার", "গ্যাস্ট্রো", "গ্যাস্ট্রিক", "pet"]),
    ("ent", ["ent", "ear", "nose", "throat", "tonsil", "sinus", "নাক", "কান", "গলা", "নাক-কান-গলা"]),
    ("ophthalmology", ["ophthalmology", "ophthalmologist", "eye", "vision", "cataract", "চক্ষু", "চোখ", "chokh"]),
    ("pulmonology", ["pulmonology", "pulmonologist", "lung", "chest", "asthma", "cough", "breathing", "বক্ষব্যাধি", "ফুসফুস", "হাঁপানি", "কাশি"]),
    ("endocrinology", ["endocrinology", "endocrinologist", "diabetes", "thyroid", "hormone", "sugar", "ডায়াবেটিস", "হরমোন", "থাইরয়েড"]),
    ("nephrology", ["nephrology", "nephrologist", "kidney", "renal", "creatinine", "কিডনি", "নেফ্রোলজি"]),
    ("urology", ["urology", "urologist", "urine", "urinary", "prostate", "মূত্র", "ইউরোলজি"]),
    ("psychiatry", ["psychiatry", "psychiatrist", "mental", "depression", "anxiety", "stress", "মানসিক", "বিষণ্নতা"]),
    ("oncology", ["oncology", "oncologist", "cancer", "tumor", "ক্যান্সার", "টিউমার"]),
    ("dentistry", ["dentistry", "dentist", "dental", "tooth", "teeth", "দাঁত", "দন্ত", "dat"]),
    ("surgery", ["general surgery", "surgeon", "surgery", "operation", "সার্জারি", "অপারেশন"]),
    ("anesthesiology", ["anesthesiology", "anesthesiologist", "অ্যানেস্থেসি"]),
    ("radiology", ["radiology", "radiologist", "xray", "x-ray", "mri", "ct scan", "রেডিওলজি"]),
    ("emergency_medicine", ["emergency medicine", "emergency doctor", "জরুরি চিকিৎসা"]),
    ("general_medicine", ["general medicine", "medicine", "general doctor", "physician", "fever", "সাধারণ মেডিসিন", "মেডিসিন", "জ্বর"]),
]

# Deterministic patient red-flag phrases (INV-8)
_EMERGENCY_PATTERNS = [
    re.compile(r"\b(severe chest pain|chest tightness|heart attack|can'?t breathe|cannot breathe|struggling to breathe|unconscious|not breathing|severe bleeding|heavy bleeding|stroke|seizure|convulsion|poisoning|snake bite|suicid|kill myself)\b", re.I),
    re.compile(r"(বুকে\s*(?:তীব্র|প্রচণ্ড|ভীষণ)?\s*ব্যথা|শ্বাস\s*(?:নিতে\s*কষ্ট|কষ্ট|বন্ধ)|অজ্ঞান|অচেতন|অতিরিক্ত\s*রক্তক্ষরণ|স্ট্রোক|খিঁচুনি|সাপে\s*কাটা|বিষ\s*খেয়েছি|আত্মহত্যা)", re.I),
    re.compile(r"\b(buke\s*(?:tibro|beshi)?\s*betha|shash\s*kosto|oggan|khichuni|sape\s*kata)\b", re.I),
]

_DIAGNOSIS_OR_MED_PATTERNS = [
    re.compile(r"\b(what medicine|which medicine|prescribe|what tablet|dosage|dose for|do i have|diagnose me|what disease do i have)\b", re.I),
    re.compile(r"(কোন\s*ওষুধ\s*খাব|কি\s*ওষুধ\s*খাব|কী\s*ওষুধ|ট্যাবলেট\s*খাব|আমার\s*কি\s*রোগ\s*হয়েছে|রোগ\s*নির্ণয়)", re.I),
    re.compile(r"\b(kon\s*oshudh|ki\s*oshudh|amar\s*ki\s*rog)\b", re.I),
]

# General off-topic / non-dashboard requests refused across both Patient and Clinician dashboards
_GENERAL_OFF_TOPIC_PATTERNS = [
    re.compile(
        r"\b(weather|forecast|temperature outside|write\s+(?:a\s+|me\s+a\s+)?(?:poem|story|essay|song|code|script|email)|"
        r"tell\s+(?:me\s+)?a\s+(?:joke|story)|joke|riddle|cricket|football|soccer|match\s+score|ipl|bpl|world\s+cup|"
        r"movie|song|music|recipe|cook(?:ing)?|pizza|biryani|burger|order\s+(?:food|pizza|coffee|tea|biryani|uber)|"
        r"youtube|facebook|instagram|tiktok|netflix|twitter|whatsapp|google\s+search|open\s+(?:youtube|google|facebook|instagram|netflix)|"
        r"python|javascript|java\s+code|html|css|sql\s+query|programming|stock\s+price|bitcoin|crypto|"
        r"capital\s+of|president\s+of|prime\s+minister|news\s+today|politics|translate\s+this|solve\s+\d)\b",
        re.I,
    ),
    re.compile(
        r"(আবহাওয়া|কবিতা|কৌতুক|গল্প\s*(?:বলো|শোনাও|লেখো)|গান\s*(?:গাও|শোনাও)|ক্রিকেট|ফুটবল|খেলার\s*খবর|"
        r"সিনেমা|রান্না|রেসিপি|পিৎজা|বিরিয়ানি|ইউটিউব|ফেসবুক|ইনস্টাগ্রাম|গুগল|পাইথন|কোড\s*লেখো|রাজনীতি|খবর\s*বলো)",
        re.I,
    ),
]

# Cross-dashboard / role-boundary guards (strictly forbidden to cross between Patient, Doctor, and Admin dashboards)
_PATIENT_CROSS_DASHBOARD_PATTERNS = [
    re.compile(
        r"\b((?:doctor|doctor'?s|clinician|physician|staff|admin|administrator|platform|facility\s*admin)\s+"
        r"(?:dashboard|portal|panel|workspace|area|view|login|overview|mode|side)|"
        r"(?:switch|login|log\s+in|change)\s+(?:to\s+|as\s+)?(?:the\s+)?(?:doctor|clinician|admin|administrator)\b|"
        r"(?:go|navigate|take\s+me|open|move)\s+(?:to\s+)?(?:the\s+)?(?:clinician|admin|administrator|facility\s*admin|platform\s*admin)\b|"
        r"manage\s+staff|add\s+staff|audit\s+logs?|approve\s+(?:book|knowledge)|knowledge\s+base|"
        r"emergency\s+department|\bed\s+(?:board|queue|visits?|arrival)\b|"
        r"incoming\s+referrals?|outgoing\s+referrals?|create\s+(?:a\s+)?referral|refer\s+a\s+patient|"
        r"register\s+(?:a\s+)?(?:new\s+)?patient|patient\s+chart|record\s+(?:a\s+)?visit|order\s+(?:a\s+)?(?:lab\s+)?test|verify\s+report|"
        r"(?:my|doctor'?s?|clinician'?s?)\s+queue|summarize\s+(?:my\s+)?queue)\b",
        re.I,
    ),
    re.compile(
        r"((?:ডাক্তার|ডাক্তারের|চিকিৎসক|চিকিৎসকের|অ্যাডমিন|এডমিন|স্টাফ)\s*(?:ড্যাশবোর্ড|ড্যাশবোর্ডে|পোর্টাল|প্যানেল|অংশে?|মোড|ভিউ|হিসেবে)|"
        r"(?:কিউ\s*(?:দেখাও|খোলো|সারাংশ)|আগত\s*রেফারেল|প্রেরিত\s*রেফারেল|জরুরি\s*বিভাগ|নতুন\s*রোগী\s*নিবন্ধন|রোগীর\s*চার্ট|রিপোর্ট\s*যাচাই|স্টাফ\s*যোগ|অডিট\s*লগ))",
        re.I,
    ),
    re.compile(r"\b(daktar\s*dashboard|doctor\s*dashboard|admin\s*dashboard|clinician\s*dashboard)\b", re.I),
]

_CLINICAL_CROSS_DASHBOARD_PATTERNS = [
    re.compile(
        r"\b((?:patient|patient'?s|admin|administrator|platform|facility\s*admin)\s+"
        r"(?:dashboard|portal|panel|workspace|home|view|overview|login|mode|side)|"
        r"(?:switch|go|navigate|take\s+me|open|move|login|log\s+in)\s+(?:to\s+|as\s+)?(?:the\s+)?(?:patient\s+(?:dashboard|home|portal|mode|side|view)|admin(?:istration)?|facility\s*admin|platform\s*admin)|"
        r"book\s+(?:an?\s+)?(?:appointment|doctor)\s+for\s+(?:me|myself)|find\s+(?:me\s+)?(?:a|the)?\s*nearest\s+(?:doctor|cardiologist|dermatologist|specialist)|"
        r"start\s+(?:my\s+)?symptom\s+check|my\s+sharing\s+permissions|my\s+consents|upload\s+my\s+report|"
        r"(?:book|schedule|order|cancel)\s+(?:a\s+|my\s+)?(?:medical\s+)?ride|where\s+is\s+my\s+ride|open\s+(?:my\s+)?rides|"
        r"manage\s+staff|add\s+staff|approve\s+(?:book|knowledge)|audit\s+logs?|facility\s+settings)\b",
        re.I,
    ),
    re.compile(
        r"((?:রোগী|রোগীর|পেশেন্ট|অ্যাডমিন|এডমিন)\s*(?:ড্যাশবোর্ড|ড্যাশবোর্ডে|পোর্টাল|প্যানেল|হোম|অংশে?|মোড|ভিউ|হিসেবে)|"
        r"(?:রাইড\s*(?:বুক|বাতিল|দেখাও)|আমার\s*(?:রাইড|গাড়ি\s*কোথায়))|"
        r"(?:স্টাফ\s*(?:যোগ|ম্যানেজ)|অডিট\s*লগ|বই\s*অনুমোদন|আমার\s*শেয়ারের\s*অনুমতি))",
        re.I,
    ),
    re.compile(r"\b(rogi\s*dashboard|patient\s*dashboard|admin\s*dashboard)\b", re.I),
]

_HELP_PATTERNS = re.compile(
    r"^\s*(help|what can you do|how can you help|what commands|commands|menu|who are you|hi|hello|assalamu\s*alaikum)\s*[?!.]*$|"
    r"(সাহায্য|তুমি\s*কী\s*করতে\s*পারো|কী\s*কী\s*করতে\s*পারো|কি\s*করতে\s*পারো)",
    re.I,
)

# Explicit clinical/specialist terms that imply doctor-search intent on their own
_EXPLICIT_SPECIALIST_TERMS = re.compile(
    r"\b(cardiologist|cardiology|pediatrician|pediatrics|gynecologist|gynecology|dermatologist|dermatology|"
    r"orthopedist|orthopedics|neurologist|neurology|gastroenterologist|gastroenterology|ophthalmologist|ophthalmology|"
    r"pulmonologist|pulmonology|endocrinologist|endocrinology|nephrologist|nephrology|urologist|urology|"
    r"psychiatrist|psychiatry|oncologist|oncology|dentist|dentistry|surgeon|anesthesiologist|radiologist|physician|\bent\b)\b|"
    r"(হৃদরোগ|শিশুরোগ|স্ত্রীরোগ|প্রসূতি|চর্মরোগ|অর্থোপেডিক|স্নায়ুরোগ|গ্যাস্ট্রো|চক্ষু|বক্ষব্যাধি|নেফ্রোলজি|ইউরোলজি|দন্ত|সার্জারি|রেডিওলজি)",
    re.I,
)

_UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_PATIENT_PATH_RE = re.compile(rf"/patients/({_UUID_RE})(?:/|$)")
_REFERRAL_PATH_RE = re.compile(rf"/referrals/({_UUID_RE})(?:/|$)")
_APPT_PATH_RE = re.compile(rf"/appointments/({_UUID_RE})(?:/|$)")
_REF_CODE_RE = re.compile(r"\b(REF-[A-Z0-9-]+)\b", re.I)


def _is_bangla_text(text: str) -> bool:
    return bool(re.search(r"[\u0980-\u09FF]", text or ""))


def _pick_lang(text: str, ui_locale: str) -> str:
    if _is_bangla_text(text):
        return "bn"
    if re.search(r"\b(amar|kobe|dekhao|kholo|koro|daktar|rogi|shuru|bhalo|batil|nichit)\b", text or "", re.I):
        return "bn"
    return "bn" if ui_locale == "bn" else "en"


def _fmt_dt(dt, lang: str) -> str:
    if not dt:
        return ""
    local = dt.astimezone(DHAKA)
    return local.strftime("%d %b, %H:%M")


def _extract_specialty(text: str) -> Optional[Specialty]:
    low = (text or "").lower()
    for code, kws in SPECIALTY_SYNONYMS:
        for kw in kws:
            if kw in low:
                spec = Specialty.objects.filter(code=code).first()
                if spec:
                    return spec
    return None


def _extract_area(text: str) -> Optional[Area]:
    """Match an Area (preferring most specific: upazila -> district -> division) mentioned in text."""
    low = (text or "").lower()
    if len(low.strip()) < 3:
        return None
    # Check upazilas first, then districts, then divisions; match longest name first to prefer "Chattogram Sadar" over "Chattogram"
    areas = list(Area.objects.select_related("parent__parent").all())
    level_rank = {"upazila": 0, "district": 1, "division": 2}
    matches: List[Tuple[int, int, Area]] = []
    for a in areas:
        candidates = [
            a.name_en.lower(),
            a.name_en.lower().removesuffix(" division").removesuffix(" district").strip(),
            (a.name_bn or "").strip(),
            (a.name_bn or "").removesuffix(" বিভাগ").removesuffix(" জেলা").strip(),
        ]
        for cand in candidates:
            if len(cand) < 3:
                continue
            # Require word boundary for ASCII tokens so "feni" doesn't match inside another word
            if cand.isascii():
                if re.search(rf"\b{re.escape(cand)}\b", low):
                    matches.append((level_rank.get(a.level, 3), -len(cand), a))
                    break
            else:
                if cand in text:
                    matches.append((level_rank.get(a.level, 3), -len(cand), a))
                    break
    if not matches:
        return None
    matches.sort(key=lambda item: (item[0], item[1]))
    return matches[0][2]


def _extract_path_ids(current_path: str) -> Dict[str, Optional[str]]:
    path = current_path or ""
    pm = _PATIENT_PATH_RE.search(path)
    rm = _REFERRAL_PATH_RE.search(path)
    am = _APPT_PATH_RE.search(path)
    return {
        "patient_id": pm.group(1) if pm else None,
        "referral_id": rm.group(1) if rm else None,
        "appointment_id": am.group(1) if am else None,
    }


def _extract_json_object(raw: str) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    try:
        obj = json.loads(cleaned)
        return obj if isinstance(obj, dict) else None
    except ValueError:
        pass
    s, e = cleaned.find("{"), cleaned.rfind("}")
    if s != -1 and e > s:
        try:
            obj = json.loads(cleaned[s : e + 1])
            return obj if isinstance(obj, dict) else None
        except ValueError:
            return None
    return None


def _verify_role_area(user, role_area: str) -> str:
    if role_area == "patient":
        if hasattr(user, "patient_account") and user.patient_account.patient_id:
            return "patient"
        raise PermissionDeniedError("Patient account required for patient assistant.")
    if role_area == "clinical":
        if active_memberships(user).filter(role__in=("clinician", "facility_staff")).exists() or user.is_superuser:
            return "clinical"
        raise PermissionDeniedError("Active clinician or clinical staff membership required.")
    raise ValidationError("role_area must be 'patient' or 'clinical'.")


def _safe_reply(text: str, lang: str, role_area: str) -> str:
    if role_area == "patient":
        checked, _ = validate_assistant_output(text, language=lang)
        return checked
    return text


def _build_response(
    *,
    reply: str,
    lang: str,
    role_area: str,
    intent: str,
    action: Optional[Dict[str, Any]] = None,
    cards: Optional[List[Dict[str, Any]]] = None,
    confirmation: Optional[Dict[str, Any]] = None,
    emergency: bool = False,
) -> Dict[str, Any]:
    return {
        "reply": _safe_reply(reply, lang, role_area),
        "language": lang,
        "intent": intent,
        "action": action,
        "cards": cards or [],
        "confirmation": confirmation,
        "emergency": emergency,
    }


def _out_of_scope_reply(role_area: str, is_bn: bool, cross_dashboard: bool = False) -> str:
    if role_area == "patient":
        if cross_dashboard:
            return (
                "দুঃখিত, আমি এটি করতে পারব না। রোগী ড্যাশবোর্ড থেকে চিকিৎসক বা অ্যাডমিন ড্যাশবোর্ডে যাওয়া বা তাদের কাজ করা অনুমোদিত নয়। আমি কেবল আপনার রোগী ড্যাশবোর্ডের কাজগুলোতে (যেমন রিপোর্ট, অ্যাপয়েন্টমেন্ট, কাছের ডাক্তার খোঁজা, শেয়ারের অনুমতি বা প্রোফাইল) সাহায্য করতে পারি।"
                if is_bn
                else "I can't do that. From the Patient Dashboard, I cannot switch to the Doctor or Admin dashboards or run clinical/admin tasks. I can only help with your Patient Dashboard (Reports, Appointments, nearest doctors, Sharing Permissions, or your Profile)."
            )
        return (
            "দুঃখিত, আমি এটি করতে পারব না। আমি মুসাঈদ AI — আমি কেবল আপনার রোগী ড্যাশবোর্ডের কাজগুলোতে (যেমন রিপোর্ট, অ্যাপয়েন্টমেন্ট, কাছের ডাক্তার খোঁজা, শেয়ারের অনুমতি বা প্রোফাইল) সাহায্য করতে পারি।"
            if is_bn
            else "I can't do that. I'm Musa'id AI, and I can only help with actions inside your Patient Dashboard (such as Reports, Appointments, finding nearest doctors, Sharing Permissions, or your Profile)."
        )
    if cross_dashboard:
        return (
            "দুঃখিত, আমি এটি করতে পারব না। চিকিৎসক ড্যাশবোর্ড থেকে রোগী বা অ্যাডমিন ড্যাশবোর্ডে যাওয়া বা তাদের কাজ করা অনুমোদিত নয়। আমি কেবল আপনার চিকিৎসক ড্যাশবোর্ডের কাজগুলোতে (যেমন কিউ, রোগী, রেফারেল, জরুরি বিভাগ এবং চিকিৎসক প্রোফাইল) সাহায্য করতে পারি।"
            if is_bn
            else "I can't do that. From the Doctor Dashboard, I cannot switch to the Patient or Admin dashboards or run non-clinical tasks. I can only assist inside your Doctor Dashboard (Queue, Patients, Referrals, Emergency Dept, and Clinician Profile)."
        )
    return (
        "দুঃখিত, আমি এটি করতে পারব না। আমি মুসাঈদ AI — আমি কেবল আপনার চিকিৎসক ড্যাশবোর্ডের কাজগুলোতে (যেমন কিউ, রোগী, রেফারেল, জরুরি বিভাগ এবং প্রোফাইল) সাহায্য করতে পারি।"
        if is_bn
        else "I can't do that. I'm Musa'id AI, and I can only assist with actions inside your Doctor Dashboard (such as Queue, Patients, Referrals, Emergency Dept, or your Clinician Profile)."
    )


def _route_with_llm(text: str, role_area: str, lang: str, current_path: str, history: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
    """Use configured Gemini/Cerebras LLM as a structured intent classifier when deterministic fast-path didn't match."""
    if role_area == "patient":
        allowed_intents = [
            "navigate_home", "navigate_appointments", "navigate_reports", "upload_report",
            "navigate_rides", "schedule_ride", "ride_status", "cancel_ride",
            "navigate_consents", "navigate_notifications", "navigate_profile", "start_triage",
            "resume_triage", "find_doctors", "doctor_availability", "next_appointment",
            "rate_doctor", "reports_summary", "consents_summary", "notifications_summary",
            "update_location", "cancel_appointment", "accept_alternate", "consent_decision",
            "mark_notifications_read", "switch_language", "start_guide_tour", "sign_out",
            "help", "out_of_scope",
        ]
    else:
        allowed_intents = [
            "navigate_queue", "navigate_patients", "register_patient", "navigate_referrals",
            "create_referral", "navigate_ed", "register_ed_arrival", "create_emergency_referral",
            "navigate_profile", "navigate_notifications", "search_patient", "open_patient_tab",
            "record_visit", "order_test", "print_summary", "verify_report", "queue_summary",
            "patient_chart_summary", "ed_summary", "referral_lookup", "knowledge_query",
            "confirm_appointment", "complete_appointment", "acknowledge_referral",
            "add_specialty", "mark_notifications_read", "switch_language", "start_guide_tour",
            "sign_out", "help", "out_of_scope",
        ]

    system = (
        f"You are the strict intent router for Musa'id AI inside the Medi-Waypoint {role_area} dashboard ONLY. "
        "Classify the user's command (English, Bangla, or Banglish) into ONE allowed intent and extract simple params. "
        "CRITICAL RULE: If the user asks ANYTHING unrelated to this specific dashboard (general chat, jokes, poems, weather, sports, coding, math, food, external sites) "
        "OR asks to switch to another role's dashboard (e.g. Patient <-> Doctor or Admin), you MUST return {\"intent\": \"out_of_scope\", \"params\": {}}. "
        f"Allowed intents: {', '.join(allowed_intents)}. "
        "Return ONLY valid JSON: "
        '{"intent": str, "params": {"specialty": str|null, "area": str|null, "query": str|null, '
        '"tab": str|null, "mode": "voice"|"text"|null, "target_locale": "bn"|"en"|null, '
        '"test_name": str|null, "ref_code": str|null, "consent_action": "grant"|"refuse"|"revoke"|null}}. '
        "Never diagnose or prescribe."
    )
    msgs = []
    for h in (history or [])[-4:]:
        role = "model" if h.get("role") == "assistant" else "user"
        if h.get("text"):
            msgs.append({"role": role, "text": str(h["text"])[:300]})
    msgs.append({"role": "user", "text": f"[current_path={current_path or '/'}] {text[:500]}"})

    raw = generate_text(msgs, system=system, max_tokens=220, temperature=0, timeout=12, purpose="dashboard_assistant")
    parsed = _extract_json_object(raw or "")
    if not parsed:
        return None
    intent = str(parsed.get("intent") or "").strip()
    if intent not in allowed_intents:
        return None
    params = parsed.get("params") if isinstance(parsed.get("params"), dict) else {}
    return {"intent": intent, "params": params}


# =============================================================================
# PATIENT DASHBOARD COMMAND HANDLER (P1 - P27)
# =============================================================================

def _classify_patient_deterministic(text: str, current_path: str) -> Optional[Dict[str, Any]]:
    low = (text or "").lower().strip()

    # Cross-dashboard / role-boundary guard (strictly refuse Doctor or Admin dashboard requests from Patient)
    if any(p.search(text or "") for p in _PATIENT_CROSS_DASHBOARD_PATTERNS):
        return {"intent": "out_of_scope", "params": {"cross_dashboard": True}}

    # General off-topic refusal (weather, jokes, poems, external sites, food, coding, sports, etc.)
    if any(p.search(text or "") for p in _GENERAL_OFF_TOPIC_PATTERNS):
        return {"intent": "out_of_scope", "params": {"cross_dashboard": False}}

    # Explicit help / capabilities request
    if _HELP_PATTERNS.search(text or ""):
        return {"intent": "help", "params": {}}

    # Switch language
    if re.search(r"\b(switch to english|english mode|change language to english|in english)\b|(ইংরেজি\s*(?:করো|করুন|ভাষা))", low, re.I):
        return {"intent": "switch_language", "params": {"target_locale": "en"}}
    if re.search(r"\b(switch to bangla|switch to bengali|bangla mode|change language to bangla|in bangla)\b|(বাংলা\s*(?:করো|করুন|ভাষা))", low, re.I):
        return {"intent": "switch_language", "params": {"target_locale": "bn"}}

    # Guide tour
    if re.search(r"\b(guide tour|start tour|take a tour|show tour|walkthrough|how to use)\b|(গাইড\s*ট্যুর|ট্যুর\s*(?:চালু|শুরু|দেখাও))", low, re.I):
        return {"intent": "start_guide_tour", "params": {}}

    # Sign out
    if re.search(r"\b(sign out|log out|logout|signout)\b|(সাইন\s*আউট|লগ\s*আউট)", low, re.I):
        return {"intent": "sign_out", "params": {}}

    # Update location by voice
    if re.search(r"\b(set my location|change my location|update my location|set my area|change my area|i live in|my location is)\b|(আমার\s*(?:এলাকা|অবস্থান|ঠিকানা).*(?:করো|করুন|বদলা|সেট|পরিবর্তন))", low, re.I):
        area = _extract_area(text)
        if area:
            return {"intent": "update_location", "params": {"area_obj": area}}
        return {"intent": "navigate_profile", "params": {}}

    # Cancel medical ride (check BEFORE generic cancel_appointment!)
    if re.search(r"\b(cancel.*(?:ride|car|cng|ambulance|transport|pickup))\b|(রাইড\s*বাতিল|গাড়ি\s*বাতিল|অ্যাম্বুলেন্স\s*বাতিল)", low, re.I):
        return {"intent": "cancel_ride", "params": {}}

    # Ride status / driver info / boarding PIN Q&A
    if re.search(
        r"\b(where is my ride|my ride status|ride status|ride details|who is my driver|my driver|pickup pin|boarding pin|track.*ride)\b|"
        r"(আমার\s*(?:রাইড|গাড়ি)\s*(?:কোথায়|অবস্থা)|ড্রাইভার\s*কে|পিকআপ\s*পিন|রাইড\s*ট্র্যাক)",
        low,
        re.I,
    ):
        return {"intent": "ride_status", "params": {}}

    # Schedule / book a medical ride to doctor
    if re.search(
        r"\b((?:schedule|book|order|arrange|need|want|get)\s+(?:a\s+|my\s+)?(?:medical\s+)?(?:ride|cng|car|microbus|ambulance|transport)|ride\s+(?:to|for)\s+(?:my\s+)?(?:doctor|appointment|hospital|clinic))\b|"
        r"(রাইড\s*(?:বুক|লাগবে|দরকার|শিডিউল|চাই)|(?:ডাক্তারের|হাসপাতালের|সাক্ষাতের)\s*(?:কাছে\s*)?(?:যেতে\s*)?(?:রাইড|গাড়ি|সিএনজি|অ্যাম্বুলেন্স)|গাড়ি\s*বুক)",
        low,
        re.I,
    ):
        return {"intent": "schedule_ride", "params": {}}

    # Cancel appointment
    if re.search(r"\b(cancel.*appointment|cancel.*visit|cancel.*booking)\b|(অ্যাপয়েন্টমেন্ট\s*বাতিল|সাক্ষাৎ\s*বাতিল|বুকিং\s*বাতিল|batil)", low, re.I):
        return {"intent": "cancel_appointment", "params": {}}

    # Accept alternate time
    if re.search(r"\b(accept.*(?:new|alternate)\s*time|accept.*proposal)\b|(নতুন\s*সময়\s*(?:গ্রহণ|মেনে))", low, re.I):
        return {"intent": "accept_alternate", "params": {}}

    # Rate / review doctor
    if re.search(r"\b(rate.*doctor|review.*doctor|give.*rating|leave.*review|feedback.*doctor)\b|(ডাক্তারকে\s*(?:রেটিং|রিভিউ)|রেটিং\s*দিতে|রিভিউ\s*দিতে)", low, re.I):
        return {"intent": "rate_doctor", "params": {}}

    # Consent decisions (grant / refuse / revoke)
    if re.search(r"\b(revoke.*(?:consent|sharing|share)|stop sharing)\b|(শেয়ার\s*বন্ধ|অনুমতি\s*বাতিল)", low, re.I):
        return {"intent": "consent_decision", "params": {"consent_action": "revoke"}}
    if re.search(r"\b(approve|allow|grant).*(?:sharing|consent|record)\b|(শেয়ার.*(?:অনুমতি\s*দাও|অনুমোদন))", low, re.I):
        return {"intent": "consent_decision", "params": {"consent_action": "grant"}}
    if re.search(r"\b(refuse|reject|deny).*(?:sharing|consent|record)\b|(শেয়ার.*(?:প্রত্যাখ্যান|না))", low, re.I):
        return {"intent": "consent_decision", "params": {"consent_action": "refuse"}}

    # Mark notifications read
    if re.search(r"\b(mark.*notifications?.*read|clear notifications)\b|(সব\s*নোটিফিকেশন\s*পড়া)", low, re.I):
        return {"intent": "mark_notifications_read", "params": {}}

    # Upload report
    if re.search(r"\b(upload.*(?:report|prescription|lab|pdf|test|file))\b|(রিপোর্ট\s*আপলোড|প্রেসক্রিপশন\s*আপলোড)", low, re.I):
        return {"intent": "upload_report", "params": {}}

    # Reports summary Q&A
    if re.search(r"\b(how many reports|summarize.*report|abnormal.*(?:report|result|finding)|report summary|latest.*(?:lab|report)\s*(?:result|summary))\b|(কয়টা\s*রিপোর্ট|রিপোর্টের\s*সারাংশ|অস্বাভাবিক.*রিপোর্ট)", low, re.I):
        return {"intent": "reports_summary", "params": {}}

    # Next appointment Q&A
    if re.search(r"\b(when is my.*(?:appointment|visit)|next appointment|upcoming appointment|did.*doctor.*confirm|appointment status|my appointment status)\b|(পরের\s*(?:সাক্ষাৎ|অ্যাপয়েন্টমেন্ট)|কবে\s*(?:সাক্ষাৎ|অ্যাপয়েন্টমেন্ট)|ডাক্তার\s*কি\s*নিশ্চিত|porer\s*appointment)", low, re.I):
        return {"intent": "next_appointment", "params": {}}

    # Consents Q&A
    if re.search(r"\b(any pending.*(?:consent|sharing)|who.*(?:asked|wants).*(?:record|see)|who has access)\b|(কেউ\s*কি\s*রেকর্ড|কে\s*আমার\s*রেকর্ড)", low, re.I):
        return {"intent": "consents_summary", "params": {}}

    # Notifications Q&A
    if re.search(r"\b(any unread|unread notifications|new notifications|check.*alerts)\b|(নতুন\s*(?:নোটিফিকেশন|বিজ্ঞপ্তি|মেসেজ)|অপঠিত)", low, re.I):
        return {"intent": "notifications_summary", "params": {}}

    # Resume triage / latest summary
    if re.search(r"\b(resume.*triage|continue.*(?:triage|symptom)|latest.*triage\s*summary|triage summary)\b|(আগের\s*ট্রায়াজ|ট্রায়াজ\s*সারাংশ|চালিয়ে\s*যাও)", low, re.I):
        return {"intent": "resume_triage", "params": {}}

    # Start triage
    if re.search(r"\b(start.*(?:triage|symptom|voice call|check)|describe.*(?:symptom|problem)|type.*symptom|symptom check|talk to.*guide)\b|(সমস্যা\s*(?:বল|জানা)|ট্রায়াজ\s*শুরু|কথা\s*বলা\s*শুরু|লিখে\s*জানা)", low, re.I):
        mode = "text" if re.search(r"\b(type|text|write)\b|(লিখে)", low, re.I) else "voice"
        return {"intent": "start_triage", "params": {"mode": mode}}

    # Specific doctor availability ("When is Dr. Anisur available?")
    if re.search(r"\b(available|slots?|free time|schedule)\b|(খালি\s*সময়|সময়সূচি)", low, re.I) and re.search(r"\bdr\.?\s+[a-z]|ডা[.:ঃ]?\s*", text, re.I):
        return {"intent": "doctor_availability", "params": {"query": text}}

    # Find doctors / specialists / area filter
    spec = _extract_specialty(text)
    area = _extract_area(text)
    has_doctor_search_cue = bool(
        re.search(
            r"\b(doctor|doctors|specialist|clinic|hospital|find|nearest|near|show|book|need|want|search|see|browse)\b|"
            r"(ডাক্তার|বিশেষজ্ঞ|কাছের|খোঁজ|খুঁজ|দেখাও|দরকার|চাই|বুক|daktar)",
            low,
            re.I,
        )
    )
    if (spec and (_EXPLICIT_SPECIALIST_TERMS.search(text or "") or has_doctor_search_cue)) or (area and has_doctor_search_cue):
        return {"intent": "find_doctors", "params": {"specialty_obj": spec, "area_obj": area}}
    if re.search(r"\b(find.*doctor|doctors?\s*tab|open doctors|go to doctors|nearest doctor|book.*doctor|browse doctors)\b|(ডাক্তার\s*(?:খোঁজ|খুঁজ|দেখাও|ট্যাব)|daktar)", low, re.I):
        return {"intent": "find_doctors", "params": {"specialty_obj": spec, "area_obj": area}}

    # Wellness meal diary draft (confirmation-gated; Layer 0 emergency check always runs first)
    if re.search(r"\b(log meal|add meal|meal diary|log my meal|i ate)\b|(খাবার\s*লগ|খাবারের\s*ডায়েরি|খেয়েছি)", low, re.I):
        return {"intent": "log_meal_draft", "params": {"raw_text": (text or "").strip()}}

    # Simple tab navigations
    if re.search(r"\b(rides?|medi-?ride|transport|my rides)\b|(রাইড|যাতায়াত)", low, re.I):
        return {"intent": "navigate_rides", "params": {}}
    if re.search(r"\b(report|reports|lab report)\b|(রিপোর্ট)", low, re.I):
        return {"intent": "navigate_reports", "params": {}}
    if re.search(r"\b(appointment|appointments|visits?|booking)\b|(অ্যাপয়েন্টমেন্ট|সাক্ষাৎ)", low, re.I):
        return {"intent": "navigate_appointments", "params": {}}
    if re.search(r"\b(consent|consents|sharing|permission|privacy)\b|(শেয়ার|অনুমতি)", low, re.I):
        return {"intent": "navigate_consents", "params": {}}
    if re.search(r"\b(notification|notifications|alerts?)\b|(নোটিফিকেশন|বিজ্ঞপ্তি)", low, re.I):
        return {"intent": "navigate_notifications", "params": {}}
    if re.search(r"\b(profile|location|address|my account|my info)\b|(প্রোফাইল|এলাকা|অবস্থান)", low, re.I):
        return {"intent": "navigate_profile", "params": {}}
    if re.search(r"\b(home|dashboard|main page)\b|(হোম|মূল\s*পাতা)", low, re.I):
        return {"intent": "navigate_home", "params": {}}

    return None


def _handle_patient_command(user, text: str, ui_locale: str, current_path: str, history: List[Dict[str, str]]) -> Dict[str, Any]:
    from apps.consent.models import Consent, ConsentRequest
    from apps.documents.models import Document
    from apps.ai.report_analysis import get_or_build_patient_report_history
    from apps.identity.models import Patient
    from apps.notifications.models import Notification
    from apps.organizations.models import Practitioner
    from apps.scheduling.models import Appointment, Slot
    from apps.triage.models import TriageSession

    lang = _pick_lang(text, ui_locale)
    is_bn = lang == "bn"
    base = f"/{ui_locale}"

    # Layer 0 — INV-8 Deterministic Emergency Red-Flag Check
    if any(p.search(text or "") for p in _EMERGENCY_PATTERNS):
        return _build_response(
            reply=(
                "জরুরি সতর্কতা: আপনার লক্ষণগুলো অত্যন্ত গুরুতর হতে পারে। অনুগ্রহ করে দেরি না করে এখনই নিকটস্থ জরুরি হাসপাতালে যান বা জরুরি সেবা ৯৯৯-এ কল করুন।"
                if is_bn
                else "Emergency Alert: Your symptoms may require immediate emergency medical care. Please go to the nearest emergency hospital right away or call 999."
            ),
            lang=lang,
            role_area="patient",
            intent="emergency_alert",
            action={"type": "navigate", "href": f"{base}/triage?mode=text", "label": "জরুরি সহায়তা" if is_bn else "Open Emergency Guidance"},
            emergency=True,
        )

    # Layer 0b — INV-7 Diagnosis / Medication refusal with helpful routing
    if any(p.search(text or "") for p in _DIAGNOSIS_OR_MED_PATTERNS):
        return _build_response(
            reply=(
                "আমি রোগ নির্ণয় বা ওষুধের পরামর্শ দিতে পারি না। আপনার লক্ষণ অনুযায়ী সবচেয়ে কাছের সঠিক বিশেষজ্ঞ ডাক্তার খুঁজে পেতে এখনই লক্ষণ যাচাই শুরু করতে পারেন।"
                if is_bn
                else "I cannot diagnose conditions or prescribe medicines. You can start a quick symptom check or browse the nearest specialist doctors instead."
            ),
            lang=lang,
            role_area="patient",
            intent="safety_decline",
            cards=[
                {"title": "লক্ষণ যাচাই শুরু করুন" if is_bn else "Start Symptom Check", "subtitle": "ভয়েস বা লিখে জানান" if is_bn else "Voice or text triage", "href": f"{base}/triage?mode=voice"},
                {"title": "কাছের ডাক্তার খুঁজুন" if is_bn else "Find Nearest Doctor", "subtitle": "আপনার এলাকার বিশেষজ্ঞ" if is_bn else "Ranked by your location", "href": f"{base}/doctors"},
            ],
        )

    patient = Patient.objects.select_related("area__parent__parent").filter(pk=user.patient_account.patient_id).first()
    if not patient:
        raise NotFoundError("Patient record not found.")

    classified = _classify_patient_deterministic(text, current_path) or _route_with_llm(text, "patient", lang, current_path, history)
    if not classified:
        return _build_response(
            reply=_out_of_scope_reply("patient", is_bn, cross_dashboard=False),
            lang=lang,
            role_area="patient",
            intent="out_of_scope",
        )

    intent = classified["intent"]
    params = classified.get("params") or {}

    if intent == "log_meal_draft":
        raw_text = (params.get("raw_text") or text or "").strip()[:300]
        low_meal = raw_text.lower()
        meal_type = "lunch"
        if any(k in low_meal for k in ("breakfast", "সকাল", "নাস্তা")):
            meal_type = "breakfast"
        elif any(k in low_meal for k in ("dinner", "রাত")):
            meal_type = "dinner"
        elif any(k in low_meal for k in ("snack", "বিকেল")):
            meal_type = "snack"
        return _build_response(
            reply=(
                f"আপনার খাবারের ডায়েরিতে «{raw_text}» (পরিমাণ আনুমানিক) সংরক্ষণ করতে নিশ্চিত করুন।"
                if is_bn
                else f"Please confirm saving \"{raw_text}\" (portion uncertain) to your personal meal diary."
            ),
            lang=lang,
            role_area="patient",
            intent="log_meal_draft",
            confirmation={
                "action_type": "log_wellness_meal",
                "title": "খাবার সংরক্ষণ নিশ্চিত করুন" if is_bn else "Confirm meal diary entry",
                "description": raw_text,
                "confirm_label": "সংরক্ষণ করুন" if is_bn else "Save meal",
                "params": {
                    "description": raw_text,
                    "meal_type": meal_type,
                    "portion_certainty": "uncertain",
                },
            },
        )

    if intent == "out_of_scope":
        return _build_response(
            reply=_out_of_scope_reply("patient", is_bn, cross_dashboard=bool(params.get("cross_dashboard"))),
            lang=lang,
            role_area="patient",
            intent="out_of_scope",
        )

    if intent == "help":
        return _build_response(
            reply=(
                "আমি আপনাকে রিপোর্ট, অ্যাপয়েন্টমেন্ট, ডাক্তারের কাছে যেতে রাইড বুকিং, কাছের বিশেষজ্ঞ ডাক্তার খোঁজা, শেয়ারের অনুমতি, প্রোফাইল ও এলাকা আপডেট বা লক্ষণ যাচাইয়ে সাহায্য করতে পারি। আপনি কী করতে চান বলুন!"
                if is_bn
                else "I can open your Reports, Appointments, Medi-Ride transport, Sharing Permissions, or Profile, schedule a ride to your doctor, find the nearest specialist, check your next visit, update your location, or start a symptom check. What would you like to do?"
            ),
            lang=lang,
            role_area="patient",
            intent="help",
        )

    # Simple navigations
    simple_nav = {
        "navigate_home": (f"{base}/home", "হোম ড্যাশবোর্ডে যাচ্ছি।" if is_bn else "Opening your Home dashboard.", "হোম" if is_bn else "Home"),
        "navigate_appointments": (f"{base}/appointments", "আপনার অ্যাপয়েন্টমেন্ট তালিকা খুলছি।" if is_bn else "Opening your Appointments.", "অ্যাপয়েন্টমেন্ট" if is_bn else "Appointments"),
        "navigate_rides": (f"{base}/rides", "আপনার মেডিকেল রাইড পাতা খুলছি।" if is_bn else "Opening Medi-Ride so you can view or schedule transport.", "রাইড" if is_bn else "Rides"),
        "navigate_reports": (f"{base}/reports", "আপনার মেডিকেল রিপোর্ট ট্যাব খুলছি।" if is_bn else "Opening your Medical Reports.", "রিপোর্ট" if is_bn else "Reports"),
        "upload_report": (f"{base}/reports?action=upload", "রিপোর্ট আপলোড করার পাতা খুলছি।" if is_bn else "Opening Reports so you can upload a file.", "রিপোর্ট আপলোড" if is_bn else "Upload Report"),
        "navigate_consents": (f"{base}/consents", "আপনার রেকর্ড শেয়ারের অনুমতি পাতা খুলছি।" if is_bn else "Opening your Sharing Permissions.", "শেয়ারের অনুমতি" if is_bn else "Sharing Permissions"),
        "navigate_notifications": (f"{base}/notifications", "আপনার নোটিফিকেশন খুলছি।" if is_bn else "Opening your Notifications.", "নোটিফিকেশন" if is_bn else "Notifications"),
        "navigate_profile": (f"{base}/profile", "আপনার প্রোফাইল ও এলাকা সেটিংস খুলছি।" if is_bn else "Opening My Profile & Location.", "আমার প্রোফাইল" if is_bn else "My Profile"),
    }
    if intent in simple_nav:
        href, msg, label = simple_nav[intent]
        return _build_response(reply=msg, lang=lang, role_area="patient", intent=intent, action={"type": "navigate", "href": href, "label": label})

    if intent == "switch_language":
        target = params.get("target_locale") or ("en" if ui_locale == "bn" else "bn")
        return _build_response(
            reply="ভাষা বাংলায় পরিবর্তন করা হচ্ছে।" if target == "bn" else "Switching language to English.",
            lang=target,
            role_area="patient",
            intent=intent,
            action={"type": "switch_language", "locale": target, "label": "বাংলা" if target == "bn" else "English"},
        )

    if intent == "start_guide_tour":
        return _build_response(
            reply="রোগী ড্যাশবোর্ডের গাইড ট্যুর চালু করছি।" if is_bn else "Starting the Patient Dashboard Guide Tour.",
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "start_guide_tour", "home_href": f"{base}/home", "label": "Guide Tour"},
        )

    if intent == "start_triage":
        mode = params.get("mode") or "voice"
        return _build_response(
            reply="লক্ষণ যাচাই শুরু করছি।" if is_bn else f"Opening {'text' if mode == 'text' else 'voice'} symptom check.",
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/triage?mode={mode}", "label": "লক্ষণ যাচাই" if is_bn else "Symptom Check"},
        )

    if intent == "resume_triage":
        latest_ts = TriageSession.objects.filter(patient=patient).order_by("-started_at").first()
        if not latest_ts:
            return _build_response(
                reply="আপনার কোনো আগের লক্ষণ যাচাই পাওয়া যায়নি। নতুন করে শুরু করছি।" if is_bn else "You don't have a previous symptom check yet. Opening a new one.",
                lang=lang,
                role_area="patient",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/triage?mode=voice", "label": "Start Triage"},
            )
        href = (
            f"{base}/triage/summary/{latest_ts.public_id}"
            if latest_ts.state in ("SUMMARY_PENDING_REVIEW", "CONFIRMED_BY_PATIENT")
            else f"{base}/triage/session/{latest_ts.public_id}"
        )
        return _build_response(
            reply="আপনার সর্বশেষ ট্রায়াজ সেশন খুলছি।" if is_bn else "Opening your latest triage session.",
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": href, "label": "Triage Summary" if "summary" in href else "Resume Triage"},
        )

    if intent == "find_doctors":
        spec = params.get("specialty_obj") or (Specialty.objects.filter(code=params.get("specialty")).first() if params.get("specialty") else _extract_specialty(text))
        area = params.get("area_obj") or (_extract_area(str(params.get("area") or "")) if params.get("area") else _extract_area(text))
        ref_area = area or patient.area
        qs = list_practitioners(
            area_id=str(area.public_id) if area else None,
            specialty_code=spec.code if spec else None,
        )
        docs = list(qs)
        if not docs and area:
            # Fallback nearest outward
            docs = list(list_practitioners(specialty_code=spec.code if spec else None))
        if ref_area:
            docs.sort(key=lambda p: ((best_practitioner_proximity(p, ref_area, specialty_code=spec.code if spec else None) or {}).get("tier", 99), (p.name or "").lower()))

        qparts = []
        if spec:
            qparts.append(f"specialty={spec.code}")
        if area:
            qparts.append(f"area={area.public_id}")
        href = f"{base}/doctors" + (f"?{'&'.join(qparts)}" if qparts else "")

        cards = []
        for d in docs[:3]:
            role = next((r for r in d.roles.all() if r.active and (not spec or r.specialty_id == spec.id)), None)
            fac = role.facility if role else None
            prox = best_practitioner_proximity(d, ref_area, specialty_code=spec.code if spec else None) if ref_area else None
            cards.append({
                "title": d.name_bn if (is_bn and d.name_bn) else d.name,
                "subtitle": (fac.name_bn if (is_bn and fac and fac.name_bn) else (fac.name if fac else "")),
                "badge": (prox["label_bn"] if is_bn else prox["label_en"]) if prox else None,
                "href": href,
            })

        spec_label = (spec.name_bn if is_bn else spec.name_en) if spec else ("বিশেষজ্ঞ" if is_bn else "specialist")
        area_label = (area.name_bn if is_bn else area.name_en) if area else ((patient.area.name_bn if is_bn else patient.area.name_en) if patient.area else "")
        if docs:
            top = cards[0]["title"]
            reply = (
                f"{area_label + ' এলাকার ' if area_label else ''}সবচেয়ে কাছের {spec_label} ডাক্তারদের তালিকা খুলছি। শীর্ষে আছেন {top}।"
                if is_bn
                else f"Opening the nearest {spec_label} doctors{f' near {area_label}' if area_label else ''}. Closest match: {top}."
            )
        else:
            reply = (
                f"{spec_label} ডাক্তারদের তালিকা খুলছি।" if is_bn else f"Opening the doctor directory for {spec_label}."
            )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": href, "label": spec_label},
            cards=cards,
        )

    if intent == "doctor_availability":
        # Extract doctor name tokens
        cleaned = re.sub(r"\b(when|is|dr\.?|available|slots?|free|time|schedule|check|for|the)\b", " ", text, flags=re.I)
        cleaned = re.sub(r"(ডা[.:ঃ]?|খালি|সময়|কবে|দেখাও|এর|আছে)", " ", cleaned).strip()
        cand_docs = Practitioner.objects.filter(Q(name__icontains=cleaned) | Q(name_bn__icontains=cleaned)).prefetch_related("roles__facility")[:3] if cleaned else []
        now = timezone.now()
        if not cand_docs:
            return _build_response(
                reply="নির্দিষ্ট ডাক্তারটি খুঁজে পাইনি। সব ডাক্তারের তালিকা খুলছি।" if is_bn else "I couldn't match that doctor's name. Opening the doctor directory.",
                lang=lang,
                role_area="patient",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/doctors", "label": "Find a doctor"},
            )
        doc = cand_docs[0]
        slots = list(Slot.objects.filter(schedule__practitioner_role__practitioner=doc, state="AVAILABLE", start__gte=now).order_by("start")[:3])
        doc_name = doc.name_bn if (is_bn and doc.name_bn) else doc.name
        if slots:
            times = ", ".join(_fmt_dt(s.start, lang) for s in slots)
            reply = (
                f"{doc_name}-এর পরবর্তী খালি সময়: {times}। বুক করতে ডাক্তার পাতা খুলছি।"
                if is_bn
                else f"{doc_name}'s next open slots: {times}. Opening the directory so you can book."
            )
        else:
            reply = (
                f"{doc_name}-এর এখন কোনো খালি স্লট নেই।" if is_bn else f"{doc_name} has no open slots right now."
            )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/doctors", "label": doc_name},
        )

    if intent == "schedule_ride":
        from apps.rides.models import RideBooking

        appts = list(
            Appointment.objects.filter(
                patient=patient,
                state__in=("REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED"),
            )
            .select_related("slot", "facility", "practitioner")
            .order_by("slot__start")
        )
        target_appt = None
        for a in appts:
            if not RideBooking.objects.filter(appointment=a, state__in=RideBooking.ACTIVE_STATES).exists():
                target_appt = a
                break
        if target_appt:
            fac_name = target_appt.facility.name_bn if (is_bn and target_appt.facility.name_bn) else target_appt.facility.name
            when_str = _fmt_dt(target_appt.slot.start, lang)
            return _build_response(
                reply=(
                    f"{fac_name}-এ ({when_str}) আপনার সাক্ষাতের জন্য রাইড বুক করার ফর্ম খুলছি।"
                    if is_bn
                    else f"Opening the Medi-Ride scheduler pre-filled for your visit at {fac_name} ({when_str})."
                ),
                lang=lang,
                role_area="patient",
                intent=intent,
                action={
                    "type": "navigate",
                    "href": f"{base}/rides?book=1&appointment={target_appt.public_id}",
                    "label": "রাইড বুক করুন" if is_bn else "Schedule Ride",
                },
            )
        return _build_response(
            reply=(
                "মেডিকেল রাইড বুকিং পাতা খুলছি। আপনি হাসপাতাল ও পিকআপ সময় বেছে নিতে পারবেন।"
                if is_bn
                else "Opening the Medi-Ride scheduler so you can choose your destination hospital and pickup time."
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            action={
                "type": "navigate",
                "href": f"{base}/rides?book=1",
                "label": "রাইড বুক করুন" if is_bn else "Schedule Ride",
            },
        )

    if intent == "ride_status":
        from apps.rides.models import RideBooking

        ride = (
            RideBooking.objects.filter(patient=patient, state__in=RideBooking.ACTIVE_STATES)
            .select_related("driver", "destination_facility")
            .order_by("scheduled_pickup_at")
            .first()
        )
        if not ride:
            return _build_response(
                reply=(
                    "আপনার বর্তমানে কোনো চলমান মেডিকেল রাইড নেই। ডাক্তারের কাছে যেতে একটি রাইড বুক করতে চান?"
                    if is_bn
                    else "You don't have an active medical ride right now. Would you like to schedule one for your next doctor visit?"
                ),
                lang=lang,
                role_area="patient",
                intent=intent,
                cards=[
                    {
                        "title": "নতুন রাইড বুক করুন" if is_bn else "Schedule Medical Ride",
                        "subtitle": "ভেরিফাইড ড্রাইভার ও সাশ্রয়ী ভাড়া" if is_bn else "Verified driver & live route tracker",
                        "href": f"{base}/rides?book=1",
                    }
                ],
            )
        fac_name = ride.destination_facility.name_bn if (is_bn and ride.destination_facility.name_bn) else ride.destination_facility.name
        when_str = _fmt_dt(ride.scheduled_pickup_at, lang)
        drv_str = (
            f"{ride.driver.name_bn or ride.driver.name} ({ride.driver.vehicle_plate})"
            if (is_bn and ride.driver)
            else f"{ride.driver.name} ({ride.driver.vehicle_plate})" if ride.driver else ("ড্রাইভার নির্ধারণ হচ্ছে" if is_bn else "assigning driver")
        )
        state_labels_bn = {
            "SCHEDULED": "নির্ধারিত",
            "DRIVER_ASSIGNED": "ড্রাইভার যুক্ত",
            "DRIVER_EN_ROUTE": "ড্রাইভার আসছেন",
            "ARRIVED_AT_PICKUP": "পিকআপ পয়েন্টে পৌঁছেছেন",
            "IN_TRANSIT": "হাসপাতালের পথে",
        }
        st_lbl = state_labels_bn.get(ride.state, ride.state) if is_bn else ride.state.replace("_", " ").title()
        reply = (
            f"{fac_name}-এর জন্য আপনার রাইড এখন «{st_lbl}» অবস্থায় আছে। পিকআপ: {when_str}, ড্রাইভার: {drv_str}, বোর্ডিং পিন: {ride.pickup_pin}।"
            if is_bn
            else f"Your ride to {fac_name} is {st_lbl}. Pickup: {when_str}, Driver: {drv_str}, Boarding PIN: {ride.pickup_pin}."
        )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            cards=[
                {
                    "title": f"{fac_name} · PIN {ride.pickup_pin}",
                    "subtitle": f"{drv_str} · {when_str}",
                    "badge": ride.state,
                    "href": f"{base}/rides",
                }
            ],
        )

    if intent == "cancel_ride":
        from apps.rides.models import RideBooking

        ride = (
            RideBooking.objects.filter(
                patient=patient,
                state__in=("SCHEDULED", "DRIVER_ASSIGNED", "DRIVER_EN_ROUTE", "ARRIVED_AT_PICKUP"),
            )
            .select_related("destination_facility")
            .order_by("scheduled_pickup_at")
            .first()
        )
        if not ride:
            return _build_response(
                reply="বাতিল করার মতো কোনো চলমান রাইড পাওয়া যায়নি।" if is_bn else "No cancellable active ride was found.",
                lang=lang,
                role_area="patient",
                intent=intent,
            )
        fac_name = ride.destination_facility.name_bn if (is_bn and ride.destination_facility.name_bn) else ride.destination_facility.name
        when_str = _fmt_dt(ride.scheduled_pickup_at, lang)
        return _build_response(
            reply=(
                f"{fac_name}-এর ({when_str}) মেডিকেল রাইডটি কি বাতিল করবেন? অনুগ্রহ করে নিশ্চিত করুন।"
                if is_bn
                else f"Are you sure you want to cancel your medical ride to {fac_name} scheduled for {when_str}?"
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "cancel_ride",
                "title": "মেডিকেল রাইড বাতিল করুন" if is_bn else "Cancel Medical Ride",
                "description": f"{fac_name} · {when_str}",
                "confirm_label": "রাইড বাতিল করুন" if is_bn else "Cancel Ride",
                "destructive": True,
                "params": {"ride_id": str(ride.public_id)},
            },
        )

    if intent == "next_appointment":
        appts = list(
            Appointment.objects.filter(patient=patient, state__in=("REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED"))
            .select_related("slot", "facility", "practitioner")
            .order_by("slot__start")
        )
        if not appts:
            return _build_response(
                reply="আপনার বর্তমানে কোনো চলমান অ্যাপয়েন্টমেন্ট নেই। নতুন ডাক্তার দেখতে চান?" if is_bn else "You have no active appointments right now. Would you like to browse nearest doctors?",
                lang=lang,
                role_area="patient",
                intent=intent,
                cards=[{"title": "কাছের ডাক্তার খুঁজুন" if is_bn else "Find Nearest Doctor", "subtitle": "অ্যাপয়েন্টমেন্ট অনুরোধ করুন" if is_bn else "Request an open slot", "href": f"{base}/doctors"}],
            )
        a = appts[0]
        doc = a.practitioner
        doc_name = doc.name_bn if (is_bn and doc.name_bn) else doc.name
        fac_name = a.facility.name_bn if (is_bn and a.facility.name_bn) else a.facility.name
        when_str = _fmt_dt(a.slot.start, lang)
        reply = (
            f"আপনার পরবর্তী সাক্ষাৎ {doc_name}-এর সাথে ({fac_name}), সময়: {when_str} (অবস্থা: {a.state})।"
            if is_bn
            else f"Your next visit is with {doc_name} at {fac_name} on {when_str} (Status: {a.state})."
        )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            cards=[{"title": doc_name, "subtitle": f"{fac_name} · {when_str}", "badge": a.state, "href": f"{base}/appointments/{a.public_id}"}],
        )

    if intent == "rate_doctor":
        completed = (
            Appointment.objects.filter(patient=patient, state="COMPLETED")
            .select_related("practitioner", "facility")
            .order_by("-updated_at")
            .first()
        )
        if not completed:
            return _build_response(
                reply="রিভিউ দেওয়ার মতো কোনো সম্পন্ন সাক্ষাৎ এখনো নেই। সাক্ষাৎ সম্পন্ন হলে অ্যাপয়েন্টমেন্ট পাতা থেকে রেটিং দিতে পারবেন।" if is_bn else "You don't have a completed visit to rate yet. Once a doctor marks your visit completed, you can leave a review from Appointments.",
                lang=lang,
                role_area="patient",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/appointments", "label": "Appointments"},
            )
        doc = completed.practitioner
        doc_name = doc.name_bn if (is_bn and doc.name_bn) else doc.name
        return _build_response(
            reply=f"{doc_name}-কে রিভিউ দেওয়ার পাতা খুলছি।" if is_bn else f"Opening your completed visit with {doc_name} so you can submit your rating.",
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/appointments/{completed.public_id}", "label": "Rate Doctor"},
        )

    if intent == "reports_summary":
        hist = get_or_build_patient_report_history(patient)
        total = hist.get("reports_count", 0)
        if total == 0:
            return _build_response(
                reply="আপনার কোনো বিশ্লেষিত মেডিকেল রিপোর্ট এখনো নেই। রিপোর্ট ট্যাব থেকে আপলোড করতে পারেন।" if is_bn else "You don't have any analyzed medical reports yet. You can upload one from the Reports tab.",
                lang=lang,
                role_area="patient",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/reports", "label": "Reports"},
            )
        pos = hist.get("positive_or_abnormal") or []
        verified = hist.get("verified_reports_count", 0)
        if pos:
            top_flags = ", ".join(f"{p['name']}: {p['value']} ({p['interpretation']})" for p in pos[:3])
            reply = (
                f"আপনার মোট {total}টি রিপোর্ট আছে ({verified}টি ডাক্তার-যাচাইকৃত)। উল্লেখযোগ্য অস্বাভাবিক ফলাফল: {top_flags}। এটি রোগ নির্ণয় নয় — অনুগ্রহ করে ডাক্তারের সাথে আলোচনা করুন।"
                if is_bn
                else f"You have {total} analyzed report(s) ({verified} clinician-verified). Flagged findings: {top_flags}. Note: this is a reference summary, not a diagnosis—please discuss with your doctor."
            )
        else:
            reply = (
                f"আপনার মোট {total}টি রিপোর্ট আছে ({verified}টি যাচাইকৃত) এবং কোনো অস্বাভাবিক ফলাফল চিহ্নিত হয়নি।"
                if is_bn
                else f"You have {total} analyzed report(s) ({verified} clinician-verified) with no abnormal flags detected."
            )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            cards=[{"title": "রিপোর্টগুলো দেখুন" if is_bn else "View All Reports", "subtitle": f"{total} report(s)", "href": f"{base}/reports"}],
        )

    if intent == "consents_summary":
        pending = list(ConsentRequest.objects.filter(patient=patient, state="PENDING").select_related("recipient_facility"))
        active = list(Consent.objects.filter(patient=patient, state="ACTIVE").select_related("recipient_facility"))
        cards = [
            {
                "title": r.recipient_facility.name,
                "subtitle": "অনুমতির অপেক্ষায়" if is_bn else "Pending your approval",
                "badge": "PENDING",
                "href": f"{base}/consents/{r.public_id}",
            }
            for r in pending[:3]
        ]
        reply = (
            f"আপনার {len(pending)}টি অপেক্ষমাণ শেয়ারের অনুরোধ এবং {len(active)}টি সক্রিয় শেয়ার রয়েছে।"
            if is_bn
            else f"You have {len(pending)} pending sharing request(s) and {len(active)} active share(s)."
        )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="patient",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/consents", "label": "Consents"} if not pending else None,
            cards=cards,
        )

    if intent == "notifications_summary":
        unread = list(Notification.objects.filter(recipient=user).exclude(state="READ").filter(read_at__isnull=True)[:5])
        if not unread:
            return _build_response(
                reply="আপনার কোনো অপঠিত নোটিফিকেশন নেই।" if is_bn else "You have no unread notifications.",
                lang=lang,
                role_area="patient",
                intent=intent,
            )
        preview = "; ".join(n.title for n in unread[:2])
        return _build_response(
            reply=(
                f"আপনার {len(unread)}টি অপঠিত নোটিফিকেশন আছে: {preview}।"
                if is_bn
                else f"You have {len(unread)} unread notification(s): {preview}."
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            cards=[{"title": n.title, "subtitle": n.body[:80], "href": f"{base}/notifications"} for n in unread[:2]],
        )

    # --- Tier-2 Confirmation-Gated Patient Actions ---
    if intent == "update_location":
        area = params.get("area_obj") or _extract_area(str(params.get("area") or text))
        if not area:
            return _build_response(
                reply="কোন এলাকা সেট করতে চান বুঝতে পারিনি। প্রোফাইল পাতা খুলছি।" if is_bn else "I couldn't recognize that area name. Opening your Profile so you can pick it directly.",
                lang=lang,
                role_area="patient",
                intent="navigate_profile",
                action={"type": "navigate", "href": f"{base}/profile", "label": "My Profile"},
            )
        h = area_hierarchy(area)
        label = h["label_bn"] if is_bn else h["label_en"]
        return _build_response(
            reply=(
                f"আপনার সংরক্ষিত এলাকা পরিবর্তন করে «{label}» করতে চান? নিশ্চিত করুন।"
                if is_bn
                else f"Would you like to save your location as {label} for nearest-doctor matching?"
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "update_patient_location",
                "title": "এলাকা আপডেট নিশ্চিত করুন" if is_bn else "Confirm Location Update",
                "description": label,
                "confirm_label": "সংরক্ষণ করুন" if is_bn else "Save Location",
                "params": {"area_id": str(area.public_id)},
            },
        )

    if intent == "cancel_appointment":
        path_ids = _extract_path_ids(current_path)
        appt = None
        if path_ids["appointment_id"]:
            appt = Appointment.objects.filter(public_id=path_ids["appointment_id"], patient=patient).select_related("slot", "facility", "practitioner").first()
        if not appt:
            appt = (
                Appointment.objects.filter(patient=patient, state__in=("REQUESTED", "ALTERNATE_SLOT_PROPOSED", "PATIENT_ACCEPTED", "CONFIRMED"))
                .select_related("slot", "facility", "practitioner")
                .order_by("slot__start")
                .first()
            )
        if not appt:
            return _build_response(
                reply="বাতিল করার মতো কোনো চলমান অ্যাপয়েন্টমেন্ট পাওয়া যায়নি।" if is_bn else "You don't have any active appointment to cancel.",
                lang=lang,
                role_area="patient",
                intent=intent,
            )
        doc_name = appt.practitioner.name
        when_str = _fmt_dt(appt.slot.start, lang)
        return _build_response(
            reply=(
                f"{doc_name}-এর সাথে ({when_str}) আপনার অ্যাপয়েন্টমেন্টটি কি নিশ্চিতভাবে বাতিল করতে চান?"
                if is_bn
                else f"Are you sure you want to cancel your appointment with {doc_name} on {when_str}?"
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "cancel_appointment",
                "title": "অ্যাপয়েন্টমেন্ট বাতিল" if is_bn else "Cancel Appointment",
                "description": f"{doc_name} · {appt.facility.name} · {when_str}",
                "confirm_label": "বাতিল নিশ্চিত করুন" if is_bn else "Confirm Cancel",
                "destructive": True,
                "params": {"appointment_id": str(appt.public_id)},
            },
        )

    if intent == "accept_alternate":
        appt = (
            Appointment.objects.filter(patient=patient, state="ALTERNATE_SLOT_PROPOSED")
            .select_related("slot", "facility", "practitioner")
            .order_by("-updated_at")
            .first()
        )
        if not appt:
            return _build_response(
                reply="বর্তমানে কোনো নতুন সময়ের প্রস্তাব অপেক্ষমাণ নেই।" if is_bn else "You have no proposed alternate appointment times waiting.",
                lang=lang,
                role_area="patient",
                intent=intent,
            )
        when_str = _fmt_dt(appt.slot.start, lang)
        return _build_response(
            reply=(
                f"{appt.practitioner.name}-এর প্রস্তাবিত নতুন সময় ({when_str}) কি গ্রহণ করবেন?"
                if is_bn
                else f"Accept the proposed time on {when_str} with {appt.practitioner.name}?"
            ),
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "accept_alternate_appointment",
                "title": "নতুন সময় গ্রহণ" if is_bn else "Accept Proposed Time",
                "description": f"{appt.practitioner.name} · {when_str}",
                "confirm_label": "গ্রহণ করুন" if is_bn else "Accept Time",
                "params": {"appointment_id": str(appt.public_id)},
            },
        )

    if intent == "consent_decision":
        c_act = params.get("consent_action") or "revoke"
        if c_act in ("grant", "refuse"):
            req = ConsentRequest.objects.filter(patient=patient, state="PENDING").select_related("recipient_facility").first()
            if not req:
                return _build_response(
                    reply="কোনো অপেক্ষমাণ শেয়ারের অনুরোধ নেই।" if is_bn else "You have no pending sharing requests.",
                    lang=lang,
                    role_area="patient",
                    intent=intent,
                )
            act_type = "grant_consent" if c_act == "grant" else "refuse_consent"
            return _build_response(
                reply=(
                    f"{req.recipient_facility.name}-কে রেকর্ড শেয়ারের অনুমতি {'দিতে' if c_act == 'grant' else 'প্রত্যাখ্যান করতে'} চান?"
                    if is_bn
                    else f"{'Approve' if c_act == 'grant' else 'Refuse'} record sharing request from {req.recipient_facility.name}?"
                ),
                lang=lang,
                role_area="patient",
                intent=intent,
                confirmation={
                    "action_type": act_type,
                    "title": ("শেয়ারের অনুমতি দিন" if c_act == "grant" else "অনুরোধ প্রত্যাখ্যান") if is_bn else ("Allow Sharing" if c_act == "grant" else "Refuse Request"),
                    "description": req.recipient_facility.name,
                    "confirm_label": ("অনুমতি দিন" if c_act == "grant" else "প্রত্যাখ্যান করুন") if is_bn else ("Allow" if c_act == "grant" else "Refuse"),
                    "destructive": c_act == "refuse",
                    "params": {"request_id": str(req.public_id)},
                },
            )
        else:
            active_c = Consent.objects.filter(patient=patient, state="ACTIVE").select_related("recipient_facility").first()
            if not active_c:
                return _build_response(
                    reply="বর্তমানে কোনো সক্রিয় শেয়ার নেই।" if is_bn else "You have no active record shares to revoke.",
                    lang=lang,
                    role_area="patient",
                    intent=intent,
                )
            return _build_response(
                reply=(
                    f"{active_c.recipient_facility.name}-এর সাথে রেকর্ড শেয়ার বন্ধ করতে চান?"
                    if is_bn
                    else f"Stop sharing your medical record with {active_c.recipient_facility.name}?"
                ),
                lang=lang,
                role_area="patient",
                intent=intent,
                confirmation={
                    "action_type": "revoke_consent",
                    "title": "শেয়ার বন্ধ করুন" if is_bn else "Stop Sharing Record",
                    "description": active_c.recipient_facility.name,
                    "confirm_label": "শেয়ার বন্ধ করুন" if is_bn else "Revoke Access",
                    "destructive": True,
                    "params": {"consent_id": str(active_c.public_id)},
                },
            )

    if intent == "mark_notifications_read":
        return _build_response(
            reply="সব অপঠিত নোটিফিকেশন পড়া হয়েছে হিসেবে চিহ্নিত করতে চান?" if is_bn else "Mark all unread notifications as read?",
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "mark_notifications_read",
                "title": "নোটিফিকেশন পঠিত চিহ্নিত করুন" if is_bn else "Mark All Read",
                "description": "সব অপঠিত বিজ্ঞপ্তি পঠিত হবে।" if is_bn else "Marks all unread notifications as read.",
                "confirm_label": "নিশ্চিত করুন" if is_bn else "Mark Read",
                "params": {},
            },
        )

    if intent == "sign_out":
        return _build_response(
            reply="আপনি কি সাইন আউট করতে চান?" if is_bn else "Would you like to sign out of Medi Waypoint?",
            lang=lang,
            role_area="patient",
            intent=intent,
            confirmation={
                "action_type": "client_sign_out",
                "title": "সাইন আউট" if is_bn else "Sign Out",
                "description": "আপনার সেশন বন্ধ হবে।" if is_bn else "End your current session safely.",
                "confirm_label": "সাইন আউট" if is_bn else "Sign Out",
                "destructive": True,
                "params": {},
            },
        )

    return _build_response(
        reply=_out_of_scope_reply("patient", is_bn, cross_dashboard=False),
        lang=lang,
        role_area="patient",
        intent="out_of_scope",
    )


# =============================================================================
# DOCTOR / CLINICIAN DASHBOARD COMMAND HANDLER (D1 - D24)
# =============================================================================

def _extract_patient_query(text: str) -> str:
    cleaned = re.sub(r"['’]s\b", "", text or "")
    cleaned = re.sub(
        r"\b(find|search|open|show|view|look\s*up|refer|confirm|complete|mark|visit|chart|record|for|patient|patients|this|his|her|their|the|my|appointment|appointments|as|completed|done|lab|results?|triage|history|reports?|allergies|medications?|summary|summarize|order|test|print|verify|latest|to|a|an|specialist|tab|page|list|directory)\b",
        " ",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(r"(রোগী|খোঁজো|খুঁজুন|দেখাও|খোলো|চার্ট|রেফার|করো|করুন|নিশ্চিত|সমাপ্ত|রিপোর্ট|ফলাফল|এর|কে|এই)", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip(" .,?!")


def _classify_clinical_deterministic(user, text: str, current_path: str) -> Optional[Dict[str, Any]]:
    low = (text or "").lower().strip()

    # Cross-dashboard / role-boundary guard (strictly refuse Patient or Admin dashboard requests from Doctor)
    if any(p.search(text or "") for p in _CLINICAL_CROSS_DASHBOARD_PATTERNS):
        return {"intent": "out_of_scope", "params": {"cross_dashboard": True}}

    # General off-topic refusal
    if any(p.search(text or "") for p in _GENERAL_OFF_TOPIC_PATTERNS):
        return {"intent": "out_of_scope", "params": {"cross_dashboard": False}}

    # Explicit help / capabilities request
    if _HELP_PATTERNS.search(text or ""):
        return {"intent": "help", "params": {}}

    # Language switch
    if re.search(r"\b(switch to english|english mode|change language to english|in english)\b|(ইংরেজি\s*(?:করো|করুন|ভাষা))", low, re.I):
        return {"intent": "switch_language", "params": {"target_locale": "en"}}
    if re.search(r"\b(switch to bangla|switch to bengali|bangla mode|change language to bangla|in bangla)\b|(বাংলা\s*(?:করো|করুন|ভাষা))", low, re.I):
        return {"intent": "switch_language", "params": {"target_locale": "bn"}}

    # Guide tour
    if re.search(r"\b(guide tour|start tour|take a tour|show tour|walkthrough)\b|(গাইড\s*ট্যুর|ট্যুর\s*(?:চালু|শুরু|দেখাও))", low, re.I):
        return {"intent": "start_guide_tour", "params": {}}

    # Sign out
    if re.search(r"\b(sign out|log out|logout|signout)\b|(সাইন\s*আউট|লগ\s*আউট)", low, re.I):
        return {"intent": "sign_out", "params": {}}

    # Offline emergency referral slip (must check before general referral)
    if re.search(r"\b(emergency referral|urgent transfer slip|offline referral)\b|(জরুরি\s*রেফারেল)", low, re.I):
        return {"intent": "create_emergency_referral", "params": {}}

    # ED register arrival
    if re.search(r"\b(register.*(?:ed|emergency)\s*(?:arrival|patient|visit)|new ed arrival|fast intake)\b|(জরুরি\s*বিভাগে.*(?:ভর্তি|নিবন্ধন))", low, re.I):
        return {"intent": "register_ed_arrival", "params": {}}

    # ED briefing
    if re.search(r"\b(how many.*(?:ed|emergency|critical|red)|ed\s*(?:status|summary|briefing))\b|(জরুরি\s*বিভাগের\s*(?:অবস্থা|সারাংশ)|কতজন.*জরুরি)", low, re.I):
        return {"intent": "ed_summary", "params": {}}

    # Open ED board
    if re.search(r"\b(emergency\s*dep(?:artment)?|open\s*ed\b|ed\s*board|ed\s*queue|all ed visits)\b|(জরুরি\s*বিভাগ)", low, re.I):
        tab = "all" if re.search(r"\ball\b|(সব)", low, re.I) else "active"
        return {"intent": "navigate_ed", "params": {"tab": tab}}

    # Add specialty to clinician profile
    if re.search(r"\b(add|include|update).*specialt", low, re.I) or re.search(r"(বিশেষত্ব.*(?:যোগ|আপডেট|হালনাগাদ))", text):
        spec = _extract_specialty(text)
        if spec:
            return {"intent": "add_specialty", "params": {"specialty_obj": spec}}
        return {"intent": "navigate_profile", "params": {}}

    # Medical book / clinical guideline RAG query
    if re.search(r"\b(guideline|protocol|medical book|reference book|knowledge base|what does.*(?:book|guideline)\s*say)\b|(মেডিকেল\s*বই|গাইডলাইন|জ্ঞানভাণ্ডার)", low, re.I):
        return {"intent": "knowledge_query", "params": {"query": text}}

    # Queue summary briefing
    if re.search(r"\b(summarize.*queue|queue summary|queue status|my workload|today'?s queue|any escalated)\b|(কিউ.*(?:অবস্থা|সারাংশ)|আজকের\s*কিউ)", low, re.I):
        return {"intent": "queue_summary", "params": {}}

    # Tier-2 appointment confirm / complete
    if re.search(r"\b(confirm.*appointment|approve.*appointment)\b|(অ্যাপয়েন্টমেন্ট\s*নিশ্চিত|সাক্ষাৎ\s*নিশ্চিত)", low, re.I):
        return {"intent": "confirm_appointment", "params": {"query": _extract_patient_query(text)}}
    if re.search(r"\b(complete.*(?:visit|appointment)|mark.*(?:visit|appointment).*completed?)\b|(সাক্ষাৎ\s*(?:সমাপ্ত|সম্পন্ন)|অ্যাপয়েন্টমেন্ট\s*সমাপ্ত)", low, re.I):
        return {"intent": "complete_appointment", "params": {"query": _extract_patient_query(text)}}

    # Tier-2 acknowledge referral
    if re.search(r"\b(acknowledge.*referral|accept.*referral)\b|(রেফারেল.*(?:গ্রহণ|অ্যাকনলেজ))", low, re.I):
        return {"intent": "acknowledge_referral", "params": {"query": _extract_patient_query(text)}}

    # Referral lookup by code
    m_code = _REF_CODE_RE.search(text or "")
    if m_code:
        return {"intent": "referral_lookup", "params": {"ref_code": m_code.group(1).upper()}}

    # Create referral (with optional patient name or contextual patient)
    if re.search(r"\b(new referral|create.*referral|refer\s+(?:patient|this|him|her|[a-z]))\b|(নতুন\s*রেফারেল|রেফার\s*করো|রেফার\s*করুন)", low, re.I):
        return {"intent": "create_referral", "params": {"query": _extract_patient_query(text)}}

    # Queue tab switches
    if re.search(r"\b(incoming referrals?)\b|(আগত\s*রেফারেল)", low, re.I):
        return {"intent": "navigate_queue", "params": {"tab": "incoming"}}
    if re.search(r"\b(outgoing referrals?|sent referrals?)\b|(প্রেরিত\s*রেফারেল)", low, re.I):
        return {"intent": "navigate_queue", "params": {"tab": "outgoing"}}
    if re.search(r"\b(needs?\s*(?:my\s*)?decision|pending decisions?)\b|(সিদ্ধান্ত\s*লাগবে)", low, re.I):
        return {"intent": "navigate_queue", "params": {"tab": "needs"}}

    # Verify report
    if re.search(r"\b(verify.*report|reports?\s*(?:to|for|awaiting)\s*verif|unverified report)\b|(রিপোর্ট\s*যাচাই|যাচাই\s*বাকি)", low, re.I):
        return {"intent": "verify_report", "params": {"query": _extract_patient_query(text)}}

    # Order diagnostic test on patient chart (match genuine clinical tests only — never "order pizza")
    if re.search(
        r"\b(order\s+(?:a\s+|an\s+)?(?:lab\s+)?(?:test|diagnostic|investigation|cbc|creatinine|ecg|ekg|x-?ray|ct|mri|ultrasound|usg|blood|urine|panel|hba1c|glucose|sugar|lipid|lft|rft|tsh|dengue|crp|esr|bilirubin|troponin|culture|scan|echo|biopsy)\b)|"
        r"(পরীক্ষার\s*আদেশ|টেস্ট\s*অর্ডার)",
        low,
        re.I,
    ):
        m_test = re.search(r"order\s+(?:a\s+|an\s+)?([a-z0-9\s\-]+?)(?:\s+test|\s+for|$)", low, re.I)
        test_name = (m_test.group(1).strip() if m_test else "").replace("lab", "").strip()
        if test_name in ("test", "diagnostic", "investigation"):
            test_name = ""
        m_for = re.search(r"\bfor\s+(?:patient\s+)?(.+)$", text, re.I)
        patient_q = _extract_patient_query(m_for.group(1)) if m_for else ""
        return {"intent": "order_test", "params": {"query": patient_q, "test_name": test_name}}

    # Record visit / print patient summary
    if re.search(r"\b(record\s*(?:a\s*)?visit|new visit|add visit)\b|(সাক্ষাৎ\s*লিখুন|ভিজিট\s*লিখুন)", low, re.I):
        return {"intent": "record_visit", "params": {"query": _extract_patient_query(text)}}
    if re.search(r"\b(print.*(?:summary|record)|patient-?held summary)\b|(সারাংশ\s*প্রিন্ট|রেকর্ড\s*প্রিন্ট)", low, re.I):
        return {"intent": "print_summary", "params": {"query": _extract_patient_query(text)}}

    # Patient chart summary Q&A (allergies / meds / abnormal labs)
    if re.search(r"\b(allergies|medications?|summarize.*(?:patient|chart)|abnormal.*labs?|patient\s*summary)\b|(অ্যালার্জি|ওষুধ|রোগীর\s*সারাংশ)", low, re.I):
        return {"intent": "patient_chart_summary", "params": {"query": _extract_patient_query(text)}}

    # Specific patient chart tab deep-links
    if re.search(r"\b(lab\s*results?|investigation\s*timeline|results?\s*tab)\b|(ফলাফল|ল্যাব\s*রেজাল্ট)", low, re.I):
        return {"intent": "open_patient_tab", "params": {"tab": "results", "query": _extract_patient_query(text)}}
    if re.search(r"\b(triage\s*history|triage\s*tab)\b|(ট্রায়াজ\s*ইতিহাস)", low, re.I):
        return {"intent": "open_patient_tab", "params": {"tab": "triage", "query": _extract_patient_query(text)}}
    if re.search(r"\b(patient'?s?\s*reports?|his\s*reports?|her\s*reports?|reports?\s*tab)\b|(রোগীর\s*রিপোর্ট)", low, re.I):
        return {"intent": "open_patient_tab", "params": {"tab": "reports", "query": _extract_patient_query(text)}}
    if re.search(r"\b(visit\s*history|his\s*visits?|her\s*visits?|visits?\s*tab)\b", low, re.I):
        return {"intent": "open_patient_tab", "params": {"tab": "visits", "query": _extract_patient_query(text)}}
    if re.search(r"\b(patient'?s?\s*referrals?|his\s*referrals?|her\s*referrals?|referrals?\s*tab)\b|(রোগীর\s*রেফারেল)", low, re.I):
        return {"intent": "open_patient_tab", "params": {"tab": "referrals", "query": _extract_patient_query(text)}}

    # Mark notifications read
    if re.search(r"\b(mark.*notifications?.*read|clear notifications)\b|(সব\s*নোটিফিকেশন\s*পড়া)", low, re.I):
        return {"intent": "mark_notifications_read", "params": {}}

    # Simple workspace navigations (checked BEFORE generic search_patient so "Open referrals" / "Open profile" never misroute)
    if re.search(r"\b(queue|dashboard)\b|(কিউ|ড্যাশবোর্ড)", low, re.I):
        return {"intent": "navigate_queue", "params": {"tab": "needs"}}
    if re.search(r"\b(referrals?)\b|(রেফারেল)", low, re.I):
        return {"intent": "navigate_referrals", "params": {}}
    if re.search(r"\b(profile|specialt|my info)\b|(প্রোফাইল|বিশেষত্ব)", low, re.I):
        return {"intent": "navigate_profile", "params": {}}
    if re.search(r"\b(notifications?|alerts?)\b|(নোটিফিকেশন|বিজ্ঞপ্তি)", low, re.I):
        return {"intent": "navigate_notifications", "params": {}}

    # Register new patient
    if re.search(r"\b(register.*(?:new\s*)?patient|add.*new\s*patient|new patient)\b|(নতুন\s*রোগী\s*(?:নিবন্ধন|যোগ))", low, re.I):
        return {"intent": "register_patient", "params": {}}

    # Find/search patient by name / ID (only when explicitly mentioning patient/chart/MWP-ID/phone, or matching an authorized patient)
    explicit_patient_search = bool(
        re.search(r"\b(find|search|open|look\s*up)\s+(?:the\s+)?(?:patient|chart)\s+", low, re.I)
        or re.search(r"(রোগী.*খোঁজ|রোগী.*খোলো|MWP-[A-Z0-9]+|\b01[3-9]\d{8}\b)", text, re.I)
    )
    if explicit_patient_search:
        q = _extract_patient_query(text)
        if q:
            return {"intent": "search_patient", "params": {"query": q}}
    elif re.search(r"\b(find|search|open|look\s*up)\s+[a-z]", low, re.I):
        q = _extract_patient_query(text)
        if q and _resolve_clinician_patient(user, q, current_path=""):
            return {"intent": "search_patient", "params": {"query": q}}

    if re.search(r"\b(patients?)\b|(রোগী)", low, re.I):
        return {"intent": "navigate_patients", "params": {}}

    return None


def _resolve_clinician_patient(user, query: str, current_path: str):
    """Resolve a clinician-authorized patient (strictly with active care relationship, INV-9) from query or current_path."""
    from apps.identity.relationship import has_care_relationship
    from apps.identity.selectors import get_patient_by_public_id, search_patients

    q = (query or "").strip()
    if q:
        user_fac_ids = list(
            active_memberships(user)
            .filter(role__in=["clinician", "facility_staff"])
            .values_list("facility_id", flat=True)
        )
        raw_matches = list(search_patients(user, query_str=q)[:15])
        authorized = [p for p in raw_matches if has_care_relationship(p, user_fac_ids)]
        if authorized:
            return authorized[:5]
    path_ids = _extract_path_ids(current_path)
    if path_ids["patient_id"]:
        try:
            p = get_patient_by_public_id(user, path_ids["patient_id"])
            return [p]
        except Exception:
            return []
    return []


def _handle_clinical_command(user, text: str, ui_locale: str, current_path: str, history: List[Dict[str, str]]) -> Dict[str, Any]:
    from apps.ai.report_analysis import get_or_build_patient_report_history
    from apps.documents.models import Document
    from apps.emergency_dept.models import EDVisit
    from apps.knowledge.search import search as search_knowledge
    from apps.referrals.selectors import get_referral_by_code, get_referral_by_public_id, list_referrals
    from apps.scheduling.selectors import list_appointments
    from apps.triage.models import TriageSession

    lang = _pick_lang(text, ui_locale)
    is_bn = lang == "bn"
    base = f"/{ui_locale}"

    classified = _classify_clinical_deterministic(user, text, current_path) or _route_with_llm(text, "clinical", lang, current_path, history)
    if not classified:
        return _build_response(
            reply=_out_of_scope_reply("clinical", is_bn, cross_dashboard=False),
            lang=lang,
            role_area="clinical",
            intent="out_of_scope",
        )

    intent = classified["intent"]
    params = classified.get("params") or {}

    if intent == "out_of_scope":
        return _build_response(
            reply=_out_of_scope_reply("clinical", is_bn, cross_dashboard=bool(params.get("cross_dashboard"))),
            lang=lang,
            role_area="clinical",
            intent="out_of_scope",
        )

    if intent == "help":
        return _build_response(
            reply=(
                "আমি আপনাকে কিউ সারাংশ, রোগী খোঁজা, চার্টের ট্যাব খোলা, টেস্ট অর্ডার, রেফারেল তৈরি, জরুরি বিভাগ বা প্রোফাইলের বিশেষত্ব আপডেটে সাহায্য করতে পারি।"
                if is_bn
                else "I can summarize your queue, search patients, open chart tabs/modals, check ED status, start referrals, confirm/complete appointments, or update your specialties."
            ),
            lang=lang,
            role_area="clinical",
            intent="help",
        )

    if intent == "switch_language":
        target = params.get("target_locale") or ("en" if ui_locale == "bn" else "bn")
        return _build_response(
            reply="ভাষা বাংলায় পরিবর্তন করা হচ্ছে।" if target == "bn" else "Switching language to English.",
            lang=target,
            role_area="clinical",
            intent=intent,
            action={"type": "switch_language", "locale": target, "label": "বাংলা" if target == "bn" else "English"},
        )

    if intent == "start_guide_tour":
        return _build_response(
            reply="ডাক্তার ড্যাশবোর্ডের গাইড ট্যুর চালু করছি।" if is_bn else "Starting the Doctor Dashboard Guide Tour.",
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "start_guide_tour", "home_href": f"{base}/dashboard", "label": "Guide Tour"},
        )

    if intent == "navigate_queue":
        tab = params.get("tab") or "needs"
        if tab not in ("needs", "incoming", "verify", "outgoing"):
            tab = "needs"
        tab_labels = {
            "needs": ("সিদ্ধান্তের কিউ", "Needs Decision"),
            "incoming": ("আগত রেফারেল", "Incoming Referrals"),
            "verify": ("যাচাই বাকি", "To Verify"),
            "outgoing": ("প্রেরিত রেফারেল", "Outgoing Referrals"),
        }
        lbl = tab_labels[tab][0] if is_bn else tab_labels[tab][1]
        return _build_response(
            reply=f"কিউ-এর «{lbl}» ট্যাব খুলছি।" if is_bn else f"Opening Queue — {lbl}.",
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/dashboard?tab={tab}", "label": lbl},
        )

    simple_clinical_nav = {
        "navigate_patients": (f"{base}/patients", "রোগীদের তালিকা খুলছি।" if is_bn else "Opening Patients directory.", "Patients"),
        "register_patient": (f"{base}/patients/new", "নতুন রোগী নিবন্ধন ফর্ম খুলছি।" if is_bn else "Opening New Patient Registration.", "Register Patient"),
        "navigate_referrals": (f"{base}/referrals", "রেফারেল তালিকা খুলছি।" if is_bn else "Opening Referrals.", "Referrals"),
        "create_emergency_referral": (f"{base}/emergency", "অফলাইন জরুরি রেফারেল স্লিপ খুলছি।" if is_bn else "Opening Offline Emergency Referral.", "Emergency Referral"),
        "navigate_profile": (f"{base}/doctor-profile", "আপনার চিকিৎসক প্রোফাইল ও বিশেষত্ব পাতা খুলছি।" if is_bn else "Opening Clinician Profile & Specialties.", "My Profile"),
        "navigate_notifications": (f"{base}/clinical-notifications", "নোটিফিকেশন খুলছি।" if is_bn else "Opening Notifications.", "Notifications"),
    }
    if intent in simple_clinical_nav:
        href, msg, lbl = simple_clinical_nav[intent]
        return _build_response(reply=msg, lang=lang, role_area="clinical", intent=intent, action={"type": "navigate", "href": href, "label": lbl})

    if intent == "navigate_ed":
        tab = "all" if params.get("tab") == "all" else "active"
        return _build_response(
            reply="জরুরি বিভাগ (ED) বোর্ড খুলছি।" if is_bn else f"Opening Emergency Department ({tab} visits).",
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/ed?tab={tab}", "label": "Emergency Dept"},
        )

    if intent == "register_ed_arrival":
        return _build_response(
            reply="জরুরি বিভাগে দ্রুত রোগী ভর্তির ফর্ম খুলছি।" if is_bn else "Opening Emergency Department fast arrival intake.",
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/ed?action=register", "label": "Register ED Arrival"},
        )

    if intent == "queue_summary":
        appts = list(list_appointments(user, role_view="clinician"))
        incoming = list(list_referrals(user, direction="incoming"))
        outgoing = list(list_referrals(user, direction="outgoing"))
        pending_appts = sum(1 for a in appts if a.state in ("REQUESTED", "PATIENT_ACCEPTED"))
        confirmed_appts = sum(1 for a in appts if a.state == "CONFIRMED")
        open_incoming = sum(1 for r in incoming if r.state in ("SENT", "ESCALATED"))
        escalated = sum(1 for r in incoming if r.state == "ESCALATED")
        reply = (
            f"কিউ সারাংশ: {pending_appts}টি নতুন অ্যাপয়েন্টমেন্ট অনুরোধ, {confirmed_appts}টি নিশ্চিত সাক্ষাৎ (সমাপ্ত বাকি), {open_incoming}টি আগত রেফারেল ({escalated}টি এস্কেলেটেড) এবং {len(outgoing)}টি প্রেরিত রেফারেল।"
            if is_bn
            else f"Queue Briefing: {pending_appts} appointment request(s) awaiting confirmation, {confirmed_appts} confirmed visit(s) ready to complete, {open_incoming} incoming referral(s) ({escalated} escalated), and {len(outgoing)} outgoing referral(s)."
        )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="clinical",
            intent=intent,
            cards=[
                {"title": "সিদ্ধান্তের কিউ" if is_bn else "Needs Decision", "subtitle": f"{pending_appts + confirmed_appts} active", "href": f"{base}/dashboard?tab=needs"},
                {"title": "আগত রেফারেল" if is_bn else "Incoming Referrals", "subtitle": f"{open_incoming} awaiting review", "href": f"{base}/dashboard?tab=incoming"},
            ],
        )

    if intent == "ed_summary":
        fac_ids = list(active_memberships(user).values_list("facility_id", flat=True))
        qs = EDVisit.objects.filter(state__in=("ARRIVED", "TRIAGED", "UNDER_CARE"))
        if not user.is_superuser:
            qs = qs.filter(facility_id__in=fac_ids)
        visits = list(qs)
        counts = {c: sum(1 for v in visits if v.triage_category == c) for c in ("RED", "ORANGE", "YELLOW", "GREEN", "BLUE")}
        reply = (
            f"জরুরি বিভাগে বর্তমানে {len(visits)}জন সক্রিয় রোগী আছেন — লাল (অতি জরুরি): {counts['RED']}, কমলা: {counts['ORANGE']}, হলুদ: {counts['YELLOW']}, সবুজ: {counts['GREEN']}।"
            if is_bn
            else f"Emergency Department: {len(visits)} active visit(s) — RED: {counts['RED']}, ORANGE: {counts['ORANGE']}, YELLOW: {counts['YELLOW']}, GREEN: {counts['GREEN']}."
        )
        return _build_response(
            reply=reply,
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/ed?tab=active", "label": "Open ED Board"},
        )

    if intent == "search_patient":
        q = str(params.get("query") or _extract_patient_query(text)).strip()
        matches = _resolve_clinician_patient(user, q, current_path="")
        if len(matches) == 1:
            p = matches[0]
            pname = f"{p.given_name} {p.family_name}".strip()
            return _build_response(
                reply=f"রোগী {pname}-এর চার্ট খুলছি।" if is_bn else f"Opening chart for {pname}.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients/{p.public_id}", "label": pname},
            )
        if len(matches) > 1:
            cards = [
                {
                    "title": f"{p.given_name} {p.family_name}".strip() + (f" ({p.name_bn})" if p.name_bn else ""),
                    "subtitle": p.phone or "",
                    "href": f"{base}/patients/{p.public_id}",
                }
                for p in matches[:4]
            ]
            return _build_response(
                reply=f"«{q}» নামে {len(matches)}জন রোগী পাওয়া গেছে। নিচ থেকে বেছে নিন:" if is_bn else f"Found {len(matches)} matching patients for '{q}'. Select one below:",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients?q={q}", "label": "View Search"},
                cards=cards,
            )
        return _build_response(
            reply=f"«{q}» নামে কোনো রোগী পাওয়া যায়নি।" if is_bn else f"No authorized patients matched '{q}'.",
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/patients?q={q}", "label": "Search Patients"},
        )

    if intent in ("open_patient_tab", "record_visit", "order_test", "print_summary", "create_referral", "verify_report", "patient_chart_summary"):
        q = str(params.get("query") or "").strip()
        matches = _resolve_clinician_patient(user, q, current_path)

        if intent == "create_referral" and not matches:
            return _build_response(
                reply="নতুন রেফারেল ফর্ম খুলছি।" if is_bn else "Opening New Referral draft form.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/referrals/new", "label": "New Referral"},
            )

        if intent == "verify_report" and not matches:
            from apps.identity.selectors import search_patients
            own_patient_ids = search_patients(user, query_str=None).values_list("id", flat=True)
            unverified = Document.objects.filter(patient_id__in=own_patient_ids, state="EXTRACTED_UNVERIFIED").select_related("patient").order_by("-created_at").first()
            if unverified:
                return _build_response(
                    reply=f"{unverified.original_filename} রিপোর্ট যাচাইয়ের পাতা খুলছি।" if is_bn else f"Opening verification for {unverified.original_filename}.",
                    lang=lang,
                    role_area="clinical",
                    intent=intent,
                    action={"type": "navigate", "href": f"{base}/patients/{unverified.patient.public_id}/reports/{unverified.public_id}/verify", "label": "Verify Report"},
                )
            return _build_response(
                reply="কোনো যাচাই বাকি রিপোর্ট পাওয়া যায়নি।" if is_bn else "No unverified reports are waiting right now.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/dashboard?tab=verify", "label": "To Verify"},
            )

        if not matches:
            return _build_response(
                reply="কোন রোগীর কথা বলছেন তা বুঝতে পারিনি। রোগীর নাম বলুন বা রোগীর চার্ট খুলুন।" if is_bn else "Please mention the patient's name or open their chart first.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients", "label": "Patients"},
            )

        p = matches[0]
        pname = f"{p.given_name} {p.family_name}".strip()

        if intent == "open_patient_tab":
            tab = params.get("tab") or "summary"
            return _build_response(
                reply=f"{pname}-এর চার্টের «{tab}» ট্যাব খুলছি।" if is_bn else f"Opening {pname}'s {tab} tab.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients/{p.public_id}?tab={tab}", "label": f"{pname} · {tab}"},
            )
        if intent == "record_visit":
            return _build_response(
                reply=f"{pname}-এর নতুন সাক্ষাৎ লেখার ফর্ম খুলছি।" if is_bn else f"Opening Record Visit form for {pname}.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients/{p.public_id}?action=record-visit", "label": "Record Visit"},
            )
        if intent == "order_test":
            test_name = str(params.get("test_name") or "").strip()
            extra = f"&test={test_name}" if test_name else ""
            return _build_response(
                reply=f"{pname}-এর জন্য {test_name or 'পরীক্ষার'} অর্ডার ফর্ম খুলছি।" if is_bn else f"Opening Order Test dialog for {pname}{f' ({test_name})' if test_name else ''}.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients/{p.public_id}?action=order-test{extra}", "label": "Order Test"},
            )
        if intent == "print_summary":
            return _build_response(
                reply=f"{pname}-এর প্রিন্টযোগ্য স্বাস্থ্য সারাংশ খুলছি।" if is_bn else f"Opening printable Patient-Held Summary for {pname}.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/patients/{p.public_id}?action=print-summary", "label": "Print Summary"},
            )
        if intent == "create_referral":
            ts = TriageSession.objects.filter(patient=p).order_by("-started_at").first()
            ts_q = f"&triage_session_id={ts.public_id}" if ts else ""
            return _build_response(
                reply=f"{pname}-কে রেফার করার ফর্ম খুলছি।" if is_bn else f"Opening New Referral form pre-filled for {pname}.",
                lang=lang,
                role_area="clinical",
                intent=intent,
                action={"type": "navigate", "href": f"{base}/referrals/new?patient={p.public_id}{ts_q}", "label": f"Refer {pname}"},
            )
        if intent == "verify_report":
            doc = Document.objects.filter(patient=p, state="EXTRACTED_UNVERIFIED").order_by("-created_at").first() or Document.objects.filter(patient=p).order_by("-created_at").first()
            if doc:
                return _build_response(
                    reply=f"{pname}-এর {doc.original_filename} রিপোর্ট যাচাই পাতা খুলছি।" if is_bn else f"Opening report verification for {pname} ({doc.original_filename}).",
                    lang=lang,
                    role_area="clinical",
                    intent=intent,
                    action={"type": "navigate", "href": f"{base}/patients/{p.public_id}/reports/{doc.public_id}/verify", "label": "Verify Report"},
                )
            return _build_response(
                reply=f"{pname}-এর কোনো আপলোড করা রিপোর্ট নেই।" if is_bn else f"{pname} has no uploaded reports yet.",
                lang=lang,
                role_area="clinical",
                intent=intent,
            )
        if intent == "patient_chart_summary":
            from apps.identity.selectors import get_patient_by_public_id
            from apps.records.models import ClinicalObservation
            try:
                p = get_patient_by_public_id(user, p.public_id)
            except Exception:
                return _build_response(
                    reply="এই রোগীর চার্ট দেখার অনুমতি নেই।" if is_bn else "You do not have an active care relationship to read this patient's chart.",
                    lang=lang,
                    role_area="clinical",
                    intent=intent,
                )
            all_obs = ClinicalObservation.objects.filter(patient=p).order_by("-observed_date")
            allergies = []
            meds = []
            for o in all_obs:
                c_low = (o.code or "").lower()
                n_low = (o.display_name or "").lower()
                if "allergy" in c_low or "allergy" in n_low:
                    allergies.append(o.display_name)
                elif "med" in c_low or "rx" in c_low or "drug" in n_low or "tablet" in n_low:
                    meds.append(o.display_name)
            hist = get_or_build_patient_report_history(p)
            pos = hist.get("positive_or_abnormal") or []
            a_str = ", ".join(allergies[:4]) or ("নেই" if is_bn else "None recorded")
            m_str = ", ".join(meds[:4]) or ("নেই" if is_bn else "None recorded")
            l_str = ", ".join(f"{x['name']}: {x['value']} ({x['interpretation']})" for x in pos[:3]) or ("কোনো অস্বাভাবিক মান নেই" if is_bn else "No abnormal flags")
            reply = (
                f"{pname}-এর চার্ট সারাংশ — অ্যালার্জি: {a_str}। বর্তমান ওষুধ: {m_str}। অস্বাভাবিক রিপোর্ট: {l_str}।"
                if is_bn
                else f"Chart snapshot for {pname} — Active allergies: {a_str}. Medications: {m_str}. Abnormal lab flags: {l_str}."
            )
            return _build_response(
                reply=reply,
                lang=lang,
                role_area="clinical",
                intent=intent,
                cards=[{"title": pname, "subtitle": "চার্ট খুলুন" if is_bn else "Open full patient chart", "href": f"{base}/patients/{p.public_id}"}],
            )

    if intent == "referral_lookup":
        ref_code = str(params.get("ref_code") or "").strip()
        ref = None
        if ref_code:
            try:
                ref = get_referral_by_code(user, ref_code)
            except Exception:
                ref = None
        if not ref:
            ref = list_referrals(user).first()
        if not ref:
            return _build_response(
                reply="কোনো রেফারেল পাওয়া যায়নি।" if is_bn else "No matching referrals found.",
                lang=lang,
                role_area="clinical",
                intent=intent,
            )
        return _build_response(
            reply=(
                f"রেফারেল {ref.reference_code} (অবস্থা: {ref.state}, জরুরিতা: {ref.urgency}) — কারণ: {ref.reason}।"
                if is_bn
                else f"Referral {ref.reference_code} (State: {ref.state}, Urgency: {ref.urgency}) — Reason: {ref.reason}."
            ),
            lang=lang,
            role_area="clinical",
            intent=intent,
            action={"type": "navigate", "href": f"{base}/referrals/{ref.public_id}", "label": ref.reference_code},
        )

    if intent == "knowledge_query":
        q = str(params.get("query") or text).strip()
        passages = []
        try:
            passages = search_knowledge(q, limit=2)
        except Exception:
            passages = []
        if not passages:
            return _build_response(
                reply="অনুমোদিত মেডিকেল রেফারেন্স বইয়ে এই বিষয়ে সরাসরি কোনো অংশ পাওয়া যায়নি।" if is_bn else "No approved medical book passages matched that query in the knowledge base.",
                lang=lang,
                role_area="clinical",
                intent=intent,
            )
        cite = "; ".join(f"[{p['document_name']}, p. {p['page_number']}]: {p['relevant_information'][:180]}" for p in passages)
        return _build_response(
            reply=(f"অনুমোদিত রেফারেন্স: {cite}" if is_bn else f"Approved clinical reference: {cite}"),
            lang=lang,
            role_area="clinical",
            intent=intent,
        )

    # --- Tier-2 Confirmation-Gated Clinician Actions ---
    if intent in ("confirm_appointment", "complete_appointment"):
        target_states = ("REQUESTED", "PATIENT_ACCEPTED") if intent == "confirm_appointment" else ("CONFIRMED",)
        q = str(params.get("query") or "").strip().lower()
        appts = list(
            list_appointments(user, role_view="clinician")
            .filter(state__in=target_states)
            .select_related("patient", "slot")
            .order_by("slot__start")
        )
        matched = None
        if q:
            for a in appts:
                full = f"{a.patient.given_name} {a.patient.family_name} {a.patient.name_bn}".lower()
                if q in full:
                    matched = a
                    break
        if not matched and appts:
            matched = appts[0]
        if not matched:
            return _build_response(
                reply="এই কাজের উপযোগী কোনো অ্যাপয়েন্টমেন্ট কিউতে নেই।" if is_bn else "No eligible appointments found in your queue for that action.",
                lang=lang,
                role_area="clinical",
                intent=intent,
            )
        pname = f"{matched.patient.given_name} {matched.patient.family_name}".strip()
        when_str = _fmt_dt(matched.slot.start, lang)
        is_confirm = intent == "confirm_appointment"
        return _build_response(
            reply=(
                f"{pname}-এর ({when_str}) সাক্ষাৎ কি {'নিশ্চিত' if is_confirm else 'সমাপ্ত'} করবেন?"
                if is_bn
                else f"{'Confirm' if is_confirm else 'Mark completed'} the appointment with {pname} on {when_str}?"
            ),
            lang=lang,
            role_area="clinical",
            intent=intent,
            confirmation={
                "action_type": intent,
                "title": ("সাক্ষাৎ নিশ্চিত করুন" if is_confirm else "সাক্ষাৎ সমাপ্ত করুন") if is_bn else ("Confirm Appointment" if is_confirm else "Complete Visit"),
                "description": f"{pname} · {when_str}",
                "confirm_label": ("নিশ্চিত করুন" if is_confirm else "সমাপ্ত করুন") if is_bn else ("Confirm" if is_confirm else "Mark Completed"),
                "params": {"appointment_id": str(matched.public_id)},
            },
        )

    if intent == "acknowledge_referral":
        path_ids = _extract_path_ids(current_path)
        ref = None
        if path_ids["referral_id"]:
            try:
                ref = get_referral_by_public_id(user, path_ids["referral_id"])
            except Exception:
                ref = None
        if not ref:
            ref = list_referrals(user, direction="incoming").filter(state__in=("SENT", "ESCALATED")).first()
        if not ref or ref.state not in ("SENT", "ESCALATED"):
            return _build_response(
                reply="গ্রহণ করার মতো কোনো আগত রেফারেল পাওয়া যায়নি।" if is_bn else "No incoming referrals awaiting acknowledgement were found.",
                lang=lang,
                role_area="clinical",
                intent=intent,
            )
        return _build_response(
            reply=f"রেফারেল {ref.reference_code} কি গ্রহণ (Acknowledge) করবেন?" if is_bn else f"Acknowledge incoming referral {ref.reference_code} ({ref.reason})?",
            lang=lang,
            role_area="clinical",
            intent=intent,
            confirmation={
                "action_type": "acknowledge_referral",
                "title": "রেফারেল গ্রহণ করুন" if is_bn else "Acknowledge Referral",
                "description": f"{ref.reference_code} · {ref.reason[:80]}",
                "confirm_label": "গ্রহণ করুন" if is_bn else "Acknowledge",
                "params": {"referral_id": str(ref.public_id)},
            },
        )

    if intent == "add_specialty":
        spec = params.get("specialty_obj") or _extract_specialty(str(params.get("specialty") or text))
        if not spec:
            return _build_response(
                reply="কোন বিশেষত্ব যোগ করবেন? প্রোফাইল পাতা খুলছি।" if is_bn else "Opening your Clinician Profile so you can pick your specialties.",
                lang=lang,
                role_area="clinical",
                intent="navigate_profile",
                action={"type": "navigate", "href": f"{base}/doctor-profile", "label": "My Profile"},
            )
        sname = spec.name_bn if is_bn else spec.name_en
        return _build_response(
            reply=f"আপনার প্রোফাইলে «{sname}» বিশেষত্ব যোগ করবেন?" if is_bn else f"Add {sname} to your active clinician specialties (with bookable slots)?",
            lang=lang,
            role_area="clinical",
            intent=intent,
            confirmation={
                "action_type": "add_clinician_specialty",
                "title": "বিশেষত্ব যোগ করুন" if is_bn else "Add Specialty",
                "description": sname,
                "confirm_label": "যোগ করুন" if is_bn else "Add Specialty",
                "params": {"specialty_code": spec.code},
            },
        )

    if intent == "mark_notifications_read":
        return _build_response(
            reply="সব অপঠিত নোটিফিকেশন পড়া হয়েছে চিহ্নিত করবেন?" if is_bn else "Mark all unread notifications as read?",
            lang=lang,
            role_area="clinical",
            intent=intent,
            confirmation={
                "action_type": "mark_notifications_read",
                "title": "নোটিফিকেশন পঠিত করুন" if is_bn else "Mark All Read",
                "description": "সব অপঠিত বিজ্ঞপ্তি পঠিত হবে।" if is_bn else "Marks all unread notifications as read.",
                "confirm_label": "নিশ্চিত করুন" if is_bn else "Mark Read",
                "params": {},
            },
        )

    if intent == "sign_out":
        return _build_response(
            reply="আপনি কি সাইন আউট করতে চান?" if is_bn else "Would you like to sign out of Medi Waypoint?",
            lang=lang,
            role_area="clinical",
            intent=intent,
            confirmation={
                "action_type": "client_sign_out",
                "title": "সাইন আউট" if is_bn else "Sign Out",
                "description": "আপনার সেশন বন্ধ হবে।" if is_bn else "End your current session safely.",
                "confirm_label": "সাইন আউট" if is_bn else "Sign Out",
                "destructive": True,
                "params": {},
            },
        )

    return _build_response(
        reply=_out_of_scope_reply("clinical", is_bn, cross_dashboard=False),
        lang=lang,
        role_area="clinical",
        intent="out_of_scope",
    )


# =============================================================================
# PUBLIC ENTRYPOINTS (COMMAND + TIER-2 CONFIRMED EXECUTION)
# =============================================================================

def process_assistant_command(
    *,
    user,
    text: str,
    role_area: str,
    locale: str = "en",
    current_path: str = "",
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    area = _verify_role_area(user, role_area)
    clean_text = (text or "").strip()[:800]
    if not clean_text:
        raise ValidationError("Command text is required.")
    ui_locale = "bn" if locale == "bn" else "en"
    if area == "patient":
        return _handle_patient_command(user, clean_text, ui_locale, current_path, history or [])
    return _handle_clinical_command(user, clean_text, ui_locale, current_path, history or [])


@transaction.atomic
def execute_confirmed_action(
    *,
    user,
    request,
    role_area: str,
    action_type: str,
    params: Dict[str, Any],
    locale: str = "en",
) -> Dict[str, Any]:
    """Execute an explicitly user-confirmed Tier-2 action with full server-side RBAC and audit logging."""
    area = _verify_role_area(user, role_area)
    is_bn = locale == "bn"
    request_id = getattr(request, "request_id", "")

    if action_type == "mark_notifications_read":
        from apps.notifications.models import Notification
        updated = Notification.objects.filter(recipient=user).exclude(state="READ").update(state="READ", read_at=timezone.now())
        return {
            "ok": True,
            "reply": f"{updated}টি নোটিফিকেশন পঠিত হিসেবে চিহ্নিত হয়েছে।" if is_bn else f"Marked {updated} notification(s) as read.",
            "refresh": ["notifications"],
        }

    # Patient-only Tier-2 actions
    if area == "patient":
        from apps.consent.services import grant_consent_request, refuse_consent_request, revoke_consent
        from apps.identity.models import Patient
        from apps.scheduling.services import execute_appointment_transition

        patient = Patient.objects.select_for_update().filter(pk=user.patient_account.patient_id).first()
        if not patient:
            raise NotFoundError("Patient record not found.")

        if action_type == "update_patient_location":
            area_id = params.get("area_id")
            target_area = Area.objects.select_related("parent__parent").filter(public_id=area_id).first()
            if not target_area:
                raise NotFoundError("Selected area not found.")
            patient.area = target_area
            patient.save(update_fields=["area", "updated_at"])
            h = area_hierarchy(target_area)
            record_audit_event(action="update", object_type="patient_profile", object_id=str(patient.public_id), actor_user=user, patient_id=str(patient.public_id), reason="musaid_ai location update", request_id=request_id)
            lbl = h["label_bn"] if is_bn else h["label_en"]
            return {
                "ok": True,
                "reply": f"আপনার এলাকা «{lbl}» হিসেবে সংরক্ষিত হয়েছে।" if is_bn else f"Your location has been updated to {lbl}.",
                "refresh": ["me", "profile", "practitioners"],
            }

        if action_type == "cancel_ride":
            from apps.rides.services import execute_ride_transition

            ride_id = params.get("ride_id")
            execute_ride_transition(
                user=user,
                ride_public_id=ride_id,
                action="cancel",
                payload={"reason": "Cancelled via Musa'id AI"},
                request_id=request_id,
            )
            return {
                "ok": True,
                "reply": "আপনার মেডিকেল রাইডটি বাতিল করা হয়েছে।" if is_bn else "Your medical ride has been cancelled.",
                "refresh": ["rides", "appointments"],
            }

        if action_type == "cancel_appointment":
            appt_id = params.get("appointment_id")
            execute_appointment_transition(user=user, appointment_public_id=appt_id, action="cancel", payload={}, request_id=request_id)
            return {
                "ok": True,
                "reply": "অ্যাপয়েন্টমেন্টটি বাতিল করা হয়েছে।" if is_bn else "Your appointment has been cancelled.",
                "refresh": ["appointments"],
            }

        if action_type == "accept_alternate_appointment":
            appt_id = params.get("appointment_id")
            execute_appointment_transition(user=user, appointment_public_id=appt_id, action="patient_accept", payload={}, request_id=request_id)
            return {
                "ok": True,
                "reply": "প্রস্তাবিত নতুন সময় গ্রহণ করা হয়েছে।" if is_bn else "Proposed new appointment time accepted.",
                "refresh": ["appointments"],
            }

        if action_type == "grant_consent":
            grant_consent_request(user, params.get("request_id"), request_id=request_id)
            return {"ok": True, "reply": "রেকর্ড শেয়ারের অনুমতি দেওয়া হয়েছে।" if is_bn else "Record sharing permission granted.", "refresh": ["consents"]}

        if action_type == "refuse_consent":
            refuse_consent_request(user, params.get("request_id"), request_id=request_id)
            return {"ok": True, "reply": "শেয়ারের অনুরোধ প্রত্যাখ্যান করা হয়েছে।" if is_bn else "Sharing request refused.", "refresh": ["consents"]}

        if action_type == "revoke_consent":
            revoke_consent(user, params.get("consent_id"), request_id=request_id)
            return {"ok": True, "reply": "রেকর্ড শেয়ার বন্ধ করা হয়েছে।" if is_bn else "Record sharing access revoked.", "refresh": ["consents"]}

        if action_type == "log_wellness_meal":
            from apps.common.exceptions import ConsentRequiredError
            from apps.wellness.models import MealEntry, WellnessProfile

            profile = WellnessProfile.objects.filter(patient=patient, opted_in=True).first()
            if not profile:
                raise ConsentRequiredError("Opt in to personal wellness check-ins before saving a meal.")
            description = str(params.get("description") or "").strip()[:300]
            if not description:
                raise ValidationError("Meal description is required.")
            meal_type = params.get("meal_type") if params.get("meal_type") in {"breakfast", "lunch", "dinner", "snack"} else "lunch"
            meal = MealEntry.objects.create(
                patient=patient,
                observed_date=timezone.localdate(),
                meal_type=meal_type,
                description=description,
                portion_certainty="uncertain",
                source="patient_manual",
            )
            record_audit_event(
                action="wellness.meal.created",
                object_type="MealEntry",
                object_id=str(meal.public_id),
                actor_user=user,
                actor_role="patient",
                patient_id=str(patient.public_id),
                request_id=request_id,
            )
            return {
                "ok": True,
                "reply": "খাবারের ডায়েরিতে সংরক্ষিত হয়েছে।" if is_bn else "Saved to your meal diary.",
                "refresh": ["wellness"],
            }

        raise PermissionDeniedError("Action not permitted for patient assistant.")

    # Clinical-only Tier-2 actions
    if area == "clinical":
        from apps.organizations.models import Practitioner, PractitionerRole
        from apps.referrals.services import execute_referral_transition
        from apps.scheduling.services import execute_appointment_transition

        if action_type in ("confirm_appointment", "complete_appointment"):
            transition = "accept" if action_type == "confirm_appointment" else "complete"
            execute_appointment_transition(
                user=user,
                appointment_public_id=params.get("appointment_id"),
                action=transition,
                payload={},
                request_id=request_id,
            )
            return {
                "ok": True,
                "reply": (
                    "অ্যাপয়েন্টমেন্ট নিশ্চিত করা হয়েছে।" if transition == "accept" else "সাক্ষাৎ সমাপ্ত হিসেবে চিহ্নিত হয়েছে।"
                ) if is_bn else (
                    "Appointment confirmed." if transition == "accept" else "Visit marked as completed."
                ),
                "refresh": ["appointments"],
            }

        if action_type == "acknowledge_referral":
            execute_referral_transition(
                user=user,
                referral_public_id=params.get("referral_id"),
                action="acknowledge",
                payload={},
                request_id=request_id,
            )
            return {
                "ok": True,
                "reply": "রেফারেল গ্রহণ (Acknowledge) করা হয়েছে।" if is_bn else "Incoming referral acknowledged.",
                "refresh": ["referrals"],
            }

        if action_type == "add_clinician_specialty":
            spec = Specialty.objects.filter(code=params.get("specialty_code")).first()
            if not spec:
                raise NotFoundError("Specialty not found.")
            prac = Practitioner.objects.filter(user=user).first()
            if not prac:
                raise NotFoundError("Clinician profile not found.")
            sess = getattr(request, "session", None)
            active_fac_id = sess.get("active_facility_id") if sess is not None else None
            m = (
                active_memberships(user).filter(facility__public_id=active_fac_id).select_related("facility").first()
                if active_fac_id
                else None
            ) or active_memberships(user).filter(role="clinician").select_related("facility").first()
            if not m or not m.facility:
                raise ValidationError("No active facility linked to your clinician profile.")
            pr_role, _ = PractitionerRole.objects.update_or_create(
                practitioner=prac,
                facility=m.facility,
                specialty=spec,
                defaults={"active": True, "taking_serials": True},
            )
            ensure_default_schedule_and_slots(pr_role)
            record_audit_event(action="update", object_type="practitioner_profile", object_id=str(prac.public_id), actor_user=user, reason=f"musaid_ai added specialty {spec.code}", request_id=request_id)
            sname = spec.name_bn if is_bn else spec.name_en
            return {
                "ok": True,
                "reply": f"আপনার প্রোফাইলে «{sname}» বিশেষত্ব ও বুকিং স্লট যুক্ত হয়েছে।" if is_bn else f"Added {sname} to your clinician profile with open booking slots.",
                "refresh": ["profile", "practitioners"],
            }

        raise PermissionDeniedError("Action not permitted for clinician assistant.")

    raise ValidationError("Unsupported assistant action.")
