import { ApiError, type MockApiClient, type RequestOptions } from "../api/client";
import type { UserMe } from "../auth/types";
import type {
  Appointment,
  Chart,
  ConsentRecord,
  ConsentRequest,
  DocumentMeta,
  EDVisitItem,
  ExtractionResponse,
  NotificationItem,
  Patient,
  Referral,
  Slot,
  TriageSessionDetail,
} from "../api/queries/types";
import {
  DEMO_USERS,
  INITIAL_ACCESS_REQUESTS,
  INITIAL_ADMIN_CAPACITY,
  INITIAL_ADMIN_FACILITIES,
  INITIAL_ADMIN_SCHEDULES,
  INITIAL_ADMIN_STAFF,
  INITIAL_APPOINTMENTS,
  INITIAL_AREAS,
  INITIAL_CHARTS,
  INITIAL_CONSENT_REQUESTS,
  INITIAL_CONSENTS,
  INITIAL_DOCUMENTS,
  INITIAL_ED_VISITS,
  INITIAL_EXTRACTIONS,
  INITIAL_FACILITIES,
  INITIAL_NOTIFICATIONS,
  INITIAL_PATIENTS,
  INITIAL_PRACTITIONERS,
  INITIAL_PRIOR_RESULTS,
  INITIAL_REFERRALS,
  INITIAL_SLOTS,
  INITIAL_SPECIALTIES,
  INITIAL_TRIAGE_SESSIONS,
  type DemoRoleKey,
} from "./fixtures";

const ROLE_STORAGE_KEY = "mw_static_preview_role";

function deepClone<T>(val: T): T {
  return JSON.parse(JSON.stringify(val)) as T;
}

function makeId(prefix: string): string {
  return `${prefix}-${Math.random().toString(36).slice(2, 10)}`;
}

function nowIso(): string {
  return new Date().toISOString();
}

function readStoredRole(): DemoRoleKey | null {
  if (typeof window === "undefined") return "patient";
  const raw = window.sessionStorage.getItem(ROLE_STORAGE_KEY);
  if (raw === "signed_out") return null;
  if (raw && raw in DEMO_USERS) return raw as DemoRoleKey;
  return "patient";
}

function writeStoredRole(role: DemoRoleKey | null) {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(ROLE_STORAGE_KEY, role ?? "signed_out");
}

function computeReferralActions(r: Referral, activeFacilityId?: string | null): string[] {
  const isSender = !activeFacilityId || r.sender_facility_id === activeFacilityId;
  const isReceiver = !activeFacilityId || r.receiver_facility_id === activeFacilityId;
  switch (r.state) {
    case "DRAFT":
      return isSender ? ["request_consent", "cancel"] : [];
    case "AWAITING_PATIENT_CONSENT":
      return isSender ? ["reopen_draft", "cancel"] : [];
    case "READY_FOR_SENDER_APPROVAL":
      return isSender ? ["approve", "reopen_draft", "cancel"] : [];
    case "APPROVED_BY_SENDER":
      return isSender ? ["send", "reopen_draft", "cancel"] : [];
    case "SENT":
    case "ESCALATED":
      return isReceiver ? ["acknowledge", "decline", "close_with_exception"] : ["close_with_exception"];
    case "ACKNOWLEDGED_BY_RECEIVER":
      return isReceiver ? ["start", "close_with_exception"] : [];
    case "IN_PROGRESS":
      return isReceiver ? ["record_outcome", "close_with_exception"] : [];
    case "OUTCOME_RETURNED":
      return isSender ? ["close"] : [];
    default:
      return [];
  }
}

function computeAppointmentActions(a: Appointment, isClinician: boolean): string[] {
  switch (a.state) {
    case "REQUESTED":
      return isClinician ? ["accept", "propose_alternate", "decline", "cancel"] : ["cancel"];
    case "ALTERNATE_SLOT_PROPOSED":
      return isClinician ? ["cancel"] : ["patient_accept", "patient_decline"];
    case "PATIENT_ACCEPTED":
      return isClinician ? ["accept", "decline", "cancel"] : ["cancel"];
    case "CONFIRMED":
      return isClinician ? ["complete", "cancel", "mark_no_show"] : ["cancel"];
    default:
      return [];
  }
}

const SAMPLE_LAB_SVG_DATA_URI =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="760" height="520" viewBox="0 0 760 520">
      <rect width="760" height="520" fill="#FAF7F2"/>
      <rect x="28" y="28" width="704" height="464" rx="12" fill="#FFFFFF" stroke="#DAD3C6" stroke-width="2"/>
      <rect x="28" y="28" width="704" height="72" rx="12" fill="#151A45"/>
      <text x="56" y="72" fill="#FFFFFF" font-family="Arial" font-size="22" font-weight="bold">DIAGNOSTIC LABORATORY REPORT (SAMPLE)</text>
      <text x="56" y="136" fill="#1A1B2E" font-family="Arial" font-size="16" font-weight="bold">Patient: Karim Ahmed (MWP-10482911)   |   Date: 2026-12-03</text>
      <text x="56" y="164" fill="#55586E" font-family="Arial" font-size="14">Facility: Popular Diagnostic Savar / Savar UHC Lab</text>
      <line x1="56" y1="184" x2="704" y2="184" stroke="#DAD3C6" stroke-width="1.5"/>
      <text x="56" y="226" fill="#1A1B2E" font-family="Arial" font-size="16" font-weight="bold">Test Name</text>
      <text x="360" y="226" fill="#1A1B2E" font-family="Arial" font-size="16" font-weight="bold">Result</text>
      <text x="520" y="226" fill="#1A1B2E" font-family="Arial" font-size="16" font-weight="bold">Reference Range</text>
      <rect x="46" y="246" width="668" height="46" rx="8" fill="#FBF1DC"/>
      <text x="56" y="275" fill="#1A1B2E" font-family="Arial" font-size="16">Serum Creatinine</text>
      <text x="360" y="275" fill="#C42B1C" font-family="Arial" font-size="16" font-weight="bold">1.9 mg/dL (HIGH)</text>
      <text x="520" y="275" fill="#55586E" font-family="Arial" font-size="15">0.7 - 1.3 mg/dL</text>
      <text x="56" y="330" fill="#1A1B2E" font-family="Arial" font-size="16">Fasting Blood Glucose</text>
      <text x="360" y="330" fill="#1D6B45" font-family="Arial" font-size="16" font-weight="bold">6.8 mmol/L</text>
      <text x="520" y="330" fill="#55586E" font-family="Arial" font-size="15">3.9 - 7.0 mmol/L</text>
      <text x="56" y="382" fill="#1A1B2E" font-family="Arial" font-size="16">Hemoglobin</text>
      <text x="360" y="382" fill="#1D6B45" font-family="Arial" font-size="16" font-weight="bold">13.4 g/dL</text>
      <text x="520" y="382" fill="#55586E" font-family="Arial" font-size="15">13.0 - 17.0 g/dL</text>
      <text x="56" y="454" fill="#55586E" font-family="Arial" font-size="13">Original diagnostic report scan remains unchanged beside clinician-verified values.</text>
    </svg>`
  );

class StaticStateStore {
  role: DemoRoleKey | null = readStoredRole();
  patients: Patient[] = deepClone(INITIAL_PATIENTS);
  appointments: Appointment[] = deepClone(INITIAL_APPOINTMENTS);
  referrals: Referral[] = deepClone(INITIAL_REFERRALS);
  documents: DocumentMeta[] = deepClone(INITIAL_DOCUMENTS);
  extractions: Record<string, ExtractionResponse> = deepClone(INITIAL_EXTRACTIONS);
  charts: Record<string, Chart> = deepClone(INITIAL_CHARTS);
  priorResults = deepClone(INITIAL_PRIOR_RESULTS);
  consentRequests: ConsentRequest[] = deepClone(INITIAL_CONSENT_REQUESTS);
  consents: ConsentRecord[] = deepClone(INITIAL_CONSENTS);
  notifications: NotificationItem[] = deepClone(INITIAL_NOTIFICATIONS);
  triageSessions: TriageSessionDetail[] = deepClone(INITIAL_TRIAGE_SESSIONS);
  edVisits: EDVisitItem[] = deepClone(INITIAL_ED_VISITS);
  slots: Record<string, Slot[]> = deepClone(INITIAL_SLOTS);
  adminFacilities = deepClone(INITIAL_ADMIN_FACILITIES);
  adminSchedules = deepClone(INITIAL_ADMIN_SCHEDULES);
  adminCapacity = deepClone(INITIAL_ADMIN_CAPACITY);
  adminStaff = deepClone(INITIAL_ADMIN_STAFF);
  accessRequests = deepClone(INITIAL_ACCESS_REQUESTS);
  orders: Record<string, Array<Record<string, unknown>>> = {};

  getMe(): UserMe | null {
    return this.role ? deepClone(DEMO_USERS[this.role]) : null;
  }

  setRole(next: DemoRoleKey | null) {
    this.role = next;
    writeStoredRole(next);
  }
}

export const staticStore = new StaticStateStore();

export function setDemoRole(role: DemoRoleKey | null) {
  staticStore.setRole(role);
}

export function getDemoRole(): DemoRoleKey | null {
  return staticStore.role;
}

function parseUrl(rawPath: string) {
  const cleaned = rawPath.startsWith("http") ? new URL(rawPath) : new URL(`http://local${rawPath.startsWith("/") ? rawPath : `/${rawPath}`}`);
  const pathname = cleaned.pathname.replace(/\/+$/, "") || "/";
  return { pathname, searchParams: cleaned.searchParams };
}

export function createStaticClient(): MockApiClient {
  async function request<T = unknown>(
    method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
    rawPath: string,
    reqOptions?: RequestOptions
  ): Promise<{ data: T; status: number }> {
    const { pathname, searchParams } = parseUrl(rawPath);
    const body = (reqOptions?.body ?? {}) as Record<string, unknown>;
    const me = staticStore.getMe();

    if (pathname === "/auth/me" && method === "GET") {
      if (!me) {
        throw new ApiError({ status: 401, code: "not_authenticated", message: "Signed out" });
      }
      return { data: me as unknown as T, status: 200 };
    }

    if ((pathname === "/auth/login" || pathname === "/auth/admin/login") && method === "POST") {
      const id = String(body.email ?? body.username ?? "").toLowerCase();
      if (pathname === "/auth/admin/login" || id.includes("admin")) {
        staticStore.setRole("admin");
      } else if (id.includes("receiving") || id.includes("farhana") || id.includes("dmch")) {
        staticStore.setRole("receiving");
      } else if (id.includes("staff") || id.includes("chw") || id.includes("rina")) {
        staticStore.setRole("staff");
      } else if (id.includes("doc") || id.includes("anisur") || id.includes("chamber")) {
        staticStore.setRole("clinician");
      } else {
        staticStore.setRole("patient");
      }
      return { data: staticStore.getMe() as unknown as T, status: 200 };
    }

    if (pathname === "/auth/register" && method === "POST") {
      staticStore.setRole("patient");
      return { data: staticStore.getMe() as unknown as T, status: 201 };
    }

    if (pathname === "/auth/mfa/verify" && method === "POST") {
      return { data: staticStore.getMe() as unknown as T, status: 200 };
    }

    if (pathname === "/auth/logout" && method === "POST") {
      staticStore.setRole(null);
      return { data: { ok: true } as unknown as T, status: 200 };
    }

    if (pathname === "/auth/active-facility" && method === "POST") {
      const facId = String(body.facility_id ?? "");
      if (facId === "fac-dmch") staticStore.setRole("receiving");
      else if (facId === "fac-savar") staticStore.setRole("clinician");
      return { data: { ok: true } as unknown as T, status: 200 };
    }

    if (pathname === "/directory/areas" && method === "GET") {
      const level = searchParams.get("level");
      const parent = searchParams.get("parent");
      let list = INITIAL_AREAS;
      if (level) list = list.filter((a) => a.level === level);
      if (parent) list = list.filter((a) => a.parent_id === parent);
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/directory/specialties" && method === "GET") {
      return { data: { results: INITIAL_SPECIALTIES, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/directory/facilities" && method === "GET") {
      const service = searchParams.get("service");
      let list = INITIAL_FACILITIES;
      if (service) list = list.filter((f) => f.services?.some((s) => s.code === service));
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/directory/practitioners" && method === "GET") {
      const spec = searchParams.get("specialty");
      const fac = searchParams.get("facility");
      let list = INITIAL_PRACTITIONERS;
      if (spec) list = list.filter((p) => p.specialties.some((s) => s.code === spec || s.id === spec));
      if (fac) list = list.filter((p) => p.facilities.some((f) => f.id === fac));
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    const slotsMatch = pathname.match(/^\/practitioners\/([^/]+)\/slots$/);
    if (slotsMatch && method === "GET") {
      const pracId = slotsMatch[1];
      const list = staticStore.slots[pracId] ?? INITIAL_SLOTS["prac-anisur"];
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/appointments" && method === "GET") {
      const isClin = Boolean(me && (me.roles.includes("clinician") || me.roles.includes("facility_staff")));
      const list = staticStore.appointments
        .filter((a) => (isClin ? true : !me?.patient_id || a.patient_id === me.patient_id))
        .map((a) => ({ ...a, allowed_actions: computeAppointmentActions(a, isClin) }));
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/appointments" && method === "POST") {
      const slotId = String(body.slot_id ?? "slot-a1");
      let chosenPrac = INITIAL_PRACTITIONERS[0];
      let chosenSlot: Slot = { id: slotId, start: "2026-12-06T04:00:00Z", end: "2026-12-06T04:30:00Z", state: "HELD" };
      for (const p of INITIAL_PRACTITIONERS) {
        const found = (staticStore.slots[p.id] ?? []).find((s) => s.id === slotId);
        if (found) {
          chosenPrac = p;
          found.state = "HELD";
          chosenSlot = { ...found };
          break;
        }
      }
      const created: Appointment = {
        id: makeId("appt"),
        patient_id: me?.patient_id ?? "pat-karim",
        practitioner_id: chosenPrac.id,
        practitioner_name: chosenPrac.name,
        facility_id: chosenPrac.facilities[0]?.id ?? "fac-savar",
        facility_name: chosenPrac.facilities[0]?.name ?? "Savar Upazila Health Complex",
        slot: chosenSlot,
        triage_session_id: (body.triage_session_id as string | undefined) ?? "triage-sample-1",
        triage_level: "MODERATE",
        state: "REQUESTED",
        allowed_actions: ["cancel"],
        version: 1,
        created_at: nowIso(),
        updated_at: nowIso(),
        history: [
          { action: "request", from_state: "NEW", to_state: "REQUESTED", actor: { id: me?.id ?? "user-patient-1", name: me?.display_name ?? "Karim Ahmed", role: "patient" }, at: nowIso() },
        ],
      };
      staticStore.appointments.unshift(created);
      return { data: created as unknown as T, status: 201 };
    }

    const apptDetailMatch = pathname.match(/^\/appointments\/([^/]+)$/);
    if (apptDetailMatch && method === "GET") {
      const found = staticStore.appointments.find((a) => a.id === apptDetailMatch[1]) ?? staticStore.appointments[0];
      const isClin = Boolean(me && (me.roles.includes("clinician") || me.roles.includes("facility_staff")));
      return { data: { ...found, allowed_actions: computeAppointmentActions(found, isClin) } as unknown as T, status: 200 };
    }

    const apptActionMatch = pathname.match(/^\/appointments\/([^/]+)\/actions\/([^/]+)$/);
    if (apptActionMatch && method === "POST") {
      const [, id, action] = apptActionMatch;
      const item = staticStore.appointments.find((a) => a.id === id);
      if (!item) throw new ApiError({ status: 404, code: "not_found", message: "Appointment not found" });
      const prev = item.state;
      const map: Record<string, string> = {
        accept: "CONFIRMED",
        decline: "DECLINED",
        propose_alternate: "ALTERNATE_SLOT_PROPOSED",
        patient_accept: "PATIENT_ACCEPTED",
        patient_decline: "CANCELLED",
        cancel: "CANCELLED",
        complete: "COMPLETED",
        mark_no_show: "NO_SHOW",
      };
      item.state = map[action] ?? item.state;
      item.version += 1;
      item.updated_at = nowIso();
      if (body.reason) item.decline_reason = String(body.reason);
      item.history.push({
        action,
        from_state: prev,
        to_state: item.state,
        actor: { id: me?.id ?? "user", name: me?.display_name ?? "User", role: me?.roles[0] ?? "clinician" },
        at: nowIso(),
        reason: body.reason ? String(body.reason) : undefined,
      });
      const isClin = Boolean(me && (me.roles.includes("clinician") || me.roles.includes("facility_staff")));
      item.allowed_actions = computeAppointmentActions(item, isClin);
      return { data: deepClone(item) as unknown as T, status: 200 };
    }

    if (pathname === "/referrals" && method === "GET") {
      const dir = searchParams.get("direction");
      const st = searchParams.get("state");
      const facId = me?.active_facility?.id;
      let list = staticStore.referrals;
      if (dir === "incoming" && facId) {
        const matched = list.filter((r) => r.receiver_facility_id === facId);
        list = matched.length > 0 ? matched : list.filter((r) => r.state === "SENT" || r.state === "ACKNOWLEDGED_BY_RECEIVER" || r.state === "IN_PROGRESS");
      } else if (dir === "outgoing" && facId) {
        list = list.filter((r) => r.sender_facility_id === facId);
      }
      if (st) list = list.filter((r) => r.state === st);
      const shaped = list.map((r) => ({ ...r, allowed_actions: computeReferralActions(r, facId) }));
      return { data: { results: shaped, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/referrals" && method === "POST") {
      const patient = staticStore.patients.find((p) => p.id === body.patient_id) ?? staticStore.patients[0];
      const recv = INITIAL_FACILITIES.find((f) => f.id === body.receiver_facility_id) ?? INITIAL_FACILITIES[1];
      const code = `MW-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
      const crId = makeId("cr");
      const created: Referral = {
        id: makeId("ref"),
        reference_code: code,
        provisional_code: `SAV-${code.slice(3)}`,
        urgency: (body.urgency as Referral["urgency"]) ?? "routine",
        emergency_mode: false,
        reason: String(body.reason ?? "Specialist evaluation requested"),
        patient_id: patient.id,
        patient_name: `${patient.given_name} ${patient.family_name ?? ""}`.trim(),
        patient_system_id: patient.system_id,
        patient_has_account: patient.has_account,
        consent_request_id: crId,
        sender_facility_id: me?.active_facility?.id ?? "fac-savar",
        sender_facility_name: me?.active_facility?.name ?? "Savar Upazila Health Complex",
        sender_practitioner_name: me?.display_name ?? "Dr. Anisur Rahman",
        receiver_facility_id: recv.id,
        receiver_facility_name: recv.name,
        state: "DRAFT",
        allowed_actions: ["request_consent", "cancel"],
        version: 1,
        consent_state: "not_requested",
        summary: {
          sections: [
            {
              name: "Draft Summary",
              statements: [{ text: String(body.reason ?? "Clinical handover summary prepared for review."), source_refs: [] }],
            },
          ],
        },
        created_at: nowIso(),
        updated_at: nowIso(),
        history: [],
      };
      staticStore.referrals.unshift(created);
      staticStore.consentRequests.unshift({
        id: crId,
        patient_id: patient.id,
        recipient_facility_id: recv.id,
        recipient_facility_name: recv.name,
        recipient_practitioner_name: null,
        purpose: created.reason,
        categories: ["Referral summary", "Lab reports"],
        content_hash: makeId("hash"),
        state: "PENDING",
        created_at: nowIso(),
      });
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    if (pathname === "/referrals/emergency" && method === "POST") {
      const recv = INITIAL_FACILITIES.find((f) => f.id === body.facility_id) ?? INITIAL_FACILITIES[1];
      const prov = String(body.provisional_code ?? `EMG-${Math.random().toString(36).slice(2, 6).toUpperCase()}`);
      const refCode = `MW-${prov.slice(-4).toUpperCase()}`;
      const created: Referral = {
        id: makeId("ref-emg"),
        reference_code: refCode,
        provisional_code: prov,
        urgency: (body.urgency as Referral["urgency"]) ?? "emergency",
        emergency_mode: true,
        reason: String(body.reason ?? "Emergency transfer"),
        patient_id: "pat-malek",
        patient_name: String(body.unverified_description ?? "Unidentified Emergency Patient"),
        sender_facility_id: me?.active_facility?.id ?? "fac-savar",
        sender_facility_name: me?.active_facility?.name ?? "Savar Upazila Health Complex",
        sender_practitioner_name: me?.display_name ?? "Emergency Desk",
        receiver_facility_id: recv.id,
        receiver_facility_name: recv.name,
        state: "SENT",
        allowed_actions: ["acknowledge", "decline", "close_with_exception"],
        version: 1,
        consent_state: "emergency_exception_pending_policy",
        summary: {
          sections: [
            {
              name: "Five-Field Emergency Dataset",
              statements: [
                { text: `Reason: ${String(body.reason ?? "")}`, source_refs: [] },
                { text: `Treatment given: ${String(body.treatment_given ?? "None recorded")}`, source_refs: [] },
              ],
            },
          ],
        },
        sent_at: nowIso(),
        created_at: nowIso(),
        updated_at: nowIso(),
        history: [
          { action: "send", from_state: "NEW", to_state: "SENT", actor: { id: me?.id ?? "staff", name: me?.display_name ?? "Emergency Staff", role: "clinician" }, at: nowIso() },
        ],
      };
      staticStore.referrals.unshift(created);
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    if (pathname === "/referrals/partial-intake" && method === "POST") {
      const prov = String(body.provisional_code ?? "SAV-0000").replace(/^MW-REF:/i, "");
      const created: Referral = {
        id: makeId("ref-part"),
        reference_code: `MW-${prov.slice(-4).toUpperCase()}`,
        provisional_code: prov,
        urgency: (body.urgency as Referral["urgency"]) ?? "urgent",
        emergency_mode: false,
        is_partial: true,
        completeness_status: "PARTIAL",
        missing_fields: ["sender_clinical_summary", "prior_lab_reports"],
        reason: String(body.reason ?? "Partial intake from printed QR slip"),
        patient_id: "pat-malek",
        patient_name: String(body.patient_name ?? "Walk-in QR Patient"),
        sender_facility_id: "fac-savar",
        sender_facility_name: "Offline Sending Facility (Pending Sync)",
        receiver_facility_id: me?.active_facility?.id ?? "fac-dmch",
        receiver_facility_name: me?.active_facility?.name ?? "Dhaka Medical College Hospital",
        state: "ACKNOWLEDGED_BY_RECEIVER",
        allowed_actions: ["start", "close_with_exception"],
        version: 1,
        consent_state: "active",
        summary: { sections: [] },
        acknowledged_at: nowIso(),
        created_at: nowIso(),
        updated_at: nowIso(),
        history: [],
      };
      staticStore.referrals.unshift(created);
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    const byRefMatch = pathname.match(/^\/referrals\/by-reference\/([^/]+)$/);
    if (byRefMatch && method === "GET") {
      const rawCode = decodeURIComponent(byRefMatch[1]).replace(/^MW-REF:/i, "").toUpperCase();
      const found = staticStore.referrals.find(
        (r) => r.reference_code.toUpperCase() === rawCode || (r.provisional_code ?? "").toUpperCase() === rawCode
      );
      if (!found) throw new ApiError({ status: 404, code: "not_found", message: "Referral code not found" });
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    const refDetailMatch = pathname.match(/^\/referrals\/([^/]+)$/);
    if (refDetailMatch && method === "GET") {
      const found = staticStore.referrals.find((r) => r.id === refDetailMatch[1]) ?? staticStore.referrals[0];
      return {
        data: { ...deepClone(found), allowed_actions: computeReferralActions(found, me?.active_facility?.id) } as unknown as T,
        status: 200,
      };
    }

    if (refDetailMatch && method === "PATCH") {
      const found = staticStore.referrals.find((r) => r.id === refDetailMatch[1]);
      if (!found) throw new ApiError({ status: 404, code: "not_found", message: "Referral not found" });
      if (body.reason) found.reason = String(body.reason);
      if (body.urgency) found.urgency = body.urgency as Referral["urgency"];
      if (body.summary) found.summary = body.summary as Referral["summary"];
      found.version += 1;
      found.updated_at = nowIso();
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    const refDraftMatch = pathname.match(/^\/referrals\/([^/]+)\/generate-draft$/);
    if (refDraftMatch && method === "POST") {
      const found = staticStore.referrals.find((r) => r.id === refDraftMatch[1]);
      if (found) {
        found.summary = {
          sections: [
            {
              name: "Sample Handover Summary",
              statements: [
                { text: found.reason, source_refs: ["enc-1"] },
                { text: "Prior verified lab reports attached for receiving clinician review.", source_refs: ["doc-cbc"] },
              ],
            },
          ],
        };
        found.version += 1;
        found.updated_at = nowIso();
      }
      return { data: { status: "ready" } as unknown as T, status: 200 };
    }

    const refActionMatch = pathname.match(/^\/referrals\/([^/]+)\/actions\/([^/]+)$/);
    if (refActionMatch && method === "POST") {
      const [, id, action] = refActionMatch;
      const item = staticStore.referrals.find((r) => r.id === id);
      if (!item) throw new ApiError({ status: 404, code: "not_found", message: "Referral not found" });
      const prev = item.state;
      const map: Record<string, string> = {
        request_consent: "AWAITING_PATIENT_CONSENT",
        use_existing_consent: "READY_FOR_SENDER_APPROVAL",
        reopen_draft: "DRAFT",
        approve: "APPROVED_BY_SENDER",
        send: "SENT",
        acknowledge: "ACKNOWLEDGED_BY_RECEIVER",
        decline: "DECLINED",
        start: "IN_PROGRESS",
        record_outcome: "OUTCOME_RETURNED",
        close: "CLOSED",
        close_with_exception: "CLOSED",
        cancel: "CANCELLED",
      };
      item.state = map[action] ?? item.state;
      if (action === "request_consent") item.consent_state = "pending";
      if (action === "send") item.sent_at = nowIso();
      if (action === "acknowledge") item.acknowledged_at = nowIso();
      if (action === "record_outcome") {
        item.outcome = {
          summary: String(body.summary ?? body.outcome ?? "Specialist consultation completed and follow-up plan returned."),
          follow_up_plan: String(body.follow_up_plan ?? "Continue follow-up at primary facility."),
        };
      }
      if (body.reason) item.decline_reason = String(body.reason);
      item.version += 1;
      item.updated_at = nowIso();
      item.history.push({
        action,
        from_state: prev,
        to_state: item.state,
        actor: { id: me?.id ?? "user", name: me?.display_name ?? "Clinician", role: me?.roles[0] ?? "clinician" },
        at: nowIso(),
        reason: body.reason ? String(body.reason) : undefined,
      });
      item.allowed_actions = computeReferralActions(item, me?.active_facility?.id);
      return { data: deepClone(item) as unknown as T, status: 200 };
    }

    if (pathname === "/patients" && method === "GET") {
      const q = (searchParams.get("q") ?? "").trim().toLowerCase();
      let list = staticStore.patients;
      if (q) {
        list = list.filter(
          (p) =>
            p.given_name.toLowerCase().includes(q) ||
            (p.family_name ?? "").toLowerCase().includes(q) ||
            (p.name_bn ?? "").includes(q) ||
            (p.system_id ?? "").toLowerCase().includes(q) ||
            (p.phone ?? "").includes(q)
        );
      }
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/patients" && method === "POST") {
      const sysId = `MWP-${Math.floor(10000000 + Math.random() * 89999999)}`;
      const created: Patient = {
        id: makeId("pat"),
        system_id: sysId,
        has_account: Boolean(body.phone),
        given_name: String(body.given_name ?? "New"),
        family_name: body.family_name ? String(body.family_name) : "",
        name_bn: body.name_bn ? String(body.name_bn) : undefined,
        sex: String(body.sex ?? "unknown"),
        estimated_age: typeof body.estimated_age === "number" ? body.estimated_age : null,
        phone: body.phone ? String(body.phone) : "",
        area_id: body.area_id ? String(body.area_id) : "area-up-savar",
        identifiers: [{ id: makeId("id"), system: "system_id", value: sysId, verified: true }],
        version: 1,
      };
      staticStore.patients.unshift(created);
      staticStore.charts[created.id] = {
        patient_id: created.id,
        encounters: [],
        active_allergies: [],
        active_medications: [],
        active_problems: [],
        documents: [],
        triage_sessions: [],
      };
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    const patChartMatch = pathname.match(/^\/patients\/([^/]+)\/chart$/);
    if (patChartMatch && method === "GET") {
      const pid = patChartMatch[1];
      const chart = staticStore.charts[pid] ?? {
        patient_id: pid,
        encounters: [],
        active_allergies: [],
        active_medications: [],
        active_problems: [],
        documents: staticStore.documents.filter((d) => d.patient_id === pid),
        triage_sessions: [],
      };
      chart.documents = staticStore.documents.filter((d) => d.patient_id === pid);
      return { data: deepClone(chart) as unknown as T, status: 200 };
    }

    const patEncMatch = pathname.match(/^\/patients\/([^/]+)\/encounters$/);
    if (patEncMatch && method === "POST") {
      const pid = patEncMatch[1];
      const enc = {
        id: makeId("enc"),
        patient_id: pid,
        facility_id: String(body.facility_id ?? me?.active_facility?.id ?? "fac-savar"),
        facility_name: me?.active_facility?.name ?? "Savar Upazila Health Complex",
        practitioner_name: me?.display_name ?? "Dr. Anisur Rahman",
        period_start: String(body.period_start ?? nowIso()),
        encounter_type: String(body.encounter_type ?? "outpatient"),
        reason: String(body.reason ?? "Outpatient consultation"),
        observations: [],
      };
      if (!staticStore.charts[pid]) {
        staticStore.charts[pid] = { patient_id: pid, encounters: [], documents: [], triage_sessions: [] };
      }
      staticStore.charts[pid].encounters.unshift(enc);
      return { data: enc as unknown as T, status: 201 };
    }

    const patResMatch = pathname.match(/^\/patients\/([^/]+)\/results$/);
    if (patResMatch && method === "GET") {
      const pid = patResMatch[1];
      const results = (staticStore.priorResults[pid] ?? []).map((r) => ({ ...r, verified: true }));
      const grouped = results.map((r) => ({ test_name: r.display_name, code: r.code, results: [r] }));
      return { data: { patient_id: pid, results, timeline: grouped } as unknown as T, status: 200 };
    }

    const patDupMatch = pathname.match(/^\/patients\/([^/]+)\/duplicate-candidates$/);
    if (patDupMatch && method === "GET") {
      return { data: { results: [], next_cursor: null } as unknown as T, status: 200 };
    }

    const patDetailMatch = pathname.match(/^\/patients\/([^/]+)$/);
    if (patDetailMatch && method === "GET") {
      const found = staticStore.patients.find((p) => p.id === patDetailMatch[1]) ?? staticStore.patients[0];
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    if (pathname === "/documents" && method === "POST") {
      const pid = body instanceof FormData ? String(body.get("patient_id") ?? "pat-karim") : String(body.patient_id ?? "pat-karim");
      const file = body instanceof FormData ? (body.get("file") as File | null) : null;
      const docId = makeId("doc");
      const meta: DocumentMeta = {
        id: docId,
        patient_id: pid,
        original_filename: file?.name ?? "Uploaded_Lab_Report.pdf",
        content_type: file?.type || "application/pdf",
        size: file?.size || 184320,
        state: "EXTRACTED_UNVERIFIED",
        fields_count: 1,
        positive_count: 0,
        uploaded_by_role: me?.roles[0] ?? "patient",
        created_at: nowIso(),
      };
      staticStore.documents.unshift(meta);
      staticStore.extractions[docId] = {
        document_id: docId,
        state: "EXTRACTED_UNVERIFIED",
        raw_text: `Sample uploaded file: ${meta.original_filename}`,
        fields: [
          {
            id: makeId("ef"),
            name: "Blood Glucose",
            value: "6.4",
            unit: "mmol/L",
            reference_range: "3.9-7.0",
            interpretation: "normal",
            observed_date: "2026-12-04",
            lab: "Sample Lab",
            confidence: 0.93,
            page: 1,
            bbox: [0.1, 0.25, 0.85, 0.35],
            status: "pending",
          },
        ],
      };
      return { data: deepClone(meta) as unknown as T, status: 201 };
    }

    const docDownloadMatch = pathname.match(/^\/documents\/([^/]+)\/download-link$/);
    if (docDownloadMatch && method === "POST") {
      return {
        data: {
          document_id: docDownloadMatch[1],
          url: SAMPLE_LAB_SVG_DATA_URI,
          expires_at: new Date(Date.now() + 3600_000).toISOString(),
        } as unknown as T,
        status: 200,
      };
    }

    const docExtractMatch = pathname.match(/^\/documents\/([^/]+)\/extraction$/);
    if (docExtractMatch && method === "GET") {
      const ext = staticStore.extractions[docExtractMatch[1]] ?? INITIAL_EXTRACTIONS["doc-creat"];
      return { data: deepClone(ext) as unknown as T, status: 200 };
    }

    const docVerifyMatch = pathname.match(/^\/documents\/([^/]+)\/extraction\/(verify|reject)$/);
    if (docVerifyMatch && method === "POST") {
      const [, docId, kind] = docVerifyMatch;
      const doc = staticStore.documents.find((d) => d.id === docId);
      const ext = staticStore.extractions[docId];
      if (doc) {
        doc.state = kind === "verify" ? "VERIFIED" : "REJECTED";
        if (doc.ai_report) doc.ai_report.verified = kind === "verify";
      }
      if (ext) {
        ext.state = kind === "verify" ? "VERIFIED" : "REJECTED";
        ext.fields = ext.fields.map((f) => ({ ...f, status: kind === "verify" ? "accepted" : "rejected" }));
      }
      return { data: { status: doc?.state ?? "VERIFIED" } as unknown as T, status: 200 };
    }

    const docDetailMatch = pathname.match(/^\/documents\/([^/]+)$/);
    if (docDetailMatch && method === "GET") {
      const doc = staticStore.documents.find((d) => d.id === docDetailMatch[1]) ?? staticStore.documents[0];
      return { data: deepClone(doc) as unknown as T, status: 200 };
    }

    if (pathname === "/consents" && method === "GET") {
      const pid = me?.patient_id ?? "pat-karim";
      return {
        data: {
          consents: staticStore.consents.filter((c) => c.patient_id === pid),
          pending_requests: staticStore.consentRequests.filter((r) => r.patient_id === pid),
        } as unknown as T,
        status: 200,
      };
    }

    const crDetailMatch = pathname.match(/^\/consent-requests\/([^/]+)$/);
    if (crDetailMatch && method === "GET") {
      const req = staticStore.consentRequests.find((r) => r.id === crDetailMatch[1]) ?? staticStore.consentRequests[0];
      return { data: deepClone(req) as unknown as T, status: 200 };
    }

    const crActionMatch = pathname.match(/^\/consent-requests\/([^/]+)\/(grant|refuse)$/);
    if (crActionMatch && method === "POST") {
      const [, id, kind] = crActionMatch;
      const req = staticStore.consentRequests.find((r) => r.id === id);
      if (req) {
        req.state = kind === "grant" ? "GRANTED" : "REFUSED";
        if (kind === "grant") {
          staticStore.consents.unshift({
            id: makeId("con"),
            patient_id: req.patient_id,
            recipient_facility_id: req.recipient_facility_id,
            recipient_facility_name: req.recipient_facility_name,
            purpose: req.purpose,
            categories: req.categories,
            content_hash: req.content_hash,
            method: "in_app",
            state: "ACTIVE",
            revoked_at: null,
            created_at: nowIso(),
          });
          const linkedRef = staticStore.referrals.find((r) => r.consent_request_id === id);
          if (linkedRef) {
            linkedRef.state = "READY_FOR_SENDER_APPROVAL";
            linkedRef.consent_state = "active";
          }
        }
      }
      return { data: deepClone(req) as unknown as T, status: 200 };
    }

    const assistedConsentMatch = pathname.match(/^\/consents\/requests\/([^/]+)\/record-assisted$/);
    if (assistedConsentMatch && method === "POST") {
      const id = assistedConsentMatch[1];
      const req = staticStore.consentRequests.find((r) => r.id === id);
      if (req) req.state = "GRANTED";
      const linkedRef = staticStore.referrals.find((r) => r.consent_request_id === id);
      if (linkedRef) {
        linkedRef.state = "READY_FOR_SENDER_APPROVAL";
        linkedRef.consent_state = "active";
        linkedRef.version += 1;
      }
      return { data: { status: "GRANTED" } as unknown as T, status: 200 };
    }

    const conRevokeMatch = pathname.match(/^\/consents\/([^/]+)\/revoke$/);
    if (conRevokeMatch && method === "POST") {
      const con = staticStore.consents.find((c) => c.id === conRevokeMatch[1]);
      if (con) {
        con.state = "REVOKED";
        con.revoked_at = nowIso();
      }
      return { data: deepClone(con) as unknown as T, status: 200 };
    }

    if (pathname === "/notifications" && method === "GET") {
      return { data: { results: staticStore.notifications, next_cursor: null } as unknown as T, status: 200 };
    }

    const notifReadMatch = pathname.match(/^\/notifications\/([^/]+)\/read$/);
    if (notifReadMatch && method === "POST") {
      const n = staticStore.notifications.find((x) => x.id === notifReadMatch[1]);
      if (n) {
        n.state = "READ";
        n.read_at = nowIso();
      }
      return { data: deepClone(n) as unknown as T, status: 200 };
    }

    if (pathname === "/triage/sessions" && method === "GET") {
      return { data: { results: staticStore.triageSessions, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/triage/sessions" && method === "POST") {
      const created: TriageSessionDetail = {
        ...deepClone(INITIAL_TRIAGE_SESSIONS[0]),
        id: makeId("triage"),
        state: "ACTIVE",
        language: (body.language as "bn" | "en") ?? "bn",
        mode: (body.mode as "voice" | "text") ?? "text",
        started_at: nowIso(),
        ended_at: null,
        turns: [],
      };
      staticStore.triageSessions.unshift(created);
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    const triageDetailMatch = pathname.match(/^\/triage\/sessions\/([^/]+)$/);
    if (triageDetailMatch && method === "GET") {
      const found = staticStore.triageSessions.find((s) => s.id === triageDetailMatch[1]) ?? staticStore.triageSessions[0];
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    const triageConfirmMatch = pathname.match(/^\/triage\/sessions\/([^/]+)\/summary\/confirm$/);
    if (triageConfirmMatch && method === "POST") {
      const found = staticStore.triageSessions.find((s) => s.id === triageConfirmMatch[1]) ?? staticStore.triageSessions[0];
      found.state = "CONFIRMED_BY_PATIENT";
      if (found.summary) {
        found.summary.patient_confirmed_at = nowIso();
        if (body.edits) found.summary.patient_edits = body.edits as Record<string, string>;
      }
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    if (pathname === "/ed-visits" && method === "GET") {
      const st = searchParams.get("state");
      let list = staticStore.edVisits;
      if (st) list = list.filter((v) => v.state === st);
      return { data: { results: list, next_cursor: null } as unknown as T, status: 200 };
    }

    if (pathname === "/ed-visits" && method === "POST") {
      const created: EDVisitItem = {
        id: makeId("ed"),
        facility_id: me?.active_facility?.id ?? "fac-savar",
        facility_name: me?.active_facility?.name ?? "Savar Upazila Health Complex",
        patient_id: String(body.patient_id ?? "pat-malek"),
        patient_name: String(body.patient_name ?? "Emergency Arrival"),
        chief_complaint: String(body.chief_complaint ?? "Acute symptoms"),
        arrival_mode: (body.arrival_mode as EDVisitItem["arrival_mode"]) ?? "WALK_IN",
        state: "ARRIVED",
        triage_category: "ORANGE",
        arrived_at: nowIso(),
        observations: [],
        version: 1,
        allowed_actions: ["triage", "start_care", "transfer"],
        created_at: nowIso(),
      };
      staticStore.edVisits.unshift(created);
      return { data: deepClone(created) as unknown as T, status: 201 };
    }

    const edDetailMatch = pathname.match(/^\/ed-visits\/([^/]+)$/);
    if (edDetailMatch && method === "GET") {
      const found = staticStore.edVisits.find((v) => v.id === edDetailMatch[1]) ?? staticStore.edVisits[0];
      return { data: deepClone(found) as unknown as T, status: 200 };
    }

    const edActionMatch = pathname.match(/^\/ed-visits\/([^/]+)\/actions\/([^/]+)$/);
    if (edActionMatch && method === "POST") {
      const [, id, action] = edActionMatch;
      const item = staticStore.edVisits.find((v) => v.id === id);
      if (item) {
        const map: Record<string, EDVisitItem["state"]> = {
          triage: "TRIAGED",
          start_care: "UNDER_CARE",
          admit: "ADMITTED",
          discharge: "DISCHARGED",
          transfer: "TRANSFERRED",
          mark_left: "LEFT",
          mark_died: "DIED",
        };
        item.state = map[action] ?? item.state;
        item.version += 1;
        item.allowed_actions = item.state === "TRIAGED" ? ["start_care", "admit", "transfer"] : item.state === "UNDER_CARE" ? ["discharge", "admit", "transfer"] : [];
      }
      return { data: deepClone(item) as unknown as T, status: 200 };
    }

    const encOrdersMatch = pathname.match(/^\/encounters\/([^/]+)\/orders$/);
    if (encOrdersMatch && method === "GET") {
      return { data: { orders: staticStore.orders[encOrdersMatch[1]] ?? [] } as unknown as T, status: 200 };
    }
    if (encOrdersMatch && method === "POST") {
      const encId = encOrdersMatch[1];
      const order = {
        id: makeId("ord"),
        encounter_id: encId,
        patient_id: "pat-karim",
        test_name: String(body.test_name ?? "Serum Creatinine"),
        code: String(body.code ?? "CREAT"),
        notes: String(body.notes ?? ""),
        priority: String(body.priority ?? "ROUTINE"),
        status: "PLACED",
        ordered_by_name: me?.display_name ?? "Dr. Anisur Rahman",
        created_at: nowIso(),
      };
      staticStore.orders[encId] = [order, ...(staticStore.orders[encId] ?? [])];
      return {
        data: {
          order,
          recent_results: [
            { id: "pr-3", test_name: "Serum Creatinine", code: "CREAT", value: "1.9", unit: "mg/dL", observed_date: "2026-12-03", days_ago: 2, facility_name: "Popular Diagnostic Savar", verified: true },
          ],
          advisory: "A similar test was recorded 2 days ago at Popular Diagnostic Savar.",
        } as unknown as T,
        status: 201,
      };
    }

    if (pathname === "/access-requests" && method === "POST") {
      const reqItem = {
        id: makeId("ar"),
        name: String(body.name ?? "Clinician Applicant"),
        bmdc_registration_number: String(body.bmdc_registration_number ?? "BMDC-A-00000"),
        contact: String(body.contact ?? "+8801700000000"),
        chamber_name: body.chamber_name ? String(body.chamber_name) : undefined,
        status: "PENDING" as const,
        created_at: nowIso(),
      };
      staticStore.accessRequests.unshift(reqItem);
      return { data: { reference: reqItem.id, status: "PENDING" } as unknown as T, status: 201 };
    }

    if (pathname === "/admin/facilities" && method === "GET") {
      return { data: { results: staticStore.adminFacilities, next_cursor: null } as unknown as T, status: 200 };
    }
    if (pathname === "/admin/schedules" && method === "GET") {
      return { data: { results: staticStore.adminSchedules, next_cursor: null } as unknown as T, status: 200 };
    }
    if (pathname === "/admin/capacity-reports" && method === "GET") {
      return { data: { results: staticStore.adminCapacity, next_cursor: null } as unknown as T, status: 200 };
    }
    if (pathname === "/admin/staff" && method === "GET") {
      return { data: { results: staticStore.adminStaff, next_cursor: null } as unknown as T, status: 200 };
    }
    if (pathname === "/admin/permissions" && method === "GET") {
      return {
        data: {
          results: [
            { code: "schedule.manage", description: "Manage appointments and schedules" },
            { code: "referral.create", description: "Create referrals and register patients" },
            { code: "referral.acknowledge", description: "Acknowledge incoming referrals" },
            { code: "emergency.create", description: "Submit emergency referrals" },
            { code: "ed.manage", description: "Manage emergency department arrivals" },
          ],
          next_cursor: null,
        } as unknown as T,
        status: 200,
      };
    }
    if (pathname === "/admin/access-requests" && method === "GET") {
      return { data: { results: staticStore.accessRequests, next_cursor: null } as unknown as T, status: 200 };
    }

    return { data: { ok: true, results: [] } as unknown as T, status: 200 };
  }

  return {
    request,
    get: <T = unknown>(path: string, opts?: RequestOptions) => request<T>("GET", path, opts),
    post: <T = unknown>(path: string, opts?: RequestOptions) => request<T>("POST", path, opts),
    patch: <T = unknown>(path: string, opts?: RequestOptions) => request<T>("PATCH", path, opts),
    delete: <T = unknown>(path: string, opts?: RequestOptions) => request<T>("DELETE", path, opts),
  };
}
