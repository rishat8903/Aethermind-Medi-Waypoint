# Mobile front desk: execution order and acceptance

Use this as the integration checklist for the five detailed plans. Target mobile web, not an inbound telephone line. Shefa General Hospital and Sathi are synthetic demo settings, not global production defaults.

## What exists vs. what to build

| Reference | Current repository | Delivery |
|---|---|---|
| Web call | `src/voice/controller.ts` already routes credentials to Vapi or a fallback and maps captions. Placeholder mode is not proof of live audio. | D: reuse controller, session and language handling. B: persist outcomes. |
| Doctors and Serials | Patient doctors/appointments, admin schedules and Django Schedule, Slot, Appointment exist. `create_appointment_request` and `execute_appointment_transition` already mutate scheduling state. | A: extend those paths to share slot exclusion with voice and desk. Race an app request against voice for the last slot; only one succeeds. |
| Overview and Calls | `/dashboard` belongs to the clinician queue. There are patient triage sessions, not an admin call console. | B: add permission-filtered destinations through `src/auth/nav.ts`, not a replacement dashboard. |
| Knowledge and Settings | Admin Knowledge already has document upload, approval and search. No matching settings page in the admin route group. | C: extend Knowledge. D: add settings. Keep platform-only controls out of facility navigation. |
| Referrals and emergency | Existing clinical routes and services go beyond the demo. | E: protect access now; stage new clinical features separately. Never defer existing emergency escalation. |

## Build order

1. **Before live data:** E Task 0; verify denial for unrelated staff. Run D Task 7's capability check first, not its implementation. Confirm authenticated provider events bind to the correct session and recording defaults off. Use synthetic callers until consent, retention, deletion and provider processing are approved.
2. **Make a booking without audio:** A through Task 10. Seed a Medicine doctor at Shefa, Sat–Thu 17:00–21:00 Asia/Dhaka, BDT 800, ten-minute intervals. Verify live fees, leave, full sessions, duplicate confirmations and lost-slot re-quote. Demo SMS uses a fake delivery backend; say "simulated", not "sent".
3. **Connect the call:** D Tasks 1–4, B Task 1, then D Tasks 5–7 and B Tasks 2–10. B's dependency on D7 gates recording activation, not schema creation. Recheck A Task 11 on the integrated path. Bring in C's scoped articles and search before testing FAQ calls; schedule C Task 6's book re-ingestion separately.
4. **Prove the real voice path:** compare ElevenLabs Scribe (`scribe_v2_live` as reported), Gemini Flash-Lite and Cartesia Sonic-3 against supported provider IDs, Bengali streaming, actual synthesized digits, interruption and available telemetry. Keep Vapi as transport if compatible; do not replace Django booking or safety rules with provider actions. Record observed IDs and gaps. If unsupported, document the mismatch before selecting a substitute; never label a placeholder as a live call.
5. **After MVP:** E Tasks 1–5. Separately scope PSTN, verified forwarding destinations, transfer consent, busy/no-answer fallback and operator acknowledgement. A callback task is not a transfer.

## Mobile interaction contract

Use existing `src/tokens/tokens.css`, UI components and bn/en messages. Paper background, ink text, indigo primary action, surface for the active task, muted dividers between rows. Reserve destructive styling for End and destructive confirmations. Use text and icons for status. At 320–767 px use 16 px gutters, 8 px spacing increments, 16 px body/input text and generous Bengali line height (1.6). Keep names wrapping and phone/code strings intact. Check 4.5:1 body contrast and 48 px hit targets.

- **Caller:** show service, language, AI disclosure, transcript notice and separate optional recording choice before the microphone prompt. Primary "কল শুরু করুন", secondary text path. In-call: compact name/status/timer header, scrolling speaker-labelled captions, thumb-reachable mute and end above the safe area. Use dynamic viewport height. Pin to newest only while already at bottom; otherwise show "New messages". Announce final turns only. Permission denied, audio blocked and disconnected states offer specific recovery without replaying booking writes.
- **Review:** render the spoken proposal inline, not a second booking flow. Show doctor, facility, full date, window, estimate, fee and masked phone. Correct or confirm through the same state machine. Only a committed result shows serial and copyable code. Keep the receipt reachable after a later handoff or disconnect.
- **Staff:** preserve existing shell and role destinations. Prioritize Overview, Calls, Serials and More on narrow screens. More includes authorized Doctors, Knowledge, Agent Settings and existing admin tools. Overview leads with open callbacks, then today's counts and latest calls. Tap a count to open the equivalent filtered list. Preserve filters, focus and scroll on Back.
- **Calls:** row = time, status, masked caller and outcome. Full-screen detail starts with pending callback reason and claim/resolve action, then summary, linked serial, audio, transcript and expandable model/action timestamps. Show Web call, duration and reply time. Keep playback mounted during refresh. A second staff claim conflict refreshes ownership, never overwrites it. If no verified callback number exists, show that instead of a dial button.
- **Serials:** group by doctor/session with prominent serial and estimated time; reveal contact/code only to authorized staff. Doctors shows the next session and fee before qualifications. Use single-column editors with persistent labels, inline errors, unsaved-change warning and a reachable Save. Knowledge previews the source and facility; Settings previews the localized greeting before save.
- **Responsive proof:** at 768 px retain readable lists; at 1024 px allow tables and list/detail panes with the same URLs. Check 320/375/768/1280 px, 200% zoom, keyboard and screen reader, reduced motion, iOS Safari and Android Chrome. Test loading, empty, stale, retry and restricted states. No horizontal clipping, focus under sticky controls or private-data flash on role changes.

## Release replay

Freeze a Wednesday before opening with serial 1 occupied. Ask in Bengali for Medicine, visiting days and fee. Use A's grouped phone fixture, request English digits, correct the name, then confirm twice. Expect one serial 2 at about 17:10, one numeric code (intentional difference from `95UCE2` for speech reliability), one simulated SMS and a 30-minute arrival reminder. Ask about the model, then directions, then say goodbye. Expect refusal, correct Shefa directions, one unresolved Needs a person call and the booking still present. Verify the log, action ordering and authorized seekable audio. Repeat without recording consent: no audio artifact anywhere.

In another call reschedule with code and matching phone. Wrong phone reveals nothing; occupied destination keeps the original; success releases it once. Separately test emergency interruption during confirmation: 999 first, no implicit booking. Run the affected Django suites on PostgreSQL and frontend typecheck per plan; attach device results and observed provider limitations before sign-off.
