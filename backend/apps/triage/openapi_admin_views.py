"""OpenAPI docs for the hand-written APIViews in apps.triage.admin_views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.triage.admin_views import AgentSettingsUpdateSerializer
from drf_spectacular.types import OpenApiTypes
from apps.triage.admin_views import (AdminAgentSettingsView, AdminCallActionView, AdminCallDetailView, AdminCallRecordingView, AdminCallsListView, AdminOverviewView, PublicAgentSettingsView,)

extend_schema_view(
    get=extend_schema(
        summary='Admin overview',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminOverviewGetResponse', fields={
        'live': serializers.IntegerField(),
        'calls_today': serializers.IntegerField(),
        'booked_today': serializers.IntegerField(),
        'needs_person_open': serializers.IntegerField(),
        'trend_7d': serializers.ListField(child=inline_serializer(name='AdminOverviewGetTrend7dItem', fields={
        'date': serializers.DateField(),
        'calls': serializers.IntegerField(),
        'needs_person': serializers.IntegerField(),
    })),
        'latest': serializers.ListField(child=inline_serializer(name='AdminOverviewGetLatestItem', fields={
        'id': serializers.UUIDField(),
        'status': serializers.CharField(),
        'mode': serializers.CharField(),
        'language': serializers.CharField(),
        'started_at': serializers.DateTimeField(),
        'ended_at': serializers.DateTimeField(),
        'duration_seconds': serializers.IntegerField(),
        'needs_human': serializers.BooleanField(),
        'handoff_reason': serializers.CharField(),
        'claimed_by': serializers.JSONField(allow_null=True),
        'resolved_at': serializers.DateTimeField(allow_null=True),
        'restricted': serializers.BooleanField(),
    })),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'live': 6,
 'calls_today': 15,
 'booked_today': 0,
 'needs_person_open': 0,
 'trend_7d': [{'date': '2026-12-15', 'calls': 0, 'needs_person': 0}],
 'latest': [{'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
             'status': 'completed',
             'mode': 'text',
             'language': 'bn',
             'started_at': '2026-12-21T05:13:38.370734Z',
             'ended_at': '2026-12-21T05:13:56.915069Z',
             'duration_seconds': 18,
             'needs_human': False,
             'handoff_reason': '',
             'claimed_by': None,
             'resolved_at': None,
             'restricted': False}]}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminOverviewView)

extend_schema_view(
    get=extend_schema(
        summary='Admin calls list',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminCallsListGetResponse', fields={
        'results': serializers.ListField(child=inline_serializer(name='AdminCallsListGetResultsItem', fields={
        'id': serializers.UUIDField(),
        'status': serializers.CharField(),
        'mode': serializers.CharField(),
        'language': serializers.CharField(),
        'started_at': serializers.DateTimeField(),
        'ended_at': serializers.DateTimeField(),
        'duration_seconds': serializers.IntegerField(),
        'needs_human': serializers.BooleanField(),
        'handoff_reason': serializers.CharField(),
        'claimed_by': serializers.JSONField(allow_null=True),
        'resolved_at': serializers.DateTimeField(allow_null=True),
        'restricted': serializers.BooleanField(),
    })),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('status', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
              'status': 'completed',
              'mode': 'text',
              'language': 'bn',
              'started_at': '2026-12-21T05:13:38.370734Z',
              'ended_at': '2026-12-21T05:13:56.915069Z',
              'duration_seconds': 18,
              'needs_human': False,
              'handoff_reason': '',
              'claimed_by': None,
              'resolved_at': None,
              'restricted': False}]}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminCallsListView)

extend_schema_view(
    get=extend_schema(
        summary='Admin call detail',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminCallDetailGetResponse', fields={
        'id': serializers.UUIDField(),
        'status': serializers.CharField(),
        'mode': serializers.CharField(),
        'language': serializers.CharField(),
        'started_at': serializers.DateTimeField(),
        'ended_at': serializers.DateTimeField(),
        'duration_seconds': serializers.IntegerField(),
        'needs_human': serializers.BooleanField(),
        'handoff_reason': serializers.CharField(),
        'claimed_by': serializers.JSONField(allow_null=True),
        'resolved_at': serializers.DateTimeField(allow_null=True),
        'restricted': serializers.BooleanField(),
        'staff_summary': serializers.CharField(),
        'voice_stack': serializers.DictField(),
        'recording': serializers.JSONField(allow_null=True),
        'transcript': serializers.ListField(child=inline_serializer(name='AdminCallDetailGetResponseTranscriptItem', fields={
        'id': serializers.UUIDField(),
        'role': serializers.CharField(),
        'text': serializers.CharField(),
        'at': serializers.DateTimeField(),
        'llm_model': serializers.JSONField(allow_null=True),
        'stt_model': serializers.JSONField(allow_null=True),
        'tts_model': serializers.JSONField(allow_null=True),
        'latency_ms': serializers.JSONField(allow_null=True),
    })),
        'events': serializers.ListField(child=serializers.JSONField()),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'status': 'completed',
 'mode': 'text',
 'language': 'bn',
 'started_at': '2026-12-21T05:13:38.370734Z',
 'ended_at': '2026-12-21T05:13:56.915069Z',
 'duration_seconds': 18,
 'needs_human': False,
 'handoff_reason': '',
 'claimed_by': None,
 'resolved_at': None,
 'restricted': False,
 'staff_summary': '',
 'voice_stack': {},
 'recording': None,
 'transcript': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
                 'role': 'assistant',
                 'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                         'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ '
                         'আমাদের সাথে য...',
                 'at': '2026-12-21T05:13:38.391135Z',
                 'llm_model': None,
                 'stt_model': None,
                 'tts_model': None,
                 'latency_ms': None}],
 'events': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminCallDetailView)

extend_schema_view(
    post=extend_schema(
        summary='Admin call action',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nReturns the call row, same shape as the items of GET /api/v1/triage/admin/calls.',
        request=None,
        responses={200: inline_serializer(name='AdminCallActionPostResponse', fields={
        'id': serializers.UUIDField(),
        'status': serializers.CharField(),
        'mode': serializers.CharField(),
        'language': serializers.CharField(),
        'started_at': serializers.DateTimeField(),
        'ended_at': serializers.DateTimeField(),
        'duration_seconds': serializers.IntegerField(),
        'needs_human': serializers.BooleanField(),
        'handoff_reason': serializers.CharField(),
        'claimed_by': serializers.JSONField(allow_null=True),
        'resolved_at': serializers.DateTimeField(allow_null=True),
        'restricted': serializers.BooleanField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'status': 'completed',
 'mode': 'text',
 'language': 'bn',
 'started_at': '2026-12-21T05:13:38.370734Z',
 'ended_at': '2026-12-21T05:13:56.915069Z',
 'duration_seconds': 18,
 'needs_human': False,
 'handoff_reason': '',
 'claimed_by': None,
 'resolved_at': None,
 'restricted': False}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminCallActionView)

extend_schema_view(
    get=extend_schema(
        summary='Admin call recording',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nAudio file (wav, mp3 or ogg). Supports Range requests (206). The seed calls have no recordings, so this returns 404 locally.',
        responses={(200, 'audio/mpeg'): OpenApiTypes.BINARY, (206, 'audio/mpeg'): OpenApiTypes.BINARY, **errors(401, 403, 404)},
    ),
)(AdminCallRecordingView)

extend_schema_view(
    get=extend_schema(
        summary='Public agent settings',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PublicAgentSettingsGetResponse', fields={
        'service_name': serializers.CharField(),
        'agent_name': serializers.CharField(),
        'greeting_bn': serializers.CharField(),
        'greeting_en': serializers.CharField(),
        'front_desk_number': serializers.CharField(),
        'front_desk_extension': serializers.CharField(),
    }), **errors()},
        examples=[
            OpenApiExample('Response 200', value={'service_name': 'Medi Waypoint',
 'agent_name': 'সাথী',
 'greeting_bn': 'আসসালামু আলাইকুম, স্বাগতম। ডাক্তারের সিরিয়াল বা হাসপাতালের যেকোনো তথ্যের জন্য '
                'বলুন আমি কীভাবে সাহায্য করতে পারি?',
 'greeting_en': 'Assalamu Alaikum, welcome. How can I help you with doctor serials or hospital '
                'information today?',
 'front_desk_number': '01700000000',
 'front_desk_extension': ''}, response_only=True, status_codes=['200']),
        ],
    ),
)(PublicAgentSettingsView)

extend_schema_view(
    get=extend_schema(
        summary='Get: admin agent settings',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: AgentSettingsUpdateSerializer, **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'service_name': 'Medi Waypoint',
 'agent_name': 'সাথী',
 'greeting_bn': 'আসসালামু আলাইকুম, স্বাগতম। ডাক্তারের সিরিয়াল বা হাসপাতালের যেকোনো তথ্যের জন্য '
                'বলুন আমি কীভাবে সাহায্য করতে পারি?',
 'greeting_en': 'Assalamu Alaikum, welcome. How can I help you with doctor serials or hospital '
                'information today?',
 'extra_rules': '',
 'front_desk_number': '01700000000',
 'front_desk_extension': ''}, response_only=True, status_codes=['200']),
        ],
    ),
    patch=extend_schema(
        summary='Update: admin agent settings',
        description='**Account to use:** admin (checked against the seed accounts).',
        request=AgentSettingsUpdateSerializer,
        responses={200: AgentSettingsUpdateSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'service_name': 'Medi Waypoint',
 'agent_name': 'সাথী',
 'greeting_bn': 'আসসালামু আলাইকুম, স্বাগতম। ডাক্তারের সিরিয়াল বা হাসপাতালের যেকোনো তথ্যের জন্য '
                'বলুন আমি কীভাবে সাহায্য করতে পারি?',
 'greeting_en': 'Assalamu Alaikum, welcome. How can I help you with doctor serials or hospital '
                'information today?',
 'extra_rules': '',
 'front_desk_number': '01700000000',
 'front_desk_extension': ''}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'service_name': 'service name',
 'agent_name': 'agent name',
 'greeting_bn': 'greeting bn',
 'greeting_en': 'greeting en',
 'extra_rules': 'extra rules',
 'front_desk_number': 'front desk number',
 'front_desk_extension': 'front desk extension'}, request_only=True),
        ],
    ),
)(AdminAgentSettingsView)
