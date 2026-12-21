# Goldfish Review Report: Plan E

**Target:** `docs/superpowers/plans/2026-12-19-plan-e-referral-and-emergency-continuity.md` (whole document)
**Context:** spec `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` §8 (D15–D18); dependency `docs/superpowers/plans/2026-12-19-plan-a-doctors-and-serial-booking.md`
**Date:** 2026-12-19
**Verdict:** Not ready. 6 blockers, 12 majors, 12 minors after deduplication.

## Reviewer Status

| Reviewer | Status | Notes |
| --- | --- | --- |
| `codebase-details` | completed | Checked the plan's claims against the real code (referrals, consent, records, identity, workflow, directory, triage, fhir) |
| `design` | completed | Partial: did not read referral services, transitions or the consent model in full |
| `implementation-readiness` | completed | |
| `structural` | completed | |
| `zoom-out` | completed | |
| `comprehension` | completed | Read only the plan, as intended for this lens |
| `inventive-catalyst` | completed | |
| `style` | not run | Optional; not requested |

## Summary of the main problem

The plan says "nothing widens record access", but the code already gives wider access than the plan assumes, and Task 2 makes it worse:

- Any active clinician can already read any patient's whole chart.
- Any referral, in any state, already counts as a care relationship.
- A booked serial would add a permanent care relationship that withdrawing consent cannot remove.

On top of that, the `record_refs` field that the referral packet is built around does not exist. Until these are fixed, the packet's careful limits protect nothing.

---

## Blockers

### B1. `record_refs` is not a field on `Referral`
* **Reviewer lens:** codebase-details, implementation-readiness
* **Where in the plan:** Architecture; Global Constraints; Task 1 scenario 1; Task 3 (records rule); Review Focus 3
* **Problem:** The name `record_refs` appears only as a parameter of `compute_content_hash` (`backend/apps/referrals/models.py:15-18`). It is stored nowhere. A referral links to records only through `encounter` (FK, `models.py:58`), `summary` (JSON) and `triage_session_id`. So the rule "only the referral's `record_refs`" and the test `test_packet_limited_to_consented_refs` have nothing to filter on.
* **Fix:** Pick one of these:
  - Add `record_refs = JSONField(default=list)` with a migration, in a new Task 0 or inside Task 3. Set the ref format (for example `"observation:<public_id>"`), say how creating a referral fills it, and include it in `content_hash` so the consent covers exactly that list.
  - Or define the packet's scope as `referral.encounter` plus the observations named in `summary`.

  Either way, correct the Architecture line so it stops listing `record_refs` as something that already exists.

### B2. Any clinician can already read any patient's whole chart, so "nothing widens access" starts from a false premise
* **Reviewer lens:** codebase-details (also raised by design, implementation-readiness, comprehension and inventive-catalyst)
* **Where in the plan:** Global Constraints; Task 1 scenario 4; Task 3; Task 6; Review Focus 3
* **Problem:**
  - `backend/apps/identity/selectors.py:14-28` (`get_patient_by_public_id`) returns any patient to any user with an active clinician or facility_staff membership. It never calls `has_care_relationship`.
  - `backend/apps/records/views.py:19-95` (`PatientChartView`) uses only that check. It then returns every encounter, observation and document, the `report_history` and the last 10 triage summaries, across all facilities.
  - There is no break-glass flow. Only an audit action value exists (`backend/apps/audit/models.py:19`).

  So scenario 4's expectation ("hidden until consent or break-glass") does not match the code, and anyone can bypass the packet's limits through `/patients/<id>/chart`.
* **Fix:**
  - Make scenario 4 check the real (open) behaviour, and record it in the gaps note as a security gap.
  - Add a prerequisite task, or an explicit decision for the owner, to gate `PatientChartView` and `get_patient_by_public_id` on `has_care_relationship`.
  - Delete the break-glass wording unless the plan builds a break-glass flow.

### B3. A referral counts as a care relationship in every state, including before consent
* **Reviewer lens:** codebase-details, design, implementation-readiness
* **Where in the plan:** Review Focus 1; Global Constraints
* **Problem:** `backend/apps/identity/relationship.py:22` counts any `Referral` whose `receiver_facility` is one of the user's facilities, in any state (DRAFT, AWAITING_PATIENT_CONSENT, DECLINED, CANCELLED, EXPIRED). The same rule is repeated in `identity/selectors.py:49-50` and `triage/services.py:81-91`. So "no packet data before consent" holds only for the new packet endpoint, not for chart or triage reads.
* **Fix:**
  - Limit the referral branch to states after consent (READY_FOR_SENDER_APPROVAL or later, excluding CANCELLED, EXPIRED and DECLINED) in all three places.
  - Add `test_receiver_facility_no_chart_access_before_consent`, run against the chart and triage endpoints, not only the packet.
  - Add `test_packet_forbidden_before_consent` to Task 3, and list the referral states in which the packet is available.

### B4. A booked serial would give a permanent care relationship that withdrawing consent cannot remove
* **Reviewer lens:** codebase-details, design, inventive-catalyst, comprehension
* **Where in the plan:** Global Constraints ("A booked serial creates a care relationship… used deliberately"); Task 2 `test_appointment_links_referral_and_counts_as_care_relationship`; Review Focus 3
* **Problem:**
  - `relationship.py:20` grants access for any appointment that is not DECLINED, CANCELLED or EXPIRED, which includes COMPLETED ones, so the access never ends.
  - `consent/services.py:292-298`: withdrawing consent moves the referral back to DRAFT only from READY_FOR_SENDER_APPROVAL or APPROVED_BY_SENDER. After SENT, it does nothing to the referral or to the booked appointment.
  - The booking is made by the sending doctor or desk staff, not by the patient.
  - Plan A's desk path (`POST /admin/serials`, `book_serial(patient=...)`) could let any user with `schedule.manage` give their own facility chart access just by booking. This needs checking.

  Together this widens access beyond the consent's `categories` to the whole record, and the access survives withdrawal of consent. This is exactly the "gain record access by booking" hole.
* **Fix:**
  - Do not let `Appointment.source="referral"` count toward `has_care_relationship`. Referral access goes only through the packet, which is limited by consent. If needed, the appointment can count from CHECKED_IN onward, or once an `Encounter` exists.
  - When consent is withdrawn or no longer ACTIVE, cancel the referral-sourced appointment through `cancel_serial` (with an SMS to the patient), or flag it for the desk.
  - Replace the Task 2 test with `test_referral_booking_does_not_grant_chart_access`, and add a test for consent withdrawal.
  - In Plan A, make sure the desk path never accepts an existing patient id from the request.
  - Rewrite the Global Constraint so it no longer says access widens "deliberately".

### B5. Making `receiver_facility` nullable breaks code paths the plan does not name
* **Reviewer lens:** codebase-details (also raised by zoom-out, implementation-readiness and inventive-catalyst)
* **Where in the plan:** Task 4
* **Problem:** The plan puts off finding the affected code until implementation ("grep and list in the commit message"). There are 64 uses across 14 files. Verified breakages:
  - `consent/services.py:53`, `consent/models.py:18,58`: `ConsentRequest.recipient_facility` and `Consent.recipient_facility` cannot be null. Requesting consent on an external referral raises IntegrityError.
  - `referrals/services.py:87`: on an idempotent replay, `existing.receiver_facility.public_id` raises AttributeError.
  - `referrals/services.py:132-136` and `serializers.py:113`: `receiver_facility_id` is a required UUIDField.
  - `serializers.py:20-21`: the source fields `receiver_facility.public_id` and `.name` need `allow_null`.
  - `workflow/handlers.py:14-36`: `facility_users(r.receiver_facility)` runs on every state change and broadcasts to the channel `facility_None`.
  - `workflow/tasks.py:113-116`: the reminder job is safe only because external referrals never reach SENT. The plan should say so.
  - `reconciliation.py:136-139,304-305` and `models.py:143-146`: the uniqueness rule for provisional codes includes `receiver_facility`.
  - `selectors.py:53,77`: `None in ids` is False, which is safe, but the plan should note it.
  - Not affected: FHIR sync (`fhir/sync.py:37-67` never reads the receiver).
* **Fix (choose one):**
  - Recommended: keep `Referral` internal-only, with `receiver_facility` NOT NULL, and record outside referrals in a separate `ExternalReferral` model (patient, sender, summary, `{name, place, phone}`, `handed_at`) or as a clinical note. This avoids touching access-control code.
  - Or keep the nullable field, but put the list above in the plan with an action for each item (guard, skip or make nullable). Make the consent `recipient_facility` fields nullable, or decide that external referrals need no consent. Add a `Referral.objects.internal()` manager. Add tests for idempotent replay and for the outbox handler on an external referral.

### B6. Design decisions are left for "Task 1's notes", which never look at them
* **Reviewer lens:** comprehension, implementation-readiness, structural, zoom-out, design
* **Where in the plan:** Task 3 (consent scope for the AI summary), Task 5 (capacity status mapping), Task 6 ("Files: decided by the gaps note")
* **Problem:** None of Task 1's five scenarios looks at the consent scope or at `CapacityReport`, so these answers will never appear. This breaks the zero-decision rule. The facts can be found now:
  - Consent scope is `categories: JSONField` (`consent/models.py:27,67`), and the value for reports is `"reports"` (`consent/services.py:56`), not "documents".
  - `CapacityReport.reported_value` has no schema. The seed data uses `emergency_open`, `emergency_beds_total` and `emergency_beds_available`.
* **Fix:**
  - Task 3: include the AI summary only if `"reports" in referral.consent.categories` and `consent.state == "ACTIVE"` and the `content_hash` matches. Apply the same rule to the triage summary.
  - Task 5: write the exact mapping into the plan:
    - `not emergency_open` or `available == 0` → full
    - `available/total < 0.2` → limited
    - otherwise → available
    - missing keys or missing service → stale
  - Task 6: list the likely files (`apps/records/views.py`, `apps/identity/relationship.py`, `apps/identity/selectors.py`) and add a stop rule: a fix that changes access rules goes back to the owner. Or split Task 6 into its own plan revision once Task 1's notes exist.

---

## Major

### M1. Double-booking protection is broken: the idempotency key is undefined and conflicts with Task 7
* **Reviewer lens:** all reviewers except structural
* **Where in the plan:** Global Constraints (`f"referral:{referral.public_id}:{n}"`); Task 2; Task 7 ("an Idempotency-Key per click"); Review Focus 5
* **Problem:** `n` is never defined. If the client makes a new key on every click, a double-click books two serials.
* **Fix:** Build the key from the client's `Idempotency-Key` header, namespaced as `referral:{public_id}:{header}`. Create the key once when the booking panel opens and reuse it on retries. Also add a partial unique constraint allowing at most one active appointment per referral (`Appointment(referral)` where the state is active). Changing the time goes through Plan A's reschedule.

### M2. External-referral state machine is incomplete
* **Reviewer lens:** codebase-details, design, structural, comprehension
* **Where in the plan:** Task 4; Task 2 interaction
* **Problem:**
  - `hand_to_patient` (APPROVED_BY_SENDER → CLOSED) requires passing `approve` (`transitions.py:122-127`), which calls `guard_active_consent`, which needs a `Consent` with a facility (see B5).
  - It skips the OUTCOME_* states.
  - Nothing stops `send`, `request_consent` or `acknowledge` on an external referral.
  - APPROVED_BY_SENDER is an allowed booking state, so Task 2 would accept an external referral.
  - The JSON constraint lets `{}` through.
* **Fix:**
  - Define the path as DRAFT → APPROVED_BY_SENDER (no consent needed, because the patient carries the summary; say so) → `hand_to_patient`.
  - Add `guard_internal_only` to send, request_consent, use_existing_consent, acknowledge and start.
  - Write the constraint as `Q(receiver_facility__isnull=False, external_receiver__isnull=True) | Q(receiver_facility__isnull=True, external_receiver__isnull=False)`, and validate that `name` and `phone` are present in a serializer.
  - Add `test_external_referral_cannot_book` and an external-referral case to the packet tests.
  - Either do Task 4 before Tasks 2 and 3, or add these guards to Tasks 2 and 3.

### M3. Booking permission does not match today's actors
* **Reviewer lens:** codebase-details, implementation-readiness, comprehension
* **Where in the plan:** Global Constraints ("Who can book"); Task 3 ("staff with clinical access")
* **Problem:**
  - `transitions.py:5` says facility admins have no referral actions.
  - Sender actions are checked through sender-facility membership (`transitions.py:16`).
  - The receiving side acts through `referral.acknowledge`.
  - "Receiving-facility admins" and "clinical access" are not defined anywhere.
* **Fix:** Name the exact permissions:
  - an active clinician at `sender_facility`;
  - receiver-facility staff with `schedule.manage`;
  - optionally receiver-facility admins, matching Plan A's desk rule.

  Name the permission code for reading the packet.

### M4. ESCALATED is missing from the allowed booking states
* **Reviewer lens:** codebase-details
* **Where in the plan:** Global Constraints (allowed states)
* **Problem:** Emergency referrals move SENT → ESCALATED (`transitions.py:196-201`) and can still be acknowledged (`transitions.py:137`), but they cannot be booked.
* **Fix:** Add ESCALATED to the allowed booking states, or explain why urgent referrals are excluded.

### M5. The patient is neither told about nor asked to confirm a booking made for them
* **Reviewer lens:** design, inventive-catalyst
* **Where in the plan:** Task 2
* **Problem:** The sender or the desk picks a time using the patient's phone number, and only staff are notified. Consent to the referral is not consent to a particular time. This also departs from the owner's flow (serial number, time, "arrive 30 minutes early", and an appointment number to quote for rescheduling).
* **Fix:** Send a non-clinical SMS that passes `validate_sms_body_non_clinical`, or book in a pending-confirmation state. Record who booked and whether the patient confirmed in the audit event (give the event's name). Add `test_patient_sms_on_referral_booking`. Say what happens to the appointment when the referral is cancelled or deleted: `SET_NULL` leaves an orphaned appointment that still grants access.

### M6. The AI summary in the packet can show content outside the consented records
* **Reviewer lens:** design, codebase-details
* **Where in the plan:** Task 3
* **Problem:** `PatientReportHistory.concise_summary` summarises all of the patient's documents, not just the referenced ones.
* **Fix:** Build the summary from the referenced documents only, or show the history summary only when `"reports"` is in the consent's categories, and label it as covering all of the patient's reports.

### M7. Task 5's capacity design: two staleness rules, wrong ranking, and a claimed "nearest" with no location
* **Reviewer lens:** codebase-details, zoom-out, design, inventive-catalyst, structural
* **Where in the plan:** Task 5
* **Problem:**
  - The plan hard-codes a 2-hour staleness rule, but `CapacityReport.is_stale` already uses 6 hours ("configurable per Q-08", `directory/models.py:103-104`).
  - `service` is nullable (`models.py:82-88`).
  - The ranking puts stale above full.
  - "কাছের" ("nearest") is spoken, but nothing orders the departments by distance.
* **Fix:**
  - Reuse `is_stale`, with one setting for the threshold.
  - Reuse `list_facilities(service_code="emergency")` (`triage/context.py:48`).
  - Rank a recent "full" above stale, and never speak a report older than 24 hours.
  - Order by the caller's district, or change the wording to "সমন্বিত জরুরি বিভাগ" ("integrated emergency department").
  - Optional, from zoom-out: ship Task 5 with names and phone numbers only, and add live status once departments actually report capacity.

### M8. Task 5 sits on the live emergency path without a failure fallback or exact output
* **Reviewer lens:** design, inventive-catalyst, implementation-readiness, codebase-details, comprehension
* **Where in the plan:** Task 5
* **Problem:**
  - `_escalate_emergency` (`triage/services.py:312-339`) writes a single Turn containing the official INV-8 instruction, which must stay byte-identical.
  - The plan doesn't say whether the options are appended to that text or sent as a second Turn.
  - There is no English template.
  - `limit=3` conflicts with "up to 2 departments".
  - The output for 0 or all-full departments is not defined.
  - Repeating "৯৯৯ নম্বরে কল করুন" ("call 999") conflicts with `test_999_always_first`.
* **Fix:**
  - Send the options as a second Turn after the unchanged instruction.
  - Bound the query, or read from a cache; on any failure, say the 999 instruction only (`test_options_failure_still_speaks_999`).
  - Give the exact bn and en output for 0, 1 and 2 departments, and make `limit` equal to what is spoken.
  - Fall back to `name` when `name_bn` is empty.

### M9. Migrations and Plan A coupling are not specified
* **Reviewer lens:** implementation-readiness, structural, codebase-details, design, zoom-out
* **Where in the plan:** Tasks 2 and 4
* **Problem:**
  - No migration files are named. Today's latest scheduling migration is `0002_appointment_triage_level`, and Plan A adds more.
  - referrals has two `0003_*` migrations.
  - Plan A's `source` is `CharField(10)`. Plan E adds the value "referral" without saying whether that means a choices entry, a constant or a validator.
  - Adding `referral=None` to `book_serial` gives two ways to choose the patient.
  - `scheduling/admin_views.py` and `admin_serializers.py` exist only after Plan A Task 9.
* **Fix:**
  - Name `scheduling/migrations/00NN_appointment_referral.py`, depending on Plan A's last scheduling migration and `referrals.0005`.
  - Name `referrals/migrations/0006_external_receiver.py`, and confirm `0004` merges both `0003` migrations.
  - Add "Plan A Tasks 1–9 merged" as a stated prerequisite.
  - Keep Plan A's interface unchanged: `book_referral_serial` calls `book_serial(patient=referral.patient, source="referral", ...)` and sets `appointment.referral` in the same transaction.

### M10. The API contract for booking from a referral is missing
* **Reviewer lens:** implementation-readiness, comprehension
* **Where in the plan:** Tasks 2, 3 and 7
* **Problem:**
  - The request body and response of `POST book-serial` are not given.
  - The format and default of `?from=` are not given.
  - Where `has_triage_summary`, `summary_fields` and `triage_level` come from is not given.
  - Tier and fee are shown in the Task 7 panel, but no response includes them.
* **Fix:** Write down the request and response JSON, including the Quote fields (`slot_id`, `role_id`, `day`, `serial_number`, tier, fee). Map each field in the packet's records shape (`kind`, `name`, `value`, `unit`, `source_ref`) to a model field.

### M11. The plan does not trace its tasks to D15–D18 and is silent on the D16 tier rule
* **Reviewer lens:** structural, inventive-catalyst
* **Where in the plan:** Header and all tasks
* **Problem:** No task names the decision it carries out, and the plan never says whether a referral booking skips the D16 tier rule.
* **Fix:** Add a traceability table:
  - D15 → Task 2 role check
  - D16 → referral booking skips the tier rule (record the skip in the audit event and test it)
  - D17 → Tasks 2, 3 and 4
  - D18 → Tasks 5 and 6

### M12. Same-hospital continuity under D18 "with consent", and cross-hospital scope
* **Reviewer lens:** structural, inventive-catalyst
* **Where in the plan:** Task 6, scenario 4
* **Problem:** The plan treats a care relationship at the same hospital as enough, but D18 says "with consent". It also gives no continuity across hospitals, which is the owner's main value ("no repeat history on a repeat emergency").
* **Fix:** State that at the same hospital, the care relationship satisfies D18's consent requirement. State plainly that this plan delivers continuity at the same hospital only. Add an open decision for the owner: a standing emergency-sharing consent held by the patient.

---

## Minor

1. **xfail ownership** (Task 1 Step 3; Tasks 2, 4, 5). Only Tasks 3 and 6 have a step for removing xfail markers. Map each scenario to the task that fixes it (1→T3, 2→T3, 3 and 5→T6). Scenario 4 should be a normal passing test, not a strict xfail. *(structural, comprehension, design)*
2. **Audit events not named** (Tasks 2 and 4). Name the action and target type for booking and for handing the referral to the patient. *(structural, design)*
3. **SMS text for the outside doctor** (Task 4). A name like "Dr X, Oncologist" leaks clinical information and may fail `validate_sms_body_non_clinical`. Allow only name and place, say what happens on failure or when the patient has no phone, and test a name that contains a specialty word. *(design, implementation-readiness)*
4. **External referrals stay CLOSED with no outcome** (Task 4). Either accept that explicitly, or add `outcome_reported_by_patient`. *(design)*
5. **`normalise_phone` and `notify()` have no module paths** (Task 2). Cite them, make sure the output is Plan A's 11-character `contact_phone`, and handle a missing `Patient.phone`. *(codebase-details, comprehension)*
6. **Two links between an appointment and its referral** (Task 2). Both the `Appointment.referral` FK and `source="referral"` record the same fact. Treat the FK as the source of truth. *(zoom-out)*
7. **Headings** (whole document). Add a `## Tasks` H2 above the `### Task N` headings. *(structural)*
8. **Code block has no language** (Task 3). Tag the packet shape as `json`. *(structural)*
9. **Frontend paths are vague** (Task 7). "Clinician dashboard serial card" has no file path, and `src/i18n/messages/*.json` is a glob. Give exact paths from the repository root and the i18n keys to add. *(structural, implementation-readiness)*
10. **Working directory for test commands** (Tasks 1, 4, 6, 7). Commands mix `cd backend` with `backend/tests/...` paths. State the working directory for each command, including `npm run typecheck`. *(comprehension, implementation-readiness)*
11. **`test_existing_internal_flow_unchanged` is a command, not a test** (Task 4). Remove it from the list of new tests. *(implementation-readiness)*
12. **Task 4 step order** (Task 4). The grep and commit-message list come before Step 1. Move them into the right steps, or drop them if B5's list is put into the plan. *(comprehension)*

---

## Recommended restructure (zoom-out, endorsed by inventive-catalyst)

- **E1, ship with Plan A:**
  - Task 0: fix access (B2–B4) and add the `record_refs` field (B1)
  - Task 1, with the consent and capacity facts
  - Tasks 2 and 3
  - Task 5, reduced to department names and phone numbers
  - Task 6
  - Task 7, without the outside-doctor form
- **E2, later:**
  - outside referrals, as an `ExternalReferral` model or a clinical note, not a nullable FK
  - live emergency capacity, once the `reported_value` schema and how departments report capacity are decided
