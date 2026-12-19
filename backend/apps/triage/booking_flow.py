"""Deterministic voice booking state machine (Plan A Task 7)."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from apps.common.exceptions import SlotUnavailableError
from apps.organizations.models import PractitionerRole
from apps.scheduling.codes import normalise_phone
from apps.scheduling.offers import DoctorOffer
from apps.scheduling.serials import Quote, book_serial, quote_serials
from apps.triage import booking_templates as tpl

DHAKA = ZoneInfo("Asia/Dhaka")

_YES_WORDS = ("হ্যাঁ", "হ্যা", "জি", "জ্বি", "ঠিক আছে", "বুক করেন", "বুক করে দেন", "yes", "yeah", "ok", "okay", "confirm", "book")
_NO_WORDS = ("না", "ভুল", "পরিবর্তন", "change", "wrong", "no", "edit")
_EN_DIGITS_WORDS = ("ইংরেজিতে", "ইংলিশে", "english", "in english")


def _is_yes(text: str) -> bool:
    low = (text or "").strip().lower()
    return any(w in low for w in _YES_WORDS)


def _is_no(text: str) -> bool:
    low = (text or "").strip().lower()
    return any(w in low for w in _NO_WORDS)


def _asks_english_digits(text: str) -> bool:
    low = (text or "").strip().lower()
    return any(w in low for w in _EN_DIGITS_WORDS)


def start_booking_flow(session, offer: DoctorOffer) -> str:
    q = offer.quote
    session.booking_state = {
        "step": "ASK_NAME",
        "role_id": offer.role_id,
        "doctor_bn": offer.name_bn,
        "doctor_en": offer.name_en,
        "fee": offer.fee,
        "quote": {
            "slot_id": q.slot_id,
            "role_id": q.role_id,
            "day": q.day.isoformat(),
            "serial_number": q.serial_number,
            "start": q.start.isoformat(),
            "session_label": q.session_label,
        }
        if q
        else None,
        "contact_name": "",
        "contact_phone": "",
        "phone_confirmed": False,
        "appointment_id": None,
        "booking_code": None,
    }
    session.save(update_fields=["booking_state", "updated_at"])
    return tpl.ask_name(session.language)


def handle_booking_turn(session, user_text: str, *, now: datetime | None = None) -> tuple[str, bool]:
    """Process one caller turn while booking_state is active. Returns (reply_text, booking_committed)."""
    st = dict(session.booking_state or {})
    step = st.get("step")
    lang = session.language or "bn"
    text = (user_text or "").strip()

    if step == "ASK_NAME":
        if not text:
            return tpl.ask_name(lang), False
        st["contact_name"] = text
        st["step"] = "ASK_PHONE"
        session.booking_state = st
        session.save(update_fields=["booking_state", "updated_at"])
        return tpl.ask_phone(lang, text), False

    if step == "ASK_PHONE":
        phone = normalise_phone(text)
        if not phone:
            return tpl.ask_phone_again(lang), False
        st["contact_phone"] = phone
        st["phone_confirmed"] = False
        st["step"] = "CONFIRM_PHONE"
        session.booking_state = st
        session.save(update_fields=["booking_state", "updated_at"])
        return tpl.confirm_phone(lang, phone), False

    if step == "CONFIRM_PHONE":
        if _asks_english_digits(text):
            return tpl.confirm_phone(lang, st["contact_phone"], digits_lang="en"), False
        new_phone = normalise_phone(text)
        if new_phone:
            st["contact_phone"] = new_phone
            st["phone_confirmed"] = False
            session.booking_state = st
            session.save(update_fields=["booking_state", "updated_at"])
            return tpl.confirm_phone(lang, new_phone), False
        if _is_yes(text):
            st["phone_confirmed"] = True
            st["step"] = "CONFIRM_BOOKING"
            session.booking_state = st
            session.save(update_fields=["booking_state", "updated_at"])
            return _render_confirm_booking(lang, st), False
        if _is_no(text):
            st["step"] = "ASK_PHONE"
            st["phone_confirmed"] = False
            session.booking_state = st
            session.save(update_fields=["booking_state", "updated_at"])
            return tpl.ask_phone(lang, st["contact_name"]), False
        return tpl.confirm_phone(lang, st["contact_phone"]), False

    if step == "CONFIRM_BOOKING":
        if _asks_english_digits(text):
            return tpl.confirm_phone(lang, st["contact_phone"], digits_lang="en"), False
        if _is_no(text):
            st["step"] = "ASK_NAME"
            st["phone_confirmed"] = False
            session.booking_state = st
            session.save(update_fields=["booking_state", "updated_at"])
            return tpl.ask_name(lang), False
        if _is_yes(text):
            q_data = st.get("quote") or {}
            quote = Quote(
                slot_id=q_data["slot_id"],
                role_id=q_data["role_id"],
                day=date.fromisoformat(q_data["day"]),
                serial_number=q_data["serial_number"],
                start=datetime.fromisoformat(q_data["start"]),
                session_label=q_data.get("session_label", ""),
            )
            idem_key = f"voice:{session.public_id}:{quote.slot_id}"
            try:
                appt = book_serial(
                    quote=quote,
                    contact_name=st["contact_name"],
                    contact_phone=st["contact_phone"],
                    source="voice",
                    idempotency_key=idem_key,
                    triage_session=session,
                    now=now,
                )
            except SlotUnavailableError:
                role = PractitionerRole.objects.get(pk=quote.role_id)
                fresh = quote_serials(role, quote.day, now=now, days=7, limit=1)
                if not fresh:
                    return ("কোনো খালি সিরিয়াল পাওয়া যায়নি।" if lang == "bn" else "No free serial is available."), False
                nq = fresh[0]
                st["quote"] = {
                    "slot_id": nq.slot_id,
                    "role_id": nq.role_id,
                    "day": nq.day.isoformat(),
                    "serial_number": nq.serial_number,
                    "start": nq.start.isoformat(),
                    "session_label": nq.session_label,
                }
                session.booking_state = st
                session.save(update_fields=["booking_state", "updated_at"])
                time_label = nq.start.astimezone(DHAKA).strftime("%I:%M %p").lstrip("0")
                return tpl.slot_taken_requote(lang, serial_number=nq.serial_number, time_label=time_label), False

            st["step"] = "BOOKED"
            st["appointment_id"] = str(appt.public_id)
            st["booking_code"] = appt.booking_code
            session.booking_state = st
            session.save(update_fields=["booking_state", "updated_at"])
            time_label = appt.slot.start.astimezone(DHAKA).strftime("%I:%M %p").lstrip("0")
            return (
                tpl.booking_confirmed(
                    lang,
                    serial_number=appt.slot.serial_number or 1,
                    time_label=time_label,
                    booking_code=appt.booking_code,
                ),
                True,
            )
        return _render_confirm_booking(lang, st), False

    if step == "BOOKED":
        # Duplicate confirmation is idempotent: repeat the receipt without creating another booking
        q_data = st.get("quote") or {}
        time_label = datetime.fromisoformat(q_data["start"]).astimezone(DHAKA).strftime("%I:%M %p").lstrip("0")
        return (
            tpl.booking_confirmed(
                lang,
                serial_number=q_data.get("serial_number", 1),
                time_label=time_label,
                booking_code=st.get("booking_code", ""),
            ),
            False,
        )

    return "", False


def _render_confirm_booking(lang: str, st: dict) -> str:
    q = st["quote"]
    start_local = datetime.fromisoformat(q["start"]).astimezone(DHAKA)
    return tpl.confirm_booking(
        lang,
        name=st["contact_name"],
        phone=st["contact_phone"],
        doctor=st["doctor_bn"] if lang == "bn" else st["doctor_en"],
        day_label=q["day"],
        session_label=q.get("session_label", ""),
        serial_number=q["serial_number"],
        time_label=start_local.strftime("%I:%M %p").lstrip("0"),
        fee=st.get("fee"),
    )
