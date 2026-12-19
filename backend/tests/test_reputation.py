from datetime import date, time, timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import PatientAccount, PlatformAdmin, User
from apps.directory.models import Area, Specialty
from apps.identity.models import Patient
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.referrals.models import Referral
from apps.reputation.models import (
    AccountabilityEvent,
    ClinicalReviewCase,
    DoctorAccountability,
    PatientReview,
)
from apps.reputation.services import (
    flag_clinical_review,
    resolve_clinical_review,
    reverse_accountability_event,
    reward_appropriate_referral,
)
from apps.scheduling.models import Appointment, Schedule, Slot
from apps.scheduling.offers import recommend_doctors


@pytest.fixture
def reputation_fixtures(db):
    area = Area.objects.create(name_en="Dhaka", name_bn="ঢাকা", level="district")
    specialty = Specialty.objects.create(code="CARD", name_en="Cardiology", name_bn="হৃদরোগ")
    facility = Facility.objects.create(
        name="Dhaka Heart Clinic",
        name_bn="ঢাকা হার্ট ক্লিনিক",
        type="private_clinic",
        area=area,
        address="Dhanmondi, Dhaka",
    )
    receiver_facility = Facility.objects.create(
        name="National Heart Institute",
        name_bn="জাতীয় হৃদরোগ ইনস্টিটিউট",
        type="specialized_hospital",
        area=area,
        address="Sher-e-Bangla Nagar, Dhaka",
    )

    doc_good = Practitioner.objects.create(
        registration_number="BMDC-REP-101",
        name="Dr. Ahmed",
        name_bn="ডাঃ আহমেদ",
        designation="Consultant",
        qualifications="MBBS, FCPS",
    )
    doc_bad = Practitioner.objects.create(
        registration_number="BMDC-REP-102",
        name="Dr. Islam",
        name_bn="ডাঃ ইসলাম",
        designation="Consultant",
        qualifications="MBBS, MD",
    )

    role_good = PractitionerRole.objects.create(
        practitioner=doc_good,
        facility=facility,
        specialty=specialty,
        active=True,
        taking_serials=True,
        consultation_fee=800,
    )
    role_bad = PractitionerRole.objects.create(
        practitioner=doc_bad,
        facility=facility,
        specialty=specialty,
        active=True,
        taking_serials=True,
        consultation_fee=800,
    )

    patient_user = User.objects.create_user(
        phone="+8801711000901",
        email="patient.rep@example.com",
        password="password123",
    )
    patient = Patient.objects.create(
        given_name="Rahim",
        family_name="Mia",
        phone="+8801711000901",
        sex="male",
        birth_date=date(1990, 1, 1),
    )
    PatientAccount.objects.create(user=patient_user, patient=patient)

    other_patient_user = User.objects.create_user(
        phone="+8801711000902",
        email="other.rep@example.com",
        password="password123",
    )
    other_patient = Patient.objects.create(
        given_name="Karim",
        family_name="Mia",
        phone="+8801711000902",
        sex="male",
        birth_date=date(1992, 5, 5),
    )
    PatientAccount.objects.create(user=other_patient_user, patient=other_patient)

    doctor_user = User.objects.create_user(
        phone="+8801711000903",
        email="doctor.rep@example.com",
        password="password123",
    )
    doc_good.user = doctor_user
    doc_good.save(update_fields=["user"])

    admin_user = User.objects.create_user(
        phone="+8801711000904",
        email="admin.rep@example.com",
        password="password123",
        is_staff=True,
    )
    PlatformAdmin.objects.create(user=admin_user)

    sched_good = Schedule.objects.create(practitioner_role=role_good)
    slot_completed = Slot.objects.create(
        schedule=sched_good,
        start=timezone.now() - timedelta(days=2),
        end=timezone.now() - timedelta(days=2) + timedelta(minutes=15),
        state="BOOKED",
    )
    slot_pending = Slot.objects.create(
        schedule=sched_good,
        start=timezone.now() + timedelta(days=1),
        end=timezone.now() + timedelta(days=1) + timedelta(minutes=15),
        state="BOOKED",
    )

    completed_appt = Appointment.objects.create(
        patient=patient,
        practitioner=doc_good,
        facility=facility,
        slot=slot_completed,
        state="COMPLETED",
    )
    pending_appt = Appointment.objects.create(
        patient=patient,
        practitioner=doc_good,
        facility=facility,
        slot=slot_pending,
        state="CONFIRMED",
    )

    referral = Referral.objects.create(
        patient=patient,
        sender_facility=facility,
        sender_practitioner=doc_good,
        receiver_facility=receiver_facility,
        urgency="routine",
        reason="Suspected cardiac arrhythmia requiring specialist care",
    )

    return {
        "area": area,
        "specialty": specialty,
        "facility": facility,
        "doc_good": doc_good,
        "doc_bad": doc_bad,
        "role_good": role_good,
        "role_bad": role_bad,
        "patient": patient,
        "patient_user": patient_user,
        "other_patient_user": other_patient_user,
        "doctor_user": doctor_user,
        "admin_user": admin_user,
        "completed_appt": completed_appt,
        "pending_appt": pending_appt,
        "referral": referral,
    }


@pytest.mark.django_db
def test_new_doctor_starts_with_100_points(reputation_fixtures):
    doc = reputation_fixtures["doc_good"]
    acc = DoctorAccountability.objects.get(practitioner=doc)
    assert acc.score == 100
    assert acc.internal_band == "standard"


@pytest.mark.django_db
def test_referral_reward_is_idempotent(reputation_fixtures):
    doc = reputation_fixtures["doc_good"]
    referral = reputation_fixtures["referral"]

    ev1 = reward_appropriate_referral(referral)
    ev2 = reward_appropriate_referral(referral)

    assert ev1.pk == ev2.pk
    assert DoctorAccountability.objects.get(practitioner=doc).score == 105
    assert AccountabilityEvent.objects.filter(practitioner=doc).count() == 1


@pytest.mark.django_db
def test_clinical_review_flag_confirm_dismiss_and_reverse(reputation_fixtures):
    doc_bad = reputation_fixtures["doc_bad"]
    admin_user = reputation_fixtures["admin_user"]

    # Flagging does NOT prematurely deduct points
    case1 = flag_clinical_review(doc_bad, reason="Retained cardiac patient outside scope", flagged_by=admin_user)
    assert DoctorAccountability.objects.get(practitioner=doc_bad).score == 100

    # Dismissing deducts nothing
    resolve_clinical_review(case1, reviewer=admin_user, confirm=False, decision_note="Emergency stabilization justified")
    assert DoctorAccountability.objects.get(practitioner=doc_bad).score == 100

    # Confirming deducts penalty
    case2 = flag_clinical_review(doc_bad, reason="Ignored clinically necessary referral", flagged_by=admin_user)
    resolved = resolve_clinical_review(
        case2,
        reviewer=admin_user,
        confirm=True,
        penalty_type="PENALTY_IGNORED_REFERRAL",
        decision_note="Confirmed misconduct",
    )
    assert resolved.status == "CONFIRMED"
    assert DoctorAccountability.objects.get(practitioner=doc_bad).score == 80

    # Overturning restores exact deducted points
    reversal = reverse_accountability_event(resolved.penalty_event, reviewer=admin_user, reason="Appeal upheld")
    assert reversal.points_delta == 20
    assert DoctorAccountability.objects.get(practitioner=doc_bad).score == 100


@pytest.mark.django_db
def test_patient_review_lifecycle_and_privacy(reputation_fixtures):
    client = APIClient()
    doc_good = reputation_fixtures["doc_good"]
    completed_appt = reputation_fixtures["completed_appt"]
    pending_appt = reputation_fixtures["pending_appt"]

    # Patient cannot review incomplete appointment
    client.force_authenticate(user=reputation_fixtures["patient_user"])
    resp = client.post(
        "/api/v1/reputation/reviews",
        {"appointment_id": str(pending_appt.public_id), "rating": 5, "comment": "Too early"},
        format="json",
    )
    assert resp.status_code == 400

    # Rating out of bounds (6) rejected
    resp = client.post(
        "/api/v1/reputation/reviews",
        {"appointment_id": str(completed_appt.public_id), "rating": 6},
        format="json",
    )
    assert resp.status_code == 400

    # Another patient cannot review someone else's appointment
    client.force_authenticate(user=reputation_fixtures["other_patient_user"])
    resp = client.post(
        "/api/v1/reputation/reviews",
        {"appointment_id": str(completed_appt.public_id), "rating": 1},
        format="json",
    )
    assert resp.status_code == 403

    # Owning patient submits valid review
    client.force_authenticate(user=reputation_fixtures["patient_user"])
    resp = client.post(
        "/api/v1/reputation/reviews",
        {"appointment_id": str(completed_appt.public_id), "rating": 4, "comment": "Explained clearly."},
        format="json",
    )
    assert resp.status_code == 201
    review_id = resp.data["id"]

    # Duplicate review rejected
    resp = client.post(
        "/api/v1/reputation/reviews",
        {"appointment_id": str(completed_appt.public_id), "rating": 5},
        format="json",
    )
    assert resp.status_code == 409

    # Owning patient can edit review
    resp = client.patch(
        f"/api/v1/reputation/reviews/{review_id}",
        {"rating": 5, "comment": "Updated: excellent care."},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["rating"] == 5

    # Doctor cannot delete or edit patient review
    client.force_authenticate(user=reputation_fixtures["doctor_user"])
    assert client.delete(f"/api/v1/reputation/reviews/{review_id}").status_code == 403
    assert client.patch(f"/api/v1/reputation/reviews/{review_id}", {"rating": 5}, format="json").status_code == 403

    # Public endpoint exposes rating & 'Verified Patient', NEVER private accountability score or patient name
    client.force_authenticate(user=None)
    pub = client.get(f"/api/v1/reputation/practitioners/{doc_good.public_id}/reviews")
    assert pub.status_code == 200
    assert pub.data["average_rating"] == 5.0
    assert pub.data["review_count"] == 1
    assert pub.data["reviews"][0]["author_label"] == "Verified Patient"
    raw_text = str(pub.data).lower()
    assert "accountability" not in raw_text
    assert "rahim" not in raw_text


@pytest.mark.django_db
def test_recommend_doctors_prioritizes_accountability_privately(reputation_fixtures):
    doc_good = reputation_fixtures["doc_good"]
    doc_bad = reputation_fixtures["doc_bad"]
    admin_user = reputation_fixtures["admin_user"]

    # Reward doc_good and penalize doc_bad
    reward_appropriate_referral(reputation_fixtures["referral"], urgent=True)
    case = flag_clinical_review(doc_bad, reason="Repeated misconduct", flagged_by=admin_user)
    resolve_clinical_review(
        case,
        reviewer=admin_user,
        confirm=True,
        penalty_type="PENALTY_REPEATED_MISCONDUCT",
        decision_note="Confirmed",
    )

    offers = recommend_doctors("Cardiology", limit=5)
    names = [o.name_en for o in offers]
    assert names[0] == "Dr. Ahmed"
    assert names.index("Dr. Ahmed") < names.index("Dr. Islam")
    # Ensure no private accountability attribute is leaked on DoctorOffer
    assert not hasattr(offers[0], "accountability_score")
