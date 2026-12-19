"""Referral packet builder (Plan E Task 2). Never advises skipping a test."""
from apps.accounts.selectors import active_memberships
from apps.common.exceptions import NotFoundError, PermissionDeniedError
from apps.records.models import ClinicalObservation, Encounter
from apps.referrals.models import POST_CONSENT_STATES, Referral
from apps.triage.models import TriageSession

PACKET_NOTICE_BN = "আগের পরীক্ষার ফলাফল (তারিখসহ)। কোন পরীক্ষা আবার করতে হবে তা চিকিৎসকের সিদ্ধান্ত।"
PACKET_NOTICE_EN = "Earlier test results, with dates. Which tests to repeat is the doctor's decision."


def build_packet(user, referral_public_id, *, language: str = "bn") -> dict:
    referral = (
        Referral.objects.select_related(
            "patient",
            "sender_facility",
            "sender_practitioner",
            "receiver_facility",
            "receiver_practitioner",
            "consent",
        )
        .filter(public_id=referral_public_id)
        .first()
    )
    if not referral:
        raise NotFoundError("Referral not found.")

    memberships = list(active_memberships(user))
    is_receiver = any(
        m.facility_id == referral.receiver_facility_id and m.role == "clinician"
        for m in memberships
    ) or (referral.receiver_practitioner_id and referral.receiver_practitioner.user_id == user.pk)
    if not is_receiver:
        raise PermissionDeniedError("Only the receiving clinician can open the referral packet.")

    if referral.state not in POST_CONSENT_STATES:
        raise PermissionDeniedError("Referral packet is available only after patient consent.")

    consent_valid = (
        referral.consent is not None
        and referral.consent.state == "ACTIVE"
        and (not referral.consent.content_hash or referral.consent.content_hash == referral.content_hash)
    )
    if not consent_valid:
        raise PermissionDeniedError("Valid active consent is required to open the referral packet.")

    triage_data = None
    if referral.triage_session_id:
        ts = TriageSession.objects.select_related("summary").filter(public_id=referral.triage_session_id).first()
        if ts:
            triage_data = {
                "summary_fields": ts.summary.structured_fields if hasattr(ts, "summary") else {},
                "created_at": ts.created_at,
            }

    records = []
    for ref in referral.record_refs or []:
        if ":" not in ref:
            continue
        kind, raw_id = ref.split(":", 1)
        if kind == "observation":
            obs = ClinicalObservation.objects.select_related("encounter__facility").filter(
                public_id=raw_id, patient=referral.patient
            ).first()
            if obs:
                records.append(
                    {
                        "kind": "observation",
                        "name": obs.display_name,
                        "value": str(obs.value_numeric if obs.value_numeric is not None else obs.value_text),
                        "unit": obs.unit,
                        "observed_at": obs.observed_date,
                        "facility": obs.encounter.facility.name if obs.encounter and obs.encounter.facility else "",
                        "source_ref": ref,
                    }
                )
        elif kind == "encounter":
            enc = Encounter.objects.select_related("facility").filter(public_id=raw_id, patient=referral.patient).first()
            if enc:
                records.append(
                    {
                        "kind": "encounter",
                        "name": enc.reason,
                        "value": enc.encounter_type,
                        "unit": "",
                        "observed_at": enc.period_start,
                        "facility": enc.facility.name if enc.facility else "",
                        "source_ref": ref,
                    }
                )

    return {
        "referral": {
            "reference_code": referral.reference_code,
            "reason": referral.reason,
            "urgency": referral.urgency,
            "sender": referral.sender_practitioner.name if referral.sender_practitioner else "",
            "sender_facility": referral.sender_facility.name if referral.sender_facility else "",
            "sent_at": referral.sent_at,
            "summary": referral.summary,
        },
        "triage": triage_data,
        "records": records,
        "notice": PACKET_NOTICE_EN if language == "en" else PACKET_NOTICE_BN,
    }
