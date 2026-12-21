"""OpenAPI docs for the hand-written APIViews in apps.ai.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.ai.views import AssistantCommandSerializer
from apps.ai.views import AssistantExecuteSerializer
from apps.ai.views import (AssistantCommandView, AssistantExecuteView, AssistantVoiceView,)

extend_schema_view(
    post=extend_schema(
        summary="Musa'id AI voice/text command interpreter (Patient & Clinician dashboards only).",
        description='**Account to use:** doctor (clinician).\n\nHand-written example (not captured from a live call). This calls the LLM.',
        request=AssistantCommandSerializer,
        responses={200: inline_serializer(name='AssistantCommandPostResponse', fields={
        'reply': serializers.CharField(),
        'language': serializers.CharField(),
        'intent': serializers.CharField(),
        'action': inline_serializer(name='AssistantCommandPostResponseAction', fields={
        'type': serializers.CharField(),
        'path': serializers.CharField(),
    }),
        'cards': serializers.ListField(child=serializers.JSONField()),
        'confirmation': serializers.JSONField(allow_null=True),
        'emergency': serializers.BooleanField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'reply': 'Opening your appointments.',
 'language': 'en',
 'intent': 'open_appointments',
 'action': {'type': 'navigate', 'path': '/patient/appointments'},
 'cards': [],
 'confirmation': None,
 'emergency': False}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'text': 'text',
 'role_area': 'patient',
 'locale': 'bn',
 'current_path': 'current path',
 'history': []}, request_only=True),
        ],
    ),
)(AssistantCommandView)

extend_schema_view(
    post=extend_schema(
        summary="Execute an explicitly user-confirmed Tier-2 Musa'id AI action.",
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nHand-written example (not captured from a live call).',
        request=AssistantExecuteSerializer,
        responses={200: inline_serializer(name='AssistantExecutePostResponse', fields={
        'reply': serializers.CharField(),
        'language': serializers.CharField(),
        'intent': serializers.CharField(),
        'action': inline_serializer(name='AssistantExecutePostResponseAction', fields={
        'type': serializers.CharField(),
        'path': serializers.CharField(),
    }),
        'cards': serializers.ListField(child=serializers.JSONField()),
        'confirmation': serializers.JSONField(allow_null=True),
        'emergency': serializers.BooleanField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'reply': 'Opening your appointments.',
 'language': 'en',
 'intent': 'open_appointments',
 'action': {'type': 'navigate', 'path': '/patient/appointments'},
 'cards': [],
 'confirmation': None,
 'emergency': False}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'role_area': 'patient', 'action_type': 'action type', 'params': {}, 'locale': 'bn'}, request_only=True),
        ],
    ),
)(AssistantExecuteView)

extend_schema_view(
    get=extend_schema(
        summary="Vapi web-call credentials for Musa'id voice: Vapi only hears and speaks, Musa'id decides the reply.",
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: inline_serializer(name='AssistantVoiceGetResponse', fields={
        'public_key': serializers.JSONField(),
        'assistant_id': serializers.JSONField(),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'public_key': None, 'assistant_id': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AssistantVoiceView)
