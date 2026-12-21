# Goldfish Review Report: Plan B (Call Log and Handoff)

**Target:** `docs/superpowers/plans/2026-12-19-plan-b-call-log-and-handoff.md` (whole document)
**Context:** spec `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md`, Plan A `docs/superpowers/plans/2026-12-19-plan-a-doctors-and-serial-booking.md`
**Date:** 2026-12-19
**Verdict:** NOT READY. Revise before execution. 6 blockers, 16 majors, 14 minors (after deduplication).

## Reviewer Status

| Reviewer | Status | Notes |
| --- | --- | --- |
| `codebase-details` | completed | Checked claims against triage models/services/views/transitions/dialogue/providers, common/consumers.py, audit, knowledge/views.py, ws.ts, workflow/tasks.py, settings. Did not read the spec. |
| `design` | completed | Architecture only; spec compliance not checked. |
| `implementation-readiness` | completed | Read code and Plan A sections; only grepped the spec cross-references. |
| `structural` | completed | Read plan and spec. |
| `zoom-out` | completed | Did not open the spec or Plan A. |
| `comprehension` | completed | Plan only, by design. |
| `inventive-catalyst` | completed | Read the relevant spec sections. |
| `style` | not run | Optional; skipped. |

Where a finding says "verified", a reviewer confirmed it against the code at the file:line given.

---

## Blockers

### B1. Task 10: phase 2 does not re-check the session after the LLM call
* **Lens:** codebase-details, design, implementation-readiness, inventive-catalyst (all four agree)
* **Scope:** Task 10, Phase 1 / Phase 2
* **Problem:** While the lock is released for the LLM call, several things can change the session: a newer turn's phase 1 can escalate it to `EMERGENCY_PATHWAY` (`services.py:381-382`), the sweeper or end-of-call can run `abandon`, the patient can hit `/end`, or Plan A's booking flow can change stage. Phase 2 only checks "a newer patient turn exists". If the model returns `[EMERGENCY]` in the LLM step, `run_triage_action("red_flag")` then runs on a session that has already ended. That raises `TransitionNotAllowedError` (`engine.py:120-123`, source `{ACTIVE, PAUSED}`) and Vapi gets a 500. `_build_clinical_dialogue_and_summary` (`services.py:245-309`) also writes `TriageSummary` (line 292) and decides the `MAX_ANSWERS` close (line 294). Today those writes run inside the lock; in the split design nothing says where they go.
* **Fix:**
  - Phase 2 does `select_for_update` again and refreshes `state`/`version` (as at `services.py:357-358`). It drops the reply unless all three hold: `state in (ACTIVE, PAUSED)`, the latest patient turn id equals the one phase 1 saw, and the `booking_state` stage/version is unchanged.
  - Run the `[EMERGENCY]`, `[DONE]`/closing, `[HANDOFF:x]` and summary-write logic only in phase 2, after that check.
  - Phase 1 passes a snapshot (transcript, turn_count) to the LLM call, so the LLM step never reads the DB without the lock.
  - Add tests `test_emergency_during_llm_drops_reply`, `test_abandon_during_llm_drops_reply` and `test_end_of_call_during_llm_drops_reply`.

### B2. Task 10: the "dropped reply" return contract is undefined and breaks both callers
* **Lens:** codebase-details, implementation-readiness, comprehension
* **Scope:** Task 10 ("return contract is unchanged ... the view speaks nothing")
* **Problem:** `process_patient_turn` always returns a `Turn` today. `TriageTurnCreateView` serializes it (`views.py:94-101`) and `TriageProviderEventsView` reads `reply.response_policy` (`views.py:224-227`). Returning `None` crashes both. Returning a placeholder shows a bogus reply in the text client.
* **Fix:** Define a superseded result, either a sentinel or a `TurnOutcome(turn=None, superseded=True)`. The text view returns 200 `{"superseded": true, "session_state": ...}`. The voice view skips `speak`. Add one test per view.

### B3. Task 10: dropping replies can starve the caller and leave dead air
* **Lens:** design, inventive-catalyst, comprehension
* **Scope:** Task 10 ("drop this reply (the newer turn's call answers both)")
* **Problem:** A caller who keeps sending fragments (common with Bangla STT endpointing) can have every reply dropped. If the newer turn's LLM call fails, nobody answers. Vapi's custom-LLM request expects a response, so an empty answer means silence on the line. The plan also never says the newer turn's prompt includes the earlier fragment, and never covers the case where the newer turn was answered deterministically (red flag or booking) while the older LLM call was still running.
* **Fix:**
  - Only a turn that is no longer the newest may be dropped. The newest turn always stores either a reply or the fallback (scripted question or `validate_assistant_output` fallback).
  - Cap drops in a row (for example, after 2 drops, store the reply).
  - State that the LLM context is rebuilt from every patient turn after the last assistant turn.
  - Optionally debounce for 300-600 ms before the LLM call, so fragments merge before generation.
  - Add tests `test_newer_turn_llm_failure_still_answers` and "fragments every 1 s for 6 s still get a reply within N s".

### B4. Plan A dedup combined with Task 10: no link from a patient turn to its reply
* **Lens:** codebase-details
* **Scope:** Task 10, and Plan A Task 7 step 1 ("dedup returns that turn's assistant reply")
* **Problem:** `Turn` has no reply link (`models.py:58-72`). Once replies can be in flight or superseded, a Vapi retry with a duplicate `provider_event_id` can find a patient turn with no reply. It then returns nothing, or a reply to a different turn.
* **Fix:** Add `Turn.reply_to = FK("self", null=True)` in Plan B's migration. Dedup returns the `reply_to` turn, or "pending/superseded" (speak nothing). Add a test where the duplicate arrives during the LLM step.

### B5. Task order: tasks call code that later tasks create
* **Lens:** implementation-readiness, structural
* **Scope:** Task 2 (`raise_handoff` broadcasts `call.changed`, uses `call_status`), Task 3 (queues `write_staff_summary` and `store_call_recording`), Task 10 vs Tasks 2/3
* **Problem:**
  - `broadcast_call_changed` arrives in Task 8 and `call_status` in Task 6, so Task 2 cannot pass its tests when built in order.
  - Task 3 queues tasks from Tasks 4 and 5, so it cannot pass its tests either.
  - Task 10 rewrites `process_patient_turn` after Tasks 2 and 3 have edited it, and gives no placement for their additions.
* **Fix:** Reorder to 1, 6, 8-backend, 2, 4, 5, 3, 10, 7, 8-frontend, 9. Or have Task 1 create explicit no-op stubs. Add a placement table to Task 10:
  - phase 1: red-flag check, booking flow, `touch`;
  - phase 2: marker parsing, `raise_handoff`, assistant turn, close.
  
  Add `test_dropped_reply_marker_still_raises_handoff`.

### B6. Task 3 duplicates an existing sweeper
* **Lens:** implementation-readiness, codebase-details
* **Scope:** Task 3 (silent-call sweeper)
* **Problem:** `apps/workflow/tasks.py:121-139` `abandon_idle_triage_sessions` already abandons idle CREATED/ACTIVE/PAUSED/SUMMARY_PENDING_REVIEW sessions every 60 s (`settings/base.py:239`). `tests/test_referral_alignment.py:175-183` asserts it. That job takes no row lock and sets no `ended_reason`, CallEvent, `booking_state` reset or summary. Two jobs would race over the same rows, and one of them bypasses the new bookkeeping.
* **Fix:** Make `sweep_silent_calls` replace the old job, or have the old job delegate to it. Keep the beat name or update `test_referral_alignment.py` in Task 3. Define how `TRIAGE_IDLE_TIMEOUT_MINUTES` (text) relates to `CALL_SILENCE_SECONDS` (voice).

---

## Majors

### M1. The sweeper abandons text sessions and patient-paused sessions
* **Lens:** codebase-details, design
* **Scope:** Task 3
* **Problem:** `TriageSession.mode` covers both text and voice (`models.py:39`). A patient who types for more than 120 s is abandoned, and their next turn fails with `TransitionNotAllowedError` (`services.py:359-360`). `pause` is a patient action (`transitions.py:22`), so paused sessions get swept too. Voice sessions stuck in CREATED (never connected) are never swept, and `call_status` then calls them "completed".
* **Fix:** Filter on `mode="voice"`. Include CREATED for voice. Leave text to the existing idle timeout. Re-check `last_activity_at` inside the same locking query.

### M2. `ended_at` is never set on the new terminal paths
* **Lens:** codebase-details, implementation-readiness, design
* **Scope:** Tasks 3, 4, 7
* **Problem:** `abandon` (sweeper and end-of-call) and `_close_interview` (`services.py:342-347`) don't set `ended_at`. Only confirm and end set it (`views.py:147,190`). `purge_old_recordings` keys on `ended_at`, so recordings of those calls are kept forever, which breaks the 90-day rule. `seconds` and `avg_seconds_today` are wrong for the same reason.
* **Fix:** Set `ended_at = now` (if null) in every terminal path, including Plan A's `finish_service_call`. Purge on `coalesce(ended_at, started_at)`.

### M3. `ProviderEvent` cannot carry the end-of-call data; `durationSeconds` has no path
* **Lens:** codebase-details, implementation-readiness, structural, comprehension
* **Scope:** Tasks 3, 4
* **Problem:** `ProviderEvent` is a frozen dataclass with fixed fields (`providers/base.py:26-32`). `verify_webhook` deliberately keeps only `raw={"type": mtype}` (`vapi.py:81`). The task signature `store_call_recording(session_public_id, url)` has no way to receive the duration.
* **Fix:**
  - Add `ended_reason`, `recording_url` and `duration_seconds` (with defaults) to `ProviderEvent`, and update `placeholder.py`.
  - Name the Vapi JSON paths (`message.endedReason`, `message.artifact.recordingUrl` / `message.recordingUrl`, `message.durationSeconds`).
  - Change the signature to `store_call_recording(id, url, duration_seconds=None)`.
  - Add `base.py` and `placeholder.py` to the Files list.

### M4. Recording download: SSRF hardening is under-specified
* **Lens:** codebase-details, design
* **Scope:** Task 4
* **Problem:** `requests` follows redirects by default, so an allow-listed host can redirect to `169.254.169.254` or an internal host. The plan doesn't specify exact host matching, rejection of userinfo/port, whole-download timeout vs per-read timeout, streamed byte counting (rather than trusting `Content-Length`), or deriving the extension from the content type. `storage.vapi.ai` as the only host is unverified. Only a foreign host writes `recording.failed`.
* **Fix:**
  - Use `allow_redirects=False` and treat 3xx as failed.
  - Match the parsed hostname exactly, https only, no userinfo, no explicit port.
  - Stream with a byte counter and abort above 50 MB. Enforce a total deadline.
  - Take `ext` from an allow-listed Content-Type.
  - No retry on refusal or size errors.
  - Write `recording.failed {why}` for every failure, and delete partial files.
  - Add tests `test_redirect_refused`, `test_userinfo_host_trick_refused` and `test_size_cap_streamed`.
  - Confirm the host against a real end-of-call report.

### M5. "Private ACL" storage does not exist
* **Lens:** codebase-details, implementation-readiness
* **Scope:** Task 4
* **Problem:** There is no `STORAGES`/S3 setting, only `MEDIA_ROOT`/`MEDIA_URL` (`settings/base.py:186-188`), so `default_storage` is the local filesystem. If `/media/` is ever served, `recordings/{public_id}.ext` is guessable by anyone who holds the session id, and guest session ids are given to patients' browsers.
* **Fix:** Use a dedicated private storage outside `MEDIA_ROOT` (or a private bucket), with random keys. Serve files only through the audited admin `FileResponse`. Name the settings and env vars.

### M6. Consent is enforced only on our side; Vapi still records
* **Lens:** design, inventive-catalyst
* **Scope:** Task 4, spec D4
* **Problem:** When `recording_consent=False`, Vapi still records and keeps its own copy. The plan also doesn't say how consent is captured (it depends on Plan D).
* **Fix:** Set Vapi's per-call recording flag (`artifactPlan.recordingEnabled`) from consent. Optionally delete the provider copy after a checksum-verified save. Document this in OPERATIONS.md. State the soft dependency on Plan D, with consent defaulting to False.

### M7. Transcript and summary exposure to platform admins, and audit gaps
* **Lens:** codebase-details, design, zoom-out
* **Scope:** Tasks 1, 2, 7
* **Problem:**
  - `get_triage_session_for_read` (`services.py:96-118`, INV-9) withholds turns from clinicians. Plan B gives platform admins full transcripts for every patient without recording that as a decision.
  - The list endpoint returns `staff_summary` for 25 rows with no audit.
  - Claim and resolve write only CallEvents, not audit events.
  - The recording stream uses `read` although `download` exists in `audit/models.py` `ACTION_CHOICES`.
  - Task 2 writes both a CallEvent and an AuditEvent for the same handoff with no stated split between them.
  - Plan A's `handoff_requested` audit action is not in `ACTION_CHOICES`.
* **Fix:**
  - Record the access decision in the spec.
  - Audit detail reads with `patient_id`.
  - Keep `staff_summary` to the detail view, or audit list reads.
  - Write `record_audit_event(action="update")` on claim, resolve and release, and use `download` for the recording.
  - State: CallEvent is the operational timeline, AuditEvent is the compliance record.
  - Add `handoff_requested` in a Plan A migration, or use `update` with a reason.

### M8. Admin call URLs are mounted under the wrong prefix
* **Lens:** codebase-details, implementation-readiness
* **Scope:** Task 7
* **Problem:** `apps.triage.urls` is mounted at `api/v1/triage/` (`config/urls.py:89`), so routes added there resolve to `/api/v1/triage/admin/calls`.
* **Fix:** Add `path("api/v1/admin/calls/", include("apps.triage.admin_calls_urls"))` to `config/urls.py` next to lines 65-77. Check `tests/test_masterplan_urls.py`.

### M9. `raise_handoff`: idempotency, race safety and re-opening after resolve
* **Lens:** design, inventive-catalyst, implementation-readiness, codebase-details, comprehension
* **Scope:** Task 2
* **Problem:**
  - "Later calls return False" means a new handoff after staff resolve is swallowed. An emergency after a resolve replaces the reason, but `resolved_at` stays set, so the call never shows as needs_person again.
  - `raise_handoff` is called both inside the turn lock and from the view without a lock, so two callers can both return True.
  - The plan doesn't say whether the emergency upgrade overwrites `handoff_at`/`handoff_note` or resets the claim.
  - Nothing writes CallEvent kind `emergency`, and `ended_reason="emergency"` is never set.
* **Fix:**
  - Use `select_for_update`, or a conditional UPDATE with a row-count check.
  - If `resolved_at` is set, or the reason is upgraded to emergency: clear `resolved_at` and `claimed_by`, write a new handoff event, and broadcast.
  - Have `_escalate_emergency` write `CallEvent("emergency")` and `ended_reason`.
  - Add `test_handoff_after_resolve_reopens` and `test_concurrent_raise_single_event`.
  - Longer term, consider a `Handoff` row per occurrence.

### M10. Claim and resolve semantics are incomplete; a claim can get stuck
* **Lens:** design, inventive-catalyst, comprehension, implementation-readiness
* **Scope:** Task 7, Task 9
* **Problem:** The plan doesn't specify:
  - whether claiming needs `needs_human=True` and `resolved_at=None`;
  - whether a same-user re-claim is idempotent;
  - the error for resolve by a non-claimer (403 or 409) and for a missing note;
  - what `{claimed_by}` contains;
  - whether resolve clears `needs_human`.
  
  There is no release or override, so an emergency is stuck if the claimer goes off shift.
* **Fix:**
  - Specify the preconditions and status codes.
  - Same-user re-claim returns 200.
  - Add `POST .../release` (claimer, or admin with an audited `force`). Optionally add a claim lease that the sweeper expires.
  - `claimed_by` is a display name taken from a named User field.

### M11. Status vocabulary: session state, `ended_reason` and `call_status` are not mapped
* **Lens:** comprehension, zoom-out, inventive-catalyst, codebase-details, design
* **Scope:** Global Constraints, Tasks 3 and 6
* **Problem:**
  - A normal Vapi hangup goes through `abandon` with `provider_ended`, so finished calls are stored as ABANDONED and only the turn count separates them.
  - `patient_ended` and `agent_ended` are never set.
  - CREATED, SUMMARY_PENDING_REVIEW, CONFIRMED and ENDED all fall through to "completed".
  - A live call with a handoff disappears from Live and from the live count.
  - Count over joined turns plus events double-counts.
* **Fix:**
  - Add a table: transition, then `ended_reason`, then state, then `call_status`.
  - Map Vapi `endedReason` (customer-ended or assistant-ended) to a completion path. Use `abandon` only for silence and errors.
  - Build the annotation with `Count("turns", filter=Q(role="patient"), distinct=True)` plus `Exists(provider.error)`.
  - Generate the status matrix with `itertools.product` instead of 8 hand-picked cases.
  - Show a needs-person badge on Live rows, or split into `lifecycle` plus `attention`.

### M12. Emergency is not visually distinct
* **Lens:** zoom-out, design
* **Scope:** Tasks 6, 7, 9, and the user request
* **Problem:** The user explicitly asked for emergency flags. Emergency is folded into needs_person. `off_topic` and `not_understanding` handoffs go into the same red queue, so staff learn to ignore it.
* **Fix:**
  - Give `handoff_reason=emergency` its own red badge, sorted first. Then sensitive and asked_for_person.
  - Make off_topic and not_understanding a lower "review" flag, or raise them only when they repeat.
  - Extend `test_list_status_filter_and_needs_person_first`.

### M13. `speak` failure produces false `system_failure` flags
* **Lens:** codebase-details, comprehension
* **Scope:** Task 2, integration item 4
* **Problem:** `PlaceholderVoiceProvider.speak` always returns False (`placeholder.py:44-46`). Vapi's `speak` returns False when no control URL is cached yet (`vapi.py:86-89`). So every placeholder turn and early Vapi turns would be flagged.
* **Fix:** Have `speak` return a reason, and flag only HTTP or transport failure. Re-check `tests/test_vapi_provider.py:85-105`. Also raise `system_failure` when the LLM fails on every key.

### M14. Task 2's handoff sentence assembly is ambiguous
* **Lens:** comprehension, implementation-readiness
* **Scope:** Task 2, integration item 2, and Global Constraints (`front_desk_number`)
* **Problem:**
  - "First question" is undefined: split on `?`, `।` or `؟`, and what if there is none?
  - `HANDOFF_RE` is anchored with `^`, so a marker in the middle of the reply would be spoken.
  - The marker should be parsed inside `_build_clinical_dialogue_and_summary` next to the EMERGENCY check (`services.py:298`), but the plan doesn't say so.
  - The plan doesn't say whether the result goes through `validate_assistant_output`, or whether Plan A's booking handoff sentence is replaced.
  - `front_desk_number` is a Plan D setting with no fallback.
* **Fix:**
  - Strip the marker anywhere in the reply.
  - Define the sentence-extraction rule and the behaviour when the cleaned reply is empty.
  - Run the result through validation.
  - Use one shared `handoff_sentence()`.
  - Name the setting key, with a fallback sentence that has no number.

### M15. Task 10 solves an unproven problem and leaves out the real capacity limits
* **Lens:** zoom-out, design
* **Scope:** Task 10, Review Focus 5
* **Problem:** The lock is per session, so separate calls never block each other. Concurrency across calls depends on worker/thread count, the DB pool and LLM rate limits. `TRIAGE_FAKE_LLM_DELAY` does not exist, and the plan doesn't say how it is kept out of production. The load script also lacks a session-creation step, a base URL and the `httpx` dependency.
* **Fix:**
  - Gate Task 10 on the load test showing lock contention, or keep it but fix B1-B4.
  - State the server model (ASGI or gunicorn workers/threads) and `CONN_MAX_AGE`, and have the load test assert workers are at least the concurrency target.
  - Put the fake delay in test settings only, read inside the `llm_next_reply` mock path.
  - Add `httpx` as a dev dependency.

### M16. Plan D soft dependency, spec traceability and unrequested scope
* **Lens:** structural, zoom-out, comprehension
* **Scope:** header and dependency line, Tasks 4, 5 and 9
* **Problem:**
  - The plan needs Plan D (`front_desk_number`, consent capture, the Agent settings page) but declares only Plan A.
  - Spec ids D3, D4, D7, D8, I8 and I10 are not mapped to tasks.
  - Spec I8 requires audit events on every booking action, which nobody verifies.
  - The spec's "0:00 / 0:00 player" bug has no acceptance step.
  - Recording (Task 4) and the LLM summary (Task 5) were not in the user's request.
  - The user's Bangla Vapi assistant instructions (greeting "Assalamu alaikum ...") have no owning plan.
* **Fix:**
  - Add the soft dependency on Plan D, with the behaviour when it is absent.
  - Add a "Spec coverage" table (spec item, task, test).
  - Hide the player when `recording` is null or `recording_seconds` is 0.
  - Mark Tasks 4-5 as deferrable, or keep them with the fixes above.
  - Cross-reference the plan that delivers the full Bangla Vapi prompt and greeting.

---

## Minors

1. **Task 1: CallEvent is append-only only through `save()`.** `QuerySet.update()`/`.delete()` bypass it. Add a DB trigger, or override `delete` and document the rule. `touch()` and `record_call_event` do raw UPDATEs, so any later full `save()` overwrites `last_activity_at`; require `update_fields` everywhere. `record_call_event` needs a `now=None` parameter per Global Constraints. (design, comprehension, impl-readiness)
2. **Task 1: staff events refresh `last_activity_at`.** Claim and resolve events can keep a dead call "live". Refresh activity only for caller and agent events, and add `last_event_at` for the rest. (codebase-details, inventive-catalyst)
3. **Task 1 / Plan A hook:** calling `record_call_event` from `serials.*` makes scheduling import triage. Record the event in `booking_flow`, or pass a callback. Define the `doctor`, `start`, `from` and `to` detail formats, and whether the call runs inside Plan A's `atomic`. (codebase-details, impl-readiness)
4. **Migrations:** triage is at `0002_turn_passage_ids` and Plan A adds 0003. Name Plan B's migration `0004_call_tracking`, depend on Plan A's migration, and generate it only after Plan A merges. (codebase-details, impl-readiness)
5. **Task 3: end-of-call `abandon` takes no row lock.** Use `select_for_update`, re-check the state, and make a repeated end-of-call report idempotent (no second `call.end`). Look up the session by `session_ref` before branching on `event_type`. (codebase-details, impl-readiness)
6. **Task 3: "add `abandon` if missing" is moot.** It exists at `transitions.py:32` (OPEN_STATES, `is_system`); remove the wording. Populate `voice_stack` and `recording_consent` at creation. (zoom-out, codebase-details, impl-readiness)
7. **Task 3: the sweeper wipes `booking_state` in the middle of contact capture.** Raise a callback handoff carrying the captured contact before clearing. (inventive-catalyst)
8. **Task 4/5: Celery eager default.** `CELERY_TASK_ALWAYS_EAGER=True` (`settings/base.py:201`), so a 30 s download runs inside the webhook request in dev. Name the beat entries and schedules. (codebase-details, impl-readiness)
9. **Task 5:** the `staff_summary_prompt.md` content is missing. State that it calls `dialogue.generate_text`, so tests can stub it. List the `write_staff_summary.delay` call sites, each via `on_commit`. For sensitive and emergency handoffs, consider summaries built only from events, and document LLM data processing. (impl-readiness, inventive-catalyst, design)
10. **Task 7: permission codes and paging.** `_require_platform_admin` (`knowledge/views.py:16-20`) returns 401 for anonymous users and its message mentions the knowledge base; state 401/403 or write a dedicated helper. "Needs-person first" conflicts with cursor paging; use a separate unpaginated pinned query. Define `model_versions`, `avg_reply_ms`, `channel` and `booked_by_voice_today`. `recording.url` must always be the relative `/recording` endpoint. Name the OpenAPI generation command (there is no script in package.json). (codebase-details, impl-readiness, structural, comprehension)
11. **Task 8: consumer.** `connect` must add `platform_calls` via a `database_sync_to_async` platform-admin lookup, and `disconnect` must discard it. A revoked role keeps receiving events until reconnect; accept that explicitly. Reload the row in the `on_commit` callback. `WebsocketCommunicator` tests need pytest-asyncio or `async_to_sync`. The `ws.ts` union addition is safe (verified, `ws.ts:8-16`). (codebase-details, design, impl-readiness)
12. **Task 8/9: load.** Polling every 5 s plus a broadcast on every turn multiplies with the number of admin tabs. Debounce broadcasts to at most 1 per second per session, pause polling while the WebSocket is healthy, and cache overview counters briefly. (inventive-catalyst, zoom-out)
13. **Task 9:**
    - The sidebar file path, API client module and query keys are not named.
    - The `src/i18n/calls.ts` loader is missing from Files, and `calls.*.json` sits right next to the existing `call.*.json`.
    - The admin `/doctors` route would collide with `(patient)/doctors`.
    - Links to pages from Plans A, C and D should be gated until those pages exist.
    - Task 9 has no test step; add component tests or mark it as a manual check.
    
    (impl-readiness, structural, comprehension)
14. **Structure.** Add `## Tasks` and `## File Structure` headings. Name the test file in every "Run them" step, and add `test_triage*.py`, `test_referral_alignment.py` and `test_vapi_provider.py` to the verification steps of Tasks 2, 3, 4 and 10. List which handoff reasons the model may emit and which only the platform raises (`code_check_failed` and `system_failure` are missing from `HANDOFF_RE`). Define the undefined references (spec ids, "§0", "the reference video" layout). (structural, impl-readiness, comprehension)

---

## Confirmed accurate (verified against code)
- `abandon` transition exists with `is_system` (`transitions.py:32`).
- Platform-admin detection via `hasattr(user, "platform_admin")` matches `knowledge/views.py`.
- `broadcast_event` exists (`consumers.py:70`). `event_broadcast` forwards only type, id, state and version (`consumers.py:57-67`), which suits `call.changed`.
- Red-flag runs before dialogue (`services.py:376-387`), so "emergency beats marker" holds as long as the marker is parsed after that check.
- The `[DONE]`/`[EMERGENCY]` marker pattern (`dialogue.py:32-33`) supports adding `HANDOFF_RE`.

## Strengths
The core shape is the right size for the request: a single `raise_handoff` where emergency always wins, a single `call_status` rule, CallEvent, ids-only WebSocket events, the claim-race 409 test, `skip_locked` in the sweeper, call log restricted to platform admins, and a fixed Bangla handoff sentence that never promises a human is on the line now.
