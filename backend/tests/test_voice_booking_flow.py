import pytest
from django.utils import timezone

from apps.scheduling.models import Appointment
from apps.scheduling.offers import recommend_doctors
from apps.triage.booking_flow import handle_booking_turn, start_booking_flow
from apps.triage.models import TriageSession
from tests.serial_fixtures import MON, NOW, facility, practitioner, role, session_mon_5pm, specialty_medicine  # noqa: F401


@pytest.mark.django_db
def test_sathi_demo_voice_booking_flow(role, session_mon_5pm):
    offers = recommend_doctors("Medicine", facility_id=role.facility_id, from_day=MON, now=NOW)
    assert len(offers) == 1
    assert offers[0].fee == 800
    assert offers[0].quote.serial_number == 1

    session = TriageSession.objects.create(
        language="bn",
        mode="voice",
        state="ACTIVE",
        triage_disclosure_version="1.0",
        triage_disclosure_accepted_at=timezone.now(),
    )

    # 1. Start booking
    reply = start_booking_flow(session, offers[0])
    assert "নাম" in reply

    # 2. Give name
    reply, committed = handle_booking_turn(session, "আব্দুল্লাহ মোহাম্মদ সায়েম", now=NOW)
    assert not committed
    assert "মোবাইল নম্বর" in reply

    # 3. Give mixed Bengali/English spoken phone
    reply, committed = handle_booking_turn(
        session, "০১৫ তারপর ১৫ আর ৬৭ তারপর হচ্ছে ডাবল ফাইভ আর লাস্টে ৭১", now=NOW
    )
    assert not committed
    assert session.booking_state["contact_phone"] == "01515675571"
    assert session.booking_state["step"] == "CONFIRM_PHONE"

    # 4. Ask for English digits — stays in Bengali session, does not book
    reply, committed = handle_booking_turn(session, "একটু ইংরেজিতে বলেন না", now=NOW)
    assert not committed
    assert "zero one five" in reply
    assert session.language == "bn"
    assert session.booking_state["step"] == "CONFIRM_PHONE"

    # 5. Confirm phone -> advances to full booking review (not commit!)
    reply, committed = handle_booking_turn(session, "হ্যাঁ, এটাই", now=NOW)
    assert not committed
    assert session.booking_state["step"] == "CONFIRM_BOOKING"
    assert "ঠিক আছে কি?" in reply
    assert Appointment.objects.count() == 0

    # 6. Confirm booking -> commits exactly one appointment
    reply, committed = handle_booking_turn(session, "হ্যাঁ, ঠিক আছে। বুক করেন।", now=NOW)
    assert committed
    assert session.booking_state["step"] == "BOOKED"
    assert Appointment.objects.count() == 1
    appt = Appointment.objects.first()
    assert appt.contact_phone == "01515675571"
    assert appt.slot.serial_number == 1
    assert appt.booking_code == session.booking_state["booking_code"]

    # 7. Duplicate yes is idempotent
    reply2, committed2 = handle_booking_turn(session, "হ্যাঁ", now=NOW)
    assert not committed2
    assert Appointment.objects.count() == 1
