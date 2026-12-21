"""OpenAPI docs for the hand-written APIViews in apps.scheduling.admin_views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.scheduling.admin_serializers import AdminDoctorCreateSerializer
from apps.scheduling.admin_serializers import AdminDoctorRoleSerializer
from apps.scheduling.admin_serializers import AdminDoctorUpdateSerializer
from apps.scheduling.admin_serializers import DeskBookSerialSerializer
from apps.scheduling.admin_serializers import SerialRowSerializer
from apps.scheduling.admin_views import (AdminDoctorDetailView, AdminDoctorsView, AdminSerialActionView, AdminSerialsView, ClinicianSerialsView,)

extend_schema_view(
    patch=extend_schema(
        summary='Admin doctor detail',
        description='**Account to use:** doctor (clinician).',
        request=AdminDoctorUpdateSerializer,
        responses={200: AdminDoctorRoleSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '9f76ca2a-1892-4dad-818e-6e69535ba61c',
 'name': 'Dr. Anisur Mollah',
 'name_bn': 'ডা. আনিসুর মোল্লা',
 'registration_number': 'BMDC-SEED-00595',
 'designation': '',
 'qualifications': '',
 'tier': 'specialist',
 'specialty_id': '2b83cbf2-ba53-440d-a62f-951c62b621c1',
 'specialty_name': 'Anesthesiology',
 'specialty_name_bn': 'অ্যানেস্থেসিওলজি',
 'facility_id': 'b1bb4ec6-cb0c-4299-9926-397b240abf17',
 'facility_name': 'Cumilla District Hospital',
 'consultation_fee': None,
 'minutes_per_patient': 10,
 'taking_serials': True,
 'active': True,
 'sessions': [],
 'leave_days': []}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'name': 'Seed Patient 0001',
 'name_bn': 'name bn',
 'designation': 'designation',
 'qualifications': 'qualifications',
 'tier': 'medical_officer',
 'consultation_fee': 1,
 'minutes_per_patient': 1,
 'taking_serials': True,
 'sessions': [{'weekday': 1, 'start_time': 'start time', 'end_time': 'end time', 'max_serials': 1}],
 'leave_dates': []}, request_only=True),
        ],
    ),
)(AdminDoctorDetailView)

extend_schema_view(
    get=extend_schema(
        summary='Get: admin serials',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminSerialsGetResponse', fields={
        'results': SerialRowSerializer(many=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('date', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('doctor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('status', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: admin serials',
        description='**Account to use:** admin (checked against the seed accounts).',
        request=DeskBookSerialSerializer,
        responses={201: SerialRowSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'role_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'day': '2026-12-21',
 'contact_name': 'contact name',
 'contact_phone': '+8801700000001'}, request_only=True),
        ],
    ),
)(AdminSerialsView)

extend_schema_view(
    post=extend_schema(
        summary='Admin serial action',
        description='**Account to use:** doctor (clinician).',
        request=None,
        responses={200: SerialRowSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(AdminSerialActionView)

extend_schema_view(
    get=extend_schema(
        summary='Clinician serials',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='ClinicianSerialsGetResponse', fields={
        'results': SerialRowSerializer(many=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('date', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(ClinicianSerialsView)

extend_schema_view(
    get=extend_schema(
        summary='Get: admin doctors',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminDoctorsGetResponse', fields={
        'results': AdminDoctorRoleSerializer(many=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '9f76ca2a-1892-4dad-818e-6e69535ba61c',
              'name': 'Dr. Anisur Mollah',
              'name_bn': 'ডা. আনিসুর মোল্লা',
              'registration_number': 'BMDC-SEED-00595',
              'designation': '',
              'qualifications': '',
              'tier': 'specialist',
              'specialty_id': '2b83cbf2-ba53-440d-a62f-951c62b621c1',
              'specialty_name': 'Anesthesiology',
              'specialty_name_bn': 'অ্যানেস্থেসিওলজি',
              'facility_id': 'b1bb4ec6-cb0c-4299-9926-397b240abf17',
              'facility_name': 'Cumilla District Hospital',
              'consultation_fee': None,
              'minutes_per_patient': 10,
              'taking_serials': True,
              'active': True,
              'sessions': [],
              'leave_days': []}]}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Create: admin doctors',
        description='**Account to use:** admin (checked against the seed accounts).',
        request=AdminDoctorCreateSerializer,
        responses={201: AdminDoctorRoleSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '9f76ca2a-1892-4dad-818e-6e69535ba61c',
 'name': 'Dr. Anisur Mollah',
 'name_bn': 'ডা. আনিসুর মোল্লা',
 'registration_number': 'BMDC-SEED-00595',
 'designation': '',
 'qualifications': '',
 'tier': 'specialist',
 'specialty_id': '2b83cbf2-ba53-440d-a62f-951c62b621c1',
 'specialty_name': 'Anesthesiology',
 'specialty_name_bn': 'অ্যানেস্থেসিওলজি',
 'facility_id': 'b1bb4ec6-cb0c-4299-9926-397b240abf17',
 'facility_name': 'Cumilla District Hospital',
 'consultation_fee': None,
 'minutes_per_patient': 10,
 'taking_serials': True,
 'active': True,
 'sessions': [],
 'leave_days': []}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'name': 'Seed Patient 0001',
 'name_bn': 'name bn',
 'registration_number': 'registration number',
 'designation': 'designation',
 'qualifications': 'qualifications',
 'tier': 'medical_officer',
 'specialty_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'consultation_fee': 1,
 'minutes_per_patient': 1,
 'taking_serials': True,
 'sessions': [{'weekday': 1, 'start_time': 'start time', 'end_time': 'end time', 'max_serials': 1}]}, request_only=True),
        ],
    ),
)(AdminDoctorsView)
