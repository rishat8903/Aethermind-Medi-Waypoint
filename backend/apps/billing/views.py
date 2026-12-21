import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.common.idempotency import persist_idempotent_response, resolve_idempotent_replay
from .entitlements import has_active_entitlement
from .models import PaymentLedger, Plan, Subscription


def _require_patient(request):
    account = getattr(request.user, "patient_account", None)
    if account is None or getattr(account, "patient", None) is None:
        raise PermissionDeniedError("Patient account required for patient subscriptions.")
    return account.patient


def _serialize_plan(plan: Plan) -> dict:
    return {
        "id": str(plan.public_id),
        "code": plan.code,
        "audience": plan.audience,
        "name_en": plan.name_en,
        "name_bn": plan.name_bn,
        "amount_bdt": plan.amount_bdt,
        "currency": plan.currency,
        "duration_days": plan.duration_days,
    }


def _serialize_subscription(sub: Subscription) -> dict:
    return {
        "id": str(sub.public_id),
        "plan_code": sub.plan.code,
        "amount_bdt": sub.plan.amount_bdt,
        "currency": sub.plan.currency,
        "status": sub.status,
        "cancel_at_period_end": sub.cancel_at_period_end,
        "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
        "ends_at": sub.ends_at.isoformat() if sub.ends_at else None,
        "cancelled_at": sub.cancelled_at.isoformat() if sub.cancelled_at else None,
    }


class PlanListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        plans = Plan.objects.filter(is_active=True)
        return Response({"results": [_serialize_plan(p) for p in plans]})


class PatientSubscriptionListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        patient = _require_patient(request)
        subs = Subscription.objects.select_related("plan").filter(patient=patient)[:20]
        return Response(
            {
                "has_active_plus": has_active_entitlement(patient=patient),
                "results": [_serialize_subscription(s) for s in subs],
            }
        )

    @transaction.atomic
    def post(self, request):
        replay = resolve_idempotent_replay(request)
        if replay is not None:
            return replay

        patient = _require_patient(request)
        plan_code = str(request.data.get("plan_code") or "").strip()
        plan = Plan.objects.filter(code=plan_code, audience="patient", is_active=True).first()
        if not plan:
            raise ValidationError("Selected patient plan is not available.")

        # Always starts pending; never activates on browser redirect.
        sub = Subscription.objects.create(plan=plan, patient=patient, status="pending")
        ledger = PaymentLedger.objects.create(
            subscription=sub,
            provider="sandbox",
            amount_bdt=plan.amount_bdt,
            currency=plan.currency,
            status="pending",
        )
        record_audit_event(
            action="billing.checkout.created",
            object_type="Subscription",
            object_id=sub.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason=plan.code,
        )
        payload = {
            "subscription": _serialize_subscription(sub),
            "order_id": str(ledger.public_id),
            "amount_bdt": ledger.amount_bdt,
            "currency": ledger.currency,
        }
        response = Response(payload, status=status.HTTP_201_CREATED)
        persist_idempotent_response(request, response)
        return response


class PatientSubscriptionCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        patient = _require_patient(request)
        sub = (
            Subscription.objects.select_for_update()
            .select_related("plan")
            .filter(public_id=public_id, patient=patient)
            .first()
        )
        if not sub:
            raise NotFoundError("Subscription not found.")
        sub.cancel_at_period_end = True
        if not sub.cancelled_at:
            sub.cancelled_at = timezone.now()
        sub.save()
        record_audit_event(
            action="billing.subscription.cancelled",
            object_type="Subscription",
            object_id=sub.public_id,
            actor_user=request.user,
            actor_role="patient",
            patient_id=patient.public_id,
            reason="cancel_at_period_end",
        )
        return Response(_serialize_subscription(sub), status=status.HTTP_200_OK)


class BillingWebhookView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @transaction.atomic
    def post(self, request):
        secret = getattr(settings, "BILLING_WEBHOOK_SECRET", settings.SECRET_KEY).encode("utf-8")
        provided_sig = (request.headers.get("X-Billing-Signature") or "").strip()
        expected_sig = hmac.new(secret, request.body or b"", hashlib.sha256).hexdigest()
        if not provided_sig or not hmac.compare_digest(provided_sig, expected_sig):
            raise PermissionDeniedError("Invalid webhook signature.")

        event_id = str(request.data.get("event_id") or "").strip()
        event_type = str(request.data.get("event_type") or "").strip()
        order_id = str(request.data.get("order_id") or "").strip()
        txn_id = str(request.data.get("transaction_id") or "").strip()
        amount_bdt = request.data.get("amount_bdt")
        currency = str(request.data.get("currency") or "").strip().upper()

        if not event_id or not order_id or event_type not in {"payment.succeeded", "payment.refunded"}:
            raise ValidationError("Invalid webhook event payload.")

        # Atomic deduplication on provider_event_id
        if PaymentLedger.objects.filter(provider_event_id=event_id).exists():
            return Response({"status": "duplicate_ignored"}, status=status.HTTP_200_OK)

        ledger = (
            PaymentLedger.objects.select_for_update(of=("self",))
            .select_related("subscription__plan")
            .filter(public_id=order_id)
            .first()
        )
        if not ledger:
            raise NotFoundError("Payment order not found.")

        if amount_bdt != ledger.amount_bdt or currency != ledger.currency:
            raise ValidationError("Payment amount or currency mismatch.")

        sub = Subscription.objects.select_for_update().get(pk=ledger.subscription_id)
        now = timezone.now()

        try:
            ledger.provider_event_id = event_id
            if txn_id:
                ledger.provider_txn_id = txn_id
            if event_type == "payment.succeeded":
                ledger.status = "verified"
                ledger.verified_at = now
                sub.status = "active"
                sub.starts_at = now
                sub.ends_at = now + timedelta(days=sub.plan.duration_days)
            else:
                ledger.status = "refunded"
                sub.status = "refunded"
            ledger.save()
            sub.save()
        except IntegrityError:
            return Response({"status": "duplicate_ignored"}, status=status.HTTP_200_OK)

        record_audit_event(
            action="billing.paid" if event_type == "payment.succeeded" else "billing.refunded",
            object_type="Subscription",
            object_id=sub.public_id,
            patient_id=sub.patient.public_id if sub.patient_id else None,
            reason=event_id,
        )
        return Response({"status": "processed", "subscription_status": sub.status}, status=status.HTTP_200_OK)
