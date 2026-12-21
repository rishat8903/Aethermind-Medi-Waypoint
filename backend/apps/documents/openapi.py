"""OpenAPI docs for the hand-written APIViews in apps.documents.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.documents.serializers import DocumentSerializer
from apps.documents.serializers import ExtractedFieldSerializer
from apps.documents.serializers import ExtractionVerificationSerializer
from drf_spectacular.types import OpenApiTypes
from apps.documents.views import (DocumentContentView, DocumentDetailView, DocumentDownloadLinkView, DocumentExtractionView, DocumentRejectView, DocumentRetryOcrView, DocumentUploadView, DocumentVerifyView, PatientPriorResultsView,)

extend_schema_view(
    get=extend_schema(
        summary='DocumentDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: DocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(DocumentDetailView)

extend_schema_view(
    get=extend_schema(
        summary='DocumentExtractionView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: inline_serializer(name='DocumentExtractionGetResponse', fields={
        'document_id': serializers.UUIDField(),
        'state': serializers.JSONField(),
        'fields': ExtractedFieldSerializer(many=True),
        'raw_text': serializers.JSONField(),
        'ai_report': serializers.JSONField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'document_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'state': None,
 'fields': [{'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
             'name': 'Seed Patient 0001',
             'value': 'value',
             'unit': 'unit',
             'reference_range': 'reference range',
             'interpretation': 'normal',
             'observed_date': '2026-12-21T10:30:00+06:00',
             'lab': 'lab',
             'confidence': 1.0,
             'page': 1,
             'bbox': {},
             'status': 'candidate'}],
 'raw_text': None,
 'ai_report': None}, response_only=True, status_codes=['200']),
        ],
    ),
)(DocumentExtractionView)

extend_schema_view(
    post=extend_schema(
        summary='DocumentVerifyView',
        description='**Account to use:** doctor (clinician).',
        request=ExtractionVerificationSerializer,
        responses={200: DocumentSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'fields': []}, request_only=True),
        ],
    ),
)(DocumentVerifyView)

extend_schema_view(
    post=extend_schema(
        summary='DocumentUploadView',
        description='**Account to use:** any signed-in account; the view checks access for each record.\n\nSend as multipart/form-data.',
        request={'multipart/form-data': inline_serializer(name='DocumentUploadRequest', fields={'patient_id': serializers.UUIDField(), 'encounter_id': serializers.UUIDField(required=False), 'file': serializers.FileField(help_text='PDF, PNG, JPG or WEBP, at most 20 MB.')})},
        responses={201: DocumentSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value=[], response_only=True, status_codes=['201']),
        ],
    ),
)(DocumentUploadView)

extend_schema_view(
    post=extend_schema(
        summary='DocumentRejectView',
        description='**Account to use:** doctor (clinician).',
        request=None,
        responses={200: DocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(DocumentRejectView)

extend_schema_view(
    post=extend_schema(
        summary='Retry OCR on an OCR_FAILED document (MASTERPLAN §5.4 retry_ocr).',
        description='**Account to use:** doctor (clinician).',
        request=None,
        responses={200: DocumentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value=[], response_only=True, status_codes=['200']),
        ],
    ),
)(DocumentRetryOcrView)

extend_schema_view(
    post=extend_schema(
        summary='Short-lived signed download link bound to the session (MASTERPLAN §6.3, SECURITY §6.2).',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=None,
        responses={200: inline_serializer(name='DocumentDownloadLinkPostResponse', fields={
        'document_id': serializers.UUIDField(),
        'url': serializers.CharField(),
        'expires_at': serializers.DateTimeField(),
    }), **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'document_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'url': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'expires_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(DocumentDownloadLinkView)

extend_schema_view(
    get=extend_schema(
        summary='Serve the raw stored document bytes for authorized clinicians / viewers.',
        description="**Account to use:** doctor (clinician).\n\nReturns the stored file bytes with the document's own content type.",
        responses={(200, 'application/octet-stream'): OpenApiTypes.BINARY, **errors(401, 403, 404)},
    ),
)(DocumentContentView)

extend_schema_view(
    get=extend_schema(
        summary='Prior verified results with date and lab; never suppresses tests (MASTERPLAN §6.3, INV-15).',
        description='**Account to use:** patient, doctor, staff (checked against the seed accounts).',
        responses={200: inline_serializer(name='PatientPriorResultsGetResponse', fields={
        'patient_id': serializers.UUIDField(),
        'results': serializers.ListField(child=inline_serializer(name='PatientPriorResultsGetResultsItem', fields={
        'id': serializers.UUIDField(),
        'code': serializers.CharField(),
        'display_name': serializers.CharField(),
        'value': serializers.CharField(),
        'unit': serializers.CharField(),
        'observed_date': serializers.DateTimeField(),
        'lab': serializers.CharField(),
        'verified': serializers.BooleanField(),
    })),
        'timeline': serializers.ListField(child=inline_serializer(name='PatientPriorResultsGetTimelineItem', fields={
        'test_name': serializers.CharField(),
        'code': serializers.CharField(),
        'results': serializers.ListField(child=inline_serializer(name='PatientPriorResultsGetTimelineItemResultsItem', fields={
        'id': serializers.UUIDField(),
        'code': serializers.CharField(),
        'display_name': serializers.CharField(),
        'value': serializers.CharField(),
        'unit': serializers.CharField(),
        'observed_date': serializers.DateTimeField(),
        'lab': serializers.CharField(),
        'verified': serializers.BooleanField(),
    })),
    })),
    }), **errors(400, 401, 403, 404)},
        parameters=[OpenApiParameter('test', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'patient_id': 'b3378c4d-904c-4987-9d6b-0fbfaebfba7d',
 'results': [{'id': '602dde10-52c2-4e26-b630-070885573cbe',
              'code': '8480-6',
              'display_name': 'Systolic blood pressure',
              'value': '131.0',
              'unit': 'mmHg',
              'observed_date': '2026-03-30T02:41:36.886994+00:00',
              'lab': 'Barguna District Hospital',
              'verified': True}],
 'timeline': [{'test_name': 'Systolic blood pressure',
               'code': '8480-6',
               'results': [{'id': '602dde10-52c2-4e26-b630-070885573cbe',
                            'code': '8480-6',
                            'display_name': 'Systolic blood pressure',
                            'value': '131.0',
                            'unit': 'mmHg',
                            'observed_date': '2026-03-30T02:41:36.886994+00:00',
                            'lab': 'Barguna District Hospital',
                            'verified': True}]}]}, response_only=True, status_codes=['200']),
        ],
    ),
)(PatientPriorResultsView)
