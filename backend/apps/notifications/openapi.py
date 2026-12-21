"""OpenAPI docs for the hand-written APIViews in apps.notifications.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.notifications.views import NotificationSerializer
from apps.notifications.views import (NotificationListView, NotificationReadView,)

extend_schema_view(
    get=extend_schema(
        summary='NotificationListView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='NotificationListGetPage', fields={
        'results': NotificationSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(401, 403)},
        parameters=[OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [], 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(NotificationListView)

extend_schema_view(
    post=extend_schema(
        summary='NotificationReadView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=None,
        responses={200: NotificationSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'type': 'type',
 'title': 'title',
 'body': 'body',
 'object_ref': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'channel': 'in_app',
 'state': 'PENDING',
 'sent_at': '2026-12-21T10:30:00+06:00',
 'read_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(NotificationReadView)
