# Goldfish Review Report: Plan D (Call Experience and Settings)

**Target:** `docs/superpowers/plans/2026-12-19-plan-d-call-experience-and-settings.md` (whole document)
**Context:** spec `2026-12-19-voice-agent-product-spec.md`, Plan B `2026-12-19-plan-b-call-log-and-handoff.md` (Task 4)
**Verdict:** Needs revision before anyone executes it. 5 blockers, 12 majors, 12 minors.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `codebase-details` | completed (checked against the real code) |
| `design` | completed |
| `implementation-readiness` | completed |
| `structural` (comprehension lens folded in) | completed |
| `zoom-out` (inventive-catalyst lens folded in) | completed |
| `comprehension` as its own reviewer | not run (covered as a lens inside `structural`) |
| `inventive-catalyst` as its own reviewer | not run (covered as a lens inside `zoom-out`) |
| `style` | not run (optional) |

---

## Blockers

### B1. The greeting is not guaranteed to be spoken exactly once, and one branch leaves every call silent (Task 6 "Greeting rule")
* **Lens:** codebase-details, design, zoom-out, implementation-readiness
* **Problem:** The plan says "read controller.ts, then decide". The code already answers this:
  * `services.py:187-199` only stores the greeting as a `Turn`.
  * `views.py:202-230` calls `provider.speak` only in reply to a patient transcript.
  * `providers/vapi.py:66-68` caches `controlUrl` only after the first webhook, and `speak` drops the text when no URL is cached (`:86-88`).
  
  So with `firstMessageMode="assistant-waits-for-user"` and an empty `firstMessage`, the caller hears nothing until they speak. Pushing the greeting through the control URL races the webhook: if it loses, the caller hears nothing; if both paths fire, the caller hears the greeting twice. Today the spoken greeting comes from the dashboard `firstMessage`, which isn't in the repo.
* **Fix:** Choose one path in the plan. The backend's per-call overrides set `firstMessage = session.greeting` and `firstMessageMode = "assistant-speaks-first"`. `assistant.json` leaves `firstMessage` empty. The turn loop treats turn 0 as already spoken and never sends it through `speak`. The fallback prompt must never produce a greeting. Add tests: exactly one greeting per session; nothing extra on a duplicate or late `status-update`.
* **Note:** The design lens preferred speaking through the control URL on `in-progress`. Because of the caching race described above, the reviewers settled on the per-call `firstMessage`.

### B2. The greeting shows up twice in the on-screen transcript (Tasks 4 and 5, controller contract)
* **Lens:** codebase-details
* **Problem:** `controller.ts:288` seeds the turns from `data.turns`, which already include the greeting. `vapiClient.ts:79-87` then adds Vapi's own transcript of `firstMessage` as a second assistant bubble.
* **Fix:** In voice mode, drop the first assistant final caption when it matches the seeded greeting, or don't seed the greeting turn. Add this to the manual checks.

### B3. The browser can still turn Vapi recording on, so consent is not enforced (Task 5, Task 6 Step 3, Review Focus 4)
* **Lens:** design, zoom-out
* **Problem:** The Vapi Web SDK calls `vapi.start(assistantId, overrides)` with a public key. Whatever the backend builds, a modified client can send `artifactPlan.recordingEnabled=true`. Plan B's `store_call_recording` gate only stops us copying the file. Vapi would still record and keep the audio. So the claims "the browser can't turn recording on" and "nothing is stored" are false.
* **Fix:**
  * (a) Make the assistant's default `recordingEnabled: false` in the synced config.
  * (b) Better: use Vapi's `assistant-request` server message so the backend returns each call's config based on the stored `recording_consent`. The client can then no longer change it.
  * (c) On `end-of-call-report`, if a `recordingUrl` arrives and there is no consent, delete the call's artifacts through the Vapi API, ignore the URL, and log a `CallEvent`. Test this path directly.
  * (d) Make `recording_consent` unchangeable once the session is created, and store the consent-text version and a timestamp.

### B4. The credentials and overrides contract doesn't match the code (Tasks 5 and 6)
* **Lens:** codebase-details, implementation-readiness
* **Problem:**
  * `providers/base.py:15-23` `to_dict()` spreads `metadata` into the top level, so the client gets `creds.overrides`, not `metadata.overrides`.
  * `src/voice/types.ts:16-23` has no `overrides` field, and `controller.ts:348-355` copies only 5 fields.
  * `vapiClient.ts:97` hard-codes `{ metadata: { session_ref } }`. Passing the overrides "as returned" would drop `session_ref`, which the webhook needs (`vapi.py:61-64`, `test_vapi_provider.py:21`).
  * `create_session(session_ref, language)` (`base.py:41`, `vapi.py:40`, `placeholder.py:22`, called at `views.py:208`) has no way to receive the consent.
  * The override builder has no name, signature or shape.
* **Fix:**
  * Define `build_call_overrides(session) -> dict` in `vapi_config.py`. It returns `artifactPlan.recordingEnabled`, `firstMessage`/`firstMessageMode` (B1), and `metadata.session_ref`.
  * Change the Protocol and both providers to `create_session(session_ref, language, recording_consent=False)`, or pass the session in.
  * Add `overrides?: Record<string, unknown>` to `types.ts`, map it in `controller.ts`, and remove the hard-coded literal in `vapiClient.ts`.
  * List `base.py`, `placeholder.py`, `views.py`, `types.ts`, `controller.ts` and `vapiClient.ts` under Modify.
  * Move this builder into its own task placed before the call start page (see M1).

### B5. Task 2 breaks existing tests without naming them, and it contradicts the greeting-language rule
* **Lens:** codebase-details, implementation-readiness, structural
* **Problem:**
  * `test_triage_interview.py:101-102` asserts that `"৩ মিনিট"` is in the greeting. The new default greeting drops it.
  * `test_triage_knowledge_context.py:28-30` asserts a Bangla greeting when `language="en"`. The plan says the greeting follows the session language, which contradicts `prompt.md:42` and the comment at `services.py:186` ("always Bangla").
  * `test_voice_summary_fix.py:100` relies on "only the greeting exists".
  * `test_existing_greeting_tests_updated` is not a real test.
* **Fix:** Decide bn-only or per-language and update `prompt.md` to match. Name each test edit as a concrete step, and add `test_voice_summary_fix.py` to the Task 2 run. Check the 220-character limit against the final greeting.

---

## Majors

### M1. Tasks 5 and 6 are in the wrong order (Task 5 "Do Task 6 before this step")
* **Lens:** all five
* **Fix:** Renumber the tasks, or pull the override builder (B4) into a task that comes before the call start page. Fix the Review Focus cross-references too: item 2 points at Task 6 for `callSetup`, and item 4 cites a test that is actually in Task 6.

### M2. Patients can't read the agent name or service name (Tasks 3, 4 and 5)
* **Lens:** structural, codebase-details, implementation-readiness
* **Problem:** The only endpoint is admin-only. `CallScreenProps` (`CallScreen.tsx:14-28`) has no agent name, so "TriageView needs no change" is false. Task 5 edits `TriageView.tsx` anyway. "Service name" is not a field at all.
* **Fix:** Add `agent_name` (and `service_name_*`, or drop the service name from the card) to the `POST /triage/sessions` response or a public `GET /api/v1/triage/agent-profile`. Add an `agentName` prop and define the fallback text for when the name is blank.

### M3. Admin extra instructions are a prompt-injection risk (Global Constraints; Task 2)
* **Lens:** design
* **Problem:** A header saying "these never override the safety rules" is only a request to the LLM. A stolen or careless admin account could add fake numbers or URLs, made-up fees or doctors, remove the AI disclosure, or add fake `### SYSTEM:` headers. `agent_name_*` goes into the prompt as well.
* **Fix:**
  * State that the red-flag and emergency decision is made in code, before the LLM runs.
  * When saving, reject phone numbers (ASCII and ০-৯ digits, spaced or dashed), URLs, role or heading markers, and "ignore previous" in both languages.
  * Wrap the text in delimiters and present it as data.
  * The output validator rejects any number other than 999 and the front-desk number, and any fee or doctor that didn't come from tool results.
  * Add adversarial tests and store the before and after text in the audit event.

### M4. Voice-path selection is in the wrong file, and the webrtc client is never used (Task 5)
* **Lens:** codebase-details, structural
* **Problem:** `callSetup.ts` only builds the Vapi call. The provider choice happens in `controller.ts:295-357`. Nothing ever creates `WebrtcVoiceClient` (the controller uses `PlaceholderVoiceClient`, `:82,146`). A missing `VAPI_WEBHOOK_SECRET` raises an error (`vapi.py:42-43`), and the controller goes back to `permission_prompt` instead of text mode. Global Constraints and Task 5 also disagree about checking for bn-BD support.
* **Fix:** Point Task 5 at `controller.ts`. Either wire up the webrtc client with its own steps or drop that branch. On `ProviderUnavailableError`, call `startTextSession()`. Write one rule for choosing the voice path, including iPadOS detection (`maxTouchPoints > 1 && /Macintosh/`).

### M5. The settings API URL is wrong (Task 3)
* **Lens:** codebase-details, implementation-readiness
* **Problem:** `config/urls.py:89` mounts the triage URLs at `api/v1/triage/`, so the route would end up at `/api/v1/triage/admin/agent-settings`.
* **Fix:** Add `path("api/v1/admin/agent-settings", ...)` in `config/urls.py`, as knowledge does at `:69`. Regenerate `openapi.json` and `schema.d.ts`. Name the permission class, the JSON request and response shapes, the error format, the admin nav link and how the i18n namespace is loaded.

### M6. The mobile layout misses known pitfalls (Tasks 4 and 5)
* **Lens:** implementation-readiness
* **Problem and fix:**
  * `100dvh` doesn't shrink when the iOS keyboard opens. Use a `visualViewport`-driven `--vvh` variable (`height: var(--vvh, 100dvh)`), plus `interactive-widget=resizes-content` for Chrome Android. Inputs need a font size of at least 16px, or iOS zooms in.
  * `env(safe-area-inset-*)` returns 0 without `viewportFit: "cover"` in the Next viewport export. Name the file.
  * On iOS, `getUserMedia`, `AudioContext.resume` and the ringtone must start inside the tap handler, before any `await fetch`. Alternatively, create the session on page load or when the consent box is ticked.
  * Give separate Bangla copy for `NotAllowedError` and `NotFoundError`.
  * Say what happens on `visibilitychange`: iOS stops the mic when the app goes to the background.
  * Name the reduced-motion mechanism, for example `motion-reduce:animate-none`.

### M7. Interim captions have no data source (Task 4)
* **Lens:** codebase-details
* **Problem:** `vapiClient.ts:80` drops partial transcripts, and `TriageCaptionEvent` has no interim flag.
* **Fix:** Add `interim?: boolean`, emit partials and replace them when the final arrives. List the files. Otherwise drop the requirement.

### M8. Plans B and D conflict on silence timeout and on who owns `vapi.py` (Task 6)
* **Lens:** codebase-details, structural
* **Problem:** Plan D sets `silenceTimeoutSeconds = 30`. Plan B sets `CALL_SILENCE_SECONDS = 120` and spec I10 says 120 s. Both plans edit `create_session`.
* **Fix:** Pick one value. Map each Vapi end reason (silence, hang, max duration) to Completed, Abandoned or Failed, so calls don't get stuck as "Live". Name the plan that owns the override code and update the docstring at `vapi.py:9-12`.

### M9. Dependencies are understated (header)
* **Lens:** all
* **Problem:** Task 2 edits Plan B's `handoff.py`, which doesn't exist yet. Task 1 uses Plan A's `normalise_phone` with a vague "or a local copy". Task 5's checks need the Plan B call detail page.
* **Fix:** List each dependency on Plans A and B for each task. Change the header to "Tasks 1 and 3 can start before Plan B".

### M10. Overrides and credentials aren't bound to the session (Tasks 5 and 6)
* **Lens:** design
* **Fix:** Require a single-use session token for voice credentials. Set the session id in metadata on the server only. The webhook rejects call ids that don't match the call bound to the session. Pass through only an allowlist of override keys.

### M11. AgentSettings caching and concurrent saves don't work (Task 1)
* **Lens:** all
* **Problem:** The key `agent-settings:v{updated_at}` can't be looked up without first reading the row it caches. Two admins saving at once overwrite each other. Changing settings mid-call gives one call mixed greeting and rules.
* **Fix:** Use a fixed key (or no cache at all) and delete it in `transaction.on_commit`. Use `select_for_update` plus an ETag, returning 409 on conflict. Snapshot `settings_version` on the session.

### M12. Task 6 is overbuilt (assistant config as code plus sync command)
* **Lens:** zoom-out
* **Problem:** Vapi only does STT/TTS. Almost every setting that matters can go in the per-call overrides. `assistant.json` plus a PATCH command creates a second source of truth that drifts from the dashboard. It also needs `PUBLIC_API_BASE`, `VAPI_ASSISTANT_ID`, `VAPI_PRIVATE_KEY`, `requests`, the management `__init__` files and masking.
* **Fix:** Keep only `build_call_overrides` and a short note on deploy settings. If the sync command stays, list the env variables in `base.py` and `.env.example`, raise CommandError when they are missing, and define the masking. Note that B3(a) does depend on the assistant's default config, so that one setting must be documented somewhere either way.

---

## Minors

1. **Spec D4 contradiction.** D4 says audio is "recorded, played and downloadable". Plan D makes recording opt-in. Record the change in spec §4 and say Plan D covers only the consent half of D4. (structural, design)
2. **Greeting rules aren't testable.** The "AI" substring check passes on "not AI". Give a phone regex (7 or more ASCII or Bangla digits). Measure the 220-character limit with Nabanita. (design, structural)
3. **`front_desk_number CharField(11)`** won't hold +880 numbers (14 characters) or landlines. Match the normaliser's output. (design, structural)
4. **Task 1 migration details are missing.** Name the file, its dependency, the RunPython insert and reverse functions, and `CheckConstraint(condition=Q(id=1), ...)`. The 1000-character limit must be enforced in the serializer. Name the audit event. (readiness)
5. **There is no frontend test runner** (`package.json` has only `typecheck`). Delete the "write callSetup.test.ts if a runner exists" clause and state the manual check. Optionally add vitest as an explicit step. (codebase-details, readiness)
6. **Task 5's backend test duplicates Plan B Task 4.** Reference Plan B's test instead. (codebase-details)
7. **The fallback prompt carries its own emergency script.** Limit it to a "please wait" line. (zoom-out)
8. **The disclosure copy leaves out audio storage under consent** and the spec "use made-up details" line. Make it depend on consent. (structural)
9. **Missing strings.** The five Bangla sample prompts and the microphone-denied copy aren't written out. (readiness)
10. **`CallCaptions.tsx:31`** has fixed `max-h-[340px]` and `lg:max-h-[460px]` values that conflict with a full-height layout. Remove them. (codebase-details)
11. **Undefined terms.** Add a glossary or environment-variable table: control URL, platform text, `ProviderCredentials.metadata`, `EMERGENCY_PATHWAY`, context blocks. (structural)
12. **Document structure.** Tasks sit under the "Review Focus" H2, and the sub-blocks differ from task to task. Add a "Tasks" H2 and use Files / Interfaces / Test / Steps in every task. (structural)

---

## Vapi field-name check (confirm against the current Vapi API reference before running Task 6)

| Field | Assessment |
| --- | --- |
| `firstMessageMode` (`assistant-speaks-first`, `assistant-waits-for-user`) | Likely valid. Use `assistant-speaks-first` (see B1). |
| `artifactPlan.recordingEnabled` | Likely valid, including in `assistantOverrides`. Client overrides can change it (see B3). |
| `monitorPlan.controlEnabled` | Likely valid. Required for `controlUrl`. |
| `silenceTimeoutSeconds`, `maxDurationSeconds` | Likely valid. The silence value conflicts with Plan B (see M8). |
| `serverMessages` (`transcript`, `status-update`, `speech-update`, `end-of-call-report`, `hang`) | Mostly valid. Consider `transcript[transcriptType="final"]` to cut webhook load. Check that `hang` is a valid value. |
| `serverUrl` / `serverUrlSecret` | **Uncertain.** These are likely deprecated in favour of `server: {url, secret}`. |
| `backgroundDenoisingEnabled` | **Uncertain.** It may have been replaced by `backgroundSpeechDenoisingPlan`. |
| transcriber `azure` + `bn-BD` | **Most uncertain.** Azure STT has historically listed Bengali only as `bn-IN`. Check Vapi's language list, or fall back to `bn-IN`, Google or Deepgram `bn`. |
| voice `azure` / `bn-BD-NabanitaNeural` | Plausible. It is a real Azure neural voice. |

Pin the Vapi API version you checked in the plan. If Task 6 keeps the sync command, add a dry-run or smoke-test step.
