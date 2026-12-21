"""OpenAPI docs for the hand-written APIViews in apps.wellness.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.wellness.serializers import MealEntrySerializer
from apps.wellness.serializers import MealEntryWriteSerializer
from apps.wellness.serializers import WellnessCheckInSerializer
from apps.wellness.serializers import WellnessCheckInWriteSerializer
from apps.wellness.serializers import WellnessProfileSerializer
from apps.wellness.serializers import WellnessProfileWriteSerializer
from apps.wellness.views import AuditAnswers
from apps.wellness.views import (MealEntryDetailView, MealEntryListCreateView, ProfessionalWellnessPlanListCreateView, WellnessAuditView, WellnessCheckInDetailView, WellnessCheckInListCreateView, WellnessProfileView, WellnessShareListCreateView, WellnessSharePreviewView, WellnessShareRevokeView, WellnessWeeklySummaryView,)

extend_schema_view(
    get=extend_schema(
        summary='WellnessProfileView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: WellnessProfileSerializer, **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'f2796bd2-090b-411e-b2f3-b87683e5021d',
 'opted_in': False,
 'opted_in_at': None,
 'withdrawn_at': None,
 'primary_goal': '',
 'opening': {'bn': 'আজ কোন অভ্যাস নিয়ে কথা বলতে চান?',
             'en': 'Which habit would you like to talk about today?'},
 'preferred_locale': 'bn',
 'version': 1,
 'updated_at': '2026-12-21T10:48:16.386331+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
    put=extend_schema(
        summary='WellnessProfileView',
        description='**Account to use:** patient (checked against the seed accounts).',
        request=WellnessProfileWriteSerializer,
        responses={200: WellnessProfileSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'f2796bd2-090b-411e-b2f3-b87683e5021d',
 'opted_in': False,
 'opted_in_at': None,
 'withdrawn_at': None,
 'primary_goal': '',
 'opening': {'bn': 'আজ কোন অভ্যাস নিয়ে কথা বলতে চান?',
             'en': 'Which habit would you like to talk about today?'},
 'preferred_locale': 'bn',
 'version': 1,
 'updated_at': '2026-12-21T10:48:16.386331+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'opted_in': True, 'primary_goal': '', 'preferred_locale': 'bn', 'expected_version': 1}, request_only=True),
        ],
    ),
    delete=extend_schema(
        summary='WellnessProfileView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='WellnessProfileDeleteResponse', fields={
        'status': serializers.CharField(),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'status': 'removed'}, response_only=True, status_codes=['200']),
        ],
    ),
)(WellnessProfileView)

extend_schema_view(
    get=extend_schema(
        summary='WellnessCheckInListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='WellnessCheckInListCreateGetResponse', fields={
        'profile': WellnessProfileSerializer,
        'results': WellnessCheckInSerializer(many=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'profile': {'id': 'f2796bd2-090b-411e-b2f3-b87683e5021d',
             'opted_in': False,
             'opted_in_at': None,
             'withdrawn_at': None,
             'primary_goal': '',
             'opening': {'bn': 'আজ কোন অভ্যাস নিয়ে কথা বলতে চান?',
                         'en': 'Which habit would you like to talk about today?'},
             'preferred_locale': 'bn',
             'version': 1,
             'updated_at': '2026-12-21T10:48:16.386331+06:00'},
 'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='WellnessCheckInListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        request=WellnessCheckInWriteSerializer,
        responses={200: WellnessCheckInSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'observed_date': '2026-12-21',
 'sleep_minutes': 1,
 'activity_minutes': 1,
 'goal_focus': '',
 'note': 'note',
 'expected_version': 1}, request_only=True),
        ],
    ),
)(WellnessCheckInListCreateView)

extend_schema_view(
    get=extend_schema(
        summary='WellnessCheckInDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: WellnessCheckInSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
    patch=extend_schema(
        summary='WellnessCheckInDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=WellnessCheckInWriteSerializer,
        responses={200: WellnessCheckInSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'observed_date': '2026-12-21',
 'sleep_minutes': 1,
 'activity_minutes': 1,
 'goal_focus': '',
 'note': 'note',
 'expected_version': 1}, request_only=True),
        ],
    ),
    delete=extend_schema(
        summary='WellnessCheckInDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={204: None, **errors(401, 403, 404)},
    ),
)(WellnessCheckInDetailView)

extend_schema_view(
    get=extend_schema(
        summary='WellnessWeeklySummaryView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='WellnessWeeklySummaryGetResponse', fields={
        'start_date': serializers.DateField(),
        'end_date': serializers.DateField(),
        'primary_goal': serializers.CharField(),
        'days_logged': serializers.IntegerField(),
        'missing_days': serializers.IntegerField(),
        'missing_dates': serializers.ListField(child=serializers.DateField()),
        'avg_sleep_minutes': serializers.JSONField(allow_null=True),
        'sleep_days_reported': serializers.IntegerField(),
        'total_activity_minutes': serializers.JSONField(allow_null=True),
        'activity_days_reported': serializers.IntegerField(),
        'meal_entries_count': serializers.IntegerField(),
        'uncertain_portions_count': serializers.IntegerField(),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'start_date': '2026-12-15',
 'end_date': '2026-12-21',
 'primary_goal': '',
 'days_logged': 0,
 'missing_days': 7,
 'missing_dates': ['2026-12-15'],
 'avg_sleep_minutes': None,
 'sleep_days_reported': 0,
 'total_activity_minutes': None,
 'activity_days_reported': 0,
 'meal_entries_count': 0,
 'uncertain_portions_count': 0}, response_only=True, status_codes=['200']),
        ],
    ),
)(WellnessWeeklySummaryView)

extend_schema_view(
    get=extend_schema(
        summary='MealEntryListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='MealEntryListCreateGetResponse', fields={
        'results': MealEntrySerializer(many=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='MealEntryListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        request=MealEntryWriteSerializer,
        responses={201: MealEntrySerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'observed_date': '2026-12-21',
 'meal_type': 'breakfast',
 'description': 'description',
 'portion_note': 'portion note',
 'portion_certainty': 'uncertain',
 'expected_version': 1}, request_only=True),
        ],
    ),
)(MealEntryListCreateView)

extend_schema_view(
    patch=extend_schema(
        summary='MealEntryDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=MealEntryWriteSerializer,
        responses={200: MealEntrySerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'observed_date': '2026-12-21',
 'meal_type': 'breakfast',
 'description': 'description',
 'portion_note': 'portion note',
 'portion_certainty': 'uncertain',
 'expected_version': 1}, request_only=True),
        ],
    ),
    delete=extend_schema(
        summary='MealEntryDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={204: None, **errors(401, 403, 404)},
    ),
)(MealEntryDetailView)

extend_schema_view(
    get=extend_schema(
        summary='WellnessShareListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='WellnessShareListCreateGetResponse', fields={
        'results': serializers.ListField(child=serializers.JSONField()),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='WellnessShareListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).\n\nHand-written example (not captured from a live call).',
        request=inline_serializer(name='WellnessShareListCreatePostRequest', fields={
        'practitioner_id': serializers.UUIDField(),
        'include_summary': serializers.BooleanField(),
        'include_meals': serializers.BooleanField(),
    }),
        responses={201: inline_serializer(name='WellnessShareListCreatePostResponse', fields={
        'id': serializers.UUIDField(),
        'practitioner_id': serializers.UUIDField(),
        'practitioner_name': serializers.CharField(),
        'include_summary': serializers.BooleanField(),
        'include_meals': serializers.BooleanField(),
        'expires_at': serializers.DateTimeField(),
        'revoked_at': serializers.JSONField(allow_null=True),
        'created_at': serializers.DateTimeField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'Dr. Anisur Rahman',
 'include_summary': True,
 'include_meals': False,
 'expires_at': '2026-12-21T10:30:00+06:00',
 'revoked_at': None,
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'include_summary': True,
 'include_meals': False}, request_only=True),
        ],
    ),
)(WellnessShareListCreateView)

extend_schema_view(
    post=extend_schema(
        summary='WellnessShareRevokeView',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nHand-written example (not captured from a live call).',
        request=None,
        responses={200: inline_serializer(name='WellnessShareRevokePostResponse', fields={
        'id': serializers.UUIDField(),
        'practitioner_id': serializers.UUIDField(),
        'practitioner_name': serializers.CharField(),
        'include_summary': serializers.BooleanField(),
        'include_meals': serializers.BooleanField(),
        'expires_at': serializers.DateTimeField(),
        'revoked_at': serializers.DateTimeField(),
        'created_at': serializers.DateTimeField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'Dr. Anisur Rahman',
 'include_summary': True,
 'include_meals': False,
 'expires_at': '2026-12-21T10:30:00+06:00',
 'revoked_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(WellnessShareRevokeView)

extend_schema_view(
    get=extend_schema(
        summary='WellnessSharePreviewView',
        description='**Account to use:** doctor (clinician).',
        responses={200: inline_serializer(name='WellnessSharePreviewGetResponse', fields={
        'share_id': serializers.UUIDField(),
        'patient_id': serializers.UUIDField(),
        'summary': serializers.JSONField(),
        'meals': serializers.JSONField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'share_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'summary': None,
 'meals': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(WellnessSharePreviewView)

extend_schema_view(
    get=extend_schema(
        summary='ProfessionalWellnessPlanListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).',
        responses={200: inline_serializer(name='ProfessionalWellnessPlanListCreateGetResponse', fields={
        'results': serializers.ListField(child=serializers.JSONField()),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='ProfessionalWellnessPlanListCreateView',
        description='**Account to use:** patient (checked against the seed accounts).\n\nHand-written example (not captured from a live call).',
        request=inline_serializer(name='ProfessionalWellnessPlanListCreatePostRequest', fields={
        'patient_id': serializers.UUIDField(),
        'title': serializers.CharField(),
        'guidance': serializers.CharField(),
    }),
        responses={201: inline_serializer(name='ProfessionalWellnessPlanListCreatePostResponse', fields={
        'id': serializers.UUIDField(),
        'author_id': serializers.UUIDField(),
        'author_name': serializers.CharField(),
        'title': serializers.CharField(),
        'guidance': serializers.CharField(),
        'review_status': serializers.CharField(),
        'published_at': serializers.JSONField(allow_null=True),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'author_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'author_name': 'Dr. Anisur Rahman',
 'title': 'Lower salt intake',
 'guidance': 'Keep added salt under 5 g a day.',
 'review_status': 'draft',
 'published_at': None}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'Lower salt intake',
 'guidance': 'Keep added salt under 5 g a day.'}, request_only=True),
        ],
    ),
)(ProfessionalWellnessPlanListCreateView)

extend_schema_view(
    post=extend_schema(
        summary='Re-evaluate the short conversation without storing transcripts or creating clinical sessions.',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=AuditAnswers,
        responses={200: inline_serializer(name='WellnessAuditPostResponse', fields={
        'reply': serializers.JSONField(),
        'draft': serializers.JSONField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'reply': None, 'draft': None}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'language': 'bn', 'turns': [{'role': 'user', 'text': 'text'}]}, request_only=True),
        ],
    ),
)(WellnessAuditView)
