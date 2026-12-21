"""OpenAPI docs for the hand-written APIViews in apps.consent.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.consent.serializers import AssistedConsentRecordSerializer
from apps.consent.serializers import ConsentRequestSerializer
from apps.consent.serializers import ConsentSerializer
from apps.consent.views import (ConsentRequestDetailView, GrantConsentRequestView, PatientConsentsView, RecordAssistedConsentView, RefuseConsentRequestView, RevokeConsentView,)

extend_schema_view(
    get=extend_schema(
        summary='PatientConsentsView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PatientConsentsGetResponse', fields={
        'consents': ConsentSerializer(many=True),
        'pending_requests': ConsentRequestSerializer(many=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'consents': [], 'pending_requests': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(PatientConsentsView)

extend_schema_view(
    get=extend_schema(
        summary='ConsentRequestDetailView',
        description='**Account to use:** patient.',
        responses={200: ConsentRequestSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(ConsentRequestDetailView)

extend_schema_view(
    post=extend_schema(
        summary='GrantConsentRequestView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=None,
        responses={200: ConsentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(GrantConsentRequestView)

extend_schema_view(
    post=extend_schema(
        summary='Record witnessed in-person consent (`assisted_verbal` / `assisted_paper`) for account-less patients.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=AssistedConsentRecordSerializer,
        responses={201: ConsentSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'method': 'method',
 'patient_confirmed_in_person': True,
 'witness_name': 'witness name',
 'notes': 'notes',
 'consent_language': 'bn'}, request_only=True),
        ],
    ),
)(RecordAssistedConsentView)

extend_schema_view(
    post=extend_schema(
        summary='RefuseConsentRequestView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=None,
        responses={200: ConsentRequestSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(RefuseConsentRequestView)

extend_schema_view(
    post=extend_schema(
        summary='RevokeConsentView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=None,
        responses={200: ConsentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(RevokeConsentView)
