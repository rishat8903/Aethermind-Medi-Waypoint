"""OpenAPI docs for the hand-written APIViews in apps.audit.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.audit.serializers import AuditEventSerializer
from apps.audit.views import (AuditEventListView,)

extend_schema_view(
    get=extend_schema(
        summary='AuditEventListView',
        description='**Account to use:** admin (platform or facility admin).',
        responses={200: inline_serializer(name='AuditEventListGetPage', fields={
        'results': AuditEventSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('actor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('patient', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': 1,
              'at': '2026-12-21T10:30:00+06:00',
              'actor_user': 'actor user',
              'actor_role': 'actor role',
              'actor_facility': 'actor facility',
              'action': 'read',
              'object_type': 'object type',
              'object_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
              'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
              'outcome': 'outcome',
              'reason': 'reason',
              'request_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AuditEventListView)
