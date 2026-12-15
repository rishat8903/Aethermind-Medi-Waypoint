"""Outbox handlers for workflow state_changed events.

Carries IDs and states only (never clinical content):
  1. WebSocket messages to active facility and user channels,
  2. In-app notifications for key appointment transitions."""
from apps.common.consumers import broadcast_event
from apps.notifications.services import notify, patient_user
from apps.scheduling.models import Appointment
from apps.workflow.models import HistoryEntry


APPOINTMENT_NOTICE = {
    "accept": "appointment.accepted",
    "decline": "appointment.declined",
    "propose_alternate": "appointment.alternate_proposed",
    "expire": "appointment.expired",
}


def _appointment(event):
    a = Appointment.objects.select_related("patient", "facility").filter(public_id=event.aggregate_id).first()
    if not a:
        return
    action = event.payload.get("action")
    patient = patient_user(a.patient)
    kind = APPOINTMENT_NOTICE.get(action)
    if action == "cancel":
        last = HistoryEntry.objects.filter(aggregate_type="appointment", aggregate_id=a.public_id, action="cancel").order_by("-id").first()
        if last and last.actor_user_id != getattr(patient, "id", None):
            kind = "appointment.cancelled"
    if kind:
        notify([patient], kind, a.public_id)
    broadcast_event(f"facility_{a.facility_id}", "appointment.state_changed", event.payload)
    if patient:
        broadcast_event(f"user_{patient.id}", "appointment.state_changed", event.payload)


HANDLERS = {"appointment.state_changed": _appointment}
