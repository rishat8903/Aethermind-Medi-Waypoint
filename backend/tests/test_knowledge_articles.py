import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.knowledge.article_rules import search_facility_articles
from apps.organizations.models import Facility, Practitioner


@pytest.mark.django_db
def test_facility_scoped_articles_and_validation():
    plat = User.objects.create_user(email="plat-kb@mw.bd", password="password", is_superuser=True)
    shefa = Facility.objects.create(name="Shefa General Hospital", name_bn="শেফা", type="specialized_hospital")
    other = Facility.objects.create(name="City Care Hospital", name_bn="সিটি কেয়ার", type="specialized_hospital")
    Practitioner.objects.create(name="Farhana Rahman", name_bn="ফারহানা রহমান", registration_number="BMDC-KB-1")

    client = APIClient()
    client.force_authenticate(user=plat)

    # Rejects drug dose
    r_dose = client.post(
        "/api/v1/admin/knowledge/articles",
        {"facility_id": str(shefa.public_id), "title": "Fever", "answer": "Take 500 mg twice daily."},
        format="json",
    )
    assert r_dose.status_code == 400

    # Rejects drug name
    r_drug = client.post(
        "/api/v1/admin/knowledge/articles",
        {"facility_id": str(shefa.public_id), "title": "Pain", "answer": "আপনি নাপা খেতে পারেন।"},
        format="json",
    )
    assert r_drug.status_code == 400

    # Rejects registered doctor name
    r_doc = client.post(
        "/api/v1/admin/knowledge/articles",
        {"facility_id": str(shefa.public_id), "title": "Fee", "answer": "ডাক্তার ফারহানা রহমানের ফি ৮০০ টাকা।"},
        format="json",
    )
    assert r_doc.status_code == 400

    # Create identical title at two facilities
    r1 = client.post(
        "/api/v1/admin/knowledge/articles",
        {
            "facility_id": str(shefa.public_id),
            "title": "হাসপাতালের লোকেশন",
            "answer": "বাড়ি ১২, রোড ৫, ধানমন্ডি, ঢাকা ১২০৫। ধানমন্ডি ২৭ নম্বর মোড় থেকে হেঁটে পাঁচ মিনিট।",
            "category": "directions",
        },
        format="json",
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/v1/admin/knowledge/articles",
        {
            "facility_id": str(other.public_id),
            "title": "হাসপাতালের লোকেশন",
            "answer": "গুলশান ২ সার্কেল, ঢাকা।",
            "category": "directions",
        },
        format="json",
    )
    assert r2.status_code == 201

    # No facility_id -> no article candidates
    assert search_facility_articles("লোকেশন", facility_id=None) == []

    # Scoped search returns only Shefa's directions
    shefa_hits = search_facility_articles("লোকেশন", facility_id=shefa.pk)
    assert len(shefa_hits) == 1
    assert "ধানমন্ডি" in shefa_hits[0]["relevant_information"]

    # Edit updates next query immediately
    art_id = r1.data["id"]
    upd = client.patch(
        f"/api/v1/admin/knowledge/articles/{art_id}",
        {"answer": "নতুন ঠিকানা: ধানমন্ডি ২৭, ঢাকা।"},
        format="json",
    )
    assert upd.status_code == 200
    shefa_hits2 = search_facility_articles("ধানমন্ডি", facility_id=shefa.pk)
    assert "নতুন ঠিকানা" in shefa_hits2[0]["relevant_information"]
