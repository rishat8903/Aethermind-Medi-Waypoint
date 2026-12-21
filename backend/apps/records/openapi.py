"""OpenAPI docs for the hand-written APIViews in apps.records.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.documents.serializers import DocumentSerializer
from apps.records.serializers import ClinicalObservationSerializer
from apps.records.serializers import ClinicalOrderCreateSerializer
from apps.records.serializers import ClinicalOrderSerializer
from apps.records.serializers import EncounterCreateSerializer
from apps.records.serializers import EncounterSerializer
from apps.records.serializers import ObservationCreateSerializer
from apps.records.views import (EncounterDetailView, EncounterObservationCreateView, EncounterOrderListCreateView, PatientChartView, PatientEncounterListCreateView,)

extend_schema_view(
    get=extend_schema(
        summary='EncounterDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: EncounterSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'c4d37376-2fbb-4015-98af-c09849bef883',
 'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'facility_id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
 'facility_name': 'Barguna District Hospital',
 'practitioner_name': 'Dr. Rezaul Hossain',
 'period_start': '2026-03-30T08:41:36.886994+06:00',
 'period_end': '2026-03-30T09:11:36.886994+06:00',
 'encounter_type': 'outpatient',
 'reason': 'Fever for three days',
 'observations': [{'id': '8b72ceef-9c21-4e74-8cf7-b9cd3a442c93',
                   'code': '29463-7',
                   'display_name': 'Body weight',
                   'value_string': '',
                   'value_numeric': 73.9,
                   'unit': 'kg',
                   'observed_date': '2026-03-30T08:41:36.886994+06:00',
                   'fhir_id': None}],
 'fhir_id': None,
 'fhir_sync_status': 'NOT_REQUIRED',
 'created_at': '2026-11-24T12:41:36.933166+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
    patch=extend_schema(
        summary='EncounterDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=inline_serializer(name='EncounterDetailPatchRequest', fields={
        'reason': serializers.CharField(),
        'period_end': serializers.DateTimeField(),
    }),
        responses={200: EncounterSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': 'c4d37376-2fbb-4015-98af-c09849bef883',
 'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'facility_id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
 'facility_name': 'Barguna District Hospital',
 'practitioner_name': 'Dr. Rezaul Hossain',
 'period_start': '2026-03-30T08:41:36.886994+06:00',
 'period_end': '2026-03-30T09:11:36.886994+06:00',
 'encounter_type': 'outpatient',
 'reason': 'Fever for three days',
 'observations': [{'id': '8b72ceef-9c21-4e74-8cf7-b9cd3a442c93',
                   'code': '29463-7',
                   'display_name': 'Body weight',
                   'value_string': '',
                   'value_numeric': 73.9,
                   'unit': 'kg',
                   'observed_date': '2026-03-30T08:41:36.886994+06:00',
                   'fhir_id': None}],
 'fhir_id': None,
 'fhir_sync_status': 'NOT_REQUIRED',
 'created_at': '2026-11-24T12:41:36.933166+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reason': 'Follow-up for fever', 'period_end': '2026-12-21T10:30:00+06:00'}, request_only=True),
        ],
    ),
)(EncounterDetailView)

extend_schema_view(
    post=extend_schema(
        summary='EncounterObservationCreateView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ObservationCreateSerializer,
        responses={201: ClinicalObservationSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'code': 'code',
 'display_name': 'Seed Patient 0001',
 'value_string': 'value string',
 'value_numeric': 1.0,
 'unit': 'unit',
 'observed_date': '2026-12-21T10:30:00+06:00',
 'fhir_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'code': 'code',
 'display_name': 'Seed Patient 0001',
 'value_string': 'value string',
 'value_numeric': 1.0,
 'unit': 'unit',
 'observed_date': '2026-12-21T10:30:00+06:00'}, request_only=True),
        ],
    ),
)(EncounterObservationCreateView)

extend_schema_view(
    get=extend_schema(
        summary='PatientChartView',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: inline_serializer(name='PatientChartGetResponse', fields={
        'patient_id': serializers.UUIDField(),
        'encounters': EncounterSerializer(many=True),
        'documents': DocumentSerializer(many=True),
        'report_history': inline_serializer(name='PatientChartGetReportHistory', fields={
        'reports_count': serializers.IntegerField(),
        'verified_reports_count': serializers.IntegerField(),
        'concise_summary': serializers.CharField(),
        'positive_or_abnormal': serializers.ListField(child=serializers.JSONField()),
        'negative_or_normal': serializers.ListField(child=serializers.JSONField()),
        'tests_performed': serializers.ListField(child=serializers.JSONField()),
        'rag_references': serializers.ListField(child=serializers.JSONField()),
        'documents': serializers.ListField(child=serializers.JSONField()),
        'disclaimer': serializers.CharField(),
        'updated_at': serializers.DateTimeField(),
    }),
        'active_allergies': serializers.ListField(child=serializers.JSONField()),
        'active_medications': serializers.ListField(child=serializers.JSONField()),
        'active_problems': serializers.ListField(child=inline_serializer(name='PatientChartGetActiveProblemsItem', fields={
        'encounter_id': serializers.UUIDField(),
        'reason': serializers.CharField(),
        'period_start': serializers.DateTimeField(),
    })),
        'triage_sessions': serializers.ListField(child=inline_serializer(name='PatientChartGetTriageSessionsItem', fields={
        'id': serializers.UUIDField(),
        'started_at': serializers.DateTimeField(),
        'ended_at': serializers.DateTimeField(),
        'state': serializers.CharField(),
        'mode': serializers.CharField(),
        'triage_level': serializers.CharField(),
        'summary': inline_serializer(name='PatientChartGetTriageSessionsItemSummary', fields={
        'patient_words': serializers.CharField(),
        'structured_fields': inline_serializer(name='PatientChartGetTriageSessionsItemSummaryStructuredFields', fields={
        'report': inline_serializer(name='PatientChartGetTriageSessionsItemSummaryStructuredFieldsReport', fields={
        'health_assessment': inline_serializer(name='PatientChartGetTriageSessionsItemSummaryStructuredFieldsReportHealthAssessment', fields={
        'disclaimer': serializers.CharField(),
        'triage_level': serializers.CharField(),
        'warning_signs': serializers.ListField(child=serializers.CharField()),
        'primary_concern': serializers.CharField(),
        'medical_evidence': serializers.ListField(child=serializers.JSONField()),
        'triage_reasoning': serializers.CharField(),
        'reported_symptoms': serializers.ListField(child=serializers.CharField()),
        'follow_up_guidance': serializers.CharField(),
        'missing_information': serializers.ListField(child=serializers.CharField()),
        'recommended_actions': serializers.ListField(child=serializers.CharField()),
        'possible_explanations': serializers.ListField(child=serializers.JSONField()),
        'emergency_instructions': serializers.JSONField(allow_null=True),
        'requires_clinician_review': serializers.BooleanField(),
        'recommended_specialization': serializers.CharField(),
        'recommended_specialty_code': serializers.CharField(),
    }),
        'conversation_summary': inline_serializer(name='PatientChartGetTriageSessionsItemSummaryStructuredFieldsReportConversationSummary', fields={
        'language': serializers.CharField(),
        'overview': serializers.CharField(),
        'severity': serializers.CharField(),
        'advice_given': serializers.ListField(child=serializers.JSONField()),
        'medical_history': serializers.ListField(child=serializers.CharField()),
        'symptom_duration': serializers.CharField(),
        'primary_complaint': serializers.CharField(),
        'reported_symptoms': serializers.ListField(child=serializers.CharField()),
        'missing_information': serializers.ListField(child=serializers.CharField()),
        'referral_information': serializers.CharField(),
        'important_questions_and_answers': serializers.ListField(child=serializers.CharField()),
    }),
    }),
        'duration': serializers.CharField(),
        'severity': serializers.CharField(),
        'triage_level': serializers.CharField(),
        'report_status': serializers.CharField(),
        'red_flag_check': serializers.CharField(),
        'chief_complaint': serializers.CharField(),
        'additional_notes': serializers.CharField(),
        'guidance_sources': serializers.ListField(child=inline_serializer(name='PatientChartGetTriageSessionsItemSummaryStructuredFieldsGuidanceSourcesItem', fields={
        'title': serializers.CharField(),
        'version': serializers.CharField(),
        'publisher': serializers.CharField(),
    })),
        'suggested_specialty_bn': serializers.CharField(),
        'suggested_specialty_en': serializers.CharField(),
        'suggested_specialty_code': serializers.CharField(),
    }),
        'guidance_given': serializers.CharField(),
        'patient_confirmed_at': serializers.DateTimeField(),
        'patient_edits': serializers.DictField(),
    }),
    })),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'encounters': [{'id': 'c4d37376-2fbb-4015-98af-c09849bef883',
                 'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
                 'facility_id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
                 'facility_name': 'Barguna District Hospital',
                 'practitioner_name': 'Dr. Rezaul Hossain',
                 'period_start': '2026-03-30T08:41:36.886994+06:00',
                 'period_end': '2026-03-30T09:11:36.886994+06:00',
                 'encounter_type': 'outpatient',
                 'reason': 'Fever for three days',
                 'observations': [{'id': '8b72ceef-9c21-4e74-8cf7-b9cd3a442c93',
                                   'code': '29463-7',
                                   'display_name': 'Body weight',
                                   'value_string': '',
                                   'value_numeric': 73.9,
                                   'unit': 'kg',
                                   'observed_date': '2026-03-30T08:41:36.886994+06:00',
                                   'fhir_id': None}],
                 'fhir_id': None,
                 'fhir_sync_status': 'NOT_REQUIRED',
                 'created_at': '2026-11-24T12:41:36.933166+06:00'}],
 'documents': [],
 'report_history': {'reports_count': 0,
                    'verified_reports_count': 0,
                    'concise_summary': '',
                    'positive_or_abnormal': [],
                    'negative_or_normal': [],
                    'tests_performed': [],
                    'rag_references': [],
                    'documents': [],
                    'disclaimer': 'This AI-assisted report summary is for reference and care '
                                  'continuity only. It is not a confirmed medical diagnosis and '
                                  'requires review by a qualified clinician.',
                    'updated_at': '2026-12-21T04:48:16.755269+00:00'},
 'active_allergies': [],
 'active_medications': [],
 'active_problems': [{'encounter_id': 'c4d37376-2fbb-4015-98af-c09849bef883',
                      'reason': 'Fever for three days',
                      'period_start': '2026-03-30T02:41:36.886994+00:00'}],
 'triage_sessions': [{'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
                      'started_at': '2026-12-21T05:13:38.370734+00:00',
                      'ended_at': '2026-12-21T05:13:56.915069+00:00',
                      'state': 'CONFIRMED_BY_PATIENT',
                      'mode': 'text',
                      'triage_level': 'MODERATE',
                      'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ '
                                                   'ডিগ্রির মতো | অন্য কোনো অসুখ নেই, কোনো ওষুধ '
                                                   'খাই না',
                                  'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই '
                                                                                                       'এআই-তৈরি '
                                                                                                       'প্রতিবেদন '
                                                                                                       'স্বাস্থ্যসেবা '
                                                                                                       'নির্দেশনা '
                                                                                                       'ও '
                                                                                                       'ট্রায়াজ '
                                                                                                       'সহায়তার '
                                                                                                       'জন্য। '
                                                                                                       'এটি '
                                                                                                       'নিশ্চিত '
                                                                                                       'চিকিৎসা '
                                                                                                       'রোগ '
                                                                                                       'নির্ণয় '
                                                                                                       'নয় '
                                                                                                       'এবং '
                                                                                                       'যোগ্য '
                                                                                                       'স্বাস্থ্যসেবা '
                                                                                                       'পেশাদারের '
                                                                                                       'পরামর্শের '
                                                                                                       'বিকল্...',
                                                                                         'triage_level': 'MODERATE',
                                                                                         'warning_signs': ['জ্বর '
                                                                                                           'আরও '
                                                                                                           'বাড়লে '
                                                                                                           '(১০৪ '
                                                                                                           'ডিগ্রি '
                                                                                                           'বা '
                                                                                                           'তার '
                                                                                                           'বেশি)'],
                                                                                         'primary_concern': '৩ '
                                                                                                            'দিন '
                                                                                                            'ধরে '
                                                                                                            '১০২ '
                                                                                                            'ডিগ্রি '
                                                                                                            'তাপমাত্রার '
                                                                                                            'জ্বর '
                                                                                                            'এবং '
                                                                                                            'মাথাব্যথা',
                                                                                         'medical_evidence': [],
                                                                                         'triage_reasoning': '১০২ '
                                                                                                             'ডিগ্রি '
                                                                                                             'তাপমাত্রার '
                                                                                                             'জ্বর '
                                                                                                             'এবং '
                                                                                                             '৩ '
                                                                                                             'দিন '
                                                                                                             'ধরে '
                                                                                                             'টিকে '
                                                                                                             'থাকা '
                                                                                                             'লক্ষণগুলোর '
                                                                                                             'জন্য '
                                                                                                             'চিকিৎসকের '
                                                                                                             'পরামর্শ '
                                                                                                             'প্রয়োজন। '
                                                                                                             'যদিও '
                                                                                                             'কোনো '
                                                                                                             'জরুরি '
                                                                                                             'লাল '
                                                                                                             'পতাকা '
                                                                                                             '(red '
                                                                                                             'flag) '
                                                                                                             'চিহ্নিত '
                                                                                                             'হয়নি, '
                                                                                                             'উচ্চ '
                                                                                                             'তাপমা...',
                                                                                         'reported_symptoms': ['জ্বর '
                                                                                                               '(১০২ '
                                                                                                               'ডিগ্রি)'],
                                                                                         'follow_up_guidance': 'চিকিৎসকের '
                                                                                                               'পরামর্শ '
                                                                                                               'অনুযায়ী '
                                                                                                               'চিকিৎসা '
                                                                                                               'সম্পন্ন '
                                                                                                               'করুন। '
                                                                                                               'যদি '
                                                                                                               'লক্ষণগুলো '
                                                                                                               '২৪-৪৮ '
                                                                                                               'ঘণ্টার '
                                                                                                               'মধ্যে '
                                                                                                               'উন্নতি '
                                                                                                               'না '
                                                                                                               'হয় '
                                                                                                               'বা '
                                                                                                               'খারাপ '
                                                                                                               'হয়, '
                                                                                                               'তবে '
                                                                                                               'আবার '
                                                                                                               'চিকিৎসকের '
                                                                                                               'সাথে '
                                                                                                               'যোগাযোগ '
                                                                                                               'করুন।',
                                                                                         'missing_information': ['রোগীর '
                                                                                                                 'বয়স'],
                                                                                         'recommended_actions': ['দ্রুত '
                                                                                                                 'একজন '
                                                                                                                 'সাধারণ '
                                                                                                                 'চিকিৎসকের '
                                                                                                                 '(General '
                                                                                                                 'Medicine) '
                                                                                                                 'সাথে '
                                                                                                                 'দেখা '
                                                                                                                 'করুন।'],
                                                                                         'possible_explanations': [],
                                                                                         'emergency_instructions': None,
                                                                                         'requires_clinician_review': False,
                                                                                         'recommended_specialization': 'General '
                                                                                                                       'Medicine',
                                                                                         'recommended_specialty_code': 'general_medicine'},
                                                                   'conversation_summary': {'language': 'bn',
                                                                                            'overview': 'রোগী '
                                                                                                        '৩ '
                                                                                                        'দিন '
                                                                                                        'ধরে '
                                                                                                        'জ্বর '
                                                                                                        'এবং '
                                                                                                        'মাথাব্যথার '
                                                                                                        'সমস্যায় '
                                                                                                        'ভুগছেন। '
                                                                                                        'জ্বরের '
                                                                                                        'তাপমাত্রা '
                                                                                                        '১০২ '
                                                                                                        'ডিগ্রি '
                                                                                                        'পর্যন্ত '
                                                                                                        'পৌঁছেছে। '
                                                                                                        'রোগী '
                                                                                                        'জানিয়েছেন '
                                                                                                        'যে '
                                                                                                        'তার '
                                                                                                        'অন্য '
                                                                                                        'কোনো '
                                                                                                        'অসুখ '
                                                                                                        'নেই '
                                                                                                        'এবং '
                                                                                                        'তিনি '
                                                                                                        'কোনো '
                                                                                                        'ওষুধ...',
                                                                                            'severity': 'মাঝারি '
                                                                                                        '/ '
                                                                                                        'Moderate',
                                                                                            'advice_given': [],
                                                                                            'medical_history': ['অন্য '
                                                                                                                'কোনো '
                                                                                                                'অসুখ '
                                                                                                                'নেই'],
                                                                                            'symptom_duration': '৩ '
                                                                                                                'দিন',
                                                                                            'primary_complaint': '৩ '
                                                                                                                 'দিন '
                                                                                                                 'ধরে '
                                                                                                                 'জ্বর '
                                                                                                                 'এবং '
                                                                                                                 'মাথাব্যথা',
                                                                                            'reported_symptoms': ['জ্বর'],
                                                                                            'missing_information': ['রোগীর '
                                                                                                                    'বয়স'],
                                                                                            'referral_information': 'সাধারণ '
                                                                                                                    'চিকিৎসক '
                                                                                                                    '(General '
                                                                                                                    'Medicine)',
                                                                                            'important_questions_and_answers': ['আপনার '
                                                                                                                                'কী '
                                                                                                                                'সমস্যা '
                                                                                                                                'হচ্ছে? '
                                                                                                                                '— '
                                                                                                                                '৩ '
                                                                                                                                'দিন '
                                                                                                                                'ধরে '
                                                                                                                                'জ্বর '
                                                                                                                                'আর '
                                                                                                                                'মাথাব্যথা']}},
                                                        'duration': '৩ দিন',
                                                        'severity': 'মাঝারি / Moderate',
                                                        'triage_level': 'MODERATE',
                                                        'report_status': 'ready',
                                                        'red_flag_check': 'No deterministic red '
                                                                          'flags triggered (INV-8)',
                                                        'chief_complaint': '৩ দিন ধরে জ্বর এবং '
                                                                           'মাথাব্যথা',
                                                        'additional_notes': 'অন্য কোনো অসুখ নেই; '
                                                                            'কোনো ওষুধ খাচ্ছেন না',
                                                        'guidance_sources': [{'title': 'PLACEHOLDER '
                                                                                       '— NOT '
                                                                                       'CLINICALLY '
                                                                                       'APPROVED: '
                                                                                       'Outpatient '
                                                                                       'Wayfinding '
                                                                                       'Guide',
                                                                              'version': '0.1-placeholder',
                                                                              'publisher': 'Medi '
                                                                                           'Waypoint '
                                                                                           'Pilot '
                                                                                           'Review '
                                                                                           'Board '
                                                                                           '(Pending '
                                                                                           'Q-06)'}],
                                                        'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                                        'suggested_specialty_en': 'General '
                                                                                  'Medicine',
                                                        'suggested_specialty_code': 'general_medicine'},
                                  'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) '
                                                    'বিভাগে বহির্বিভাগীয় ডাক্তারের পরামর্শ নিন। '
                                                    'পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
                                  'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
                                  'patient_edits': {}}}]}, response_only=True, status_codes=['200']),
        ],
    ),
)(PatientChartView)

extend_schema_view(
    get=extend_schema(
        summary='Diagnostic investigation orders (MASTERPLAN §6.3, INV-15).',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: inline_serializer(name='EncounterOrderListCreateGetResponse', fields={
        'orders': ClinicalOrderSerializer(many=True),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'orders': [{'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
             'encounter_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
             'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
             'test_name': 'test name',
             'code': 'code',
             'notes': 'notes',
             'priority': 'ROUTINE',
             'status': 'PLACED',
             'ordered_by_name': 'ordered by name',
             'created_at': '2026-12-21T10:30:00+06:00'}]}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='Diagnostic investigation orders (MASTERPLAN §6.3, INV-15).',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=ClinicalOrderCreateSerializer,
        responses={201: inline_serializer(name='EncounterOrderListCreatePostResponse', fields={
        'order': ClinicalOrderSerializer,
        'recent_results': serializers.JSONField(),
        'advisory': serializers.JSONField(),
    }), **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 201', value={'order': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
           'encounter_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
           'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
           'test_name': 'test name',
           'code': 'code',
           'notes': 'notes',
           'priority': 'ROUTINE',
           'status': 'PLACED',
           'ordered_by_name': 'ordered by name',
           'created_at': '2026-12-21T10:30:00+06:00'},
 'recent_results': None,
 'advisory': None}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'test_name': 'test name', 'code': 'code', 'notes': 'notes', 'priority': 'ROUTINE'}, request_only=True),
        ],
    ),
)(EncounterOrderListCreateView)

extend_schema_view(
    get=extend_schema(
        summary='PatientEncounterListCreateView',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: inline_serializer(name='PatientEncounterListCreateGetPage', fields={
        'results': EncounterSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(401, 403, 404)},
        parameters=[OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': 'c4d37376-2fbb-4015-98af-c09849bef883',
              'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
              'facility_id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
              'facility_name': 'Barguna District Hospital',
              'practitioner_name': 'Dr. Rezaul Hossain',
              'period_start': '2026-03-30T08:41:36.886994+06:00',
              'period_end': '2026-03-30T09:11:36.886994+06:00',
              'encounter_type': 'outpatient',
              'reason': 'Fever for three days',
              'observations': [{'id': '602dde10-52c2-4e26-b630-070885573cbe',
                                'code': '8480-6',
                                'display_name': 'Systolic blood pressure',
                                'value_string': '',
                                'value_numeric': 131.0,
                                'unit': 'mmHg',
                                'observed_date': '2026-03-30T08:41:36.886994+06:00',
                                'fhir_id': None}],
              'fhir_id': None,
              'fhir_sync_status': 'NOT_REQUIRED',
              'created_at': '2026-11-24T12:41:36.933166+06:00'}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='PatientEncounterListCreateView',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        request=EncounterCreateSerializer,
        responses={201: EncounterSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 201', value={'id': 'c4d37376-2fbb-4015-98af-c09849bef883',
 'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'facility_id': '397a6a68-5c37-4b4c-ac7b-172ed9b5f349',
 'facility_name': 'Barguna District Hospital',
 'practitioner_name': 'Dr. Rezaul Hossain',
 'period_start': '2026-03-30T08:41:36.886994+06:00',
 'period_end': '2026-03-30T09:11:36.886994+06:00',
 'encounter_type': 'outpatient',
 'reason': 'Fever for three days',
 'observations': [{'id': '8b72ceef-9c21-4e74-8cf7-b9cd3a442c93',
                   'code': '29463-7',
                   'display_name': 'Body weight',
                   'value_string': '',
                   'value_numeric': 73.9,
                   'unit': 'kg',
                   'observed_date': '2026-03-30T08:41:36.886994+06:00',
                   'fhir_id': None}],
 'fhir_id': None,
 'fhir_sync_status': 'NOT_REQUIRED',
 'created_at': '2026-11-24T12:41:36.933166+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'period_start': '2026-12-21T10:30:00+06:00',
 'period_end': '2026-12-21T10:30:00+06:00',
 'encounter_type': 'outpatient',
 'reason': 'reason'}, request_only=True),
        ],
    ),
)(PatientEncounterListCreateView)
