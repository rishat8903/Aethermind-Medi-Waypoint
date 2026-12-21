"""OpenAPI docs for the hand-written APIViews in apps.scheduling.views.

Generated from the views and from real responses of the local seed data, then
trimmed. Applied by apps.common.apps.CommonConfig.ready(). Docs only: none of
these serializers validate input.
"""
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers

from apps.common.schema import errors
from apps.scheduling.serializers import AppointmentActionSerializer
from apps.scheduling.serializers import AppointmentCreateSerializer
from apps.scheduling.serializers import AppointmentSerializer
from apps.scheduling.serializers import SlotSerializer
from apps.scheduling.views import (AppointmentActionView, AppointmentDetailView, AppointmentListCreateView, PractitionerSlotsView,)

extend_schema_view(
    get=extend_schema(
        summary='PractitionerSlotsView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: SlotSerializer(many=True), **errors(400, 404)},
        parameters=[OpenApiParameter('facility', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('from', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('to', str, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value=[{'id': '2d710988-fa3f-4fbf-aee3-12d004a0470f',
  'start': '2026-11-25T16:30:00+06:00',
  'end': '2026-11-25T17:00:00+06:00',
  'state': 'AVAILABLE'}], response_only=True, status_codes=['200']),
        ],
    ),
)(PractitionerSlotsView)

extend_schema_view(
    get=extend_schema(
        summary='AppointmentListCreateView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        responses={200: inline_serializer(name='AppointmentListCreateGetPage', fields={
        'results': AppointmentSerializer(many=True),
        'next_cursor': serializers.CharField(allow_null=True),
    }), **errors(400, 401, 403)},
        parameters=[OpenApiParameter('role_view', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('state', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('cursor', str, OpenApiParameter.QUERY, required=False), OpenApiParameter('limit', int, OpenApiParameter.QUERY, required=False)],
        examples=[
            OpenApiExample('Response 200', value={'results': [], 'next_cursor': None}, response_only=True, status_codes=['200']),
        ],
    ),
    post=extend_schema(
        summary='AppointmentListCreateView',
        description='**Account to use:** any signed-in account (patient, doctor, staff or admin). Results are scoped to the caller.',
        request=AppointmentCreateSerializer,
        responses={201: AppointmentSerializer, **errors(400, 401, 403)},
        examples=[
            OpenApiExample('Response 201', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'state': 'REQUESTED',
 'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'practitioner name',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'facility name',
 'slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
          'start': '2026-12-21T10:30:00+06:00',
          'end': '2026-12-21T10:30:00+06:00',
          'state': 'AVAILABLE'},
 'original_slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
                   'start': '2026-12-21T10:30:00+06:00',
                   'end': '2026-12-21T10:30:00+06:00',
                   'state': 'AVAILABLE'},
 'triage_session_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'triage_level': 'triage level',
 'decline_reason': 'decline reason',
 'expires_at': '2026-12-21T10:30:00+06:00',
 'version': 1,
 'fhir_sync_status': 'fhir sync status',
 'pending_action': 'pending action',
 'allowed_actions': 'allowed actions',
 'history': 'history',
 'created_at': '2026-12-21T10:30:00+06:00',
 'updated_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['201']),
            OpenApiExample('Request', value={'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'slot_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'triage_session_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, request_only=True),
        ],
    ),
)(AppointmentListCreateView)

extend_schema_view(
    get=extend_schema(
        summary='AppointmentDetailView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        responses={200: AppointmentSerializer, **errors(401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'state': 'REQUESTED',
 'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'practitioner name',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'facility name',
 'slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
          'start': '2026-12-21T10:30:00+06:00',
          'end': '2026-12-21T10:30:00+06:00',
          'state': 'AVAILABLE'},
 'original_slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
                   'start': '2026-12-21T10:30:00+06:00',
                   'end': '2026-12-21T10:30:00+06:00',
                   'state': 'AVAILABLE'},
 'triage_session_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'triage_level': 'triage level',
 'decline_reason': 'decline reason',
 'expires_at': '2026-12-21T10:30:00+06:00',
 'version': 1,
 'fhir_sync_status': 'fhir sync status',
 'pending_action': 'pending action',
 'allowed_actions': 'allowed actions',
 'history': 'history',
 'created_at': '2026-12-21T10:30:00+06:00',
 'updated_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
        ],
    ),
)(AppointmentDetailView)

extend_schema_view(
    post=extend_schema(
        summary='AppointmentActionView',
        description='**Account to use:** any signed-in account; the view checks access for each record.',
        request=AppointmentActionSerializer,
        responses={200: AppointmentSerializer, **errors(400, 401, 403, 404)},
        examples=[
            OpenApiExample('Response 200', value={'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'state': 'REQUESTED',
 'patient_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'practitioner_name': 'practitioner name',
 'facility_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'facility_name': 'facility name',
 'slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
          'start': '2026-12-21T10:30:00+06:00',
          'end': '2026-12-21T10:30:00+06:00',
          'state': 'AVAILABLE'},
 'original_slot': {'id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
                   'start': '2026-12-21T10:30:00+06:00',
                   'end': '2026-12-21T10:30:00+06:00',
                   'state': 'AVAILABLE'},
 'triage_session_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6',
 'triage_level': 'triage level',
 'decline_reason': 'decline reason',
 'expires_at': '2026-12-21T10:30:00+06:00',
 'version': 1,
 'fhir_sync_status': 'fhir sync status',
 'pending_action': 'pending action',
 'allowed_actions': 'allowed actions',
 'history': 'history',
 'created_at': '2026-12-21T10:30:00+06:00',
 'updated_at': '2026-12-21T10:30:00+06:00'}, response_only=True, status_codes=['200']),
            OpenApiExample('Request', value={'reason': 'reason', 'alternate_slot_id': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}, request_only=True),
        ],
    ),
)(AppointmentActionView)
