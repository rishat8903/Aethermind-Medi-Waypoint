"""
Idempotent command to ensure:
1. All 64 districts have bilingual Upazilas populated.
2. All 8 divisional Medical College Hospitals (plus Savar Upazila Health Complex)
   have bookable specialist doctors across every specialty in the catalog, so triage
   and nearest-doctor matching always find a local/regional specialist smoothly.
"""
import random
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Membership, User
from apps.common import seed_data as D
from apps.directory.models import Area, Specialty
from apps.directory.utils import ensure_default_schedule_and_slots
from apps.organizations.models import Facility, Practitioner, PractitionerRole

DOCTOR_PERMISSIONS = ["schedule.manage", "referral.create", "referral.acknowledge"]


class Command(BaseCommand):
    help = "Seeds bilingual Upazilas for all 64 districts and ensures every specialty has bookable demo specialists in every division."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="Password123!", help="Password for newly created demo specialist accounts.")

    def handle(self, *args, **opts):
        hashed_pw = make_password(opts["password"])
        upazilas_created = 0
        specialists_created = 0

        with transaction.atomic():
            # 1. Ensure all specialties exist
            spec_map = {}
            for code, en, bn, _ in D.SPECIALTIES:
                spec_map[code], _ = Specialty.objects.get_or_create(code=code, defaults={"name_en": en, "name_bn": bn})
            em_code, em_en, em_bn = D.EMERGENCY_SPECIALTY
            spec_map[em_code], _ = Specialty.objects.get_or_create(code=em_code, defaults={"name_en": em_en, "name_bn": em_bn})

            # 2. Ensure divisions, districts, and upazilas exist
            district_areas = {}
            for div_en, (div_bn, districts) in D.DIVISIONS.items():
                div = Area.objects.filter(level="division", name_en=f"{div_en} Division").first()
                if not div:
                    div = Area.objects.create(
                        level="division",
                        name_en=f"{div_en} Division",
                        name_bn=f"{div_bn} বিভাগ",
                        code=f"BD-{div_en.upper()}-DIVI",
                    )
                for dist_en, dist_bn in districts:
                    dist = Area.objects.filter(level="district", name_en=f"{dist_en} District").first()
                    if not dist:
                        dist = Area.objects.create(
                            level="district",
                            name_en=f"{dist_en} District",
                            name_bn=f"{dist_bn} জেলা",
                            parent=div,
                            code=f"BD-{dist_en.upper().replace(' ', '-').replace(chr(39), '')}-DIST",
                        )
                    district_areas[dist_en] = dist
                    for up_en, up_bn in D.UPAZILAS_BY_DISTRICT.get(dist_en, [(f"{dist_en} Sadar", f"{dist_bn} সদর")]):
                        exists = Area.objects.filter(level="upazila", name_en=up_en, parent=dist).first()
                        if not exists:
                            Area.objects.create(
                                level="upazila",
                                name_en=up_en,
                                name_bn=up_bn,
                                parent=dist,
                                code=f"BD-{dist_en.upper().replace(' ', '-')}-{up_en.upper().replace(' ', '-')}-UPAZ"[:50],
                            )
                            upazilas_created += 1

            # 3. Collect the 8 divisional Medical College Hospitals (ensure they exist) + Savar UHC
            hub_facilities = []
            for div_en, dist_en, fac_en, fac_bn in D.MEDICAL_COLLEGES:
                dist_area = district_areas[dist_en]
                fac, _ = Facility.objects.get_or_create(
                    name=fac_en,
                    defaults={
                        "name_bn": fac_bn,
                        "type": "medical_college_hospital",
                        "area": dist_area,
                        "address": f"Medical College Road, {dist_en}",
                    },
                )
                hub_facilities.append((div_en[:3].upper(), fac))

            savar_fac = Facility.objects.filter(name="Savar Upazila Health Complex").first()
            if savar_fac:
                hub_facilities.append(("SVR", savar_fac))

            # 4. Ensure every hub has at least 1 active, bookable specialist for every specialty in D.SPECIALTIES
            all_codes = [code for code, _, _, _ in D.SPECIALTIES]
            for hub_slug, fac in hub_facilities:
                # For Savar UHC, seed core primary + high-frequency specialties; for Medical Colleges, seed ALL 20 specialties
                target_codes = (
                    ["general_medicine", "pediatrics", "gynecology", "cardiology", "dermatology", "gastroenterology", "orthopedics", "ent"]
                    if hub_slug == "SVR"
                    else all_codes
                )
                for code in target_codes:
                    existing_role = PractitionerRole.objects.filter(
                        facility=fac,
                        specialty=spec_map[code],
                        active=True,
                    ).first()
                    if existing_role:
                        ensure_default_schedule_and_slots(existing_role)
                        continue

                    rng = random.Random(f"demo-spec-{hub_slug}-{code}")
                    sex = rng.choice(["male", "female"])
                    given = rng.choice(D.MALE_NAMES if sex == "male" else D.FEMALE_NAMES)
                    family = rng.choice(D.FAMILY_NAMES)
                    full_en = f"Dr. {given[0]} {family[0]}"
                    full_bn = f"ডা. {given[1]} {family[1]}"
                    bmdc = f"BMDC-DEMO-{hub_slug}-{code[:6].upper()}"
                    email = f"specialist.{hub_slug.lower()}.{code}@demo.medi-waypoint.test"

                    user, _ = User.objects.get_or_create(
                        email=email,
                        defaults={
                            "display_name": full_en,
                            "preferred_language": "bn",
                            "password": hashed_pw,
                            "is_active": True,
                        },
                    )
                    Membership.objects.get_or_create(
                        user=user,
                        facility=fac,
                        role="clinician",
                        defaults={"permissions": DOCTOR_PERMISSIONS},
                    )
                    prac, _ = Practitioner.objects.get_or_create(
                        registration_number=bmdc,
                        defaults={
                            "name": full_en,
                            "name_bn": full_bn,
                            "designation": f"Consultant, {spec_map[code].name_en}",
                            "qualifications": "MBBS, FCPS",
                            "tier": "specialist",
                            "user": user,
                        },
                    )
                    role, _ = PractitionerRole.objects.update_or_create(
                        practitioner=prac,
                        facility=fac,
                        specialty=spec_map[code],
                        defaults={"active": True, "taking_serials": True, "consultation_fee": 700},
                    )
                    ensure_default_schedule_and_slots(role)
                    specialists_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {upazilas_created} new upazilas ensured (total {Area.objects.filter(level='upazila').count()}), "
                f"{specialists_created} new demo specialists added with open slots."
            )
        )
