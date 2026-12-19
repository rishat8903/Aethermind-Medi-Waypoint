from datetime import timedelta
from zoneinfo import ZoneInfo
import pytest
from django.utils import timezone

from apps.accounts.models import Membership, User
from apps.common.exceptions import PermissionDeniedError, SlotUnavailableError
from apps.consent.models import Consent
from apps.directory.models import Specialty
from apps.emergency_dept.options import EMERGENCY_999_BN, emergency_options_text
from apps.identity.models import Patient
from apps.identity.relationship import has_care_relationship
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.referrals.booking import (
    book_referral_serial,
    cancel_referral_bookings_on_consent_withdrawal,
    referral_quotes,
)
from apps.referrals.models import Referral, compute_content_hash
from apps.referrals.packet import PACKET_NOTICE_BN, build_packet
from apps.scheduling.models import Appointment, ChamberSession, Slot

DHAKA = ZoneInfo("Asia/Dhaka")


@pytest.mark.django_db
def test_referral_serial_booking_consent_withdrawal_and_packet():
    sender_fac = Facility.objects.create(name="Sender Clinic", name_bn="সেন্ডার", type="private_clinic")
    receiver_fac = Facility.objects.create(
        name="Shefa General Hospital",
        name_bn="শেফা জেনারেল হাসপাতাল",
        type="specialized_hospital",
        phone="01700000000",
    )
    sender_user = User.objects.create_user(email="sdoc@clinic.bd", password="password")
    sender_prac = Practitioner.objects.create(user=sender_user, name="Dr. Sender", registration_number="BMDC-E-S1")
    Membership.objects.create(user=sender_user, facility=sender_fac, role="clinician")

    recv_user = User.objects.create_user(email="rdoc@shefa.bd", password="password")
    recv_prac = Practitioner.objects.create(user=recv_user, name="Dr. Farhana", registration_number="BMDC-E-R1")
    Membership.objects.create(user=recv_user, facility=receiver_fac, role="clinician")

    spec = Specialty.objects.create(code="MED", name_en="Medicine", name_bn="মেডিসিন")
    role = PractitionerRole.objects.create(
        practitioner=recv_prac, facility=receiver_fac, specialty=spec, consultation_fee=800, taking_serials=True
    )
    tomorrow = (timezone.now().astimezone(DHAKA) + timedelta(days=1)).date()
    ChamberSession.objects.create(
        practitioner_role=role,
        weekday=tomorrow.weekday(),
        start_time="17:00",
        end_time="21:00",
        max_serials=20,
    )

    patient = Patient.objects.create(given_name="Rahim", phone="01515675571")
    summary = {"notes": "Chest pain"}
    c_hash = compute_content_hash(summary, [])
    consent = Consent.objects.create(
        patient=patient,
        recipient_facility=receiver_fac,
        state="ACTIVE",
        content_hash=c_hash,
    )
    referral = Referral.objects.create(
        patient=patient,
        sender_facility=sender_fac,
        sender_practitioner=sender_prac,
        receiver_facility=receiver_fac,
        receiver_practitioner=recv_prac,
        reason="Cardiology review",
        state="SENT",
        summary=summary,
        content_hash=c_hash,
        consent=consent,
    )

    # Sender clinician gets quotes and books
    quotes = referral_quotes(sender_user, referral.public_id, from_day=tomorrow, days=3)
    assert len(quotes) >= 1
    appt = book_referral_serial(sender_user, referral.public_id, quotes[0], client_key="key-1")
    assert appt.referral_id == referral.pk
    assert appt.source == "referral"

    # Idempotent with same key
    appt_again = book_referral_serial(sender_user, referral.public_id, quotes[0], client_key="key-1")
    assert appt_again.pk == appt.pk

    # Second active appointment with different key -> 409
    with pytest.raises(SlotUnavailableError):
        book_referral_serial(sender_user, referral.public_id, quotes[0], client_key="key-2")

    # Referral packet works after consent and contains fixed non-skipping notice
    packet = build_packet(recv_user, referral.public_id)
    assert packet["notice"] == PACKET_NOTICE_BN
    assert packet["referral"]["reference_code"] == referral.reference_code

    # Consent withdrawal cancels referral booking and releases slot
    cancelled_count = cancel_referral_bookings_on_consent_withdrawal(referral)
    assert cancelled_count == 1
    assert Appointment.objects.get(pk=appt.pk).state == "CANCELLED"
    assert Slot.objects.get(pk=appt.slot_id).state == "AVAILABLE"

    # Withdrawn consent blocks packet
    consent.state = "REVOKED"
    consent.save(update_fields=["state"])
    with pytest.raises(PermissionDeniedError):
        build_packet(recv_user, referral.public_id)


@pytest.mark.django_db
def test_emergency_options_always_speaks_999_even_on_db_error(monkeypatch):
    Facility.objects.create(
        name="Shefa General Hospital",
        name_bn="শেফা জেনারেল হাসপাতাল",
        type="specialized_hospital",
        phone="01700000000",
    )
    text = emergency_options_text("bn")
    assert text.startswith(EMERGENCY_999_BN)
    assert "01700000000" in text

    # Simulate DB failure -> 999 instruction is still byte-identical
    def _boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(Facility.objects, "filter", _boom)
    assert emergency_options_text("bn") == EMERGENCY_999_BN
