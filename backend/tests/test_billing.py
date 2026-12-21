import hashlib
import hmac
import json
import uuid

import pytest
from django.conf import settings
from rest_framework.test import APIClient

from apps.accounts.models import PatientAccount, User
from apps.billing.entitlements import has_active_entitlement
from apps.billing.models import Plan
from apps.identity.models import Patient


def _signed_webhook(client: APIClient, payload: dict, *, secret: str | None = None):
    raw = json.dumps(payload).encode("utf-8")
    key = (secret if secret is not None else getattr(settings, "BILLING_WEBHOOK_SECRET", settings.SECRET_KEY)).encode("utf-8")
    sig = hmac.new(key, raw, hashlib.sha256).hexdigest()
    return client.post(
        "/api/v1/billing/webhooks/provider",
        data=raw,
        content_type="application/json",
        HTTP_X_BILLING_SIGNATURE=sig,
    )


@pytest.mark.django_db
def test_billing_checkout_webhook_dedup_cancel_refund_and_free_care():
    Plan.objects.create(
        code="waypoint_plus_monthly",
        audience="patient",
        name_en="Waypoint+ Monthly",
        name_bn="ওয়েপয়েন্ট+ মাসিক",
        amount_bdt=149,
        currency="BDT",
        duration_days=30,
    )

    user = User.objects.create_user(username="01712000001", phone="01712000001", password="pw")
    patient = Patient.objects.create(given_name="Farhana", phone="01712000001")
    PatientAccount.objects.create(user=user, patient=patient)
    client = APIClient()
    client.force_authenticate(user=user)

    # Free care (wellness opt-in & check-in) works with no paid plan
    assert has_active_entitlement(patient=patient) is False
    assert client.put("/api/v1/wellness/profile", {"opted_in": True}, format="json").status_code == 200
    assert client.post("/api/v1/wellness/check-ins", {"sleep_minutes": 420}, format="json").status_code == 201

    # Create pending checkout intent (idempotent)
    idem = str(uuid.uuid4())
    c1 = client.post(
        "/api/v1/billing/subscriptions",
        {"plan_code": "waypoint_plus_monthly"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=idem,
    )
    c2 = client.post(
        "/api/v1/billing/subscriptions",
        {"plan_code": "waypoint_plus_monthly"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=idem,
    )
    assert c1.status_code == 201
    assert c2.headers.get("X-Idempotent-Replay") == "true"
    assert c1.data["subscription"]["status"] == "pending"
    assert has_active_entitlement(patient=patient) is False

    order_id = c1.data["order_id"]
    sub_id = c1.data["subscription"]["id"]
    anon = APIClient()

    # Forged signature rejected
    forged = _signed_webhook(
        anon,
        {"event_id": "evt-1", "event_type": "payment.succeeded", "order_id": order_id, "amount_bdt": 149, "currency": "BDT"},
        secret="wrong-secret",
    )
    assert forged.status_code == 403

    # Amount mismatch rejected
    mismatch = _signed_webhook(
        anon,
        {"event_id": "evt-1", "event_type": "payment.succeeded", "order_id": order_id, "amount_bdt": 1, "currency": "BDT"},
    )
    assert mismatch.status_code == 400

    # Valid webhook activates subscription
    ok = _signed_webhook(
        anon,
        {"event_id": "evt-1", "event_type": "payment.succeeded", "order_id": order_id, "transaction_id": "txn-1", "amount_bdt": 149, "currency": "BDT"},
    )
    assert ok.status_code == 200
    assert ok.data["subscription_status"] == "active"
    assert has_active_entitlement(patient=patient, plan_code="waypoint_plus_monthly") is True

    # Duplicate event ignored atomically
    dup = _signed_webhook(
        anon,
        {"event_id": "evt-1", "event_type": "payment.succeeded", "order_id": order_id, "transaction_id": "txn-1", "amount_bdt": 149, "currency": "BDT"},
    )
    assert dup.status_code == 200
    assert dup.data["status"] == "duplicate_ignored"

    # Cancellation stops renewal without removing paid-through access
    cancelled = client.post(f"/api/v1/billing/subscriptions/{sub_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.data["cancel_at_period_end"] is True
    assert has_active_entitlement(patient=patient) is True

    # Refund immediately revokes paid entitlement, while free wellness remains accessible
    refunded = _signed_webhook(
        anon,
        {"event_id": "evt-2", "event_type": "payment.refunded", "order_id": order_id, "amount_bdt": 149, "currency": "BDT"},
    )
    assert refunded.status_code == 200
    assert refunded.data["subscription_status"] == "refunded"
    assert has_active_entitlement(patient=patient) is False
    assert client.get("/api/v1/wellness/check-ins").status_code == 200
