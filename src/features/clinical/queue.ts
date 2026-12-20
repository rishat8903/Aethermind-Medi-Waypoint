import type { Appointment, Patient, Referral } from "../../api/queries/types";
import { PERMISSIONS, can, hasRole } from "../../auth/access";
import type { UserMe } from "../../auth/types";
import type { Locale } from "../../i18n/config";
import { formatDhakaDateTime, t } from "../../i18n/format";
import { holderOf } from "../../state/routes";
import type { QueueItem } from "../../components/QueueList/QueueList";

export type QueueTab = "needs" | "incoming" | "verify" | "outgoing";

export interface QueueEntry {

  key: string;
  kind: "appointment" | "referral";
  direction?: "incoming" | "outgoing";
  appointment?: Appointment;
  referral?: Referral;
  patientId: string;
  createdAt: string;
  urgency: "emergency" | "urgent" | "routine";
  escalated: boolean;
  needsYou: boolean;
}

const levelUrgency = (level: Appointment["triage_level"]): QueueEntry["urgency"] =>
  level === "EMERGENCY" ? "emergency" : level === "HIGH" ? "urgent" : "routine";

const FINISHED = ["CLOSED", "DECLINED", "CANCELLED", "EXPIRED"];

const APPOINTMENT_DECISION = ["REQUESTED", "PATIENT_ACCEPTED", "CONFIRMED"];

export function buildEntries(appointments: Appointment[], incoming: Referral[], outgoing: Referral[]): QueueEntry[] {
  const entries: QueueEntry[] = appointments.map((a) => ({
    key: `appt:${a.id}`, kind: "appointment", appointment: a, patientId: a.patient_id, createdAt: a.created_at,
    urgency: levelUrgency(a.triage_level), escalated: false, needsYou: APPOINTMENT_DECISION.includes(a.state),
  }));
  const referral = (r: Referral, direction: "incoming" | "outgoing"): QueueEntry => {
    const holder = holderOf("referral", r.state);
    return {
      key: `${direction === "incoming" ? "in" : "out"}:${r.id}`, kind: "referral", direction, referral: r, patientId: r.patient_id,
      createdAt: r.escalated_at ?? r.sent_at ?? r.created_at, urgency: r.urgency, escalated: r.state === "ESCALATED",
      needsYou: holder === (direction === "incoming" ? "receiver" : "sender"),
    };
  };
  return [...entries, ...incoming.map((r) => referral(r, "incoming")), ...outgoing.map((r) => referral(r, "outgoing"))];
}

const open = (e: QueueEntry) => e.kind === "referral" && !FINISHED.includes(e.referral!.state);

export function entriesForTab(entries: QueueEntry[], tab: QueueTab): QueueEntry[] {
  switch (tab) {
    case "needs": return entries.filter((e) => e.needsYou);

    case "incoming": return entries.filter((e) => e.direction === "incoming" && open(e) && holderOf("referral", e.referral!.state) === "receiver");
    case "outgoing": return entries.filter((e) => e.direction === "outgoing" && open(e));
    case "verify": return [];
  }
}

export function countsByTab(entries: QueueEntry[]): Record<QueueTab, number> {
  return { needs: entriesForTab(entries, "needs").length, incoming: entriesForTab(entries, "incoming").length, verify: 0, outgoing: entriesForTab(entries, "outgoing").length };
}

export function visibleTabs(me: UserMe | null | undefined): QueueTab[] {
  const clinician = hasRole(me, "clinician");
  const tabs: QueueTab[] = ["needs"];
  if (clinician || can(me, PERMISSIONS.referralAcknowledge)) tabs.push("incoming");
  if (clinician) tabs.push("verify", "outgoing");
  return tabs;
}

export function toQueueItem(e: QueueEntry, patients: Map<string, Pick<Patient, "given_name" | "family_name" | "name_bn">>, locale: Locale): QueueItem {
  const p = patients.get(e.patientId);
  const name = p ? [p.given_name, p.family_name].filter(Boolean).join(" ") : e.referral?.patient_name ?? "";
  return {
    id: e.key,
    patientName: name || "…",
    patientNameBn: p?.name_bn || undefined,
    reason: e.referral
      ? e.referral.reason
      : `${e.appointment!.state === "CONFIRMED" ? t(locale, "status.appointment.CONFIRMED") : t(locale, "queue.appointmentRequest")}, ${formatDhakaDateTime(e.appointment!.slot.start, locale)}`,
    urgency: e.urgency,
    escalated: e.escalated,
    escalatedAt: e.referral?.escalated_at ?? undefined,
    createdAt: e.createdAt,
  };
}
