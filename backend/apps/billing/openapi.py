"""OpenAPI docs for the hand-written APIViews in apps.billing.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.billing.views import (BillingWebhookView, PatientSubscriptionCancelView, PatientSubscriptionListCreateView, PlanListView,)

extend_schema_view(
    post=extend_schema(
        summary='PatientSubscriptionCancelView',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nHand-written example (not captured from a live call).',
        request=None,
        responses={200: inline_serializer(name='PatientSubscriptionCancelPostResponse', fields={
        'id': serializers.UUIDField(),
        'plan_code': serializers.CharField(),
        'amount_bdt': serializers.IntegerField(),
        'currency': serializers.CharField(),
        'status': serializers.CharField(),
        'cancel_at_period_end': serializers.BooleanField(),
        'starts_at': serializers.JSONField(allow_null=True),
        'ends_at': serializers.JSONField(allow_null=True),
        'cancelled_at': serializers.JSONField(allow_null=True),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'plan_code': 'plus_monthly',
 'amount_bdt': 199,
 'currency': 'BDT',
 'status': 'active',
 'cancel_at_period_end': True,
 'starts_at': None,
 'ends_at': None,
 'cancelled_at': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(PatientSubscriptionCancelView)

extend_schema_view(
    post=extend_schema(
        summary='BillingWebhookView',
        description='**Account to use:** none, this endpoint is public.\n\nHand-written example (not captured from a live call). Called by the payment provider, not by people. Repeated events return {"status": "duplicate_ignored"}.',
        request=inline_serializer(name='BillingWebhookPostRequest', fields={
        'event_id': serializers.CharField(),
        'event_type': serializers.CharField(),
        'order_id': serializers.UUIDField(),
        'transaction_id': serializers.CharField(),
        'amount_bdt': serializers.IntegerField(),
        'currency': serializers.CharField(),
    }),
        responses={200: inline_serializer(name='BillingWebhookPostResponse', fields={
        'status': serializers.CharField(),
        'subscription_status': serializers.CharField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 200', value={'status': 'processed', 'subscription_status': 'active'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'event_id': 'evt_0001',
 'event_type': 'payment.succeeded',
 'order_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'transaction_id': 'TXN0001',
 'amount_bdt': 199,
 'currency': 'BDT'}, request_only=True),
        ],
    ),
)(BillingWebhookView)

extend_schema_view(
    get=extend_schema(
        summary='PlanListView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PlanListGetResponse', fields={
        'results': serializers.ListField(child=serializers.JSONField()),
    }), **errors()},
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(PlanListView)

extend_schema_view(
    get=extend_schema(
        summary='PatientSubscriptionListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='PatientSubscriptionListCreateGetResponse', fields={
        'has_active_plus': serializers.BooleanField(),
        'results': serializers.ListField(child=serializers.JSONField()),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'has_active_plus': False, 'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='PatientSubscriptionListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).\n\nHand-written example (not captured from a live call). Starts a payment order; send an Idempotency-Key header.',
        request=inline_serializer(name='PatientSubscriptionListCreatePostRequest', fields={
        'plan_code': serializers.CharField(),
    }),
        responses={201: inline_serializer(name='PatientSubscriptionListCreatePostResponse', fields={
        'subscription': inline_serializer(name='PatientSubscriptionListCreatePostResponseSubscription', fields={
        'id': serializers.UUIDField(),
        'plan_code': serializers.CharField(),
        'amount_bdt': serializers.IntegerField(),
        'currency': serializers.CharField(),
        'status': serializers.CharField(),
        'cancel_at_period_end': serializers.BooleanField(),
        'starts_at': serializers.JSONField(allow_null=True),
        'ends_at': serializers.JSONField(allow_null=True),
        'cancelled_at': serializers.JSONField(allow_null=True),
    }),
        'order_id': serializers.UUIDField(),
        'amount_bdt': serializers.IntegerField(),
        'currency': serializers.CharField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'subscription': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
                  'plan_code': 'plus_monthly',
                  'amount_bdt': 199,
                  'currency': 'BDT',
                  'status': 'pending',
                  'cancel_at_period_end': False,
                  'starts_at': None,
                  'ends_at': None,
                  'cancelled_at': None},
 'order_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'amount_bdt': 199,
 'currency': 'BDT'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'plan_code': 'plus_monthly'}, request_only=True),
        ],
    ),
)(PatientSubscriptionListCreateView)
