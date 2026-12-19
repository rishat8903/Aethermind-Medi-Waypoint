import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Membership, User
from apps.identity.models import Patient
from apps.directory.models import Specialty
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.records.models import ClinicalObservation, Encounter
from apps.referrals.models import Referral, compute_content_hash
from apps.scheduling.models import Appointment, Schedule, Slot
from apps.triage.models import TriageSession


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def access_setup(db):
    sender_fac = Facility.objects.create(name="Sender Clinic", type="clinic")
    receiver_fac = Facility.objects.create(name="Receiver Hospital", type="hospital")
    unrelated_fac = Facility.objects.create(name="Unrelated Hospital", type="hospital")

    sender_user = User.objects.create_user(email="sender@clinic.bd", password="password")
    sender_prac = Practitioner.objects.create(user=sender_user, name="Dr. Sender", registration_number="BMDC-S1")
    Membership.objects.create(user=sender_user, facility=sender_fac, role="clinician")

    receiver_user = User.objects.create_user(email="receiver@hosp.bd", password="password")
    receiver_prac = Practitioner.objects.create(user=receiver_user, name="Dr. Receiver", registration_number="BMDC-R1")
    Membership.objects.create(user=receiver_user, facility=receiver_fac, role="clinician")

    unrelated_user = User.objects.create_user(email="unrelated@hosp.bd", password="password")
    Practitioner.objects.create(user=unrelated_user, name="Dr. Unrelated", registration_number="BMDC-U1")
    Membership.objects.create(user=unrelated_user, facility=unrelated_fac, role="clinician")

    patient = Patient.objects.create(given_name="Rahim", family_name="Uddin", phone="+8801711000001", sex="male")
    other_patient = Patient.objects.create(given_name="Karim", family_name="Mia", phone="+8801711000002", sex="male")

    encounter = Encounter.objects.create(
        patient=patient,
        facility=sender_fac,
        practitioner=sender_prac,
        period_start=timezone.now(),
        encounter_type="outpatient",
        reason="Chest pain",
    )
    other_encounter = Encounter.objects.create(
        patient=other_patient,
        facility=sender_fac,
        practitioner=sender_prac,
        period_start=timezone.now(),
        encounter_type="outpatient",
        reason="Fever",
    )
    obs = ClinicalObservation.objects.create(
        encounter=encounter,
        patient=patient,
        code="718-7",
        display_name="Hemoglobin",
        value_numeric=13.0,
        unit="g/dL",
        observed_date=timezone.now(),
    )
    other_obs = ClinicalObservation.objects.create(
        encounter=other_encounter,
        patient=other_patient,
        code="718-7",
        display_name="Hemoglobin",
        value_numeric=12.0,
        unit="g/dL",
        observed_date=timezone.now(),
    )

    return {
        "sender_fac": sender_fac,
        "receiver_fac": receiver_fac,
        "unrelated_fac": unrelated_fac,
        "sender_user": sender_user,
        "sender_prac": sender_prac,
        "receiver_user": receiver_user,
        "receiver_prac": receiver_prac,
        "unrelated_user": unrelated_user,
        "patient": patient,
        "other_patient": other_patient,
        "encounter": encounter,
        "obs": obs,
        "other_obs": other_obs,
    }


@pytest.mark.django_db
def test_chart_requires_care_relationship(api_client, access_setup):
    api_client.force_authenticate(user=access_setup["unrelated_user"])
    res = api_client.get(f"/api/v1/patients/{access_setup['patient'].public_id}")
    assert res.status_code == 404


@pytest.mark.django_db
def test_chart_allowed_with_appointment_at_facility(api_client, access_setup):
    spec = Specialty.objects.create(code="MED", name_en="Medicine", name_bn="মেডিসিন")
    role = PractitionerRole.objects.create(
        practitioner=access_setup["receiver_prac"],
        facility=access_setup["receiver_fac"],
        specialty=spec,
    )
    sched = Schedule.objects.create(practitioner_role=role)
    now = timezone.now()
    slot = Slot.objects.create(
        schedule=sched,
        start=now + timedelta(hours=1),
        end=now + timedelta(hours=1, minutes=15),
    )
    Appointment.objects.create(
        patient=access_setup["patient"],
        facility=access_setup["receiver_fac"],
        practitioner=access_setup["receiver_prac"],
        slot=slot,
        state="CONFIRMED",
    )
    api_client.force_authenticate(user=access_setup["receiver_user"])
    res = api_client.get(f"/api/v1/patients/{access_setup['patient'].public_id}")
    assert res.status_code == 200


@pytest.mark.django_db
def test_receiver_no_chart_access_before_consent(api_client, access_setup):
    session = TriageSession.objects.create(
        patient=access_setup["patient"],
        mode="text",
        state="COMPLETED",
        triage_disclosure_accepted_at=timezone.now(),
    )
    Referral.objects.create(
        patient=access_setup["patient"],
        sender_facility=access_setup["sender_fac"],
        sender_practitioner=access_setup["sender_prac"],
        receiver_facility=access_setup["receiver_fac"],
        reason="Cardiology review",
        state="AWAITING_PATIENT_CONSENT",
        triage_session_id=session.public_id,
    )
    api_client.force_authenticate(user=access_setup["receiver_user"])
    assert api_client.get(f"/api/v1/patients/{access_setup['patient'].public_id}").status_code == 404
    assert api_client.get(f"/api/v1/triage/sessions/{session.public_id}").status_code == 404


@pytest.mark.django_db
def test_receiver_chart_access_after_consent(api_client, access_setup):
    session = TriageSession.objects.create(
        patient=access_setup["patient"],
        mode="text",
        state="COMPLETED",
        triage_disclosure_accepted_at=timezone.now(),
    )
    Referral.objects.create(
        patient=access_setup["patient"],
        sender_facility=access_setup["sender_fac"],
        sender_practitioner=access_setup["sender_prac"],
        receiver_facility=access_setup["receiver_fac"],
        reason="Cardiology review",
        state="SENT",
        triage_session_id=session.public_id,
    )
    api_client.force_authenticate(user=access_setup["receiver_user"])
    assert api_client.get(f"/api/v1/patients/{access_setup['patient'].public_id}").status_code == 200
    assert api_client.get(f"/api/v1/triage/sessions/{session.public_id}").status_code == 200


@pytest.mark.django_db
def test_record_refs_in_content_hash(api_client, access_setup):
    api_client.force_authenticate(user=access_setup["sender_user"])
    refs = [f"observation:{access_setup['obs'].public_id}", f"encounter:{access_setup['encounter'].public_id}"]
    res = api_client.post(
        "/api/v1/referrals/",
        {
            "patient_id": str(access_setup["patient"].public_id),
            "receiver_facility_id": str(access_setup["receiver_fac"].public_id),
            "reason": "Needs specialist",
            "summary": {"notes": "Hb normal"},
            "record_refs": refs,
        },
        format="json",
    )
    assert res.status_code == 201
    ref = Referral.objects.get(public_id=res.data["id"])
    assert ref.record_refs == refs
    assert ref.content_hash == compute_content_hash(ref.summary, refs)
    assert ref.content_hash != compute_content_hash(ref.summary, [])


@pytest.mark.django_db
def test_record_refs_foreign_patient_400(api_client, access_setup):
    api_client.force_authenticate(user=access_setup["sender_user"])
    res = api_client.post(
        "/api/v1/referrals/",
        {
            "patient_id": str(access_setup["patient"].public_id),
            "receiver_facility_id": str(access_setup["receiver_fac"].public_id),
            "reason": "Needs specialist",
            "record_refs": [f"observation:{access_setup['other_obs'].public_id}"],
        },
        format="json",
    )
    assert res.status_code == 400
