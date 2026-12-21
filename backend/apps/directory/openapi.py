"""OpenAPI docs for the hand-written APIViews in apps.directory.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.directory.serializers import AreaSerializer
from apps.directory.serializers import FacilityDirectorySerializer
from apps.directory.serializers import PractitionerDirectorySerializer
from apps.directory.serializers import SpecialtySerializer
from apps.directory.views import (AreaListView, FacilityDiscoveryView, PractitionerDiscoveryView, SpecialtyListView,)

extend_schema_view(
    get=extend_schema(
        summary='AreaListView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: AreaSerializer(many=True), **errors(400)},
        parameters=[OpenApiParameter('level', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('parent', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value=[{'id': '59976611-ae7f-440a-b3ec-6210727b4098',
  'level': 'district',
  'parent_id': 'dbd0bd14-1127-4056-9091-43ee50e8a30e',
  'name_en': 'Bagerhat District',
  'name_bn': 'বাগেরহাট জেলা',
  'code': 'BD-BAGERHAT-DIST'}], response_only=True, status_codes=['200']),
        ],
    ),
)(AreaListView)

extend_schema_view(
    get=extend_schema(
        summary='SpecialtyListView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: SpecialtySerializer(many=True), **errors()},
        examples=[
            OpenApiExample('Response 200', value=[{'id': '2b83cbf2-ba53-440d-a62f-951c62b621c1',
  'code': 'anesthesiology',
  'name_en': 'Anesthesiology',
  'name_bn': 'অ্যানেস্থেসিওলজি'}], response_only=True, status_codes=['200']),
        ],
    ),
)(SpecialtyListView)

extend_schema_view(
    get=extend_schema(
        summary='FacilityDiscoveryView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='FacilityDiscoveryGetPage', fields={
        'results': FacilityDirectorySerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400)},
        parameters=[OpenApiParameter('area', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('service', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '98b6665a-a833-44be-909f-5459cfa5ad9e',
              'name': 'Sylhet MAG Osmani Medical College Hospital',
              'name_bn': 'সিলেট এম.এ.জি. ওসমানী মেডিকেল কলেজ হাসপাতাল',
              'type': 'medical_college_hospital',
              'area_name': 'Sylhet District',
              'area_name_bn': 'সিলেট জেলা',
              'address': 'Medical College Road, Sylhet',
              'phone': '+8801300600063',
              'services': [{'id': 'd6109d7a-cedf-4aac-8322-4410ecc528ec',
                            'code': 'emergency',
                            'name': '24/7 Emergency Care',
                            'name_bn': '২৪ ঘণ্টা জরুরি সেবা'}],
              'latest_capacity': {'id': '7e67cab3-be89-415f-9284-d5efc9803bce',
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
                                  'is_stale': True}}],
 'next_cursor': 'cD0yMDI2LTExLTI0KzA2JTNBNDElM0EzMi4zMjAxNzglMkIwMCUzQTAw'}, response_only=True, status_codes=['200']),
        ],
    ),
)(FacilityDiscoveryView)

extend_schema_view(
    get=extend_schema(
        summary='PractitionerDiscoveryView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='PractitionerDiscoveryGetPage', fields={
        'results': PractitionerDirectorySerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400)},
        parameters=[OpenApiParameter('area', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('facility', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('specialty', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': 'b2d2c57f-b9c3-4244-a545-464f117ede7d',
              'registration_number': 'BMDC-SEED-00713',
              'name': 'Dr. Asif Khatun',
              'name_bn': 'ডা. আসিফ খাতুন',
              'designation': '',
              'qualifications': '',
              'tier': 'specialist',
              'specialties': [{'id': 'acd5af36-7641-4e2f-83e6-dfc3a36fcc40',
                               'code': 'radiology',
                               'name_en': 'Radiology',
                               'name_bn': 'রেডিওলজি'}],
              'facilities': [{'id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
                              'name': 'Barguna District Hospital',
                              'name_bn': 'বরগুনা জেলা হাসপাতাল',
                              'type': 'district_hospital',
                              'area_name': 'Barguna District, Barishal Division',
                              'area_name_bn': 'বরগুনা জেলা, বরিশাল বিভাগ'}],
              'proximity': {'tier': 1,
                            'match': 'same_district',
                            'label_en': 'Same District',
                            'label_bn': 'একই জেলা'}}],
 'next_cursor': 'offset:20'}, response_only=True, status_codes=['200']),
        ],
    ),
)(PractitionerDiscoveryView)
