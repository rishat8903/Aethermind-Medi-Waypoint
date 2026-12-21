"""OpenAPI docs for the hand-written APIViews in apps.accounts.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.accounts.serializers import ActiveFacilitySerializer
from apps.accounts.serializers import LoginSerializer
from apps.accounts.serializers import MfaVerifySerializer
from apps.accounts.serializers import ProfileUpdateSerializer
from apps.accounts.serializers import RegisterSerializer
from apps.accounts.serializers import UserMeSerializer
from apps.accounts.views import (ActiveFacilityView, AdminLoginView, LoginView, LogoutView, MeView, MfaVerifyView, ProfileView, RegisterView,)

extend_schema_view(
    get=extend_schema(
        summary='MeView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: UserMeSerializer, **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'id': '882f33f5-af98-4b04-933b-88f0d6f27aa3',
 'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'patient_area': {'id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                  'level': 'district',
                  'name_en': 'Barguna District',
                  'name_bn': 'বরগুনা জেলা',
                  'division_id': 'a1f686d6-dfb5-4013-9a2c-2121636264df',
                  'district_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                  'upazila_id': None,
                  'label_en': 'Barguna District, Barishal Division',
                  'label_bn': 'বরগুনা জেলা, বরিশাল বিভাগ'},
 'practitioner_id': None,
 'email': 'patient0001@seed.medi-waypoint.test',
 'phone': '+8801400000001',
 'display_name': 'Rina Mollah',
 'preferred_language': 'bn',
 'roles': ['patient'],
 'active_facility': None,
 'permissions': [],
 'is_platform_admin': False,
 'memberships': []}, response_only=True, status_codes=['200']),
        ],
    ),
)(MeView)

extend_schema_view(
    get=extend_schema(
        summary='Self-service profile view/update for patients (demographics & location) and clinicians (bio & specialties).',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='ProfileGetResponse', fields={
        'user': inline_serializer(name='ProfileGetResponseUser', fields={
        'id': serializers.UUIDField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'display_name': serializers.CharField(),
        'preferred_language': serializers.CharField(),
        'roles': serializers.ListField(child=serializers.CharField()),
    }),
        'patient': inline_serializer(name='ProfileGetResponsePatient', fields={
        'id': serializers.UUIDField(),
        'given_name': serializers.CharField(),
        'family_name': serializers.CharField(),
        'name_bn': serializers.CharField(),
        'phone': serializers.CharField(),
        'sex': serializers.CharField(),
        'birth_date': serializers.DateField(),
        'estimated_age': serializers.JSONField(allow_null=True),
        'area': inline_serializer(name='ProfileGetResponsePatientArea', fields={
        'id': serializers.UUIDField(),
        'level': serializers.CharField(),
        'name_en': serializers.CharField(),
        'name_bn': serializers.CharField(),
        'division_id': serializers.UUIDField(),
        'district_id': serializers.UUIDField(),
        'upazila_id': serializers.JSONField(allow_null=True),
        'label_en': serializers.CharField(),
        'label_bn': serializers.CharField(),
    }),
    }),
        'practitioner': serializers.JSONField(allow_null=True),
    }), **errors(401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'user': {'id': '882f33f5-af98-4b04-933b-88f0d6f27aa3',
          'email': 'patient0001@seed.medi-waypoint.test',
          'username': None,
          'phone': '+8801400000001',
          'display_name': 'Rina Mollah',
          'preferred_language': 'bn',
          'roles': ['patient']},
 'patient': {'id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
             'given_name': 'Rina',
             'family_name': 'Mollah',
             'name_bn': 'রিনা মোল্লা',
             'phone': '+8801400000001',
             'sex': 'female',
             'birth_date': '1996-07-23',
             'estimated_age': None,
             'area': {'id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                      'level': 'district',
                      'name_en': 'Barguna District',
                      'name_bn': 'বরগুনা জেলা',
                      'division_id': 'a1f686d6-dfb5-4013-9a2c-2121636264df',
                      'district_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                      'upazila_id': None,
                      'label_en': 'Barguna District, Barishal Division',
                      'label_bn': 'বরগুনা জেলা, বরিশাল বিভাগ'}},
 'practitioner': None}, response_only=True, status_codes=['200']),
        ],
    ),
    patch=extend_schema(
        summary='Self-service profile view/update for patients (demographics & location) and clinicians (bio & specialties).',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.\n\nReturns the same profile shape as GET /api/v1/auth/profile.',
        request=ProfileUpdateSerializer,
        responses={200: inline_serializer(name='ProfilePatchResponse', fields={
        'user': inline_serializer(name='ProfilePatchResponseUser', fields={
        'id': serializers.UUIDField(),
        'email': serializers.CharField(),
        'username': serializers.JSONField(allow_null=True),
        'phone': serializers.CharField(),
        'display_name': serializers.CharField(),
        'preferred_language': serializers.CharField(),
        'roles': serializers.ListField(child=serializers.CharField()),
    }),
        'patient': inline_serializer(name='ProfilePatchResponsePatient', fields={
        'id': serializers.UUIDField(),
        'given_name': serializers.CharField(),
        'family_name': serializers.CharField(),
        'name_bn': serializers.CharField(),
        'phone': serializers.CharField(),
        'sex': serializers.CharField(),
        'birth_date': serializers.DateField(),
        'estimated_age': serializers.JSONField(allow_null=True),
        'area': inline_serializer(name='ProfilePatchResponsePatientArea', fields={
        'id': serializers.UUIDField(),
        'level': serializers.CharField(),
        'name_en': serializers.CharField(),
        'name_bn': serializers.CharField(),
        'division_id': serializers.UUIDField(),
        'district_id': serializers.UUIDField(),
        'upazila_id': serializers.JSONField(allow_null=True),
        'label_en': serializers.CharField(),
        'label_bn': serializers.CharField(),
    }),
    }),
        'practitioner': serializers.JSONField(allow_null=True),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'user': {'id': '882f33f5-af98-4b04-933b-88f0d6f27aa3',
          'email': 'patient0001@seed.medi-waypoint.test',
          'username': None,
          'phone': '+8801400000001',
          'display_name': 'Rina Mollah',
          'preferred_language': 'bn',
          'roles': ['patient']},
 'patient': {'id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
             'given_name': 'Rina',
             'family_name': 'Mollah',
             'name_bn': 'রিনা মোল্লা',
             'phone': '+8801400000001',
             'sex': 'female',
             'birth_date': '1996-07-23',
             'estimated_age': None,
             'area': {'id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                      'level': 'district',
                      'name_en': 'Barguna District',
                      'name_bn': 'বরগুনা জেলা',
                      'division_id': 'a1f686d6-dfb5-4013-9a2c-2121636264df',
                      'district_id': '519f25f7-067e-4abf-aea3-5d73c62d8198',
                      'upazila_id': None,
                      'label_en': 'Barguna District, Barishal Division',
                      'label_bn': 'বরগুনা জেলা, বরিশাল বিভাগ'}},
 'practitioner': None}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'preferred_language': 'bn',
 'given_name': 'given name',
 'family_name': 'family name',
 'name_bn': 'name bn',
 'phone': '+8801700000001',
 'sex': 'male',
 'birth_date': '2026-12-21',
 'estimated_age': 1,
 'area_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'practitioner name',
 'practitioner_name_bn': 'practitioner name bn',
 'designation': 'designation',
 'qualifications': 'qualifications',
 'tier': 'medical_officer',
 'specialty_codes': []}, request_only=True),
        ],
    ),
)(ProfileView)

extend_schema_view(
    post=extend_schema(
        summary='LoginView',
        description='**Account to use:** none, this endpoint is public.',
        request=LoginSerializer,
        responses={200: inline_serializer(name='LoginPostResponse', fields={
        'message': serializers.CharField(),
        'user_id': serializers.UUIDField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 200', value={'message': 'Login successful.', 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'username': 'username',
 'email': 'patient0001@seed.medi-waypoint.test',
 'phone': '+8801700000001',
 'password': 'password'}, request_only=True),
        ],
    ),
)(LoginView)

extend_schema_view(
    post=extend_schema(
        summary='ActiveFacilityView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ActiveFacilitySerializer,
        responses={200: inline_serializer(name='ActiveFacilityPostResponse', fields={
        'message': serializers.CharField(),
        'active_facility_id': serializers.JSONField(),
    }), **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 200', value={'message': 'Active facility updated.', 'active_facility_id': None}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, request_only=True),
        ],
    ),
)(ActiveFacilityView)

extend_schema_view(
    post=extend_schema(
        summary='Separate admin entrance (MASTERPLAN D-17). Not linked from the UI; MFA is mandatory.',
        description='**Account to use:** none, this endpoint is public.',
        request=LoginSerializer,
        responses={200: inline_serializer(name='AdminLoginPostResponse', fields={
        'message': serializers.CharField(),
        'user_id': serializers.UUIDField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 200', value={'message': 'Login successful.', 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'username': 'username',
 'email': 'patient0001@seed.medi-waypoint.test',
 'phone': '+8801700000001',
 'password': 'password'}, request_only=True),
        ],
    ),
)(AdminLoginView)

extend_schema_view(
    post=extend_schema(
        summary='MfaVerifyView',
        description='**Account to use:** none, this endpoint is public.',
        request=MfaVerifySerializer,
        responses={200: inline_serializer(name='MfaVerifyPostResponse', fields={
        'message': serializers.CharField(),
        'user_id': serializers.UUIDField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 200', value={'message': 'MFA verification successful.', 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'code': 'code'}, request_only=True),
        ],
    ),
)(MfaVerifyView)

extend_schema_view(
    post=extend_schema(
        summary='Patient self-registration with email or username and a password.',
        description='**Account to use:** none, this endpoint is public.',
        request=RegisterSerializer,
        responses={201: inline_serializer(name='RegisterPostResponse', fields={
        'message': serializers.CharField(),
        'user_id': serializers.UUIDField(),
    }), **errors(400)},
        examples=[
            OpenApiExample('Response 201', value={'message': 'Account created.', 'user_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'email': 'patient0001@seed.medi-waypoint.test',
 'username': 'username',
 'display_name': 'Seed Patient 0001',
 'password': 'password'}, request_only=True),
        ],
    ),
)(RegisterView)

extend_schema_view(
    post=extend_schema(
        summary='LogoutView',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: inline_serializer(name='LogoutPostResponse', fields={
        'message': serializers.CharField(),
    }), **errors()},
        examples=[
            OpenApiExample('Response 200', value={'message': 'Logged out successfully.'}, response_only=True, status_codes=['200']),
        ],
    ),
)(LogoutView)
