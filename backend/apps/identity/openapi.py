"""OpenAPI docs for the hand-written APIViews in apps.identity.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.identity.serializers import DuplicateCandidateSerializer
from apps.identity.serializers import PatientCreateSerializer
from apps.identity.serializers import PatientSerializer
from apps.identity.serializers import ResolveDuplicateSerializer
from apps.identity.views import (PatientDetailView, PatientDuplicateCandidatesView, PatientListCreateView, ResolveDuplicateCandidateView,)

extend_schema_view(
    get=extend_schema(
        summary='Get: patient list create',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PatientListCreateGetPage', fields={
        'results': PatientSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('q', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
              'system_id': 'MWP-ADEPYNG8',
              'has_account': True,
              'given_name': 'Rina',
              'family_name': 'Mollah',
              'name_bn': 'রিনা মোল্লা',
              'birth_date': '1996-07-23',
              'estimated_age': None,
              'sex': 'female',
              'phone': '+8801400000001',
              'area_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
              'identifiers': [{'id': 'b6dba0f8-a837-44b9-b193-9dfd10de6be2',
                               'system': 'system_id',
                               'value': 'MWP-ADEPYNG8',
                               'verified': True}],
              'fhir_id': None,
              'fhir_version': None,
              'version': 1,
              'created_at': '2026-11-24T12:41:36.596113+06:00',
              'updated_at': '2026-11-24T12:41:36.597730+06:00'}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: patient list create',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        request=PatientCreateSerializer,
        responses={201: PatientSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'system_id': 'MWP-ADEPYNG8',
 'has_account': True,
 'given_name': 'Rina',
 'family_name': 'Mollah',
 'name_bn': 'রিনা মোল্লা',
 'birth_date': '1996-07-23',
 'estimated_age': None,
 'sex': 'female',
 'phone': '+8801400000001',
 'area_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
 'identifiers': [{'id': 'b6dba0f8-a837-44b9-b193-9dfd10de6be2',
                  'system': 'system_id',
                  'value': 'MWP-ADEPYNG8',
                  'verified': True}],
 'fhir_id': None,
 'fhir_version': None,
 'version': 1,
 'created_at': '2026-11-24T12:41:36.596113+06:00',
 'updated_at': '2026-11-24T12:41:36.597730+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'given_name': 'given name',
 'family_name': 'family name',
 'name_bn': 'name bn',
 'birth_date': '2026-12-21',
 'estimated_age': 1,
 'sex': 'male',
 'phone': '+8801700000001',
 'area_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'identifiers': []}, request_only=True),
        ],
    ),
)(PatientListCreateView)

extend_schema_view(
    get=extend_schema(
        summary='Patient detail',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: PatientSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'system_id': 'MWP-ADEPYNG8',
 'has_account': True,
 'given_name': 'Rina',
 'family_name': 'Mollah',
 'name_bn': 'রিনা মোল্লা',
 'birth_date': '1996-07-23',
 'estimated_age': None,
 'sex': 'female',
 'phone': '+8801400000001',
 'area_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
 'identifiers': [{'id': 'b6dba0f8-a837-44b9-b193-9dfd10de6be2',
                  'system': 'system_id',
                  'value': 'MWP-ADEPYNG8',
                  'verified': True}],
 'fhir_id': None,
 'fhir_version': None,
 'version': 1,
 'created_at': '2026-11-24T12:41:36.596113+06:00',
 'updated_at': '2026-11-24T12:41:36.597730+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(PatientDetailView)

extend_schema_view(
    get=extend_schema(
        summary='Patient duplicate candidates',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: DuplicateCandidateSerializer(many=True), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(PatientDuplicateCandidatesView)

extend_schema_view(
    post=extend_schema(
        summary='Resolve duplicate candidate',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ResolveDuplicateSerializer,
        responses={200: DuplicateCandidateSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'status': 'same_person', 'notes': 'notes'}, request_only=True),
        ],
    ),
)(ResolveDuplicateCandidateView)
