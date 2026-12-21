# Waypoint delivery checklist: phases 3-7

Prerequisite: [rollout gates and phases 0-2](2026-12-21-waypoint-rollout.md).
Targets below are proposed pilot decisions, not benchmarks or public claims.

## Phase 3 - Free adult check-in, without AI dependency

- [x] 3.1 Define the minimum bilingual journey: opt in, select a goal, report
  sleep or activity, review, edit, save, revisit and withdraw. Allow skips.
  Explain what is saved, who sees it and how to remove it. No family access.
- [x] 3.2 Add `backend/apps/wellness` for confirmed check-ins, goals and
  dated entries. Reuse existing identity, consent and audit ownership. Derive
  owner from session, never request body. Keep self-report separate from
  clinical observations. Store units, source and observed date; distinguish
  missing from zero. Do not copy diagnoses or entire chat histories.
- [x] 3.3 Implement owner-scoped read, save, correct and removal operations
  under the approved retention policy. Validate ranges and dates on the server.
  Use existing idempotency conventions and reject stale competing edits.
  Update API contract and typed client before connecting the patient UI.
- [x] 3.4 Add a patient-home entry in both locales. Start with manual input.
  Show goal progress and next appointment from existing scheduling data.
  No overall medical score or recommendations inferred from sparse data.
- [x] 3.5 Test another patient's ID, staff without consent, revoked access,
  double save, stale tabs, interrupted submission, missing fields, timezone
  boundaries, correction and removal. Verify no medical content in telemetry.

**Gate:** approved adults can finish, correct and remove an entry without AI.
No unrelated user can read it. Rehearse disabling intake while preserving access
to saved data. Only then invite a small supervised cohort.

## Phase 4 - Prove a reason to return

- [x] 4.1 Compute weekly summaries from confirmed entries, with explicit date
  range and missing days. Start with one patient-chosen goal. Add opt-in
  reminders via existing notifications; honor quiet hours, withdrawal and
  deduplication. Test retries, empty weeks and corrected history.
- [x] 4.2 Add meal diary text and editable portions. Pilot local examples in
  Bangla, English and mixed speech. Leave uncertain quantities unknown.
  Defer nutrient estimates until licensed food data, preparation assumptions,
  units and representative portions are reviewed by a qualified professional.
- [x] 4.3 Extend `backend/apps/ai/assistant.py` with draft capture only.
  Apply the approved safety pathway before wellness routing, including mixed
  symptom and diet requests. A model cannot authorize writes, share data,
  select treatment or bypass escalation. Confirm every proposed change.
- [ ] 4.4 Add voice only after text works. Verify microphone refusal, provider
  timeout, mistranscription, safety fallback, explicit recording consent and
  manual input. Test a fixed bilingual set of urgent and ambiguous examples
  with clinical reviewers. No autonomous medical or therapeutic diet advice.
- [ ] 4.5 Run a four-week opt-in pilot targeting 100 adults. Define activation
  as first confirmed check-in plus one goal. Count a return only for a new log,
  goal update or completed review. Report counts and denominators by cohort,
  not just percentages. Track variable cost per active user.

**Gate:** proposed targets: 60% of starters complete intake, 35% of activated
users return on days 7-13 and 20% on days 28-34. Wait for full observation.
Require every critical safety case to pass and review all incidents. If users
do not return, fix the recurring task before selling Plus. Disable voice,
assistant writes or reminder delivery independently; keep manual history usable.

## Phase 5 - Validate payment and release subscriptions

- [ ] 5.1 Confirm optional extras and cancellation terms with product and legal.
  Test one clearly disclosed monthly Plus offer at BDT 149; compare 99 or
  199 only in later cohorts. Exclude professional fees. No annual plans yet.
  Measure actual paid uptake separately from free trials and provider pilots.
- [ ] 5.2 Select an approved merchant and verify sandbox capabilities. Start
  with hosted one-month checkout if recurring mandates are unavailable.
  Never store card credentials or activate on a browser redirect.
- [x] 5.3 Add `backend/apps/billing` for payer, plan, subscription term and
  verified payment ledger. Separate patient and facility ownership. Enforce
  benefits server-side. Distinguish pending, active, expired and refunded;
  cancellation stops renewal without removing paid-through access unless refunded.
- [x] 5.4 Authenticate callbacks, verify merchant, amount, BDT currency,
  order and payer binding against server records. Deduplicate provider events
  and transaction IDs atomically. Reconcile missed, late and conflicting events.
  Test concurrent delivery, forged success, outages, partial failure, refunds,
  expiry, facility membership removal and cancellation in sandbox.
- [ ] 5.5 Recheck free care with no plan, expired plan, exhausted voice limit
  and billing offline. Show price, limits, next charge, receipt, support and
  cancellation in both languages. Obtain separate approval before real charges.
- [ ] 5.6 Start a capped paid cohort. Measure collected revenue less refunds,
  payment fees, AI, voice, messaging, variable support and professional time.
  Compare first renewal and cost by cohort. Do not extrapolate from a few buyers.

**Gate:** ledger reconciles exactly, no duplicate charges or core-care lockout.
Target at least 65% contribution margin before scaling. If economics fail,
pause enrollment and adjust the offer. Rollback stops checkout and new renewals,
keeps reconciliation and refund handling live, and honors existing purchases.

## Phase 6 - Connect to qualified professionals

- [ ] 6.1 Verify current dermatology directory and available appointments
  against real credentials; demo data is not supply. Define dietitian
  credential checks, scope, expiry and supervision separately from doctors.
- [ ] 6.2 Let patients browse by chosen specialty, availability, location
  and disclosed fee. No paid clinical ranking. Require reviewed pathways
  for symptom-driven suggestions. Do not infer a diagnosis from the diary.
- [x] 6.3 Preview a minimal, dated self-report summary. Share only selected
  fields with the named professional after explicit consent. Verify access
  at read time. Use existing booking and referral transitions; recheck slots.
- [x] 6.4 Pilot professional-authored plans with author, date and review status.
  Test revoked permissions, expired credentials, incorrect recipient, declined
  booking, clinician absence and follow-up. No AI publication of clinical plans.

**Gate:** complete a supervised journey through follow-up, including refusal
and revocation branches. Disable new sharing on failure; preserve existing
appointments, clinician records and audit obligations.

## Phase 7 - Expand one offering at a time

- [ ] 7.1 Only after availability, update homepage to promote a free check-in
  and everyday health. Preserve a direct urgent-care route. Show accurate
  pricing and a separate provider proposition. Repeat phase 1 tests and compare
  successful care starts, not just membership clicks. Revert on care regression.
- [ ] 7.2 Test BDT 299 family interest. Start with independently consenting
  adults. Separate payer rights from record access. Test revoked invitations,
  household exit and shared-device privacy. Defer children until guardian
  authority, age transitions and safeguarding rules are approved.
- [ ] 7.3 Pilot one university or employer sponsor. No personal health data
  for sponsors. Verify access after sponsorship ends. Defer aggregate reports
  until privacy review addresses small groups and reidentification.
- [ ] 7.4 Evaluate hospital or NGO rollout only after support capacity,
  access isolation, downtime procedures, restoration and contractual service
  levels are demonstrated. Keep an independent exit/export plan per site.

**Gate:** each expansion needs its own measured value, safety sign-off, support
owner and tested exit. Do not bundle unrelated launches into one release.
