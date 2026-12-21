"""OpenAPI docs for the hand-written APIViews in apps.organizations.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.accounts.serializers import StaffCreateSerializer
from apps.accounts.serializers import StaffUpdateSerializer
from apps.directory.serializers import CapacityReportSerializer
from apps.directory.serializers import FacilityDirectorySerializer
from apps.directory.serializers import PractitionerDirectorySerializer
from apps.organizations.serializers import AccessRequestCreateSerializer
from apps.organizations.serializers import AccessRequestRejectSerializer
from apps.organizations.serializers import AccessRequestSerializer
from apps.organizations.views import (AccessRequestCreateView, AdminAccessRequestApproveView, AdminAccessRequestListView, AdminAccessRequestRejectView, AdminCapacityReportsView, AdminFacilitiesView, AdminPermissionsView, AdminPractitionersView, AdminSchedulesView, AdminStaffActionView, AdminStaffDetailView, AdminStaffView, DeviceEnrollView, DeviceRevokeView, FhirIntegrationBoundaryView,)

extend_schema_view(
    get=extend_schema(
        summary='AdminCapacityReportsView',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminCapacityReportsGetResponse', fields={
        'results': CapacityReportSerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '7e67cab3-be89-415f-9284-d5efc9803bce',
              'facility_id': '98b6665a-a833-44be-909f-5459cfa5ad9e',
              'facility_name': 'Sylhet MAG Osmani Medical College Hospital',
              'facility_name_bn': 'সিলেট এম.এ.জি. ওসমানী মেডিকেল কলেজ হাসপাতাল',
              'service_code': 'outpatient',
              'service_name': 'Outpatient Clinic',
              'reported_value': {'opd_wait_minutes': 15,
                                 'general_beds_total': 190,
                                 'general_beds_available': 18},
              'reported_at': '2026-11-24T12:41:33.483006+06:00',
              'source': 'seed',
              'is_stale': True}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminCapacityReportsView)

extend_schema_view(
    get=extend_schema(
        summary='The permission catalogue (MASTERPLAN D-16).',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminPermissionsGetResponse', fields={
        'results': serializers.ListField(child=inline_serializer(name='AdminPermissionsGetResultsItem', fields={
        'code': serializers.CharField(),
        'description': serializers.CharField(),
    })),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'code': 'schedule.manage',
              'description': "Decide appointment requests and manage the facility's schedule"}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminPermissionsView)

extend_schema_view(
    get=extend_schema(
        summary='AdminStaffView',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminStaffGetResponse', fields={
        'results': serializers.ListField(child=inline_serializer(name='AdminStaffGetResultsItem', fields={
        'id': serializers.UUIDField(),
        'user_id': serializers.UUIDField(),
        'name': serializers.CharField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'facility_name': serializers.CharField(),
        'role': serializers.CharField(),
        'permissions': serializers.ListField(child=serializers.CharField()),
        'active': serializers.BooleanField(),
        'active_from': serializers.DateTimeField(),
        'active_to': serializers.JSONField(allow_null=True),
        'mfa_enabled': serializers.BooleanField(),
    })),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '423b0eba-0284-45b1-abc4-ab932388fc15',
              'user_id': '9780e61e-571d-4c8b-946e-d895e8247e24',
              'name': 'Babul Akter',
              'email': 'staff0538@seed.medi-waypoint.test',
              'username': None,
              'phone': '+8801402000538',
              'facility_id': '86b4b482-d4d1-4ab7-a165-7a3ecdd0342f',
              'facility_name': 'Bagerhat District Hospital',
              'role': 'facility_staff',
              'permissions': ['emergency.create'],
              'active': True,
              'active_from': '2026-11-24T06:41:36.491225+00:00',
              'active_to': None,
              'mfa_enabled': False}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='AdminStaffView',
        description='**Account to use:** admin (checked against the seed accounts).\n\nHand-written example (not captured from a live call). One-time secrets (temporary_password, totp_uri) are returned here only.',
        request=StaffCreateSerializer,
        responses={201: inline_serializer(name='AdminStaffPostResponse', fields={
        'id': serializers.UUIDField(),
        'user_id': serializers.UUIDField(),
        'name': serializers.CharField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'facility_name': serializers.CharField(),
        'role': serializers.CharField(),
        'permissions': serializers.ListField(child=serializers.CharField()),
        'active': serializers.BooleanField(),
        'active_from': serializers.DateTimeField(),
        'active_to': serializers.JSONField(allow_null=True),
        'mfa_enabled': serializers.BooleanField(),
        'temporary_password': serializers.CharField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'name': 'Seed Staff 0001',
 'email': 'staff0001@seed.medi-waypoint.test',
 'username': None,
 'phone': '+8801500000001',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'Barguna District Hospital',
 'role': 'facility_staff',
 'permissions': ['patients.view'],
 'active': True,
 'active_from': '2026-12-21T10:30:00+06:00',
 'active_to': None,
 'mfa_enabled': False,
 'temporary_password': 'returned-once'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'email': 'patient0001@seed.medi-waypoint.test',
 'username': 'username',
 'phone': '+8801700000001',
 'display_name': 'Seed Patient 0001',
 'role': 'role',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'permissions': [],
 'registration_number': 'registration number',
 'specialty_code': 'specialty code'}, request_only=True),
        ],
    ),
)(AdminStaffView)

extend_schema_view(
    patch=extend_schema(
        summary='AdminStaffDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nHand-written example (not captured from a live call).',
        request=StaffUpdateSerializer,
        responses={200: inline_serializer(name='AdminStaffDetailPatchResponse', fields={
        'id': serializers.UUIDField(),
        'user_id': serializers.UUIDField(),
        'name': serializers.CharField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'facility_name': serializers.CharField(),
        'role': serializers.CharField(),
        'permissions': serializers.ListField(child=serializers.CharField()),
        'active': serializers.BooleanField(),
        'active_from': serializers.DateTimeField(),
        'active_to': serializers.JSONField(allow_null=True),
        'mfa_enabled': serializers.BooleanField(),
    }), **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'name': 'Seed Staff 0001',
 'email': 'staff0001@seed.medi-waypoint.test',
 'username': None,
 'phone': '+8801500000001',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'Barguna District Hospital',
 'role': 'facility_staff',
 'permissions': ['patients.view'],
 'active': True,
 'active_from': '2026-12-21T10:30:00+06:00',
 'active_to': None,
 'mfa_enabled': False}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'role': 'role', 'permissions': []}, request_only=True),
        ],
    ),
)(AdminStaffDetailView)

extend_schema_view(
    post=extend_schema(
        summary='deactivate, reactivate, reset-password, reset-mfa, revoke-sessions.',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nHand-written example (not captured from a live call). `action` is one of deactivate, reactivate (both return the staff row shown), reset-password ({"temporary_password": ...}), reset-mfa ({"totp_uri": ...}) or revoke-sessions ({"revoked": <count>}).',
        request=None,
        responses={200: inline_serializer(name='AdminStaffActionPostResponse', fields={
        'id': serializers.UUIDField(),
        'user_id': serializers.UUIDField(),
        'name': serializers.CharField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'facility_name': serializers.CharField(),
        'role': serializers.CharField(),
        'permissions': serializers.ListField(child=serializers.CharField()),
        'active': serializers.BooleanField(),
        'active_from': serializers.DateTimeField(),
        'active_to': serializers.JSONField(allow_null=True),
        'mfa_enabled': serializers.BooleanField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'name': 'Seed Staff 0001',
 'email': 'staff0001@seed.medi-waypoint.test',
 'username': None,
 'phone': '+8801500000001',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'Barguna District Hospital',
 'role': 'facility_staff',
 'permissions': ['patients.view'],
 'active': True,
 'active_from': '2026-12-21T10:30:00+06:00',
 'active_to': None,
 'mfa_enabled': False}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminStaffActionView)

extend_schema_view(
    get=extend_schema(
        summary='Controlled FHIR boundary for approved external systems (MASTERPLAN §6.3, DEPLOYMENT §2).',
        description='**Account to use:** admin (platform or facility admin).',
        responses={200: inline_serializer(name='FhirIntegrationBoundaryGetResponse', fields={
        'resourceType': serializers.CharField(),
        'path': serializers.JSONField(),
        'status': serializers.CharField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'resourceType': 'OperationOutcome', 'path': None, 'status': 'controlled_boundary'}, response_only=True, status_codes=['200']),
        ],
    ),
)(FhirIntegrationBoundaryView)

extend_schema_view(
    post=extend_schema(
        summary='Public access request submission (MASTERPLAN D-19, Q-16).',
        description='**Account to use:** none, this endpoint is public.',
        request=AccessRequestCreateSerializer,
        responses={201: inline_serializer(name='AccessRequestCreatePostResponse', fields={
        'reference': serializers.UUIDField(),
        'status': serializers.JSONField(),
        'message': serializers.CharField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 201', value={'reference': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'status': None,
 'message': 'Access request submitted successfully.'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'name': 'Seed Patient 0001',
 'bmdc_registration_number': 'bmdc registration number',
 'contact': 'contact',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'chamber_name': 'chamber name',
 'chamber_name_bn': 'chamber name bn'}, request_only=True),
        ],
    ),
)(AccessRequestCreateView)

extend_schema_view(
    get=extend_schema(
        summary='List access requests for platform or facility admin (MASTERPLAN D-19).',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminAccessRequestListGetResponse', fields={
        'results': AccessRequestSerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('status', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [], 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminAccessRequestListView)

extend_schema_view(
    post=extend_schema(
        summary='Approve clinician or private chamber access request (MASTERPLAN D-19).',
        description='**Account to use:** admin (platform or facility admin).',
        request=None,
        responses={200: inline_serializer(name='AdminAccessRequestApprovePostResponse', fields={
        'status': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'reference': serializers.UUIDField(),
        'details': serializers.JSONField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'status': 'APPROVED',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'reference': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'details': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminAccessRequestApproveView)

extend_schema_view(
    post=extend_schema(
        summary='Decline an access request with reason (MASTERPLAN D-19).',
        description='**Account to use:** admin (platform or facility admin).',
        request=AccessRequestRejectSerializer,
        responses={200: inline_serializer(name='AdminAccessRequestRejectPostResponse', fields={
        'status': serializers.CharField(),
        'reference': serializers.UUIDField(),
        'reason': serializers.JSONField(),
    }), **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'status': 'REJECTED', 'reference': '3fa85f64-5717-4562-b3fc-2c963f66afa6', 'reason': None}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reason': 'reason'}, request_only=True),
        ],
    ),
)(AdminAccessRequestRejectView)

extend_schema_view(
    post=extend_schema(
        summary='Enroll a facility device for offline emergency mode (MASTERPLAN §6.3, gated behind Q-09 FEATURE_OFFLINE_EMERGENCY).',
        description='**Account to use:** admin (platform or facility admin).',
        request=None,
        responses={201: inline_serializer(name='DeviceEnrollPostResponse', fields={
        'device_id': serializers.CharField(),
        'enrolled_at': serializers.DateTimeField(),
        'status': serializers.CharField(),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'device_id': None, 'enrolled_at': '2026-12-21T10:30:00+06:00', 'status': 'active'}, response_only=True, status_codes=['201']),
        ],
    ),
)(DeviceEnrollView)

extend_schema_view(
    post=extend_schema(
        summary='Revoke an enrolled offline device (MASTERPLAN §6.3, Q-09).',
        description='**Account to use:** admin (platform or facility admin).',
        request=None,
        responses={200: inline_serializer(name='DeviceRevokePostResponse', fields={
        'device_id': serializers.UUIDField(),
        'revoked_at': serializers.DateTimeField(),
        'status': serializers.CharField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'device_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'revoked_at': '2026-12-21T10:30:00+06:00',
 'status': 'revoked'}, response_only=True, status_codes=['200']),
        ],
    ),
)(DeviceRevokeView)

extend_schema_view(
    get=extend_schema(
        summary='AdminFacilitiesView',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminFacilitiesGetResponse', fields={
        'results': FacilityDirectorySerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '86b4b482-d4d1-4ab7-a165-7a3ecdd0342f',
              'name': 'Bagerhat District Hospital',
              'name_bn': 'বাগেরহাট জেলা হাসপাতাল',
              'type': 'district_hospital',
              'area_name': 'Bagerhat District',
              'area_name_bn': 'বাগেরহাট জেলা',
              'address': 'Hospital Road, Bagerhat Sadar, Bagerhat',
              'phone': '+8801500500030',
              'services': [{'id': 'a353314f-e7d4-4a37-9f83-9662f1d9a045',
                            'code': 'emergency',
                            'name': '24/7 Emergency Care',
                            'name_bn': '২৪ ঘণ্টা জরুরি সেবা'}],
              'latest_capacity': {'id': '7d6a3481-9cac-4cfb-8b64-a6336bb89d10',
                                  'facility_id': '86b4b482-d4d1-4ab7-a165-7a3ecdd0342f',
                                  'facility_name': 'Bagerhat District Hospital',
                                  'facility_name_bn': 'বাগেরহাট জেলা হাসপাতাল',
                                  'service_code': 'outpatient',
                                  'service_name': 'Outpatient Clinic',
                                  'reported_value': {'opd_wait_minutes': 14,
                                                     'general_beds_total': 70,
                                                     'general_beds_available': 16},
                                  'reported_at': '2026-11-24T12:41:32.885825+06:00',
                                  'source': 'seed',
                                  'is_stale': True}}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminFacilitiesView)

extend_schema_view(
    get=extend_schema(
        summary='AdminPractitionersView',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminPractitionersGetResponse', fields={
        'results': PractitionerDirectorySerializer(many=True),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '7b7467c1-1537-4559-bd5f-a35828d38254',
              'registration_number': 'BMDC-A-45892',
              'name': 'Dr. Anisur Rahman',
              'name_bn': 'ডাঃ আনিসুর রহমান',
              'designation': '',
              'qualifications': '',
              'tier': 'specialist',
              'specialties': [{'id': 'ba3232b0-9720-4535-9950-e0410d561260',
                               'code': 'general_medicine',
                               'name_en': 'General Medicine',
                               'name_bn': 'সাধারণ মেডিসিন'}],
              'facilities': [{'id': '5de8175e-196d-4d3b-a184-6a336482d4fe',
                              'name': 'Savar Upazila Health Complex',
                              'name_bn': 'সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স',
                              'type': 'upazila_health_complex',
                              'area_name': 'Savar, Dhaka District, Dhaka Division',
                              'area_name_bn': 'সাভার, ঢাকা জেলা, ঢাকা বিভাগ'}],
              'proximity': None}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminPractitionersView)

extend_schema_view(
    get=extend_schema(
        summary='AdminSchedulesView',
        description='**Account to use:** admin (checked against the seed accounts).',
        responses={200: inline_serializer(name='AdminSchedulesGetResponse', fields={
        'results': serializers.ListField(child=inline_serializer(name='AdminSchedulesGetResultsItem', fields={
        'id': serializers.UUIDField(),
        'practitioner_id': serializers.UUIDField(),
        'practitioner_name': serializers.CharField(),
        'specialty': serializers.CharField(),
        'facility_id': serializers.UUIDField(),
        'facility_name': serializers.CharField(),
        'slots_count': serializers.IntegerField(),
        'recurrence_rules': serializers.DictField(),
    })),
        'next_cursor': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': 'dd74ff54-d727-44d6-9546-3a5d98f117a0',
              'practitioner_id': '7b7467c1-1537-4559-bd5f-a35828d38254',
              'practitioner_name': 'Dr. Anisur Rahman',
              'specialty': 'General Medicine',
              'facility_id': '5de8175e-196d-4d3b-a184-6a336482d4fe',
              'facility_name': 'Savar Upazila Health Complex',
              'slots_count': 12,
              'recurrence_rules': {}}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(AdminSchedulesView)
