"""OpenAPI docs for the hand-written APIViews in apps.knowledge.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.knowledge.views import ApproveSerializer
from apps.knowledge.views import DocumentCreateSerializer
from apps.knowledge.views import KnowledgeDocumentSerializer
from apps.knowledge.views import (KnowledgeDocumentApproveView, KnowledgeDocumentDetailView, KnowledgeDocumentListView, KnowledgeDocumentRetireView, KnowledgeDocumentRetryView, KnowledgeSearchView,)

extend_schema_view(
    post=extend_schema(
        summary='Knowledge document approve',
        description='**Account to use:** admin (platform or facility admin).',
        request=ApproveSerializer,
        responses={200: KnowledgeDocumentSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'language',
 'rights_statement': 'rights statement',
 'status': 'PROCESSING',
 'error': 'error',
 'size': 1,
 'page_count': 1,
 'chunk_count': 1,
 'embedded_count': 1,
 'embedding_model': 'embedding model',
 'approved': True,
 'approved_by_name': 'approved by name',
 'reviewer_name': 'reviewer name',
 'approved_at': '2026-12-21T10:30:00+06:00',
 'retired_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reviewer_name': 'reviewer name', 'rights_confirmed': True}, request_only=True),
        ],
    ),
)(KnowledgeDocumentApproveView)

extend_schema_view(
    post=extend_schema(
        summary='Knowledge document retire',
        description='**Account to use:** admin (platform or facility admin).',
        request=None,
        responses={200: KnowledgeDocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'language',
 'rights_statement': 'rights statement',
 'status': 'PROCESSING',
 'error': 'error',
 'size': 1,
 'page_count': 1,
 'chunk_count': 1,
 'embedded_count': 1,
 'embedding_model': 'embedding model',
 'approved': True,
 'approved_by_name': 'approved by name',
 'reviewer_name': 'reviewer name',
 'approved_at': '2026-12-21T10:30:00+06:00',
 'retired_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(KnowledgeDocumentRetireView)

extend_schema_view(
    post=extend_schema(
        summary='Knowledge document retry',
        description='**Account to use:** admin (platform or facility admin).',
        request=None,
        responses={202: KnowledgeDocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 202', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'language',
 'rights_statement': 'rights statement',
 'status': 'PROCESSING',
 'error': 'error',
 'size': 1,
 'page_count': 1,
 'chunk_count': 1,
 'embedded_count': 1,
 'embedding_model': 'embedding model',
 'approved': True,
 'approved_by_name': 'approved by name',
 'reviewer_name': 'reviewer name',
 'approved_at': '2026-12-21T10:30:00+06:00',
 'retired_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['202']),
        ],
    ),
)(KnowledgeDocumentRetryView)

extend_schema_view(
    get=extend_schema(
        summary='Try a question against a book (approved or not) before approving it.',
        description='**Account to use:** admin (platform or facility admin).',
        responses={200: inline_serializer(name='KnowledgeSearchGetResponse', fields={
        'results': serializers.ListField(child=serializers.JSONField()),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('document', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('q', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(KnowledgeSearchView)

extend_schema_view(
    get=extend_schema(
        summary='Get: knowledge document list',
        description='**Account to use:** admin (platform or facility admin).',
        responses={200: inline_serializer(name='KnowledgeDocumentListGetResponse', fields={
        'results': KnowledgeDocumentSerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
              'title': 'title',
              'publisher': 'publisher',
              'version': 'version',
              'language': 'language',
              'rights_statement': 'rights statement',
              'status': 'PROCESSING',
              'error': 'error',
              'size': 1,
              'page_count': 1,
              'chunk_count': 1,
              'embedded_count': 1,
              'embedding_model': 'embedding model',
              'approved': True,
              'approved_by_name': 'approved by name',
              'reviewer_name': 'reviewer name',
              'approved_at': '2026-12-21T10:30:00+06:00',
              'retired_at': '2026-12-21T10:30:00+06:00',
              'created_at': '2026-12-21T10:30:00+06:00'}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: knowledge document list',
        description='**Account to use:** admin (platform or facility admin).',
        request=DocumentCreateSerializer,
        responses={201: KnowledgeDocumentSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'language',
 'rights_statement': 'rights statement',
 'status': 'PROCESSING',
 'error': 'error',
 'size': 1,
 'page_count': 1,
 'chunk_count': 1,
 'embedded_count': 1,
 'embedding_model': 'embedding model',
 'approved': True,
 'approved_by_name': 'approved by name',
 'reviewer_name': 'reviewer name',
 'approved_at': '2026-12-21T10:30:00+06:00',
 'retired_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'file': 'file',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'en',
 'rights_statement': 'rights statement'}, request_only=True),
        ],
    ),
)(KnowledgeDocumentListView)

extend_schema_view(
    get=extend_schema(
        summary='Get: knowledge document detail',
        description='**Account to use:** admin (platform or facility admin).',
        responses={200: KnowledgeDocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'publisher': 'publisher',
 'version': 'version',
 'language': 'language',
 'rights_statement': 'rights statement',
 'status': 'PROCESSING',
 'error': 'error',
 'size': 1,
 'page_count': 1,
 'chunk_count': 1,
 'embedded_count': 1,
 'embedding_model': 'embedding model',
 'approved': True,
 'approved_by_name': 'approved by name',
 'reviewer_name': 'reviewer name',
 'approved_at': '2026-12-21T10:30:00+06:00',
 'retired_at': '2026-12-21T10:30:00+06:00',
 'created_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
    delete=extend_schema(
        summary='Delete: knowledge document detail',
        description='**Account to use:** admin (platform or facility admin).',
        responses={204: None, **errors(401, 403, 404)},
    ),
)(KnowledgeDocumentDetailView)
