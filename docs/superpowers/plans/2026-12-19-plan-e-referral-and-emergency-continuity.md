# Plan E1: Access Hardening, Referral Booking, Referral Packet and Emergency Continuity: Implementation Plan (rev 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- Close the existing record-access holes first. Today any clinician can read any chart, and a referral in any state counts as a care relationship.
- The sending doctor, or the receiving desk, books the receiving doctor's serial from inside a referral. The patient gets an SMS.
- The receiving doctor opens a **referral packet** with the dated results it covers, the triage summary and, when consent allows, the AI report summary.
- On the emergency path, after the unchanged 999 instruction, the agent names integrated emergency departments and their phone numbers.
- A repeat emergency visit at the **same** hospital shows the patient's known history.

**Architecture:** This builds on existing modules:
- `referrals`, `consent`, `records`, `documents.PatientReportHistory` and `directory`
- `identity.relationship.has_care_relationship`, which becomes the single access rule
- Plan A's serial services

The plan adds one field, `Referral.record_refs`, and one FK, `Appointment.referral`.

**Tech Stack:** Django/DRF, PostgreSQL, Next.js.

**Spec:** `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` §8 (D15–D18). **Review:** `docs/superpowers/reviews/2026-12-19-egm-review-plan-e.md`.

**Prerequisite:** Run Task 0 access hardening before exposing new patient data. Task 1 onward requires Plan A Tasks 1–9 merged. Integrate referral links with Plan B when enabled; a call link alone never grants chart access. Keep Tasks 1–5 outside the front-desk MVP.

**Out of scope (Plan E2, later):**
- referrals to doctors outside the platform, as a separate `ExternalReferral` model, never a nullable `receiver_facility`
- live emergency-department capacity, which waits until the `CapacityReport.reported_value` schema and the way departments report are decided
- continuity across hospitals (see Open decisions)

## Traceability

| Decision | Where |
|---|---|
| D15 (chamber doctors, by tier) | Task 2, receiver role check |
| D16 (tier rule) | Task 2: a referral booking **skips** the tier rule. The sending doctor has already chosen. Recorded in the audit `detail.tier_rule="skipped_referral"` and tested. |
| D17 (referral carries information) | Tasks 0, 2, 3 |
| D18 (emergency continuity) | Tasks 4, 5. Same hospital only. |

## Global Constraints

- **Tests:**
  - Backend: from `backend/`, run `uv run pytest <path>` (paths relative to `backend/`).
  - Frontend: from the repo root, run `npm run typecheck`.
- **One access rule.** Every clinician or staff read of patient data requires `has_care_relationship(patient, facility_ids_of(user))`. The referral packet is the only extra path, and consent limits it.
- **Post-consent referral states:** `POST_CONSENT_STATES = ("READY_FOR_SENDER_APPROVAL", "APPROVED_BY_SENDER", "SENT", "ESCALATED", "ACKNOWLEDGED_BY_RECEIVER", "IN_PROGRESS", "OUTCOME_RECORDED", "OUTCOME_RETURNED")`. It lives in `apps/referrals/models.py` and is imported everywhere it is needed.
  - The sender facility keeps its relationship in every state, because it created the referral.
  - The receiver facility gets a relationship only in these states.
- **Allowed booking states:** `APPROVED_BY_SENDER`, `SENT`, `ESCALATED`, `ACKNOWLEDGED_BY_RECEIVER`, `IN_PROGRESS`.
- **Valid consent** means `referral.consent.state == "ACTIVE"` and `referral.consent.content_hash == referral.content_hash`. The consent category for reports is the literal `"reports"`.
- **The packet never tells a doctor to skip a test.** Fixed copy: "আগের পরীক্ষার ফলাফল (তারিখসহ)। কোন পরীক্ষা আবার করতে হবে তা চিকিৎসকের সিদ্ধান্ত।" ("Earlier test results, with dates. Which tests to repeat is the doctor's decision.") The English copy is in the same i18n file.
- **Who can book from a referral:**
  - an active clinician member of `referral.sender_facility`;
  - a member of `referral.receiver_facility` holding `schedule.manage` (this includes facility admins, matching Plan A's desk rule).
- **Who can read the packet:** an active clinician member of `receiver_facility`, or the `receiver_practitioner` user.
- **SMS** bodies pass `validate_sms_body_non_clinical`. WebSocket and notification payloads carry ids only.

## Review Focus

1. **The receiver facility before consent** (`AWAITING_PATIENT_CONSENT`). Expected: no chart, no triage summary, no packet, no booking. *Tests:* Task 0 `test_receiver_no_chart_access_before_consent`; Task 2 `test_no_booking_before_consent`; Task 3 `test_packet_forbidden_before_consent`.
2. **A clinician at an unrelated facility opens a chart.** Expected: 404. *Test:* Task 0 `test_chart_requires_care_relationship`.
3. **Booking from a referral used as a back door to the chart.** Expected: a referral booking grants no chart access until check-in. Withdrawn consent cancels the booking. *Tests:* Task 2 `test_referral_booking_does_not_grant_chart_access`, `test_consent_withdrawal_cancels_referral_booking`.
4. **A double-click on "Book serial".** Expected: exactly one appointment. *Test:* Task 2 `test_referral_booking_idempotent` and `test_one_active_appointment_per_referral`.
5. **The emergency-options query fails.** Expected: the 999 instruction is still spoken, byte-identical. *Test:* Task 4 `test_options_failure_still_speaks_999`.

## Open decisions for the owner (not built here)

1. **Cross-hospital emergency history.** Possible ways: a standing emergency-sharing consent the patient holds, or an audited break-glass flow. Both widen access, so each needs your decision.
2. **Completed appointments grant permanent access today** (`relationship.py:20`). E1 changes only referral-sourced appointments. Should all access expire, for example 12 months after the last visit?

---

## Tasks

### Task 0: Access hardening and `record_refs`

**Files:**
- Modify:
  - `backend/apps/identity/relationship.py`
  - `backend/apps/identity/selectors.py` (`get_patient_by_public_id` lines 14-28; the referral branch at lines 49-50)
  - `backend/apps/triage/services.py:81-91` (the referral branch)
  - `backend/apps/referrals/models.py` (`POST_CONSENT_STATES`; `record_refs = JSONField(default=list)`, included in `compute_content_hash`)
  - `backend/apps/referrals/services.py` and `serializers.py` (accept `record_refs` on create)
- Create: `backend/apps/referrals/migrations/0006_referral_record_refs.py` (depends on `0005_referral_triage_session_id`)
- Test: `backend/tests/test_access_hardening.py`

**Rules:**
- **Patient lookup:** `get_patient_by_public_id(user, public_id)` keeps its patient-self branch. For staff, it additionally requires `has_care_relationship(patient, user_facility_ids)`, and otherwise raises `NotFoundError`. `search_patients` is unchanged: search shows identity only, not the chart.
- **Referral branch:** in all three places, the referral branch becomes `Q(sender_facility_id__in=ids) | Q(receiver_facility_id__in=ids, state__in=POST_CONSENT_STATES)`.
- **Appointment branch:** add the rule and regression test in Task 1 alongside the FK: a referral appointment counts only in `CHECKED_IN`, `IN_PROGRESS` or `COMPLETED`. No runtime schema guard.
- **`record_refs` format:** a list of `"observation:<public_id>"`, `"encounter:<public_id>"` or `"document:<public_id>"`. The serializer rejects refs that don't belong to the referral's patient (400).

**Stop rule:** if an existing test breaks because a flow depended on open chart access, such as a desk opening a chart before the first booking, stop. Report the flow to the owner. Do not loosen the rule.

- [ ] **Step 1: Write the failing tests**
  - `test_chart_requires_care_relationship`
  - `test_chart_allowed_with_appointment_at_facility`
  - `test_receiver_no_chart_access_before_consent` (chart and triage endpoints)
  - `test_receiver_chart_access_after_consent`
  - `test_record_refs_in_content_hash`
  - `test_record_refs_foreign_patient_400`
- [ ] **Step 2: Run `uv run pytest tests/test_access_hardening.py -v`.** Expected: FAIL.
- [ ] **Step 3: Implement the changes and the migration**
- [ ] **Step 4: Run `uv run pytest`** (the full suite). Expected: PASS, or stop under the stop rule.
- [ ] **Step 5: Commit** with the message `fix(security): gate chart on care relationship; referral access only after consent`

### Task 1: Book the receiving doctor's serial from a referral

**Files:**
- Modify: `backend/apps/scheduling/models.py`
  - `Appointment.referral = FK("referrals.Referral", null=True, on_delete=PROTECT, related_name="appointments")`
  - add `"referral"` to Plan A's `SOURCE_CHOICES`
  - add a partial `UniqueConstraint(fields=["referral"], condition=Q(referral__isnull=False) & ~Q(state__in=INACTIVE_APPOINTMENT_STATES), name="one_active_appointment_per_referral")`
- Create:
  - `backend/apps/scheduling/migrations/00NN_appointment_referral.py` (depends on Plan A's last scheduling migration and `referrals.0006`)
  - `backend/apps/referrals/booking.py`
- Modify:
  - `backend/apps/referrals/views.py`, `urls.py`
  - `backend/apps/identity/relationship.py` (apply referral appointment rule)
  - `backend/apps/consent/services.py` (on withdrawal, see below)
- Test: `backend/tests/test_referral_booking.py`

**Interfaces:**
- Consumes (Plan A): `quote_serials(role, from_day, days) -> list[Quote]`, `book_serial(quote, *, patient, contact_name, contact_phone, source, idempotency_key, actor, request_id) -> Appointment`, `cancel_serial(appointment, actor, reason)`, `normalise_phone` from `apps/scheduling/serials.py`.
- Produces:
  - `referral_quotes(user, referral_public_id, from_day: date | None = None, days=7) -> list[Quote]`. `from_day` defaults to today in `Asia/Dhaka`.
  - `book_referral_serial(user, referral_public_id, quote, client_key: str, request_id="") -> Appointment`. It runs in one transaction:
    1. `select_for_update` on the referral
    2. check the state, permission and receiver role
    3. call `book_serial(patient=referral.patient, source="referral", idempotency_key=f"referral:{referral.public_id}:{client_key}", ...)`
    4. set `appointment.referral` and save
    5. write the audit event `action="create", object_type="referral_serial"`, with `detail={booked_by_role, tier_rule:"skipped_referral"}`
    6. `transaction.on_commit` sends the patient SMS and notifies receiver staff
  - Plan A's `book_serial` signature is unchanged.
- **API:**
  - `GET /api/v1/referrals/<id>/serial-quotes?from=YYYY-MM-DD` → `[{slot_id, role_id, day, serial_number, time, doctor_name, tier, fee}]`
  - `POST /api/v1/referrals/<id>/book-serial`, with the required header `Idempotency-Key` and body `{slot_id, role_id, day, serial_number}` → `201 {appointment_id, booking_code, serial_number, day, time, facility_name}`
  - Errors: 400 missing key or patient phone; 403 permission; 409 state, no sessions, or slot taken.
- **Patient SMS** (bn): "আপনার সিরিয়াল {serial_number}, {day} {time}, {facility_name}। ৩০ মিনিট আগে আসবেন। কোড {booking_code}।" ("Your serial {serial_number}, {day} {time}, {facility_name}. Please arrive 30 minutes early. Code {booking_code}.") It contains no doctor specialty and no reason. Patient without a phone → 400 before booking.
- **Consent withdrawal:** when a referral's consent stops being valid, every active appointment with that referral is cancelled through `cancel_serial(reason="consent_withdrawn")`, and the patient gets Plan A's cancel SMS.

- [ ] **Step 1: Write the failing tests**
  - `test_sender_books_receiver_serial`
  - `test_receiver_desk_can_book`
  - `test_unrelated_user_403`
  - `test_no_booking_before_consent`
  - `test_escalated_referral_can_book`
  - `test_receiver_without_sessions_409`
  - `test_referral_booking_idempotent` (same key → same appointment)
  - `test_one_active_appointment_per_referral` (a different key → 409)
  - `test_patient_without_phone_400`
  - `test_patient_sms_on_referral_booking` (the body passes the validator)
  - `test_referral_booking_does_not_grant_chart_access` (and access is granted after check-in)
  - `test_consent_withdrawal_cancels_referral_booking`
  - `test_tier_rule_skipped_audited`
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run `uv run pytest tests/test_referral_booking.py tests/test_referral_lifecycle.py tests/test_access_hardening.py` and Plan A's `tests/test_serial_*.py`.** Expected: PASS.
- [ ] **Step 5: Commit** with the message `feat(referrals): book the receiving doctor's serial from a referral`

### Task 2: Referral packet

**Files:**
- Create: `backend/apps/referrals/packet.py`
- Modify:
  - `backend/apps/scheduling/admin_views.py` (clinician serial rows add `referral: {id, reference_code, sender_name, sender_facility, urgency} | null`)
  - `backend/apps/referrals/views.py`, `urls.py`
- Test: `backend/tests/test_referral_packet.py`

**Interfaces:** `build_packet(user, referral_public_id) -> dict`, served at `GET /api/v1/referrals/<id>/packet`. It is available only in `POST_CONSENT_STATES` with valid consent; otherwise it returns 403.

```json
{
  "referral": {"reference_code": "", "reason": "", "urgency": "", "sender": "", "sender_facility": "", "sent_at": null, "summary": {}},
  "triage": {"summary_fields": {}, "triage_level": "", "created_at": ""},
  "records": [{"kind": "", "name": "", "value": "", "unit": "", "observed_at": "", "facility": "", "source_ref": ""}],
  "ai_report_summary": {"concise_summary": "", "positive_or_abnormal": [], "negative_or_normal": [], "updated_at": "", "scope": "all_reports"},
  "notice": "<fixed copy>"
}
```

**Field mapping:**
- **Triage:** the `TriageSummary` of `referral.triage_session_id` (fields `summary_fields`, the session's `triage_level`, `created_at`), or `null`.
- **Records:** built only from `record_refs`, plus the observations of any referenced encounter, newest first.
  - `ClinicalObservation`: `kind="observation"`, `name=display_name`, `value=value_string or value_numeric`, `unit`, `observed_at=observed_date`, `facility=encounter.facility.name`, `source_ref`.
  - Documents: `kind="document"`, with the title as `name`.
- **AI report summary:** included only if `"reports" in consent.categories`. It is labelled `scope:"all_reports"`, because the summary covers all of the patient's reports. The UI shows that label.

Each read writes the audit event `action="read", object_type="referral_packet"`.

- [ ] **Step 1: Write the failing tests**
  - `test_packet_for_receiving_doctor`
  - `test_packet_forbidden_before_consent`
  - `test_packet_forbidden_after_consent_withdrawn`
  - `test_packet_limited_to_record_refs` (another facility's unreferenced observation is absent)
  - `test_ai_summary_only_with_reports_category`
  - `test_packet_has_dates_and_notice`
  - `test_packet_includes_triage_summary_when_linked`
  - `test_other_facility_forbidden`
  - `test_packet_read_audited`
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them.** Expected: PASS.
- [ ] **Step 5: Commit** with the message `feat(referrals): referral packet with dated results`

### Task 3: Characterise same-hospital emergency continuity

**Files:**
- Test: `backend/tests/test_continuity_characterisation.py`
- Create: `docs/superpowers/notes/2026-12-19-continuity-gaps.md`

**Scenarios** (normal tests; run after Task 0):
1. A patient with a prior `Encounter` at hospital X that has a diabetes `ClinicalObservation`, and a new `EDVisit` at X. X's emergency clinician sees the observation in `PatientChartView`.
2. The same patient's `PatientReportHistory` is readable by that clinician.
3. The same patient at hospital Z with no relationship gets a 404. This is the expected behaviour after Task 0. Cross-hospital access is open decision 1.

At the same hospital, the care relationship satisfies D18's "with consent".

- [ ] **Step 1: Write the three tests,** using the fixtures in `tests/test_emergency_dept.py` and `tests/test_record_continuity.py`
- [ ] **Step 2: Run `uv run pytest tests/test_continuity_characterisation.py -v`, and write each result in the note**
- [ ] **Step 3: Fix a failure in scenario 1 or 2 only in `apps/records/views.py` or `apps/emergency_dept/`.** A fix that changes an access rule is not made here: stop and report it to the owner. If nothing fails, write "no gaps".
- [ ] **Step 4: Commit** with the message `test: same-hospital emergency continuity`

### Task 4: Emergency options (names and phones; no capacity yet)

**Files:**
- Modify: `backend/apps/triage/context.py` (new `emergency_options`), `backend/apps/triage/services.py` (`_escalate_emergency`, lines 312-339)
- Test: `backend/tests/test_emergency_options.py`

**Interfaces:**
- `@dataclass(frozen=True) class EDOption: name: str; phone: str`
- `emergency_options(limit=2, district: str | None = None) -> list[EDOption]`:
  - reuses `list_facilities(service_code="emergency")`
  - puts facilities in the caller's district first, when it is known
  - `name = name_bn or name` (in en: `name`)
  - skips facilities with no phone
- **Output:** a **second** `Turn`, written after the official instruction Turn, which stays byte-identical:
  - 0 options: no second Turn
  - 1 option, bn: "সমন্বিত জরুরি বিভাগ: {name1}, ফোন {phone1}।" ("Integrated emergency department: {name1}, phone {phone1}.") en: "Integrated emergency department: {name1}, phone {phone1}."
  - 2 options, bn: "সমন্বিত জরুরি বিভাগ: {name1}, ফোন {phone1}; {name2}, ফোন {phone2}।" en: "Integrated emergency departments: {name1}, phone {phone1}; {name2}, phone {phone2}."
- **Failure:** any exception in `emergency_options` is logged, and no second Turn is written. The first Turn is never affected, because it is written before the options are computed.

- [ ] **Step 1: Write the failing tests**
  - `test_instruction_turn_unchanged`
  - `test_options_second_turn_bn_and_en`
  - `test_zero_options_no_second_turn`
  - `test_district_first`
  - `test_name_bn_fallback`
  - `test_options_failure_still_speaks_999`
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run `uv run pytest tests/test_emergency_options.py tests/test_triage_escalation.py`.** Expected: PASS.
- [ ] **Step 5: Commit** with the message `feat(triage): name integrated emergency departments after 999`

### Task 5: UI

**Files:**
- Modify:
  - `src/app/[locale]/(clinician)/referrals/[id]/page.tsx` (the "Book serial" panel)
  - the clinician serial card created by Plan A Task 10 (a referral badge that opens the drawer)
  - `src/i18n/messages/bn.json`, `src/i18n/messages/en.json` (keys `referral.bookSerial`, `referral.packet.*`, `referral.packet.notice`, `referral.packet.scopeAllReports`)
- Create: `src/components/clinical/ReferralPacketDrawer.tsx`

**Rules:**
- **Booking panel:**
  - shows quotes with tier and fee
  - generates **one** `Idempotency-Key` (`crypto.randomUUID()`) when the panel opens, and reuses it on retries
  - disables the button while a request is in flight
  - on 201, shows the serial, time and code
- **Drawer:**
  - full-screen under `sm`, a side drawer on `lg`
  - section order: referral reason, triage summary, AI report summary (with the "all reports" label), dated results table, notice
  - every result shows its date and facility

- [ ] **Step 1: Build it**
- [ ] **Step 2: From the repo root, run `npm run typecheck`.** Expected: no errors.
- [ ] **Step 3: Check by hand at 375 px and 1280 px.** Doctor A refers to doctor B and books serial 1, double-clicking: one booking. Doctor B's card shows the badge, and the packet lists dated results.
- [ ] **Step 4: Commit** with the message `feat(ui): referral booking and packet drawer`

---

## Review resolution (EGM, 2026-12-19)

| Finding | Resolution |
|---|---|
| B1 `record_refs` missing | Task 0 adds the field and migration, the ref format, the hash and validation. |
| B2 open chart | Task 0 gates `get_patient_by_public_id`, with a stop rule. Break-glass wording removed; it is now open decision 1. |
| B3 referral in any state | Task 0: the receiver needs `POST_CONSENT_STATES`, in all 3 places. |
| B4 booking grants access | Referral appointments count only from check-in. Consent withdrawal cancels them. FK is `PROTECT`. |
| B5 nullable receiver | Moved to E2, as a separate `ExternalReferral` model. |
| B6 deferred decisions | Consent `"reports"` and the hash rule are written in. Capacity moved to E2. The continuity fix is bounded by a stop rule. |
| M1 idempotency | Client key reused per panel, plus the partial unique constraint. |
| M2 external state machine | E2. |
| M3 actors | Exact roles in Global Constraints. |
| M4 ESCALATED | Added. |
| M5 patient notice | SMS, audit detail, withdrawal rule, `PROTECT`. |
| M6 AI summary scope | Requires the `"reports"` category and the `all_reports` label. |
| M7, M8 emergency | Names and phones only, as a second Turn; exact bn/en copy; failure test; district order; `limit` equals what is spoken. |
| M9 migrations | Named, with dependencies; Plan A's interface unchanged. |
| M10 API contract | Request and response written in. |
| M11 traceability | Table added; D16 skip audited and tested. |
| M12 cross-hospital | Same hospital only; open decision 1. |
| Minors | No xfails. Audit events named. Exact frontend and i18n paths. Working directories stated. External SMS moved to E2. |
