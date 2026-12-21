"""OpenAPI docs for the hand-written APIViews in apps.triage.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.triage.serializers import SummaryConfirmSerializer
from apps.triage.serializers import TriageSessionCreateSerializer
from apps.triage.serializers import TriageSessionSerializer
from apps.triage.serializers import TurnCreateSerializer
from apps.triage.serializers import VoiceTurnSyncSerializer
from apps.triage.views import (TriageCaptionTranslateView, TriageEndView, TriageFinishView, TriagePauseView, TriageProviderEventsView, TriageResumeView, TriageSessionCreateView, TriageSessionDetailView, TriageSummaryConfirmView, TriageTurnCreateView, TriageVoiceCredentialsView, TriageVoiceTurnSyncView,)

extend_schema_view(
    post=extend_schema(
        summary='Persist finalized voice call captions into the session and run deterministic red-flag checks (INV-8).',
        description='**Account to use:** none, this endpoint is public.\n\nHand-written example (not captured from a live call).',
        request=VoiceTurnSyncSerializer,
        responses={200: inline_serializer(name='TriageVoiceTurnSyncPostResponse', fields={
        'id': serializers.UUIDField(),
        'role': serializers.CharField(),
        'text': serializers.CharField(),
        'language_detected': serializers.CharField(),
        'red_flag_hits': serializers.ListField(child=serializers.JSONField()),
        'response_policy': serializers.CharField(),
        'at': serializers.DateTimeField(),
        'session_state': serializers.CharField(),
    }), **errors(400, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'role': 'assistant',
 'text': 'Since when have you had the fever?',
 'language_detected': 'en',
 'red_flag_hits': [],
 'response_policy': 'normal',
 'at': '2026-12-21T10:30:00+06:00',
 'session_state': 'ACTIVE'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'role': 'patient', 'text': 'text', 'language_detected': 'bn'}, request_only=True),
        ],
    ),
)(TriageVoiceTurnSyncView)

extend_schema_view(
    post=extend_schema(
        summary='Patient pauses an ACTIVE session (§5.3 pause).',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: TriageSessionSerializer, **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriagePauseView)

extend_schema_view(
    post=extend_schema(
        summary='Patient resumes a PAUSED session (§5.3 resume).',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: TriageSessionSerializer, **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageResumeView)

extend_schema_view(
    post=extend_schema(
        summary='TriageSummaryConfirmView',
        description='**Account to use:** none, this endpoint is public.',
        request=SummaryConfirmSerializer,
        responses={200: TriageSessionSerializer, **errors(400, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'edits': {}}, request_only=True),
        ],
    ),
)(TriageSummaryConfirmView)

extend_schema_view(
    post=extend_schema(
        summary='Patient says they are done answering; the summary is then ready to review (§5.3 finish_questions).',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: TriageSessionSerializer, **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageFinishView)

extend_schema_view(
    post=extend_schema(
        summary='TriageEndView',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: TriageSessionSerializer, **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageEndView)

extend_schema_view(
    post=extend_schema(
        summary='Issue short-lived single-session provider credentials with random session_ref only (MASTERPLAN §6.3, SECURITY §8.1, Q-05).',
        description='**Account to use:** none, this endpoint is public.\n\nHand-written example (not captured from a live call). Provider-specific extra keys may be added.',
        request=None,
        responses={200: inline_serializer(name='TriageVoiceCredentialsPostResponse', fields={
        'session_ref': serializers.CharField(),
        'provider': serializers.CharField(),
        'token': serializers.CharField(),
        'expires_at': serializers.DateTimeField(),
        'status': serializers.CharField(),
    }), **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'session_ref': 'sess_3f9a',
 'provider': 'vapi',
 'token': 'short-lived-token',
 'expires_at': '2026-12-21T10:30:00+06:00',
 'status': 'ready'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageVoiceCredentialsView)

extend_schema_view(
    post=extend_schema(
        summary='Server-to-server signed webhook from voice provider (MASTERPLAN §6.3, SECURITY §8.1, Q-05).',
        description='**Account to use:** none, this endpoint is public.',
        request=None,
        responses={200: inline_serializer(name='TriageProviderEventsPostResponse', fields={
        'received': serializers.BooleanField(),
        'type': serializers.JSONField(),
    }), **errors()},
        examples=[
            OpenApiExample('Response 200', value={'received': True, 'type': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageProviderEventsView)

extend_schema_view(
    post=extend_schema(
        summary='Machine translation of one caption line for the call screen (MASTERPLAN D-22). Never stored.',
        description='**Account to use:** none, this endpoint is public.\n\nHand-written example (not captured from a live call). `text` is null when translation is unavailable.',
        request=inline_serializer(name='TriageCaptionTranslatePostRequest', fields={
        'text': serializers.CharField(),
        'source': serializers.CharField(),
    }),
        responses={200: inline_serializer(name='TriageCaptionTranslatePostResponse', fields={
        'text': serializers.CharField(),
        'lang': serializers.CharField(),
        'machine': serializers.BooleanField(),
    }), **errors(400, 404)},
        examples=[
            OpenApiExample('Response 200', value={'text': 'I have a fever', 'lang': 'en', 'machine': True}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'text': 'আমার জ্বর', 'source': 'bn'}, request_only=True),
        ],
    ),
)(TriageCaptionTranslateView)

extend_schema_view(
    get=extend_schema(
        summary="GET /triage/sessions: authenticated patient's own sessions (resolves G-6).",
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='TriageSessionCreateGetPage', fields={
        'results': TriageSessionSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400)},
        parameters=[OpenApiParameter('state', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [{'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
              'state': 'CONFIRMED_BY_PATIENT',
              'allowed_actions': [],
              'version': 4,
              'language': 'bn',
              'mode': 'text',
              'triage_disclosure_version': 'v1.0',
              'ruleset_version': '1.0.0',
              'interview': {'target': 7, 'max': 10},
              'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
                         'role': 'assistant',
                         'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে '
                                 'এবং সঠিক চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা '
                                 'হচ্ছে? কী কারণে আজ আমাদের সাথে য...',
                         'language_detected': 'bn',
                         'red_flag_hits': [],
                         'response_policy': 'question',
                         'at': '2026-12-21T11:13:38.391135+06:00'}],
              'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির '
                                           'মতো | অন্য কোনো অসুখ নেই, কোনো ওষুধ খাই না',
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
                                                'red_flag_check': 'No deterministic red flags '
                                                                  'triggered (INV-8)',
                                                'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                                'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ '
                                                                    'খাচ্ছেন না',
                                                'guidance_sources': [{'title': 'PLACEHOLDER — NOT '
                                                                               'CLINICALLY '
                                                                               'APPROVED: '
                                                                               'Outpatient '
                                                                               'Wayfinding Guide',
                                                                      'version': '0.1-placeholder',
                                                                      'publisher': 'Medi Waypoint '
                                                                                   'Pilot Review '
                                                                                   'Board (Pending '
                                                                                   'Q-06)'}],
                                                'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                                'suggested_specialty_en': 'General Medicine',
                                                'suggested_specialty_code': 'general_medicine'},
                          'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে '
                                            'বহির্বিভাগীয় ডাক্তারের পরামর্শ নিন। পূর্ববর্তী '
                                            'রিপোর্ট থাকলে সাথে রাখুন।',
                          'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
                          'patient_edits': {}},
              'started_at': '2026-12-21T11:13:38.370734+06:00',
              'ended_at': '2026-12-21T11:13:56.915069+06:00'}],
 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary="GET /triage/sessions: authenticated patient's own sessions (resolves G-6).",
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        request=TriageSessionCreateSerializer,
        responses={201: TriageSessionSerializer, **errors(400)},
        examples=[
            OpenApiExample('Response 201', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'language': 'bn', 'mode': 'voice', 'triage_disclosure_version': 'triage disclosure version'}, request_only=True),
        ],
    ),
)(TriageSessionCreateView)

extend_schema_view(
    get=extend_schema(
        summary='TriageSessionDetailView',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: TriageSessionSerializer, **errors(404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '036d9988-8ec2-4e98-b18f-66a8fb848d56',
 'state': 'CONFIRMED_BY_PATIENT',
 'allowed_actions': [],
 'version': 4,
 'language': 'bn',
 'mode': 'text',
 'triage_disclosure_version': 'v1.0',
 'ruleset_version': '1.0.0',
 'interview': {'target': 7, 'max': 10},
 'turns': [{'id': '815f3edd-b099-48c0-9c39-13c5e0eb9a1a',
            'role': 'assistant',
            'text': 'আসসালামু আলাইকুম। আমি আপনার স্বাস্থ্যসংক্রান্ত সমস্যাগুলো বুঝতে এবং সঠিক '
                    'চিকিৎসাসেবা খুঁজে পেতে সাহায্য করব। আপনার কী সমস্যা হচ্ছে? কী কারণে আজ আমাদের '
                    'সাথে য...',
            'language_detected': 'bn',
            'red_flag_hits': [],
            'response_policy': 'question',
            'at': '2026-12-21T11:13:38.391135+06:00'}],
 'summary': {'patient_words': '৩ দিন ধরে জ্বর আর মাথাব্যথা | জ্বর বাড়ছে, ১০২ ডিগ্রির মতো | অন্য '
                              'কোনো অসুখ নেই, কোনো ওষুধ খাই না',
             'structured_fields': {'report': {'health_assessment': {'disclaimer': 'এই এআই-তৈরি '
                                                                                  'প্রতিবেদন '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'নির্দেশনা ও '
                                                                                  'ট্রায়াজ '
                                                                                  'সহায়তার জন্য। '
                                                                                  'এটি নিশ্চিত '
                                                                                  'চিকিৎসা রোগ '
                                                                                  'নির্ণয় নয় এবং '
                                                                                  'যোগ্য '
                                                                                  'স্বাস্থ্যসেবা '
                                                                                  'পেশাদারের '
                                                                                  'পরামর্শের '
                                                                                  'বিকল্...',
                                                                    'triage_level': 'MODERATE',
                                                                    'warning_signs': ['জ্বর আরও '
                                                                                      'বাড়লে (১০৪ '
                                                                                      'ডিগ্রি বা '
                                                                                      'তার বেশি)'],
                                                                    'primary_concern': '৩ দিন ধরে '
                                                                                       '১০২ ডিগ্রি '
                                                                                       'তাপমাত্রার '
                                                                                       'জ্বর এবং '
                                                                                       'মাথাব্যথা',
                                                                    'medical_evidence': [],
                                                                    'triage_reasoning': '১০২ '
                                                                                        'ডিগ্রি '
                                                                                        'তাপমাত্রার '
                                                                                        'জ্বর এবং '
                                                                                        '৩ দিন ধরে '
                                                                                        'টিকে থাকা '
                                                                                        'লক্ষণগুলোর '
                                                                                        'জন্য '
                                                                                        'চিকিৎসকের '
                                                                                        'পরামর্শ '
                                                                                        'প্রয়োজন। '
                                                                                        'যদিও কোনো '
                                                                                        'জরুরি লাল '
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
                                                                                          'না হয় '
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
                                                                       'overview': 'রোগী ৩ দিন ধরে '
                                                                                   'জ্বর এবং '
                                                                                   'মাথাব্যথার '
                                                                                   'সমস্যায় '
                                                                                   'ভুগছেন। জ্বরের '
                                                                                   'তাপমাত্রা ১০২ '
                                                                                   'ডিগ্রি পর্যন্ত '
                                                                                   'পৌঁছেছে। রোগী '
                                                                                   'জানিয়েছেন যে '
                                                                                   'তার অন্য কোনো '
                                                                                   'অসুখ নেই এবং '
                                                                                   'তিনি কোনো '
                                                                                   'ওষুধ...',
                                                                       'severity': 'মাঝারি / '
                                                                                   'Moderate',
                                                                       'advice_given': [],
                                                                       'medical_history': ['অন্য '
                                                                                           'কোনো '
                                                                                           'অসুখ '
                                                                                           'নেই'],
                                                                       'symptom_duration': '৩ দিন',
                                                                       'primary_complaint': '৩ দিন '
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
                                   'red_flag_check': 'No deterministic red flags triggered (INV-8)',
                                   'chief_complaint': '৩ দিন ধরে জ্বর এবং মাথাব্যথা',
                                   'additional_notes': 'অন্য কোনো অসুখ নেই; কোনো ওষুধ খাচ্ছেন না',
                                   'guidance_sources': [{'title': 'PLACEHOLDER — NOT CLINICALLY '
                                                                  'APPROVED: Outpatient Wayfinding '
                                                                  'Guide',
                                                         'version': '0.1-placeholder',
                                                         'publisher': 'Medi Waypoint Pilot Review '
                                                                      'Board (Pending Q-06)'}],
                                   'suggested_specialty_bn': 'সাধারণ মেডিসিন',
                                   'suggested_specialty_en': 'General Medicine',
                                   'suggested_specialty_code': 'general_medicine'},
             'guidance_given': 'পরামর্শ: সাধারণ মেডিসিন (General Medicine) বিভাগে বহির্বিভাগীয় '
                               'ডাক্তারের পরামর্শ নিন। পূর্ববর্তী রিপোর্ট থাকলে সাথে রাখুন।',
             'patient_confirmed_at': '2026-12-21T11:13:56.930447+06:00',
             'patient_edits': {}},
 'started_at': '2026-12-21T11:13:38.370734+06:00',
 'ended_at': '2026-12-21T11:13:56.915069+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(TriageSessionDetailView)

extend_schema_view(
    post=extend_schema(
        summary='TriageTurnCreateView',
        description='**Account to use:** none, this endpoint is public.\n\nHand-written example (not captured from a live call). The reply comes from the triage engine (may call the LLM).',
        request=TurnCreateSerializer,
        responses={200: inline_serializer(name='TriageTurnCreatePostResponse', fields={
        'id': serializers.UUIDField(),
        'role': serializers.CharField(),
        'text': serializers.CharField(),
        'language_detected': serializers.CharField(),
        'red_flag_hits': serializers.ListField(child=serializers.JSONField()),
        'response_policy': serializers.CharField(),
        'at': serializers.DateTimeField(),
        'session_state': serializers.CharField(),
    }), **errors(400, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'role': 'assistant',
 'text': 'Since when have you had the fever?',
 'language_detected': 'en',
 'red_flag_hits': [],
 'response_policy': 'normal',
 'at': '2026-12-21T10:30:00+06:00',
 'session_state': 'ACTIVE'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'text': 'text'}, request_only=True),
        ],
    ),
)(TriageTurnCreateView)
