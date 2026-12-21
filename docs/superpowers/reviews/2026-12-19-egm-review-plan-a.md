# Goldfish Review Report: Plan A (Doctors and Serial Booking)

**Targets:**
- Spec: `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md`
- Plan: `docs/superpowers/plans/2026-12-19-plan-a-doctors-and-serial-booking.md`

**Verdict:** Not ready to implement. The core design is sound: one service writes every booking, slots are taken with row locks and `skip_locked`, the existing `unique_active_appointment_per_slot` constraint backs it, the SMS goes out only after commit, and the agent speaks fixed templates. But 8 blockers break the owner's priorities as written: atomicity, consistency, no double booking and traceability.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `codebase-details` | completed (checked the plan against the code) |
| `design` | completed |
| `implementation-readiness` | completed |
| `structural` | completed |
| `zoom-out` | completed |
| `comprehension` | completed |
| `inventive-catalyst` | completed |
| `style` | not requested (optional) |

**Totals after deduplication:** 8 blockers, 18 majors, 14 minors.

---

## Blockers

### B1. Leave days, `taking_serials` and inactive sessions do not block slots that already exist (I5)
- **Lenses:** design, implementation-readiness, comprehension, inventive-catalyst, structural
- **Scope:** Plan Task 3 (`ensure_slots`, `bookable`); Task 4 step 4; Task 5 step 3; Task 9 PATCH
- **Problem:** `ensure_slots` skips leave days and roles that are off, but only when it generates slots. Slots for the next 14 days already exist. The lock query filters only on `state` and `start`, and `bookable()` is never called. So a leave day added later, `taking_serials` turned off, or a session deactivated with PATCH still leaves AVAILABLE slots that voice and desk can book. `test_leave_day_raises` passes only because its slots were never generated.
- **Fix:** Pick one and test both directions:
  - Add `chamber_session__active=True`, `schedule__practitioner_role__taking_serials=True` and `NOT EXISTS DoctorLeave(role, slot_date)` to the lock query in both book and reschedule.
  - Or, in the same transaction as the leave, toggle or deactivation, set the affected free slots to `BLOCKED`. This must be reversible and audited, and staff need a list of the booked serials on the blocked day.
  - Add tests where the leave or toggle is applied after the slots exist.

### B2. The I6 idempotency check is a read before any lock, has no database constraint, and leaks other people's bookings
- **Lenses:** all seven
- **Scope:** Spec I6, D14; Plan Task 4 step 3
- **Problem:**
  - Race: two concurrent requests with the same phone, doctor and day both see "no existing appointment". This can be desk plus voice, two calls, or a retry outside the session lock. `skip_locked` then hands them serials N and N+1. The planned test runs the two calls one after the other, so it cannot catch this.
  - Wrong business rule: one phone often books for several family members. The second child silently gets the first child's appointment back, and the agent speaks the wrong name.
  - Privacy: anyone who knows a phone number can "book" the same doctor and day and hear the existing booking code. Code plus phone is everything needed to cancel or reschedule someone else's appointment.
  - "Same practitioner" and "same role" are used interchangeably.
- **Fix:**
  - Make replay idempotency per request, not per phone. For voice, store `appointment_id` in `booking_state` and re-speak it on a repeated confirm. For desk, use a client request key.
  - If the same phone already holds that role and day, raise `AlreadyBookedError` and speak a template that reveals nothing about the booking. Offer "for another person?", and include the normalised contact name in the key if family bookings are allowed.
  - Back the rule with the database. Copy `practitioner_role_id` and `slot_date` onto `Appointment`, add a partial `UniqueConstraint(contact_phone, practitioner_role, slot_date, contact_name_norm)` for active states, and handle the `IntegrityError`. Alternatively, take `pg_advisory_xact_lock` on (phone, role, day) before the check.
  - Add a threaded test with the same phone that starts both requests behind a barrier.

### B3. `select_for_update(skip_locked=True)` also locks the joined `Schedule` row and serialises every booker (verified against the code)
- **Lens:** codebase-details
- **Scope:** Plan Task 4 step 4; Task 5 step 3; `backend/apps/scheduling/models.py:29`
- **Problem:** The query filters on `schedule__practitioner_role=role`, so it joins `Schedule`. In PostgreSQL, `FOR UPDATE` without `OF` locks every joined row. All slots of a role share one `Schedule` row, so a concurrent booker skips every candidate and gets `SlotUnavailableError` instead of serial N+1. `test_concurrent_bookings_get_distinct_serials` fails, or production reports "full" while slots are free.
- **Fix:** Use `select_for_update(skip_locked=True, of=("self",))`, or resolve the `schedule_id`s first and filter on `schedule_id__in`. Apply the same change to reschedule.

### B4. The booked slot can differ from the time the patient agreed to, and reschedule is not idempotent
- **Lenses:** implementation-readiness, inventive-catalyst, design, zoom-out
- **Scope:** Spec D10; Plan Task 4 (`book_serial(day)`); Task 5; Task 7 CONFIRM, RS_CHOOSE and RS_CONFIRM
- **Problem:**
  - CONFIRM reads back the result of `next_free_serial`, but `book_serial` takes only a day and books whatever slot is free first at commit. Other bookers, `skip_locked` and freed-serial reuse can all move the patient to a different serial and time without their consent. The "slot taken → offer next" row never fires.
  - A retried RS_CONFIRM calls `reschedule_serial(new_day)` again. It frees the slot just taken and grabs a later one, so the appointment moves twice.
  - The `booking_state` schema is never defined.
- **Fix:**
  - Store `quoted_slot_id` in `booking_state`, pass `expected_slot_id` to `book_serial` and `reschedule_serial`, and lock exactly that row. If it is no longer free, raise `SlotUnavailableError`, re-quote, and ask again.
  - Make reschedule return the appointment unchanged when it is already on the target slot.
  - Define the `booking_state` keys: `stage`, `offers`, `role_id`, `day`, `quoted_slot_id`, `quoted_start`, `name`, `phone`, `fail_counts`, `offer_repeats`, `appointment_id`.
  - Add `test_reschedule_twice_moves_once` and a "quoted slot taken" test.
  - An optional 90-second `SlotHold` is the stronger variant.

### B5. The state machine has holes after close: a repeated confirm gets a 409, and webhook turns are not de-duplicated (verified against the code)
- **Lenses:** codebase-details, design
- **Scope:** Plan Task 7; Review Focus 2; `backend/apps/triage/services.py:342-347, 357-360`; `backend/apps/triage/transitions.py:25-27`
- **Problem:**
  - A successful CONFIRM sets `finished=True`, which calls `_close_interview`. That moves the session to `SUMMARY_PENDING_REVIEW`.
  - `process_patient_turn` raises `TransitionNotAllowedError` for anything other than ACTIVE or PAUSED. So the plan's claim that "a second yes re-speaks the code" is false, and `test_confirm_twice_books_once` cannot pass as written.
  - A retried webhook for an earlier stage (for example a name arriving at ASK_PHONE) is parsed as the wrong field and counts as a failure.
  - Reschedule-only calls still go through `_close_interview`, which queues a consultation report and leaves the session in `SUMMARY_PENDING_REVIEW` (`services.py:346`).
- **Fix:**
  - Store the provider message id on each turn with a unique constraint. A duplicate is a no-op that returns the previous assistant reply.
  - Make DONE a final stage, either replayed while the session stays ACTIVE or documented as a 409 that the Vapi layer swallows.
  - Use a separate end action, with no report, for reschedule, cancel and handoff calls.
  - Clear `booking_state` and log `booking.abandoned` when a session closes or is swept mid-flow (`workflow/tasks.py:121-139`).

### B6. Admin and staff permissions in Task 9 contradict the existing guards (verified against the code)
- **Lens:** codebase-details
- **Scope:** Plan Task 9; `backend/apps/scheduling/transitions.py:11-24, 77-80`; `backend/apps/accounts/admin_services.py:22-33`
- **Problem:**
  - `is_clinician_or_staff` excludes facility admins, so they would be denied cancel and no-show.
  - `complete` (Seen) requires `is_clinician`, so even `schedule.manage` staff cannot mark Seen.
  - `require_admin` raises `PermissionDeniedError` for `facility_staff`, so it cannot also scope requests from staff.
  - For a platform admin, `require_admin` returns `None`, and the plan does not say what that means.
- **Fix:** Define the actor model explicitly:
  - add front-desk and admin transitions or permission functions (or limit the actions to clinicians and staff);
  - write a facility resolver for staff;
  - state that `None` means all facilities for a platform admin;
  - add a permission test for each role and action.

### B7. Editing session timing corrupts days that already have slots (D11, I2)
- **Lenses:** structural, implementation-readiness, comprehension, design, inventive-catalyst
- **Scope:** Plan Task 3 (`bulk_create(ignore_conflicts=True)`); Task 9 PATCH
- **Problem:** Changing `minutes_per_patient`, `start_time` or `max_serials` produces new start times on days that already have slots. The rows that clash on (session, slot_date, serial_number) are silently dropped, and the rest are inserted. The day ends up with mixed spacing and overlapping times, so "serial N = start + (N−1)×minutes" is no longer true. Nothing stops two active sessions of one role from overlapping on the same weekday either.
- **Fix:**
  - Make `ensure_slots` a no-op for any (session, day) that already has slots, so edits apply only to days with no slots yet. Document this in spec §6.
  - Or version sessions with `effective_from` and `effective_to`.
  - Validate overlaps on create and PATCH, or add a `btree_gist` exclusion constraint.
  - Add a test that changes 10 to 15 minutes after slots exist.

### B8. No rule for which `Schedule` generated slots belong to (verified against the code)
- **Lenses:** implementation-readiness, codebase-details
- **Scope:** Plan Tasks 1 and 3; `scheduling/models.py:29`
- **Problem:** `Slot.schedule` is a required FK. `Schedule` has no unique constraint on `practitioner_role`, and seed data may have several per role. `ensure_slots` never says which one to use. The `schedule_for(role)` fixture is used but never defined. A concurrent `get_or_create` can create duplicates.
- **Fix:** Add a unique constraint on `Schedule(practitioner_role)`, with a data migration that de-duplicates existing rows, or add a direct `ChamberSession → Schedule` FK. Call `get_or_create` inside the transaction, and define the fixture.

---

## Majors

### M1. Slot state and appointment state can drift, because admin actions use a second writer
- **Lenses:** inventive-catalyst, design, implementation-readiness
- **Scope:** Spec I1, I3, §4 serial reuse; Plan Task 9 `POST .../<action>`
- **Problem:** Admin Cancel, No-show and Seen go through `execute_appointment_transition`, and the plan never confirms that it frees the slot. If it doesn't, a cancelled serial is never reused. Slots held by app bookings in REQUESTED may also still look AVAILABLE, so `book_serial` hits the unique constraint with an unhandled `IntegrityError`.
- **Fix:**
  - Send admin Cancel through `cancel_serial`, or free the slot in the same transaction.
  - Exclude slots that have an active appointment in the lock query (NOT EXISTS), and catch `IntegrityError` and move to the next slot.
  - Add `test_admin_cancel_frees_slot`.
  - Consider computing "taken" from appointments instead of `Slot.state`.

### M2. Voice cancel and reschedule bypass the workflow engine (verified against the code)
- **Lens:** codebase-details
- **Scope:** Plan Task 5; `scheduling/services.py:67-117`
- **Problem:** The existing cancel goes through `execute_transition`, with version checks and audit. The plan writes state directly instead.
- **Fix:** Add a system-actor transition (`voice_cancel`, `is_system`) and route through it, or document why voice is exempt.

### M3. The existing `Appointment.triage_session_id` is ignored, so the doctor cannot see the triage summary (verified against the code)
- **Lenses:** codebase-details, implementation-readiness
- **Scope:** Plan Task 1; `scheduling/models.py:70`; `triage/services.py:73-77`
- **Problem:** The plan adds a `booked_by_session` FK and never sets `triage_session_id`. `_clinician_has_appointment_relationship` reads `triage_session_id`, so the doctor of a voice-booked patient is denied the summary. The new FK also gives `scheduling` a migration dependency on `triage`.
- **Fix:** Set `triage_session_id=session.public_id` in `book_serial`, and drop `booked_by_session` or justify keeping it.

### M4. Guest patient matching can link a booking to the wrong clinical record
- **Lenses:** codebase-details, design, inventive-catalyst, comprehension, implementation-readiness, structural, zoom-out
- **Scope:** Plan Task 4 step 5; `identity/models.py:32, 75-78`
- **Problem:** `filter(phone, given_name__iexact).first()` merges identities without verification, which breaks the human-only merge rule (INV-13). `Patient.phone` is free text and not normalised. Filter-then-create also races and can create duplicates. Bangla and romanised spellings of the same name don't match.
- **Fix:** Always create a new guest patient, or create a `DuplicateCandidate`, or store only the contact on the appointment and link a patient later after verification. If matching is kept, add a backfill that normalises `Patient.phone`.

### M5. Spoken booking codes will not survive Bangla speech-to-text, and the regex does not match the alphabet
- **Lenses:** zoom-out, comprehension, inventive-catalyst, codebase-details, design
- **Scope:** Spec I4, D12; Plan Task 2 `BOOKING_CODE_RE`; Task 7 RS_ASK_CODE and the entry rule
- **Problem:**
  - Callers will say letters in Bangla ("বি সেভেন…"), which the regex will not match. `code_spelled` is undefined.
  - `[A-HJ-NP-Z2-9]{6}` allows `L`, which the generator never produces. Upper-cased "CANCEL" and "BREATH" match it, so ordinary words can pull an ongoing triage into the reschedule flow and count toward the 3 failures.
  - The test note about `95UCE2` is wrong (contradictory reports; the alphabet must be checked).
- **Fix:**
  - Preferred: a numeric code with a check digit (Luhn or Verhoeff), read back with `spoken_digits` and parsed with the existing Bangla-digit conversion.
  - Otherwise: make the regex match the generation alphabet exactly, require at least one digit, and look for a code only in RS_ASK_CODE after an explicit intent.
  - Add tests with transcript-style input.

### M6. Code verification has no limit across calls, and the appointment is locked before the phone check
- **Lenses:** codebase-details, design, inventive-catalyst
- **Scope:** Spec I7; Plan Task 5; Review Focus 5
- **Problem:** The 3-failure limit resets on every call, and a phone number is a weak secret. Locking before comparing the phone lets an attacker cause lock contention on real appointments. Failed checks are not audited.
- **Fix:**
  - Count failures per code and per phone in the cache (already used for cooldowns, `tests/conftest.py:7`) over a rolling window, then lock out and hand off.
  - Match with `filter(booking_code=..., contact_phone=...)` before taking the lock.
  - Audit failed checks.
  - Send a "your serial was changed" SMS on every reschedule or cancel.
  - Keep the "not found" response identical for every failure case.

### M7. I8 is only half delivered, and there are audit gaps
- **Lenses:** structural, design, comprehension, implementation-readiness
- **Scope:** Plan header ("I1–I9"); Tasks 4, 5, 7 and 9; spec I8
- **Problem:**
  - `CallEvent` is deferred to Plan B.
  - Voice bookings have `actor=None`.
  - Replays, failed code checks, handoffs, re-offers and admin schedule changes are not audited.
- **Fix:**
  - Either add a minimal `CallEvent` to Plan A, or mark I8 as partial in both documents.
  - Put the session id, request id and source in audit metadata.
  - Add an `appointment.replay` event, and audit admin changes with before and after values.
  - Assert exactly one audit row for each of book, reschedule, cancel and handoff.

### M8. Handoff and sensitive intents are swallowed during booking
- **Lens:** zoom-out
- **Scope:** Plan Task 7 integration steps 2–3; spec D8; the owner's needs-human requirement
- **Problem:** Only red-flag emergencies jump ahead of `handle_turn`. A caller in ASK_NAME who says "I want to talk to a person" is parsed as a name. In Plan A, `booking_state["handoff"]` is stored, but no screen reads it until Plan B.
- **Fix:** Add a keyword intent check for "person" or sensitive topics before `handle_turn`. On a match, clear the state and return `policy="handoff"`, and add a test. State that Plan A must not go live without Plan B's `needs_human` field.

### M9. The patient cannot choose a doctor or a day
- **Lenses:** zoom-out, comprehension
- **Scope:** Plan Task 6 (`limit=3`); Task 7 OFFER; spec D10
- **Problem:** Up to 3 offers come back, but "yes" doesn't say which doctor it books. The day is always the earliest free one, and "Thursday?" counts as a question that eventually becomes "no". Reschedule has the same gap.
- **Fix:** Offer one doctor at a time and move to the next on "no" or "another doctor". Add a stage that parses a weekday or "আজ/কাল". State that picking a free-form time is out of scope.

### M10. The session row lock may be held across the language-model call
- **Lens:** design
- **Scope:** Plan Task 7
- **Problem:** If the normal dialogue path calls the language model inside the locked transaction, the lock is held for seconds. With many simultaneous calls this exhausts the connection pool.
- **Fix:** Lock, run the flow and its database writes, and commit. Call the model outside any transaction. Then lock again and save the reply with an optimistic version check.

### M11. Several serials share a day across sessions, and the confirmation is ambiguous
- **Lens:** comprehension
- **Scope:** Spec D11; Plan Task 1 constraint; Task 4 step 4
- **Problem:** Serial numbers restart per session, so a doctor sitting 10–1 and 5–9 has two "serial 1"s on one day.
- **Fix:** Decide whether serials count per session or per day. If per session, put the session time in the speech and the SMS, and group the dashboard by session.

### M12. `send_booking_sms` is used in Task 4 but defined in Task 8
- **Lenses:** structural, implementation-readiness
- **Fix:** Add a stub in Task 3 or Task 4, or move the SMS task earlier.

### M13. Test fixtures and dependencies are missing (verified against the code)
- **Lenses:** codebase-details, implementation-readiness
- **Scope:** Tasks 1, 3 and 4; `backend/tests/conftest.py`
- **Problem:**
  - `frozen_now`, `guest_session`, `booked_mon`, `session_thu_5pm`, `MON`/`THU` and `schedule_for` are undefined.
  - Neither freezegun nor time-machine is in `pyproject.toml`.
  - The threaded `transaction=True` test needs a direct Postgres connection, not pgbouncer (`config/settings/local.py:20`).
- **Fix:** List every fixture in `serial_fixtures.py`, add the time-freezing dependency, and document the test database requirement.

### M14. Bangla name and department fields are undefined
- **Lens:** structural
- **Scope:** Plan Task 1 vs Tasks 6, 9 and 10; spec §3
- **Problem:** `name_bn`, `specialty_bn` and department are used but never added. The spec groups doctors by department, while Task 9 groups by specialty. Where `specialty_code` comes from at `start_offer` is also undefined.
- **Fix:** Say which fields already exist and which are new (with migrations), use one grouping key throughout, and define the mapping from triage output to `specialty_code`.

### M15. The 30-minute lead time contradicts "arrive 30 minutes early"
- **Lenses:** zoom-out, comprehension, inventive-catalyst
- **Problem:** A slot booked 31 minutes ahead tells the patient to arrive in 1 minute. The exact 30-minute boundary is never tested.
- **Fix:** Raise `SERIAL_MIN_LEAD_MINUTES` to 60 or more, or adapt the spoken advice to the time left. Test the boundary.

### M16. Reschedule and cancel rules are underspecified
- **Lenses:** comprehension, structural, implementation-readiness
- **Problem:** Unanswered questions:
  - Can a booking move to the same day, or to another doctor?
  - What is the window, and is I6 checked on the target day?
  - What counts as "past"?
  - Is an SMS sent on cancel?
  - `cancel_serial` has no stated `select_for_update`, and there is no cancel confirm stage or template.
- **Fix:** Add a rule table for reschedule and cancel to the spec, an RS_CANCEL_CONFIRM stage, and locking for cancel that matches reschedule.

### M17. Urgent but non-emergency patients can be offered a serial days away
- **Lens:** zoom-out
- **Fix:** If triage urgency is "soon" and the next free serial falls outside that window, speak "go to the hospital" or hand off instead of offering the booking.

### M18. Parsers and formatters are underspecified
- **Lens:** implementation-readiness
- **Problem:**
  - `parse_yes_no` will match "না" inside "নাম".
  - The `parse_name` letter rules are unclear.
  - `day_bn`, `time_bn` and `code_spelled` are undefined.
  - How the language is selected is not stated.
- **Fix:** Use token-boundary matching with "no" winning over "yes", define the formatters, and set the language from the session locale with bn as the default.

---

## Minors

1. **Task 1:** The unique constraint on nullable `slot_date` ignores NULLs. Add a `CheckConstraint` requiring `slot_date` when `chamber_session` is set.
2. **Task 1:** Sessions that cross midnight are silently forbidden by `end_time > start_time`. Document this.
3. **Task 1:** "Who booked" for desk bookings exists only as the audit actor. Accept that in writing, or add a `booked_by_user` field.
4. **Task 3:** The nightly beat `generate_upcoming_slots` is redundant with lazy `ensure_slots`. If kept, define "active role" and the `CELERY_BEAT_SCHEDULE` entry.
5. **Task 3:** `Schedule.recurrence_rules` is now unused beside `ChamberSession`. Say what happens to it.
6. **Task 4:** If every free slot is momentarily skip-locked, the caller hears "full". Retry once before raising.
7. **Task 4:** The booking-code collision retry does not say how to detect a collision (savepoint, constraint name) or what to raise after 5 tries.
8. **Task 4:** `facility` and `practitioner` on the new appointment are unspecified. Use `role.facility` and `role.practitioner`.
9. **Task 7:** The CONFIRM "no" row contradicts itself ("ask which detail" vs "restart"). The OFFER repeat counter is ambiguous.
10. **Task 7 / D10:** A second question during OFFER counts as "no". Allow N questions, or record this as a deliberate limit.
11. **Spec §4:** Say "distinct serials", not "N and N+1". A freed serial's old SMS needs a cancellation SMS.
12. **Task 8:** Label the romanised "bn" SMS body, and define the date and time formats, the logger name and the `send_sms` import path.
13. **Plan File Structure table:** It omits `admin_serializers.py`, `scheduling/urls.py`, `(admin)/layout.tsx`, `tests/serial_fixtures.py` and the migrations. Also confirm the i18n loader.
14. **Existing jobs:** Confirm that `expire_appointment_requests` touches only REQUESTED. The existing tests rely on the "none registered" wording in `triage/context.py:42`.

## Claims that match the code
`unique_active_appointment_per_slot` (`scheduling/models.py:81-87`), `SlotUnavailableError`, `NotFoundError` and `ValidationError`, `record_audit_event`, `validate_sms_body_non_clinical` and `send_sms` returning bool (`notifications/sms.py:32,42`), `assign_system_patient_id` (`identity/services.py:28`), Asia/Dhaka timezone, the session row lock (`triage/services.py:357`), `_escalate_emergency`, `_close_interview(session, text, user, request_id)`, and new fields that are nullable or defaulted, so existing rows migrate safely.
