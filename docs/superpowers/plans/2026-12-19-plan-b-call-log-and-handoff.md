# Plan B: Call Log, Needs-a-Person Handoff and Recording: Implementation Plan (rev 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- Platform admins see every call. Hospital staff see the calls connected to their hospital (spec D19, D20).
- Calls show as live, completed, failed or needs-a-person. Handoffs are claimed, released and resolved.
- Each call shows its transcript, the agent's actions and a consented recording.
- Dropped calls close automatically, and many calls can run at once.

**Architecture:**
- **The call is a `TriageSession`.**
- **New records:** call-tracking fields, an append-only `CallEvent`, and `CallFacilityLink`, which says which hospitals a call concerns.
- **One rule each** for the call's status (`call_status`), for raising handoffs (`raise_handoff`) and for ending calls (`end_call`).
- **The existing idle sweeper is extended** for voice calls.
- **Recordings** go to a separate private storage, with consent.
- **The pages** poll every 5 s, and use the existing WebSocket for live updates.

**Tech Stack:** Django/DRF, PostgreSQL, Celery beat, Channels (the existing `EventConsumer` and `broadcast_event`), Next.js.

**Spec:** `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` (D3, D4, D7, D8, D19, D20; I8, I10). **Review:** `docs/superpowers/reviews/2026-12-19-egm-review-plan-b.md`; how each finding is resolved is listed at the end.

**Depends on:**
- **Plan A, merged:** `booking_state`, `Turn.provider_event_id`, `Turn.reply_to`, the serial services, and `recommend_doctors`.
- **Plan D Task 7** for Vapi-side recording control, and **Plan D Task 1** for `AgentSettings.front_desk_number` (read with `getattr`, so Plan B also works before Plan D). Without it, Task 5 still stores nothing without consent, but Vapi's own copy isn't prevented.

## Global Constraints

- Tests: `cd backend && uv run pytest`; `npm run typecheck`. Time-dependent functions take `now=None`.
- **URLs:** platform views at `/api/v1/admin/calls/...`; hospital views at `/api/v1/facility/calls/...`. Both are registered in `config/urls.py`, next to the existing `api/v1/admin/*` routes.
- **Who sees what (D19):**
  - Platform admins: all calls, including transcripts.
  - Facility admins, and facility staff with the new permission `calls.view`: the calls with a `CallFacilityLink` to their facility. The transcript and recording are visible only when a link of kind `booked`, `referred` or `handoff` exists for that facility; otherwise they get the summary row only.
  - Every transcript or recording access writes an audit event.
- **WebSocket events carry ids and states only.**
- **Voice silence timeout:** `CALL_SILENCE_SECONDS = 120`, for `mode="voice"` sessions only. Text sessions keep the existing `TRIAGE_IDLE_TIMEOUT_MINUTES` behaviour, which is unchanged.
- **Recording:**
  - stored only with `recording_consent=True`
  - storage is `RECORDINGS_STORAGE` (a separate `Storage`: a private S3 bucket in production; in development a folder outside `MEDIA_ROOT`, never served)
  - keys are `recordings/{uuid4}.{ext}`
  - downloaded with an exact hostname match against `VAPI_RECORDING_HOSTS`, https only, `allow_redirects=False`, a 30 s timeout, and a 50 MB cap counted on the streamed bytes
  - kept 90 days after `ended_at`
- **Audit actions added to `audit.models.AuditEvent.ACTION_CHOICES`:** `handoff`, `claim`, `release`, `resolve`, `verify_failed`, `handoff_requested`. The last two are Plan A's, registered here. Recording playback uses `download`.
- **Handoff sentence (bn), assembled exactly:**
  - `H1` = "আমি আপনার বিষয়টি আমাদের টিমকে জানিয়ে দিয়েছি, একজন কর্মী শীঘ্রই আপনার সাথে যোগাযোগ করবেন।" ("I've passed your case to our team; a staff member will contact you soon.")
  - If `AgentSettings.front_desk_number` (Plan D) is set, add " জরুরি প্রয়োজনে {number} নম্বরে কল করতে পারেন।" ("If it's urgent, you can call {number}.")
  - Discard marked replies before streaming text or audio. For stack, prompt or sensitive requests use a fixed localized refusal and desk option even without a marker. Allow subsequent hospital questions; goodbye never resolves a handoff.
  - English mirrors this.

## Review Focus

1. **A voice call where the browser closes and no end report arrives.** Expected: it is abandoned within 150 s. A text session paused by the patient is not touched. *Test:* Task 7, `test_voice_silence_abandons_text_untouched`.
2. **Two staff claim the same call at once; one goes home without resolving.** Expected: one claim wins, the claim can be released or overridden by an admin, and an emergency is never stuck. *Test:* Task 8, `test_claim_race_release_override`.
3. **An emergency happens after an earlier handoff was resolved.** Expected: the call shows needs-a-person again, as an emergency. *Test:* Task 4, `test_emergency_reopens_resolved`.
4. **A recording URL that redirects to an internal address.** Expected: refused, never followed. *Test:* Task 5, `test_redirect_not_followed`.
5. **Hospital staff open a call where their doctor was only offered, not booked.** Expected: they see the summary row, but no transcript or recording. *Test:* Task 8, `test_facility_staff_transcript_needs_care_link`.

---

Task order: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10. Every task uses only things produced by earlier ones.

### Task 1: Call data, the event log and facility links

**Files:**
- Modify: `backend/apps/triage/models.py`, `backend/apps/audit/models.py` (ACTION_CHOICES)
- Create: `backend/apps/triage/calls.py`, migrations
- Test: `backend/tests/test_call_events.py`

**Interfaces (produces):**
- `TriageSession` fields:
  - `needs_human` (indexed), `handoff_reason`, `handoff_note`, `handoff_at`
  - `claimed_by` (FK User, null), `claimed_at`, `resolved_at`, `resolution_note`
  - `last_activity_at` (indexed), `ended_reason: CharField(30, blank)` with values `patient_ended`, `agent_ended`, `provider_ended`, `abandoned`, `emergency`
  - `staff_summary`, `recording_consent = False`, `recording_key`, `recording_seconds`, `voice_stack: JSONField`
- `Turn`: `llm_model: CharField(80, blank)`, `latency_ms: PositiveIntegerField(null)`, nullable `stt_model` and `tts_model` for the applicable speaker. Persist observed IDs including fallback; label configured defaults separately. Measure reply time from caller speech end to first agent audio only with correlated timestamps. Unknown is not zero.
- `CallEvent(session FK related_name="events", kind, detail JSON, at)`. `save()` raises if `pk` is already set, so events are append-only.
- `CallFacilityLink(session FK related_name="facility_links", facility FK, kind: offered|booked|referred|handoff, role FK PractitionerRole null, at)`, unique on `(session, facility, kind)`.
- `record_call_event(session, kind, detail=None) -> CallEvent`: also updates `last_activity_at`.
- `link_facility(session, facility, kind, role=None) -> None`: `get_or_create`.
- **Hooks in Plan A code:**
  - `booking_flow.start_offer`: `link_facility(offered)` for each offer.
  - `serials.book_serial`, `reschedule_serial`, `cancel_serial` (when `triage_session` is given): `record_call_event("appointment.book" | "appointment.reschedule" | "appointment.cancel", {...})`; book and reschedule also call `link_facility(booked)`.

- [ ] **Step 1: Write the failing tests**
  - `test_record_call_event_touches_activity`
  - `test_events_append_only`
  - `test_offer_links_facility_offered`
  - `test_booking_links_facility_booked_and_writes_event`
  - `test_new_audit_actions_accepted`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement, then run `makemigrations triage audit`**
- [ ] **Step 4: Run them, plus `tests/test_serial_booking.py` and `tests/test_triage_booking_flow.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): call fields, event log and facility links`

### Task 2: Ending a call, and the status rule

**Files:**
- Modify: `backend/apps/triage/calls.py`, `backend/apps/triage/transitions.py`
- Test: `backend/tests/test_call_status.py`

**Interfaces (produces):**
- `end_call(session, reason: str, *, now=None) -> None`. It's the only way a call is ended, and it's idempotent: already-ended sessions are ignored. It:
  - sets `ended_reason` and `ended_at`
  - clears `booking_state`
  - writes `CallEvent("call.end", {"reason"})`
  - queues `write_staff_summary` on commit (Task 6)
- **State moves inside `end_call`:**
  - `abandoned` → transition `abandon`
  - `patient_ended` or `provider_ended` while ACTIVE/PAUSED → transition `end_by_system`, a new system-only transition to ENDED_BY_PATIENT
  - `emergency` and `agent_ended` → the transition has already happened in the caller, so only the fields are set

  `_close_interview`, `_escalate_emergency` and Plan A's `finish_service_call` path call `end_call` after their own transition.
- `call_status(session) -> "live" | "needs_person" | "failed" | "completed"`, checked in this order:
  1. `needs_human and resolved_at is None` → `needs_person`
  2. state CREATED/ACTIVE/PAUSED → `live`
  3. `ended_reason in ("abandoned", "provider_ended")` with 0 patient turns → `failed`
  4. otherwise → `completed`
- `annotate_call_status(qs)`: the same rule in SQL. Each call has exactly one status, so the counters never double-count.

- [ ] **Step 1: Write the failing tests**
  - `test_status_matrix` (10 cases; the function and the annotation agree)
  - `test_end_call_idempotent_sets_ended_at`
  - `test_end_call_clears_booking_state`
  - `test_patient_hangup_is_ended_not_abandoned`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them, plus `tests/test_triage*.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): single end_call and call_status rules`

### Task 3: Live update events

**Files:**
- Modify: `backend/apps/common/consumers.py`, `backend/apps/triage/calls.py`, `src/api/ws.ts`
- Test: `backend/tests/test_call_realtime.py`

**Interfaces (produces):**
- On connect, platform admins also join `platform_calls`. Facility members already join `facility_{id}`.
- `broadcast_call_changed(session)`, sent on commit:
  - `broadcast_event("platform_calls", "call.changed", {"id", "state": call_status})`
  - the same event to each linked `facility_{id}`
- It's called from `record_call_event`, `end_call`, handoff, claim/release/resolve, and from every turn store in `process_patient_turn`.

- [ ] **Step 1: Write the failing tests**
  - `test_platform_admin_joins_calls_group`
  - `test_linked_facility_gets_event`
  - `test_payload_ids_only`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(realtime): call.changed events`

### Task 4: Raising a handoff

**Files:**
- Create: `backend/apps/triage/handoff.py`
- Modify:
  - `backend/apps/triage/services.py` (`_escalate_emergency`, the reply handling)
  - `backend/apps/triage/dialogue.py` (`HANDOFF_RE`)
  - `backend/apps/triage/booking_flow.py` (the HANDOFF stage)
  - `backend/apps/triage/views.py` (speak failure)
  - `backend/apps/triage/prompt.md` §0
- Test: `backend/tests/test_triage_handoff.py`

**Interfaces (produces):**
- `HANDOFF_RE = re.compile(r"^\s*\[HANDOFF:(sensitive|asked_for_person|not_understanding|off_topic)\]\s*")`
- `raise_handoff(session, reason, note="", *, facility=None, now=None) -> bool`. It locks the session row (`select_for_update(of=("self",))`). Then:
  - If it isn't currently flagged, or the new reason is `emergency` and the current one isn't: it sets the fields, sets `resolved_at=None` (re-opening a resolved one), clears `claimed_by` on an emergency, writes `CallEvent("handoff")` and the audit event `handoff`, calls `link_facility(handoff)` when `facility` is given (the booking flow passes the facility of the role in `booking_state`), and broadcasts. It returns `True`.
  - Otherwise it returns `False`.
- `handoff_sentence(language: str) -> str`: as given in Global Constraints.
- **Sources:**
  - `_escalate_emergency` → `raise_handoff("emergency")`.
  - Model marker → discard reply, `raise_handoff(reason)`, then speak `handoff_sentence(lang)`.
  - Booking HANDOFF stage → `raise_handoff(reason, facility=...)`.
  - In `TriageProviderEventsView`, a failed `speak` → `raise_handoff("system_failure")` and `CallEvent("provider.error")`, **only when** the provider is `vapi` and a control URL was cached (`speak` returns a reason code: `no_control_url` / `http_error`; only `http_error` counts). The placeholder provider never raises it.
- **Display priority:** `emergency` > `sensitive` > the other reasons. The API exposes `handoff_priority` (1, 2 or 3) for sorting.
- The prompt.md rule text is the same as rev 1.

- [ ] **Step 1: Write the failing tests**
  - `test_restricted_reply_never_spoken_with_or_without_marker`
  - `test_handoff_idempotent_and_race_safe` (`transaction=True`, 2 threads → 1 event)
  - `test_emergency_beats_marker`
  - `test_emergency_reopens_resolved`
  - `test_booking_handoff_links_facility`
  - `test_speak_http_error_flags_but_placeholder_does_not`
  - `test_front_desk_number_appended`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run `uv run pytest tests/test_triage*.py` and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): race-safe needs-a-person handoff`

### Task 5: Consent-gated recording

**Files:**
- Modify:
  - `backend/apps/triage/providers/base.py` (`ProviderEvent` gains `message_id: str = ""`, `ended_reason: str = ""`, `recording_url: str = ""`, `duration_seconds: int | None = None`)
  - `backend/apps/triage/providers/vapi.py` (fills them from `end-of-call-report`: `message.endedReason`, `message.artifact.recordingUrl` or `message.recordingUrl`, `message.durationSeconds`, and the message id)
  - `backend/apps/triage/services.py` (`create_triage_session(..., recording_consent=False)`)
  - `backend/apps/triage/serializers.py`
  - `backend/config/settings/base.py` (`RECORDINGS_STORAGE`, `VAPI_RECORDING_HOSTS`, `RECORDING_RETENTION_DAYS=90`)
- Create: `backend/apps/triage/recordings.py`
- Test: `backend/tests/test_call_recording.py`

**Interfaces (produces):**
- `store_call_recording(session_public_id: str, url: str, duration_seconds: int | None) -> bool` (Celery, 3 retries):
  - returns `False` when there's no consent, the recording is already stored, the host isn't an exact match, the URL isn't https, or there's a redirect (each writes `CallEvent("recording.failed", {"why"})` except no consent)
  - streams the file, counting bytes and stopping at 50 MB
  - saves it under a uuid4 key in `RECORDINGS_STORAGE` and writes `CallEvent("recording.saved")`
- `open_recording(session) -> File`, used by the API.
- `purge_old_recordings(now=None)`: daily; uses `ended_at`, which `end_call` now always sets.

- [ ] **Step 1: Write the failing tests** (mock `requests`)
  - `test_no_consent_no_download`
  - `test_exact_host_only` (`storage.vapi.ai.evil.com` refused)
  - `test_redirect_not_followed`
  - `test_streamed_size_cap`
  - `test_duplicate_report_stores_once`
  - `test_key_is_random_and_storage_private`
  - `test_purge_uses_ended_at`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them, plus `tests/test_vapi_provider.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): consent-gated private call recording`

### Task 6: Staff summary

The rev 1 interfaces are kept: `staff_summary_text(session)`, and `write_staff_summary`, which is idempotent and queued by `end_call`. The Celery task is defined here, and Task 2 queues it by name, so tests can run Task 2 with Celery eager mode and a stub until this task lands.

- [ ] **Step 1: Write the failing tests**
  - `test_hangup_text` (exactly "Caller hung up before saying anything.")
  - `test_llm_summary_used`
  - `test_llm_failure_fallback`
  - `test_idempotent`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement** (the prompt goes in `backend/apps/triage/staff_summary_prompt.md`)
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(triage): staff call summary`

### Task 7: Silent voice calls and the end-of-call report

**Files:**
- Modify: `backend/apps/workflow/tasks.py` (`abandon_idle_triage_sessions`), `backend/apps/triage/views.py`, `backend/apps/triage/services.py`, `backend/config/settings/base.py` (the beat schedule moves to every 30 s)
- Test: `backend/tests/test_call_sweeper.py`; update `backend/tests/test_referral_alignment.py:175-183`

**Interfaces (produces):**
- `touch(session)`: called on session create, every turn, and Vapi `status-update` / `speech-update` events.
- **The existing `abandon_idle_triage_sessions` gains a voice branch:**
  - sessions with `mode="voice"` in CREATED/ACTIVE/PAUSED, with `coalesce(last_activity_at, started_at) < now-120s`
  - each locked with `select_for_update(skip_locked=True, of=("self",))`
  - then `end_call(session, "abandoned")`

  The text branch is unchanged, apart from routing through `end_call`. The existing test is updated to call the branch it covers.
- **`end-of-call-report` in the view:**
  - `end_call(session, "patient_ended" if event.ended_reason == "customer-ended-call" else "provider_ended")`
  - then `store_call_recording.delay(...)` when `event.recording_url` is set

- [ ] **Step 1: Write the failing tests**
  - `test_voice_silence_abandons_text_untouched`
  - `test_voice_created_never_started_is_swept`
  - `test_skip_locked`
  - `test_end_report_maps_reason_and_queues_recording`
  - `test_existing_text_idle_behaviour_kept`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them, plus `tests/test_referral_alignment.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(triage): voice silence sweeper and end-of-call handling`

### Task 8: Platform and hospital call APIs

**Files:**
- Create: `backend/apps/triage/calls_views.py`
- Modify: `backend/config/urls.py`, `backend/apps/accounts` (register the permission `calls.view`, following the existing permission list)
- Test: `backend/tests/test_calls_api.py`

**Interfaces (produces).** Each prefix `P` is either `/api/v1/admin/calls` (platform admin) or `/api/v1/facility/calls` (facility admin, or staff with `calls.view`, scoped to the facilities they belong to through `CallFacilityLink`).

| Endpoint | Behaviour |
|---|---|
| `GET P/overview` | `{live, calls_today, booking_intent_today, booked_today, dropped_today, needs_person_open, avg_seconds_today, latest[8], serials_today[]}`. For a facility: booking intent = calls with an `offered` link; booked = calls with a `booked` link; dropped = an `offered` link, the call has ended, and no `booked` link for that facility (D20). |
| `GET P?status=&cursor=` | 25 per page. Open needs-a-person calls come first, sorted by `handoff_priority`. |
| `GET P/<id>` | The detail. The transcript and recording are included only for platform admins, or for a facility with a `booked`, `referred` or `handoff` link. Otherwise those keys are `null` and `restricted: true`. Writes the audit event `read`. |
| `GET P/<id>/recording` | Same access rule; audit event `download`. |
| `POST P/<id>/claim` | 409 `{claimed_by}` if someone else holds the claim. |
| `POST P/<id>/release` | The claimer, or any admin of that scope. |
| `POST P/<id>/resolve` | Body `{note}`. The claimer, or an admin. |

Claim, release and resolve each lock the row, write a `CallEvent` and the audit event `claim` / `release` / `resolve`, and broadcast.

- [ ] **Step 1: Write the failing tests**
  - `test_platform_overview_counts`
  - `test_facility_overview_intent_booked_dropped`
  - `test_list_priority_order`
  - `test_facility_staff_transcript_needs_care_link`
  - `test_other_facility_cannot_see_call`
  - `test_claim_race_release_override`
  - `test_resolve_rules`
  - `test_recording_download_audited`
  - `test_patient_forbidden`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement, then regenerate the OpenAPI types**
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(api): platform and hospital call log with claim/release/resolve`

### Task 9: Call pages (mobile first)

- [ ] Task 8 returns seven Dhaka calendar days of scoped counts for the trend. Test midnight and empty days. Restricted rows, details and events omit clinical summary, identity, callback number, raw actions and media.
- [ ] Test authenticated playback and download with consented fixture audio: correct MIME, byte ranges (206/416), duration, seek, resume and denial after role change. Show processing, not recorded, unavailable or retry, never a fake 0:00 player. No shared caching.

The rev 1 layout is kept, with these changes:
- **One set of components, two route groups:** `src/app/[locale]/(admin)/calls/*` for platform admins and `src/app/[locale]/(clinician)/calls/*` for hospital staff, each using its own API prefix.
- **The hospital Overview shows:** calls, booking intent, booked, dropped and needs-a-person for today, plus a 7-day trend.
- **Restricted rows** show the label "Transcript available only for calls booked, referred or handed off to your hospital".
- **Emergency handoffs** use a red badge and are pinned to the top; other handoffs are amber.
- **Buttons:** "Take this call", "Release" and "Resolve".

- [ ] **Step 1: Build the pages**
- [ ] **Step 2: Run `npm run typecheck`.** Expected: no errors.
- [ ] **Step 3: Check by hand at 375 px and 1280 px,** as a platform admin and as hospital staff: an offered-only call is restricted; a booked call shows its transcript; claim, release and resolve work; a closed voice tab turns Failed or Completed within 150 s.
- [ ] **Step 4: Commit** with the message `feat(ui): call log for platform and hospital staff`

### Task 10: Load test before any concurrency refactor

**Files:**
- Create: `backend/scripts/load_calls.py`
- Modify: `backend/config/settings/local.py` (`TRIAGE_FAKE_LLM_DELAY = 0.0`), `backend/apps/triage/dialogue.py` (when `settings.DEBUG and TRIAGE_FAKE_LLM_DELAY > 0`, sleep for that long and return a canned question instead of calling the LLM)
- Create: `docs/OPERATIONS.md`

The session lock is still held during the LLM call. Rev 1's two-phase refactor is **dropped**: the review showed it is unsafe, and the contention it targets hasn't been measured.

The script runs `--sessions 20 --turns 6 --llm-delay 1.5` against the text turns endpoint and prints p50/p95, lost turns and duplicate replies. Pass condition: p95 < 4 s, 0 lost, 0 duplicates, at the documented `WEB_CONCURRENCY` and database connection limits.

If it fails, the next step is more workers and connections. A redesign is a separate plan.

- [ ] **Step 1: Write the script and the debug switch**
- [ ] **Step 2: Run it at 5, 10 and 20 sessions, and record the results**
- [ ] **Step 3: Write `docs/OPERATIONS.md`:** workers, database pool, Vapi concurrency limit, Gemini quota and the measured numbers
- [ ] **Step 4: Commit** with the message `perf: call load test and operations limits`

---

## Review resolution

| Finding | Resolution |
|---|---|
| B1–B3 The two-phase turn refactor | Dropped; Task 10 measures first |
| B4 Duplicate event returns the wrong reply | `Turn.reply_to` (added to Plan A Task 7) |
| B5 Task order | Reordered; every task uses only earlier outputs |
| B6 Duplicate sweeper | The existing `abandon_idle_triage_sessions` is extended, and its test updated (Task 7) |
| M1 Sweeper scope | Voice only, including CREATED; text unchanged |
| M2 `ended_at` | `end_call` always sets it |
| M3 `ProviderEvent` fields | Added (Task 5) |
| M4 SSRF | Exact host, no redirects, streamed byte cap |
| M5 Private storage | `RECORDINGS_STORAGE`, uuid keys |
| M6 Vapi still records | Plan D Task 7 dependency, stated |
| M7 Transcript access, audit | D19 care-link rule; new audit actions; recordings use `download` |
| M8 URLs | `/api/v1/admin/calls`, `/api/v1/facility/calls` |
| M9 `raise_handoff` race, re-open | Row lock; an emergency re-opens and unclaims |
| M10 Claim stuck | Release plus admin override |
| M11 State and status mapping | `end_call` reasons and `end_by_system`; one status per call |
| M12 Emergencies diluted | `handoff_priority` and red/amber badges |
| M13 False system_failure flags | Only on a Vapi `http_error` |
| M14 Handoff sentence ambiguity | Exact assembly in Global Constraints |
| M15 Unproven contention | Load test only; `TRIAGE_FAKE_LLM_DELAY` defined |
| M16 Dependencies and scope | Dependencies listed. Recording and the staff summary come from the reference video the owner asked us to match (spec §3). The Bangla greeting and Vapi prompt are owned by Plan D. |
