import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import Membership, PatientAccount, PlatformAdmin, User
from apps.directory.models import Area, Specialty
from apps.identity.models import Patient
from apps.organizations.models import Facility, Practitioner, PractitionerRole
from apps.scheduling.models import Slot


@pytest.mark.django_db
def test_patient_profile_update_and_nearest_doctor_ranking():
    div_dhaka = Area.objects.create(level="division", name_en="Dhaka Division", name_bn="ঢাকা বিভাগ", code="D-DH")
    dist_dhaka = Area.objects.create(level="district", name_en="Dhaka District", name_bn="ঢাকা জেলা", parent=div_dhaka, code="DIST-DH")
    dist_gazipur = Area.objects.create(level="district", name_en="Gazipur District", name_bn="গাজীপুর জেলা", parent=div_dhaka, code="DIST-GZ")
    up_savar = Area.objects.create(level="upazila", name_en="Savar", name_bn="সাভার", parent=dist_dhaka, code="UP-SV")
    up_dhanmondi = Area.objects.create(level="upazila", name_en="Dhanmondi", name_bn="ধানমন্ডি", parent=dist_dhaka, code="UP-DM")

    div_ctg = Area.objects.create(level="division", name_en="Chattogram Division", name_bn="চট্টগ্রাম বিভাগ", code="D-CT")
    dist_ctg = Area.objects.create(level="district", name_en="Chattogram District", name_bn="চট্টগ্রাম জেলা", parent=div_ctg, code="DIST-CT")

    cardio = Specialty.objects.create(code="cardiology", name_en="Cardiology", name_bn="হৃদরোগ")

    fac_savar = Facility.objects.create(name="Savar Heart Center", name_bn="সাভার হার্ট সেন্টার", type="upazila_health_complex", area=up_savar)
    fac_dm = Facility.objects.create(name="Dhanmondi Clinic", name_bn="ধানমন্ডি ক্লিনিক", type="private_clinic", area=up_dhanmondi)
    fac_gz = Facility.objects.create(name="Gazipur Hospital", name_bn="গাজীপুর হাসপাতাল", type="district_hospital", area=dist_gazipur)
    fac_ctg = Facility.objects.create(name="Chattogram Medical", name_bn="চট্টগ্রাম মেডিকেল", type="medical_college_hospital", area=dist_ctg)

    p_savar = Practitioner.objects.create(registration_number="BMDC-SV-1", name="Dr. Savar Cardio")
    p_dm = Practitioner.objects.create(registration_number="BMDC-DM-1", name="Dr. Dhanmondi Cardio")
    p_gz = Practitioner.objects.create(registration_number="BMDC-GZ-1", name="Dr. Gazipur Cardio")
    p_ctg = Practitioner.objects.create(registration_number="BMDC-CT-1", name="Dr. Ctg Cardio")

    for prac, fac in [(p_savar, fac_savar), (p_dm, fac_dm), (p_gz, fac_gz), (p_ctg, fac_ctg)]:
        PractitionerRole.objects.create(practitioner=prac, facility=fac, specialty=cardio, active=True)

    user = User.objects.create_user(email="pat.loc@test.local", password="Password123!", display_name="Test Patient")
    patient = Patient.objects.create(given_name="Test", family_name="Patient", sex="unknown")
    PatientAccount.objects.create(user=user, patient=patient)

    client = APIClient()
    client.force_authenticate(user=user)

    # Update patient profile with Savar Upazila location
    res = client.patch(
        "/api/v1/auth/profile",
        {
            "given_name": "Ashiqur",
            "family_name": "Rahman",
            "name_bn": "আশিকুর রহমান",
            "sex": "male",
            "area_id": str(up_savar.public_id),
        },
        format="json",
    )
    assert res.status_code == 200
    assert res.data["patient"]["area"]["id"] == str(up_savar.public_id)
    assert res.data["patient"]["area"]["district_id"] == str(dist_dhaka.public_id)
    assert res.data["patient"]["area"]["division_id"] == str(div_dhaka.public_id)

    # /auth/me includes saved patient_area
    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.data["patient_area"]["id"] == str(up_savar.public_id)

    # Directory ranks nearest-first: Savar (tier 0) -> Dhanmondi (tier 1) -> Gazipur (tier 2) -> Chattogram (tier 3)
    dir_res = client.get("/api/v1/directory/practitioners?specialty=cardiology&near_area=me")
    assert dir_res.status_code == 200
    names = [r["name"] for r in dir_res.data["results"]]
    tiers = [r["proximity"]["tier"] for r in dir_res.data["results"]]
    assert names == ["Dr. Savar Cardio", "Dr. Dhanmondi Cardio", "Dr. Gazipur Cardio", "Dr. Ctg Cardio"]
    assert tiers == [0, 1, 2, 3]

    # 3-level Division filter includes facilities located at Upazila level under Dhaka Division
    div_filter_res = client.get(f"/api/v1/directory/practitioners?area={div_dhaka.public_id}&specialty=cardiology")
    assert div_filter_res.status_code == 200
    div_names = {r["name"] for r in div_filter_res.data["results"]}
    assert div_names == {"Dr. Savar Cardio", "Dr. Dhanmondi Cardio", "Dr. Gazipur Cardio"}


@pytest.mark.django_db
def test_clinician_profile_specialty_update_and_admin_create_doctor():
    div = Area.objects.create(level="division", name_en="Dhaka Division", name_bn="ঢাকা বিভাগ", code="D-DH2")
    fac = Facility.objects.create(name="Demo Clinic", name_bn="ডেমো ক্লিনিক", type="private_clinic", area=div)
    gen = Specialty.objects.create(code="general_medicine", name_en="General Medicine", name_bn="সাধারণ মেডিসিন")
    neuro = Specialty.objects.create(code="neurology", name_en="Neurology", name_bn="স্নায়ুরোগ")
    derm = Specialty.objects.create(code="dermatology", name_en="Dermatology", name_bn="চর্মরোগ")

    doc_user = User.objects.create_user(email="doc.spec@test.local", password="Password123!", display_name="Dr. Initial")
    Membership.objects.create(user=doc_user, facility=fac, role="clinician", permissions=["schedule.manage"])
    prac = Practitioner.objects.create(registration_number="BMDC-DOC-99", name="Dr. Initial", user=doc_user)
    PractitionerRole.objects.create(practitioner=prac, facility=fac, specialty=gen, active=True)

    client = APIClient()
    client.force_authenticate(user=doc_user)

    res = client.patch(
        "/api/v1/auth/profile",
        {
            "practitioner_name": "Dr. Updated Specialist",
            "practitioner_name_bn": "ডা. আপডেটেড",
            "designation": "Senior Consultant",
            "qualifications": "MBBS, FCPS",
            "tier": "senior",
            "specialty_codes": ["neurology", "dermatology"],
        },
        format="json",
    )
    assert res.status_code == 200
    assert set(res.data["practitioner"]["specialty_codes"]) == {"neurology", "dermatology"}
    assert not PractitionerRole.objects.filter(practitioner=prac, specialty=gen, active=True).exists()
    assert PractitionerRole.objects.filter(practitioner=prac, specialty=neuro, active=True).exists()
    # Newly selected specialties automatically receive bookable AVAILABLE slots
    assert Slot.objects.filter(schedule__practitioner_role__practitioner=prac, state="AVAILABLE").exists()

    # Admin creates a clinician with a specialty_code -> PractitionerRole + slots created immediately
    admin_user = User.objects.create_user(email="plat.admin@test.local", password="Password123!", display_name="Admin")
    PlatformAdmin.objects.create(user=admin_user)
    admin_client = APIClient()
    admin_client.force_authenticate(user=admin_user)
    create_res = admin_client.post(
        "/api/v1/admin/staff",
        {
            "display_name": "Dr. Admin Added",
            "email": "added.doc@test.local",
            "role": "clinician",
            "facility_id": str(fac.public_id),
            "registration_number": "BMDC-ADM-777",
            "specialty_code": "neurology",
            "permissions": ["schedule.manage"],
        },
        format="json",
    )
    assert create_res.status_code == 201
    added_role = PractitionerRole.objects.filter(
        practitioner__registration_number="BMDC-ADM-777",
        specialty=neuro,
        active=True,
    ).first()
    assert added_role is not None
    assert Slot.objects.filter(schedule__practitioner_role=added_role, state="AVAILABLE").exists()


@pytest.mark.django_db
def test_seed_demo_specialists_populates_upazilas_and_is_idempotent():
    call_command("seed_demo_specialists")
    assert Area.objects.filter(level="division").count() == 8
    assert Area.objects.filter(level="district").count() == 64
    assert Area.objects.filter(level="upazila").count() >= 250
    before_counts = (Area.objects.count(), Practitioner.objects.count(), PractitionerRole.objects.count())
    call_command("seed_demo_specialists")
    assert (Area.objects.count(), Practitioner.objects.count(), PractitionerRole.objects.count()) == before_counts
