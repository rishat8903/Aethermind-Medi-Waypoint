"""OpenAPI docs for the hand-written APIViews in apps.emergency_dept.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.emergency_dept.serializers import EDVisitActionSerializer
from apps.emergency_dept.serializers import EDVisitCreateSerializer
from apps.emergency_dept.serializers import EDVisitSerializer
from apps.emergency_dept.views import (EDVisitActionView, EDVisitDetailView, EDVisitListCreateView,)

extend_schema_view(
    get=extend_schema(
        summary='Get: e d visit list create',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='EDVisitListCreateGetResponse', fields={
        'results': EDVisitSerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('state', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [], 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: e d visit list create',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        request=EDVisitCreateSerializer,
        responses={201: EDVisitSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'patient_name': 'patient name',
 'patient_name_bn': 'patient name bn',
 'patient_phone': '+8801700000001',
 'patient_sex': 'male',
 'chief_complaint': 'chief complaint',
 'arrival_mode': 'AMBULANCE',
 'vitals': {},
 'notes': 'notes'}, request_only=True),
        ],
    ),
)(EDVisitListCreateView)

extend_schema_view(
    get=extend_schema(
        summary='E d visit detail',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: EDVisitSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'e7f1be27-1131-4d1d-874d-cb36116a4297',
 'facility_id': '98b6665a-a833-44be-909f-5459cfa5ad9e',
 'facility_name': 'Sylhet MAG Osmani Medical College Hospital',
 'facility_name_bn': 'সিলেট এম.এ.জি. ওসমানী মেডিকেল কলেজ হাসপাতাল',
 'patient_id': '693b6c69-7837-4252-afa8-bef7770babce',
 'patient_name': 'Rafiq Ahmed',
 'patient_name_bn': 'রফিক আহমেদ',
 'patient_phone': '+8801300000896',
 'patient_sex': 'male',
 'encounter_id': None,
 'state': 'ARRIVED',
 'triage_category': None,
 'chief_complaint': 'Sudden weakness on one side',
 'arrival_mode': 'REFERRAL',
 'arrived_at': '2026-11-22T07:49:37.651252+06:00',
 'triaged_at': None,
 'triaged_by_name': None,
 'disposition_at': None,
 'disposition_notes': '',
 'discharge_summary': '',
 'transfer_facility_id': None,
 'transfer_facility_name': None,
 'observations': [],
 'version': 1,
 'allowed_actions': [],
 'created_at': '2026-11-24T12:41:38.343428+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(EDVisitDetailView)

extend_schema_view(
    post=extend_schema(
        summary='E d visit action',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=EDVisitActionSerializer,
        responses={200: EDVisitSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'category': 'category',
 'triage_category': 'triage category',
 'notes': 'notes',
 'summary': 'summary',
 'discharge_summary': 'discharge summary',
 'transfer_facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'vitals': {}}, request_only=True),
        ],
    ),
)(EDVisitActionView)
