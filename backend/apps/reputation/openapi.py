"""OpenAPI docs for the hand-written APIViews in apps.reputation.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.reputation.serializers import AccountabilityEventAuditSerializer
from apps.reputation.serializers import ClinicalReviewCaseSerializer
from apps.reputation.serializers import CreatePatientReviewSerializer
from apps.reputation.serializers import FlagClinicalReviewSerializer
from apps.reputation.serializers import MyPatientReviewSerializer
from apps.reputation.serializers import ReportPatientReviewSerializer
from apps.reputation.serializers import ResolveClinicalReviewSerializer
from apps.reputation.serializers import ReverseEventSerializer
from apps.reputation.serializers import UpdatePatientReviewSerializer
from drf_spectacular.types import OpenApiTypes
from apps.reputation.views import (AdminAccountabilityEventReverseView, AdminAccountabilityScoresView, AdminClinicalReviewListCreateView, AdminClinicalReviewResolveView, MyPatientReviewsView, PatientReviewCreateView, PatientReviewDetailView, PatientReviewReportView, PractitionerPublicReviewsView,)

extend_schema_view(
    get=extend_schema(
        summary='Authenticated patient views their own submitted reviews.',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='MyPatientReviewsGetResponse', fields={
        'results': MyPatientReviewSerializer(many=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(MyPatientReviewsView)

extend_schema_view(
    patch=extend_schema(
        summary='Authenticated patient edits their own review. Doctors and other users cannot edit or delete.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=UpdatePatientReviewSerializer,
        responses={200: MyPatientReviewSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'rating': 1, 'comment': 'comment'}, request_only=True),
        ],
    ),
    delete=extend_schema(
        summary='Authenticated patient edits their own review. Doctors and other users cannot edit or delete.',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nAlways refused: patient reviews cannot be deleted. Returns 403.',
        responses={**errors(401, 403, 404)},
    ),
)(PatientReviewDetailView)

extend_schema_view(
    post=extend_schema(
        summary='Report a public review for abuse or sensitive medical details.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ReportPatientReviewSerializer,
        responses={200: inline_serializer(name='PatientReviewReportPostResponse', fields={
        'id': serializers.UUIDField(),
        'moderation_status': serializers.JSONField(),
    }), **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6', 'moderation_status': None}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reason': 'reason'}, request_only=True),
        ],
    ),
)(PatientReviewReportView)

extend_schema_view(
    get=extend_schema(
        summary='Authorized clinical reviewers list and flag suspected referral misconduct cases.',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminClinicalReviewListCreateGetResponse', fields={
        'results': ClinicalReviewCaseSerializer(many=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('status', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Authorized clinical reviewers list and flag suspected referral misconduct cases.',
        description='**Account to use:** admin (checked against the seed accounts).',
        request=FlagClinicalReviewSerializer,
        responses={201: ClinicalReviewCaseSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'reason': 'reason',
 'appointment_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'referral_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, request_only=True),
        ],
    ),
)(AdminClinicalReviewListCreateView)

extend_schema_view(
    post=extend_schema(
        summary='Authorized clinical reviewer confirms (applies penalty) or dismisses a pending case.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ResolveClinicalReviewSerializer,
        responses={200: ClinicalReviewCaseSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'confirm': True, 'penalty_type': 'PENALTY_UNNECESSARY_REFERRAL', 'decision_note': 'decision note'}, request_only=True),
        ],
    ),
)(AdminClinicalReviewResolveView)

extend_schema_view(
    post=extend_schema(
        summary='Authorized clinical reviewer overturns a penalty event and restores points.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ReverseEventSerializer,
        responses={200: AccountabilityEventAuditSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'event_type': 'REWARD_REFERRAL',
 'reason': 'reason',
 'reversed_event_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reason': 'reason'}, request_only=True),
        ],
    ),
)(AdminAccountabilityEventReverseView)

extend_schema_view(
    get=extend_schema(
        summary='Authorized clinical reviewers view private doctor accountability scores & recent audit events.',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminAccountabilityScoresGetResponse', fields={
        'results': serializers.ListField(child=inline_serializer(name='AdminAccountabilityScoresGetResultsItem', fields={
        'practitioner_id': serializers.UUIDField(),
        'practitioner_name': serializers.CharField(),
        'practitioner_name_bn': serializers.CharField(),
        'registration_number': serializers.CharField(),
        'score': serializers.IntegerField(),
        'internal_band': serializers.CharField(),
        'average_rating': serializers.JSONField(allow_null=True),
        'review_count': serializers.IntegerField(),
        'recent_events': serializers.ListField(child=serializers.JSONField()),
    })),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'practitioner_id': 'b8c48d72-73a2-4750-b49a-0f3f143d5d1a',
              'practitioner_name': 'Dr. Abdul Biswas',
              'practitioner_name_bn': 'ডা. আবদুল বিশ্বাস',
              'registration_number': 'BMDC-SEED-00233',
              'score': 100,
              'internal_band': 'standard',
              'average_rating': None,
              'review_count': 0,
              'recent_events': []}]}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminAccountabilityScoresView)

extend_schema_view(
    get=extend_schema(
        summary='Public doctor rating summary and verified patient reviews (no private accountability score).',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PractitionerPublicReviewsGetResponse', fields={
        'practitioner_id': serializers.UUIDField(),
        'practitioner_name': serializers.CharField(),
        'practitioner_name_bn': serializers.CharField(),
        'average_rating': serializers.JSONField(allow_null=True),
        'review_count': serializers.IntegerField(),
        'distribution': serializers.DictField(),
        'reviews': serializers.ListField(child=serializers.JSONField()),
    }), **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'practitioner_id': '7b7467c1-1537-4559-bd5f-a35828d38254',
 'practitioner_name': 'Dr. Anisur Rahman',
 'practitioner_name_bn': 'ডাঃ আনিসুর রহমান',
 'average_rating': None,
 'review_count': 0,
 'distribution': {'1': 0, '2': 0, '3': 0, '4': 0, '5': 0},
 'reviews': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(PractitionerPublicReviewsView)

extend_schema_view(
    post=extend_schema(
        summary='Authenticated patient submits a verified review for their own completed appointment.',
        description='**Account to use:** doctor (clinician).',
        request=CreatePatientReviewSerializer,
        responses={201: MyPatientReviewSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'appointment_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6', 'rating': 1, 'comment': 'comment'}, request_only=True),
        ],
    ),
)(PatientReviewCreateView)
