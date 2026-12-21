# Plan A: Doctors and Serial Booking by Voice: Implementation Plan (rev 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- [ ] Task 7 acceptance: in ASK_PHONE parse mixed digit groups, filler words and "ডাবল ফাইভ" as two fives. Replay `০১৫ তারপর ১৫ আর ৬৭ তারপর হচ্ছে ডাবল ফাইভ আর লাস্টে ৭১` → `01515675571`. Ask again on ambiguity; never guess missing digits. In CONFIRM, "ইংরেজিতে বলেন" repeats English digit words without changing the session language or booking. A phone-only yes advances to full review, not commit. Any correction invalidates prior confirmation. Test with synthesized audio as well as text.
- [ ] Task 2 release gate: five random digits allow only 100,000 lifetime unique codes. Bound collision retries, fail without partial booking and alert on exhaustion. Before production agree a longer numeric format and keep existing codes verifiable. Never treat the checksum as authentication.
- The triage agent recommends a real doctor with fee and next free time.
- It books the exact serial it quoted, after reading back the caller's name and phone number.
- It reschedules or cancels by booking code plus phone number.
- Every booking appears in serial order on the doctor's dashboard and on the admin Serials page.

**Architecture:**
- **Doctor data:** doctors get chamber sessions, a fee, minutes per patient, leave days and a taking-serials toggle.
- **Slot generation:** slots are generated once per (session, day), each with a fixed serial number and time.
- **One booking service:** `apps/scheduling/serials.py` is the only writer for voice and desk bookings. It works in quote → book-exact-slot steps, with row locks taken on the slot row only, and an idempotency key per request.
- **Voice flow:** a deterministic state machine (`apps/triage/booking_flow.py`) speaks fixed bn/en templates filled with database values.

**Tech Stack:** Django 5 + DRF, PostgreSQL, Celery, pytest-django; Next.js + TypeScript, bn/en i18n JSON.

**Spec:** `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` (including §8 rev 2: D15, D16). **Review:** `docs/superpowers/reviews/2026-12-19-egm-review-plan-a.md` (rev 2 fixes all 8 blockers and the 18 majors; see the "Review resolution" table at the end).

## Global Constraints

- Tests: `cd backend && uv run pytest`; `npm run typecheck`. No new test dependencies. Every time-dependent function takes `now: datetime | None = None`, and tests pass an explicit `now`.
- Time zone `Asia/Dhaka` (`settings.TIME_ZONE`). Slot times are aware datetimes. `Slot.slot_date` is the local date.
- **Booking code:** 6 digits. The first 5 are random (`secrets.randbelow`) and the 6th is a Luhn check digit. It's unique among appointments. Spoken digit by digit in Bangla. Codes are digits because Bangla speech-to-text writes letters unreliably.
- **Minimum lead time:** `SERIAL_MIN_LEAD_MINUTES = 60`. It covers the "arrive 30 minutes early" advice plus travel.
- **Booking horizon:** `SERIAL_HORIZON_DAYS = 14`. Default `minutes_per_patient = 10`.
- **Phone:** normalised to `^01[3-9]\d{8}$`. Bangla digits are converted to ASCII; `+88`/`88` and separators are removed.
- **Active appointment states:** `REQUESTED`, `ALTERNATE_SLOT_PROPOSED`, `PATIENT_ACCEPTED`, `CONFIRMED`.
- Voice and desk bookings are created `CONFIRMED`, with the slot `BOOKED`. The app flow is unchanged.
- **Row locks** on slots always use `select_for_update(of=("self",))`. Joins to `Schedule` must never be locked.
- Every booking, reschedule, cancel, failed code check and handoff request writes `record_audit_event`. The SMS passes `validate_sms_body_non_clinical`.
- Appointments made from a call set the existing `Appointment.triage_session_id`, so the existing summary-access rules give the doctor the triage summary.
- Guest callers always get a **new** `Patient`. Names and phones are never auto-matched; duplicates go through the existing human review in `identity.services.check_potential_duplicates`.

## Review Focus

1. **Two callers quote the same free serial and both say yes.** Expected: the first books it. The second gets "that serial was just taken" and a fresh quote, and is never silently given another time. *Test:* Task 4, `test_quoted_slot_taken_requotes`.
2. **A webhook retry delivers the same final transcript twice.** Expected: a single patient turn and a single reply. *Test:* Task 7, `test_duplicate_provider_event_is_ignored`.
3. **The admin adds leave for a day that already has free slots.** Expected: those free slots are BLOCKED in the same transaction; booked ones stay and appear in the "needs rebooking" list. *Test:* Task 3, `test_leave_blocks_free_slots_keeps_booked`.
4. **The caller asks for a person in the middle of booking** ("মানুষের সাথে কথা বলব"). Expected: the booking stops and the handoff is recorded. *Test:* Task 7, `test_person_request_mid_booking_hands_off`.
5. **Someone guesses codes across several calls.** Expected: after 5 failed checks on one code within an hour, that code is locked for an hour; every failure is audited; nothing about the appointment is revealed. *Test:* Task 5, `test_code_lockout_across_calls`.

---

## File Structure

| File | Responsibility |
|---|---|
| `backend/apps/organizations/models.py` (modify) | `PractitionerRole`: `consultation_fee`, `minutes_per_patient`, `taking_serials`. `Practitioner`: `designation`, `qualifications`. (`Practitioner.name_bn` and `Specialty.name_bn` already exist. "Department" in the UI is `Specialty`.) |
| `backend/apps/scheduling/models.py` (modify) | `ChamberSession`, `DoctorLeave`. `Slot`: `serial_number`, `slot_date`, `chamber_session`. `Appointment`: `booking_code`, `contact_name`, `contact_phone`, `source`, `idempotency_key`. `Schedule`: unique per role. |
| `backend/apps/scheduling/codes.py` | `normalise_phone`, `new_booking_code`, `valid_booking_code`, `spoken_digits`, `find_code_in_text` |
| `backend/apps/scheduling/serials.py` | `schedule_for`, `ensure_slots`, `bookable_slots`, `quote_serials`, `book_serial`, `reschedule_serial`, `cancel_serial`, `verify_code`, `apply_availability_change` |
| `backend/apps/scheduling/tasks.py` | `generate_upcoming_slots`, `send_booking_sms` |
| `backend/apps/scheduling/transitions.py` (modify) | Permissions for Seen / No-show / Cancel (Task 9) |
| `backend/apps/scheduling/admin_views.py`, `admin_serializers.py` | Admin and clinician APIs |
| `backend/apps/triage/booking_templates.py`, `booking_flow.py` | The voice state machine and its sentences |
| `backend/apps/triage/models.py` (modify) | `TriageSession.booking_state`; `Turn.provider_event_id` |
| `backend/apps/triage/services.py`, `views.py`, `transitions.py`, `context.py`, `prompt.md` (modify) | Integration |
| `src/app/[locale]/(admin)/doctors`, `src/app/[locale]/(admin)/serials`, `src/components/admin/DoctorForm.tsx`, `src/components/admin/SerialTable.tsx`, the clinician dashboard, `src/i18n/messages/serials.*.json` | UI |

---

### Task 1: Booking data model

**Files:**
- Modify: `backend/apps/organizations/models.py`, `backend/apps/scheduling/models.py`
- Create: migrations, including a data migration `scheduling/00xx_merge_duplicate_schedules.py`
- Create: `backend/tests/serial_fixtures.py`, `backend/tests/test_serial_models.py`

**Interfaces (produces):**
- `PractitionerRole`:
  - `consultation_fee = PositiveIntegerField(null=True)`
  - `minutes_per_patient = PositiveSmallIntegerField(default=10)` with the check `minutes_per_patient BETWEEN 5 AND 60`
  - `taking_serials = BooleanField(default=True)`
- `Practitioner`:
  - `designation = CharField(255, blank=True)`
  - `qualifications = CharField(255, blank=True)`
  - `tier = CharField(20, choices=[("medical_officer","Medical officer (MBBS)"),("specialist","Specialist / consultant"),("senior","Senior consultant / associate professor"),("professor","Professor")], default="specialist", db_index=True)` (spec D16). Admins set it in the Doctors form; the platform never infers it from text.
- `ChamberSession`: `practitioner_role` (FK, `related_name="chamber_sessions"`), `weekday` (0=Mon … 6=Sun), `start_time`, `end_time`, `max_serials`, `active = True`.
  - Checks: `end_time > start_time`, `max_serials >= 1`.
- `DoctorLeave`: `practitioner_role` (FK, `related_name="leave_days"`), `date`, `reason` (blank). Unique on `(practitioner_role, date)`.
- `Schedule`: `UniqueConstraint(practitioner_role)`. The data migration first merges duplicate schedules per role: it moves their slots to the oldest schedule and deletes the rest.
- `Slot`:
  - `serial_number` (null), `slot_date` (null, indexed), and `chamber_session` (FK, null, `PROTECT`)
  - Unique on `(chamber_session, start)` and on `(chamber_session, slot_date, serial_number)`, each with the condition `chamber_session IS NOT NULL`
- `Appointment`:
  - `booking_code = CharField(6, null=True, unique=True)`
  - `contact_name = CharField(150, blank=True)`
  - `contact_phone = CharField(11, blank=True, db_index=True)`
  - `source = CharField(10, default="app")`, with values `app`, `voice` or `desk`
  - `idempotency_key = CharField(80, null=True, unique=True)`
- `serial_fixtures.py`: `DHAKA`, `aware(d, t)`, `MON = date(2026, 12, 21)`, `THU = date(2026, 12, 24)`, `NOW = aware(date(2026, 12, 20), time(10))`, plus the fixtures `facility`, `role` (fee 800), `session_mon_5pm` (17:00–21:00, max 25), `session_thu_5pm`.

- [ ] **Step 1: Write the failing tests**
  - `test_chamber_session_end_after_start`
  - `test_one_slot_per_session_start`
  - `test_one_serial_number_per_session_day`
  - `test_leave_day_unique_per_role`
  - `test_one_schedule_per_role`
  - `test_merge_migration_moves_slots` (use `django_test_migrations` if it's already a dependency; otherwise call the migration's function directly on two schedules)
- [ ] **Step 2: Run `uv run pytest tests/test_serial_models.py -v`.** Expected: FAIL (ImportError).
- [ ] **Step 3: Add the fields, constraints and migrations**
- [ ] **Step 4: Run the tests, plus `tests/test_scheduling.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(scheduling): chamber sessions, leave, serial and booking fields`

### Task 2: Codes and phone numbers

**Files:**
- Create: `backend/apps/scheduling/codes.py`, `backend/tests/test_serial_codes.py`

**Interfaces (produces):**
- `normalise_phone(raw: str) -> str | None`
- `new_booking_code() -> str`
- `valid_booking_code(code: str) -> bool`: 6 digits and a correct Luhn check.
- `find_code_in_text(text: str) -> str | None`: converts Bangla digits, removes spaces between digits (callers say codes in groups), returns the first valid 6-digit run.
- `spoken_digits(digits: str, language: str) -> str`: bn `"০ ১ ৭ ১ ৬, ১ ৫ ১, ৫ ৬ ৭"`; en `"zero one seven one six, one five one, five six seven"`.

- [ ] **Step 1: Write the failing tests**
  - `test_normalise_phone_variants`, parametrised over `"01716151567"`, `"+8801716151567"`, `"8801716151567"`, `"০১৭১৬১৫১৫৬৭"`, `"017-1615-1567"`, `"০১৭১৬ ১৫১ ৫৬৭"`
  - `test_normalise_phone_rejects`, over `""`, `"0171615156"`, `"01216151567"`, `"hello"`
  - `test_codes_are_valid_and_6_digits` (500 runs)
  - `test_one_wrong_digit_fails_check`
  - `test_find_code_in_bangla_speech` (`"আমার কোড ৪৮২ ৯১৩"` → `"482913"` when valid; build the fixture with `new_booking_code()`)
  - `test_find_code_ignores_phone_numbers` (an 11-digit run is not a code)
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the tests and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(scheduling): numeric booking codes and phone normalisation`

### Task 3: Slot generation and availability changes

**Files:**
- Create: `backend/apps/scheduling/serials.py` (this task adds `schedule_for`, `ensure_slots`, `bookable_slots`, `apply_availability_change`)
- Create: `backend/apps/scheduling/tasks.py` (`generate_upcoming_slots`)
- Test: `backend/tests/test_serial_slots.py`

**Interfaces (produces):**
- `schedule_for(role) -> Schedule`: `get_or_create`, safe thanks to Task 1's unique constraint.
- `ensure_slots(role, day: date) -> list[Slot]`. For each active session on that weekday, but only when that `(session, day)` has **no** slots yet:
  - `count = min(max_serials, minutes(start..end) // role.minutes_per_patient)`
  - serial `n` starts at `aware(day, start_time) + (n-1)·minutes`
  - all of them are created in one `bulk_create` inside `transaction.atomic()`
  - On an `IntegrityError` (another worker generated them at the same moment), roll back the savepoint and re-read. Never fill in a partial grid.
  - Days on leave, and roles with `taking_serials=False`, generate nothing. Returns all of the day's chamber slots, ordered by `start`.
- `bookable_slots(role, day, now) -> QuerySet[Slot]`: the **only** availability query. It requires:
  - `schedule__practitioner_role=role`, `slot_date=day`, `state="AVAILABLE"`, `start__gte=now+60min`
  - `chamber_session__active=True` and `schedule__practitioner_role__taking_serials=True`
  - no `DoctorLeave` row for `(role, day)`, checked with `~Exists`

  It's ordered by `start`.
- `apply_availability_change(role, *, now) -> list[Appointment]`: called in the same transaction as any leave, toggle or session change. It sets free future slots that are no longer valid to `BLOCKED`, and BLOCKED slots that are valid again back to `AVAILABLE`. It returns active appointments now sitting on invalid days ("needs rebooking"). It never changes booked slots.
- Celery beat `generate_upcoming_slots` at 00:05 Asia/Dhaka, for today through +14 days.
- **Session edit rule:** editing a session's times or minutes creates a new `ChamberSession` and deactivates the old one. Days that already have slots keep them (I2); only days without slots use the new session.

- [ ] **Step 1: Write the failing tests**
  - `test_serials_follow_session_start_and_minutes` (serials 1–3 at 17:00 / 17:10 / 17:20; 24 slots)
  - `test_fifteen_minute_doctor`
  - `test_max_serials_caps_count`
  - `test_idempotent_and_never_partial`
  - `test_wrong_weekday_gives_nothing`
  - `test_bookable_excludes_leave_off_inactive_and_lead_time`
  - `test_leave_blocks_free_slots_keeps_booked`
  - `test_reenable_unblocks`
  - `test_session_edit_keeps_existing_days`
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the tests and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(scheduling): serial slot generation and availability changes`

### Task 4: Quote and book the exact slot

**Files:**
- Modify: `backend/apps/scheduling/serials.py`, `backend/apps/scheduling/tasks.py` (`send_booking_sms`, defined here)
- Test: `backend/tests/test_serial_booking.py`

**Interfaces (produces):**
- `@dataclass(frozen=True) class Quote: slot_id: int; role_id: int; day: date; serial_number: int; start: datetime; session_label: str`
- `quote_serials(role, from_day: date, *, now=None, days: int = 1, limit: int = 1) -> list[Quote]`: earliest bookable slots, at most one per day, across `days` days. Runs `ensure_slots` for each day first.
- `book_serial(*, quote: Quote, contact_name: str, contact_phone: str, source: str, idempotency_key: str, patient=None, triage_session=None, actor=None, now=None, request_id="") -> Appointment`. Inside `transaction.atomic()`:
  1. If an appointment with this `idempotency_key` exists, return it.
  2. Validate the phone and name (`ValidationError`).
  3. `slot = bookable_slots(role, quote.day, now).select_for_update(of=("self",)).filter(pk=quote.slot_id).first()`. If it's `None` → `SlotUnavailableError("taken")`. The caller re-quotes; we never quietly swap the slot.
  4. Patient: the `patient` argument, else `triage_session.patient`, else a **new** `Patient(given_name=name, phone=phone)` with `assign_system_patient_id`, followed by `check_potential_duplicates`.
  5. Create the appointment: `CONFIRMED`, `booking_code=new_booking_code()` (retry in a savepoint, at most 5 times, on a code clash), `contact_*`, `source`, `idempotency_key`, `triage_session_id=triage_session.public_id if triage_session else None`.
  6. Set the slot to `BOOKED`, write the audit event, and call `on_commit(send_booking_sms.delay)`.
- `send_booking_sms(appointment_public_id: str) -> bool`, in ASCII:
  - bn: `"Medi Waypoint: {doctor}, {d} {t}, serial {n}. Code {code}. 30 min age ashun."`
  - en: `"Medi Waypoint: {doctor}, {d} {t}, serial {n}. Code {code}. Please arrive 30 min early."`
  - A send failure only logs a warning.

- [ ] **Step 1: Write the failing tests**

```python
def test_book_exact_quoted_serials_in_order(db, role, session_mon_5pm):
    q1 = quote_serials(role, MON, now=NOW)[0]
    a = book_serial(quote=q1, contact_name="Saim", contact_phone="01716151567", source="voice", idempotency_key="k1", now=NOW)
    q2 = quote_serials(role, MON, now=NOW)[0]
    b = book_serial(quote=q2, contact_name="Rafi", contact_phone="01716151567", source="voice", idempotency_key="k2", now=NOW)
    assert (a.slot.serial_number, b.slot.serial_number) == (1, 2)  # same phone, two family members: both allowed
    assert b.slot.start.astimezone(DHAKA).time() == time(17, 10)

def test_same_key_returns_same_appointment(...): ...
def test_quoted_slot_taken_requotes(...): ...  # book q1 with k1, then book q1 with k2 → SlotUnavailableError; nothing created
@pytest.mark.django_db(transaction=True)
def test_concurrent_bookings_of_distinct_quotes(...): ...  # 8 threads, each with its own quote → serials 1..8
@pytest.mark.django_db(transaction=True)
def test_concurrent_bookings_of_same_quote_one_wins(...): ...  # 8 threads, one quote → exactly 1 appointment, 7 SlotUnavailableError
def test_guest_gets_new_patient_and_session_link(...): ...  # triage_session_id set; a second guest with the same phone → a different Patient
def test_audit_and_sms_on_commit(..., django_capture_on_commit_callbacks): ...
def test_sms_failure_keeps_appointment(...): ...
```

- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the tests, plus `tests/test_scheduling.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(scheduling): quote and book exact serial atomically`

### Task 5: Verify a code, reschedule and cancel

**Files:**
- Modify: `backend/apps/scheduling/serials.py`
- Test: `backend/tests/test_serial_reschedule.py`

**Interfaces (produces):**
- `verify_code(code: str, phone: str, *, triage_session=None, now=None) -> Appointment | None`. Order of checks:
  1. If the per-code lockout is active (cache key `serial-code-fail:{code}` holds 5 or more failures, kept for 1 hour) → `None`.
  2. Look up the appointment with **no lock**, among active future appointments only.
  3. Compare `normalise_phone(phone) == appt.contact_phone`. If they differ, increment the cache counter, write the audit event `action="verify_failed"`, and return `None`.

  The caller can't tell which check failed.
- `reschedule_serial(*, appointment: Appointment, quote: Quote, idempotency_key: str, actor=None, triage_session=None, now=None, request_id="") -> Appointment`. In one transaction:
  1. Lock the appointment.
  2. If `appointment.last_change_key == idempotency_key`, return it. (Add `last_change_key = CharField(80, null=True)` to `Appointment` in this task's migration, and set it on every reschedule and cancel.)
  3. Lock the quoted slot with the same query as `book_serial` step 3 (`SlotUnavailableError` → nothing changes).
  4. Free the old slot.
  5. Set `original_slot = old`, `slot = new`, and book the new slot.
  6. The code stays the same. Write the audit event `action="update"` with `{from_slot, to_slot}` and send the SMS on commit.
- `cancel_serial(*, appointment, idempotency_key, actor=None, triage_session=None, request_id="") -> Appointment`: delegates to the existing `execute_appointment_transition(action="cancel")` with a system actor. That function already frees the slot and goes through the workflow engine. Add `is_system` to the cancel transition's permission: `is_patient_or_staff or is_system`.
- Both refuse past appointments with `ValidationError("past")`.

- [ ] **Step 1: Write the failing tests**
  - `test_reschedule_moves_keeps_code_frees_old`
  - `test_reschedule_retry_same_key_moves_once`
  - `test_reschedule_to_taken_quote_changes_nothing`
  - `test_wrong_phone_reveals_nothing_and_audits`
  - `test_code_lockout_across_calls`
  - `test_cancel_frees_slot_via_workflow`
  - `test_cancelled_or_past_cannot_change`
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the tests and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(scheduling): verify code, reschedule and cancel`

### Task 6: Doctor offers for the agent

**Files:**
- Modify: `backend/apps/triage/context.py`
- Test: `backend/tests/test_triage_doctor_context.py`

**Interfaces (produces):**
- `@dataclass(frozen=True) class DoctorOffer: role_id: int; name_bn: str; name_en: str; designation: str; qualifications: str; specialty_bn: str; specialty_en: str; facility_name: str; facility_address: str; fee: int | None; quote: Quote | None`
- `DoctorOffer` also carries `tier: str`.
- `TIER_RULE` encodes the spec D16 table exactly:

```python
TIER_RULE = {
    "LOW":      [({"specialist","senior","professor"}, 7), ({"medical_officer"}, 3)],
    "MODERATE": [({"specialist","senior","professor"}, 3), ({"specialist"}, 7)],
    "HIGH":     [({"senior","professor"}, 1)],
}  # each entry: (allowed tiers, days); try in order, first non-empty wins; EMERGENCY and unknown levels → []. A None level is treated as MODERATE.
```

- `recommend_doctors(specialty_code: str, triage_level: str | None, *, now=None, limit: int = 2) -> list[DoctorOffer]`: the first rule step that returns offers wins. Results are sorted by earliest quote start, then by tier (professor > senior > specialist > medical_officer), then by role id.
- `doctors_block` lists the offers (name, designation, specialty, facility, fee in taka, next time), with the header "Facts for answering questions. The platform speaks all booking sentences."

- [ ] **Step 1: Write the failing tests**
  - `test_offer_has_fee_and_quote`
  - `test_off_full_or_leave_excluded`
  - `test_ordered_by_earliest`
  - `test_within_days_limits_urgent_search`
  - `test_tier_rule_low_moderate_high` (LOW never offers a medical officer while a specialist is free within 7 days; MODERATE ranks a professor before a specialist at the same time; HIGH offers only senior/professor within 24 h)
  - `test_emergency_level_offers_nothing`
  - `test_empty_block_wording_unchanged`
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the tests, plus `tests/test_triage_knowledge_context.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): doctor offers with fee and next serial`

### Task 7: Voice booking state machine

**Files:**
- Create: `backend/apps/triage/booking_templates.py`, `booking_flow.py`
- Modify:
  - `backend/apps/triage/models.py`: `TriageSession.booking_state = JSONField(default=dict)`; `Turn.provider_event_id = CharField(100, null=True)`, unique on `(session, provider_event_id)`; `Turn.reply_to = FK("self", null=True, SET_NULL, related_name="replies")`, set on every assistant turn to the patient turn it answers
  - `backend/apps/triage/services.py`, `views.py` (provider events)
  - `backend/apps/triage/transitions.py`: new system action `finish_service_call`, ACTIVE → ENDED_BY_PATIENT, for calls that only reschedule or cancel
- Test: `backend/tests/test_triage_booking_flow.py`

**Interfaces (produces):**
- `Stage`: `OFFER`, `CHOOSE_DAY`, `ASK_NAME`, `ASK_PHONE`, `CONFIRM`, `DONE`, `RS_ASK_CODE`, `RS_ASK_PHONE`, `RS_CHOOSE`, `RS_CONFIRM`, `HANDOFF`
- `@dataclass class FlowReply: text: str; policy: str; end: str | None`, where `policy` is one of `booking`, `booking_confirmed`, `handoff`, and `end` is one of `None`, `"close_interview"`, `"finish_service_call"`.
- `start_offer(session, specialty_code: str, triage_level: str | None, *, now=None) -> str | None`:
  - It calls `recommend_doctors(specialty_code, triage_level)`. If the level is `HIGH` and that returns nothing, it returns the fixed sentence "আজই হাসপাতালের বহির্বিভাগে বা জরুরি বিভাগে দেখান।" ("Please go to the hospital's outpatient or emergency department today.") with no booking, and the caller closes.
  - The offer sentence names the doctor's designation (for example "সহযোগী অধ্যাপক" for an associate professor), so the patient knows the seniority.
  - If there are no offers, it returns `None` (closing as today).
  - The level comes from the rule engine's `evaluate_session_red_flags` severity, and is `None` when there isn't one.
- `wants_reschedule(text)`, `wants_person(text)` (keywords `মানুষ`, `স্টাফ`, `ডাক্তারের সাথে কথা`, `person`, `human`, `staff`), `parse_yes_no(text) -> bool | None`, `parse_name(text) -> str | None`.
  - Yes/no matching is on **whole tokens**. Yes: `হ্যাঁ`, `হ্যা`, `জি`, `জ্বি`, `ঠিক আছে`, `আচ্ছা`, `yes`, `ok`, `okay`. No: `না`, `নাহ`, `লাগবে না`, `চাই না`, `no`. A no phrase beats a yes phrase in the same sentence. The token `না` inside `নাম` doesn't count.
- `handle_turn(session, text, *, now=None) -> FlowReply | None`. The state is kept in `booking_state = {stage, offers:[role_id...], role_id, quote:{...}, name, phone, appointment_id, fails, key_seq}`.

**Stage table:**

| Stage | Input | Reply (template) | Next stage |
|---|---|---|---|
| OFFER | yes | asks for name | ASK_NAME |
| OFFER | a different doctor's name or "অন্য দিন" ("another day") | lists the next 3 days with free serials for the chosen role | CHOOSE_DAY |
| OFFER | no | the closing line | end `close_interview` |
| OFFER | other (asked once) | repeats fee, chamber and time, asks again | OFFER (the second "other" counts as no) |
| CHOOSE_DAY | a day matched by weekday name or date | that day's quote, asks for name | ASK_NAME |
| ASK_NAME | parsed | asks for phone | ASK_PHONE |
| ASK_PHONE | parsed | reads back name, `spoken_digits(phone)`, doctor, day, serial and time, then "ঠিক আছে কি?" | CONFIRM |
| ASK_NAME / ASK_PHONE | unparsed (2nd time) | handoff sentence | HANDOFF |
| CONFIRM | yes | `book_serial(quote, key=f"{session.public_id}:book:{key_seq}")`, then the booked sentence | DONE, end `close_interview` |
| CONFIRM | yes, but `SlotUnavailableError` | "এই সিরিয়ালটি এইমাত্র নেওয়া হয়েছে" ("This serial was just taken") plus a new quote | CONFIRM (`key_seq += 1`) |
| CONFIRM | no | asks which detail was wrong | ASK_NAME |
| DONE | anything | repeats the booked sentence (the same appointment) | DONE |
| any stage | `wants_person` | handoff sentence | HANDOFF, end `close_interview` |
| RS_* | — | code → phone → `verify_code` (3 failures in the call → HANDOFF) → `RS_CHOOSE` (next 3 days, same doctor) → `RS_CONFIRM` → `reschedule_serial` or `cancel_serial` | end `finish_service_call` (or `close_interview` if the triage interview already started) |

**Booked sentence:**
- **bn:** "আপনার appointment কনফার্ম হয়েছে। {doctor_bn}, {day_bn} {session_bn}, সিরিয়াল নম্বর {serial_bn}, আনুমানিক সময় {time_bn}। আপনার booking code {code_spoken}। অনুগ্রহ করে সময়ের ৩০ মিনিট আগে {facility_bn}-এ চলে আসবেন। পরিবর্তন করতে চাইলে এই কোড আর মোবাইল নম্বর দিয়ে আবার কল করবেন।"
- **en:** "Your appointment is confirmed. {doctor_en}, {day_en} {session_en}, serial number {serial}, around {time}. Your booking code is {code_spoken}. Please arrive 30 minutes early at {facility}. To change it, call again with this code and your mobile number."

**HANDOFF:** stores `booking_state["handoff"] = reason` and writes the audit event `action="handoff_requested"`. Plan B adds the needs-a-person flag and the staff screen.

**`process_patient_turn` order** (all inside the existing session-row transaction):
1. If `provider_event_id` is given and a patient turn with it already exists → return `that_turn.replies.first()`, the stored reply. If it has none yet (the first delivery is still being processed), return `None`, and the view replies `200 {"duplicate": true}` and speaks nothing.
2. Store the patient turn.
3. Run the red-flag check. On an emergency: `booking_state = {}`, then `_escalate_emergency`.
4. If `booking_state.stage` is set, or `wants_reschedule`, or `wants_person`, call `handle_turn`, store its reply and apply `end`.
5. Otherwise run the dialogue. On `closing`: `start_offer(...)`; if there's text, store it as the reply, otherwise `_close_interview`.

In `TriageProviderEventsView`, pass the Vapi message id as `provider_event_id`. Turns for a session that isn't ACTIVE or PAUSED return `200 {"ignored": true}` instead of an error, so a late repeat never reaches the caller as an error.

**Known pre-existing risk (not changed here):** the session row lock is held during the language-model call. Plan B load-tests this before many calls run at once.

- [ ] **Step 1: Write the failing tests.** Use `process_patient_turn`, with the LLM mocked to return `[DONE]`.
  - `test_offer_after_interview_lists_fee_and_time`
  - `test_full_dialogue_books_exact_quote` (asserts one `CONFIRMED` appointment, `source="voice"`, `triage_session_id` set, the code in the last turn, and `SUMMARY_PENDING_REVIEW`)
  - `test_duplicate_provider_event_is_ignored`
  - `test_late_turn_after_close_is_ignored_by_view`
  - `test_no_closes_without_booking`
  - `test_choose_another_day`
  - `test_name_with_na_token_not_read_as_no` ("আমার নাম নাসির" → name "নাসির")
  - `test_bad_phone_twice_hands_off`
  - `test_person_request_mid_booking_hands_off`
  - `test_red_flag_during_booking_escalates` (`EMERGENCY_PATHWAY`, empty `booking_state`, 0 appointments)
  - `test_slot_taken_at_confirm_requotes`
  - `test_high_level_without_24h_slot_advises_today`
  - `test_reschedule_only_call_ends_with_finish_service_call`
  - `test_three_failed_code_checks_hand_off`
  - `test_no_doctor_closes_as_before`
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run `uv run pytest tests/test_triage*.py -v` and confirm everything passes, including the existing triage tests**
- [ ] **Step 5: Commit** with the message `feat(triage): voice booking, reschedule and cancel flow`

### Task 8: Prompt rules

**Files:**
- Modify: `backend/apps/triage/prompt.md` §0 and §9
- Test: `backend/tests/test_triage_prompt_rules.py`

Replace the "Booking is done by the patient in the app…" rule with:

> Never say an appointment is booked, changed or cancelled yourself; the platform speaks every booking sentence. If the patient asks to book, reschedule or cancel, say in one short sentence that you will help. Answer fee and chamber questions only from the DOCTORS ON THE PLATFORM block.

- [ ] **Step 1: Write the failing test** `test_prompt_booking_rule_replaced`
- [ ] **Step 2: Run it and confirm it fails**
- [ ] **Step 3: Make the edit**
- [ ] **Step 4: Run it and confirm it passes**
- [ ] **Step 5: Commit** with the message `docs(triage): prompt booking rules`

### Task 9: Admin and doctor APIs with corrected permissions

**Files:**
- Create: `backend/apps/scheduling/admin_views.py`, `admin_serializers.py`
- Modify: `backend/apps/scheduling/urls.py`, `backend/apps/scheduling/transitions.py`
- Test: `backend/tests/test_serial_admin_api.py`

**Permission changes in `transitions.py`:**
- New `is_facility_admin(actor, obj, payload)`: an active membership with `role="facility_admin"` at `obj.facility`.
- `cancel`: `is_patient_or_staff or is_facility_admin or is_system`.
- `mark_no_show`: `is_clinician_or_staff or is_facility_admin`.
- `complete` (Seen): `is_clinician_or_staff or is_facility_admin`. This widens the old clinician-only rule so the front desk can mark Seen, and the change is recorded in the commit message.

**Endpoints:**

| Endpoint | Allowed | Behaviour |
|---|---|---|
| `GET/POST /api/v1/admin/doctors`, `PATCH /api/v1/admin/doctors/<role_id>` | facility admin of the facility | Practitioner, role, sessions and leave in one transaction. Rejects overlapping active sessions for the same role and weekday (400). Every change calls `apply_availability_change` and returns `needs_rebooking: [...]`. |
| `GET /api/v1/admin/serials?date=&role=&status=` | facility admin, or staff with `schedule.manage` | Grouped by `(role, chamber_session)`. Rows have `serial_number, start, contact_name, contact_phone, booking_code, state, source`. |
| `POST /api/v1/admin/serials` | same | `quote_serials`, then `book_serial(source="desk", idempotency_key=request header Idempotency-Key)` |
| `POST /api/v1/admin/serials/<appointment_id>/<complete\|mark_no_show\|cancel>` | same | `execute_appointment_transition` |
| `GET /api/v1/clinician/serials?date=` | a clinician | Only their own roles, ordered by start. Includes `triage_session_id`. |

Every query is scoped to the caller's facility memberships, and audit events are written for doctor and session changes.

- [ ] **Step 1: Write the failing tests**
  - `test_admin_creates_doctor_with_sessions`
  - `test_overlapping_sessions_rejected`
  - `test_leave_returns_needs_rebooking`
  - `test_serial_list_grouped_and_ordered`
  - `test_other_facility_gets_404`
  - `test_desk_booking_idempotent_by_header`
  - `test_admin_and_staff_can_seen_noshow_cancel`
  - `test_clinician_sees_only_own_serials_with_triage_link`
  - `test_patient_cannot_call_admin`
- [ ] **Step 2: Run the tests and confirm they fail**
- [ ] **Step 3: Implement, then regenerate `src/api/openapi.json` and `schema.d.ts`**
- [ ] **Step 4: Run the tests, plus `tests/test_scheduling.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(api): admin doctors and serials; widen seen/no-show/cancel to desk and facility admin`

### Task 10: Admin Doctors and Serials pages, doctor dashboard (mobile first)

**Files:**
- Create: `src/app/[locale]/(admin)/doctors/page.tsx`, `src/app/[locale]/(admin)/serials/page.tsx`, `src/components/admin/DoctorForm.tsx`, `src/components/admin/SerialTable.tsx`, `src/i18n/messages/serials.{bn,en}.json`
- Modify: the admin `layout.tsx` sidebar, the clinician `dashboard/page.tsx`

**Layout rules:**
- **Doctors page:** under `sm` it shows cards; from `lg` up, tables as in the video. Doctors are grouped by specialty. The form has Name EN, Name BN ("What the agent says on the call"), Specialty, Tier (required: medical officer, specialist, senior, professor), Designation, Qualifications, Fee (taka), Minutes per patient, session rows with "+ Add session" (overlaps shown inline), leave dates and the Taking serials toggle. After saving, a non-empty `needs_rebooking` list is shown.
- **Serials page:** date, doctor and status filters; a "Book a serial" dialog that shows the quote before confirming; Seen / No-show / Cancel, with Cancel asking for confirmation in an in-page dialog.
- **Doctor dashboard:** a "Today's serials" card, grouped by session, linking to each triage summary.
- Every string comes from bn/en i18n.

- [ ] **Step 1: Build the pages**
- [ ] **Step 2: Run `npm run typecheck`.** Expected: no errors.
- [ ] **Step 3: Check by hand at 375 px and at 1280 px (`docker compose -f docker-compose.dev.yml up`).** Create a doctor with a Mon 17:00–21:00 session, book 2 desk serials (expected: 5:00 pm and 5:10 pm), mark one Seen, cancel the other, confirm the doctor's dashboard, add leave and confirm `needs_rebooking` lists the booked one.
- [ ] **Step 4: Commit** with the message `feat(ui): doctors, serials and doctor dashboard`

### Task 11: End-to-end proof

**Files:**
- Test: `backend/tests/test_voice_booking_e2e.py`

- [ ] **Step 1: Write one test covering the whole path.** Guest voice session → turns through the provider-events view (with event ids, one repeated) → offer → yes → name → phone → confirm. Then assert:
  - one `CONFIRMED` appointment, serial 1;
  - the clinician API lists it with `triage_session_id`;
  - the SMS was queued and the audit event exists.

  A second session then reschedules with the code (spoken with spaces) and the phone; the old serial becomes bookable again and the new one is booked.
- [ ] **Step 2: Run `cd backend && uv run pytest -q`.** Expected: all tests pass.
- [ ] **Step 3: Commit** with the message `test: end-to-end voice booking and reschedule`

---

## Review resolution

| Review finding | Resolution in rev 2 |
|---|---|
| B1 Leave/off/inactive slots stay bookable | `bookable_slots` is the only availability query, plus `apply_availability_change` (Task 3) |
| B2 Phone-based duplicate check: races and leaks | Removed. Requests are idempotent by key (`Appointment.idempotency_key`, unique). Family members may book. Nothing is revealed by phone. |
| B3 Lock on the joined Schedule | Locks use `select_for_update(of=("self",))` (Global Constraints) |
| B4 Booked time differs from the quoted time; reschedule retry | Quote, then book that exact slot or re-quote; the reschedule key is `last_change_key` (Tasks 4, 5) |
| B5 Repeated yes after close | De-duplication by `provider_event_id`; DONE is final; late turns are ignored; `finish_service_call` (Task 7) |
| B6 Permission contradictions | Transition permissions widened explicitly (Task 9) |
| B7 Session edits corrupt days; overlaps | Days are generated once and never partially; edits create new sessions; overlaps rejected (Tasks 3, 9) |
| B8 Which Schedule | Unique per role, merge migration, `schedule_for` (Tasks 1, 3) |
| Doctor can't see the triage summary | Uses the existing `Appointment.triage_session_id` |
| Wrong-patient attach | Guests always get a new Patient, then the human duplicate review |
| Codes don't work by voice | 6-digit Luhn code, read in spaced groups |
| Weak verification | Per-code lockout across calls, phone checked before any lock, failed checks audited |
| Traceability gaps | Every action and failed check is audited in Plan A; Plan B's CallEvent builds on these |
| Person request mid-booking | `wants_person` works in every stage |
| No doctor/day choice; urgent patients get late slots | CHOOSE_DAY stage; HIGH level limits the search to 24 h |
| Two sessions per day | Serial is per session per day; the sentence names the session |
| Cancel bypasses workflow | `cancel_serial` delegates to `execute_appointment_transition` |
| SMS task order, fixtures, undefined fields, `না` inside `নাম` | Fixed in Tasks 1, 4 and 7 |
| Arrival advice vs lead time | Lead time is 60 minutes |
| Session lock held during the LLM call | Recorded as a pre-existing risk; load-tested in Plan B |

## Later plans

- **Plan B: Call log and handoff.**
  - Needs-a-person flag (it reads `booking_state.handoff` too).
  - `CallEvent` built from the audit events.
  - `[HANDOFF]` marker; a sweeper that closes silent calls after 120 s.
  - English staff summary; the Vapi recording copied to private storage, with consent.
  - Overview and Calls pages; load test.
- **Plan C: Knowledge.** Admin articles, a test-a-question box, section-aware re-chunking of Davidson.
- **Plan D: Call experience.** Mobile-first call screen, public call page, Agent settings page, Vapi configuration and the Bangla greeting.
