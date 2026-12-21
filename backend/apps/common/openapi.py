"""OpenAPI docs for the hand-written APIViews in apps.common.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.common.views import (HealthCheckView,)

extend_schema_view(
    get=extend_schema(
        summary='Service health check endpoint (DEPLOYMENT §3, §7; MASTERPLAN §6.3).',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='HealthCheckGetResponse', fields={
        'status': serializers.CharField(),
        'database': serializers.CharField(),
        'cache': serializers.CharField(),
    }), 503: inline_serializer(name='HealthCheckGetResponse2', fields={
        'status': serializers.JSONField(),
        'database': serializers.JSONField(),
        'cache': serializers.JSONField(),
    }), **errors()},
        examples=[
            OpenApiExample('Response 200', value={'status': 'ok', 'database': 'ok', 'cache': 'ok'}, response_only=True, status_codes=['200']),
            OpenApiExample('Response 503', value={'status': None, 'database': None, 'cache': None}, response_only=True, status_codes=['503']),
        ],
    ),
)(HealthCheckView)
