"""OpenAPI docs for the hand-written APIViews in apps.knowledge.article_views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.knowledge.article_views import KnowledgeArticleInputSerializer
from apps.knowledge.article_views import KnowledgeArticleSerializer
from apps.knowledge.article_views import (KnowledgeArticleDetailView, KnowledgeArticleListCreateView, KnowledgeArticleTestSearchView,)

extend_schema_view(
    get=extend_schema(
        summary='Knowledge article test search',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: inline_serializer(name='KnowledgeArticleTestSearchGetResponse', fields={
        'results': serializers.JSONField(),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('facility_id', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('q', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(KnowledgeArticleTestSearchView)

extend_schema_view(
    get=extend_schema(
        summary='Get: knowledge article list create',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='KnowledgeArticleListCreateGetResponse', fields={
        'results': KnowledgeArticleSerializer(many=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('facility_id', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: knowledge article list create',
        description='**Account to use:** admin (checked against the seed accounts).',
        request=KnowledgeArticleInputSerializer,
        responses={201: KnowledgeArticleSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'title': 'title',
 'answer': 'answer',
 'category': 'directions',
 'language': 'language',
 'enabled': True}, request_only=True),
        ],
    ),
)(KnowledgeArticleListCreateView)

extend_schema_view(
    patch=extend_schema(
        summary='Update: knowledge article detail',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nAll fields are optional.',
        request=inline_serializer(name='KnowledgeArticleDetailPatchRequest', fields={
        'title': serializers.CharField(),
        'answer': serializers.CharField(),
        'category': serializers.CharField(),
        'language': serializers.CharField(),
        'enabled': serializers.BooleanField(),
    }),
        responses={200: KnowledgeArticleSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'title': 'Visiting hours',
 'answer': 'Visiting hours are 4 pm to 7 pm.',
 'category': 'general',
 'language': 'en',
 'enabled': True}, request_only=True),
        ],
    ),
    delete=extend_schema(
        summary='Delete: knowledge article detail',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={204: None, **errors(401, 403, 404)},
    ),
)(KnowledgeArticleDetailView)
