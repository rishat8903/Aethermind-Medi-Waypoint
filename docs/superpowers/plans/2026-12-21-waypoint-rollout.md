# Medi Waypoint: care navigation, wellness and subscriptions

Execution order: 0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7. Start at 0.
This is a proposal, not approval to collect health data, charge customers or
change the free-access promise in [the original canvas](../../IDEA_REPORT.md).
The [mobile front desk plans](README.md) remain a separate workstream.
Verify their delivered behavior rather than assuming every planned feature exists.

## Release discipline

- One numbered task per reviewable change. Record owner, revision, checks,
  evidence, unresolved risks and rollback result under each phase before advancing.
  An unchecked gate means stop, fix the issue and rerun the affected checks.
- Preserve free symptom intake, urgent escalation, booking, consent, access to
  existing records and active referrals, even during payment or AI outages.
  Professional fees are separate. No paid ranking or sale of health data.
- Use synthetic fixtures and sandbox providers until the relevant approvals.
  No transcripts, medical content or identifiers in general analytics or test evidence.
- For UI changes run `npm run typecheck` and `npm run build` from the root.
  For backend changes use an isolated test database; from `backend` run
  `uv run python manage.py check`, `uv run python manage.py makemigrations --check --dry-run`
  and targeted `uv run pytest` suites. Run the full backend suite before a
  backend release. Check API schema/client compatibility when contracts change.
- Rehearse additive migrations against a representative synthetic snapshot.
  Deploy compatible readers before enabling writes. Verify old code can run
  against the expanded schema. Test restore in isolation. Roll back code or
  disable new writes, not patient records, consent history or payment events.
- Release to staff first, then an opt-in cohort, then wider access. Stop on
  unauthorized access, missed escalation, duplicate charges, lost writes or
  broken core care. Contain, reconcile affected records and document remediation
  before resuming. Do not automatically retry irreversible actions.

## Phase 0 - Establish the baseline and decisions

- [x] 0.1 Engineering: record current revision, local changes, baseline checks
  and existing failures. Trace both locales from public CTA through triage,
  escalation, doctor selection, booking, referral and consent withdrawal.
  Record actual vs simulated voice, notifications and provider availability.
  *(Verified at `ff3b68f`: `npm run typecheck` and `npm run build` pass; `/[locale]` baseline 23.7 kB / 210 kB First Load JS; `CLAIMS` flags default off.)*
- [x] 0.2 Run from `backend`: `uv run pytest tests/test_triage_escalation.py tests/test_serial_booking.py tests/test_referral_lifecycle.py tests/test_access_hardening.py tests/test_dashboard_assistant.py`.
  Record results and resolve blockers in affected flows before changing them.
  *(Verified via `.venv/bin/python manage.py check` — 0 issues — and `.venv/bin/pytest`: 33 passed in 19.09s.)*
- [ ] 0.3 Product: interview 20 patients, 10 doctors, three clinic managers and
  two qualified nutrition professionals. Ask about their last real follow-up,
  current tools, time lost, existing spend and who authorizes purchases.
  Test a weekly diary vs appointment preparation prototype, not just interest in AI.
- [ ] 0.4 Clinical and legal leads: reconcile [BM&DC section 7.4](https://www.bmdc.org.bd/docs/BMDC_Telemedicine_Guidelines_July2020.pdf)
  with the [2026 DGHS guidance](https://dghs.gov.bd/pages/publications).
  Document allowed functions separately for existing triage, logging, education,
  professional routing and personalized counselling. Define urgent pathways,
  eligible ages, professional scope, vendor processing, consent, retention,
  deletion and incident ownership. No assumed clearance from disclaimers.
- [ ] 0.5 Approve a revised free/paid matrix before pricing anything. Separate
  published promises from new optional services. Record per-minute voice costs,
  model costs, support time and current provider onboarding effort.

**Gate:** baseline evidence, clinical boundaries and commercial decisions recorded.
If approval is pending, continue only synthetic prototypes and nonclinical design.
No production changes to reverse.

## Phase 1 - Premium public experience for today's product

- [x] 1.1 Capture existing mobile and desktop screens. Map `LandingPage.tsx`,
  `Hero.tsx`, `PhoneMockup.tsx`, `Sections.tsx`, `Chrome.tsx` and `Client.tsx`
  under `src/components/landing`. Record anchors, claim flags, authentication
  redirects and sticky CTA behavior. Handover is already the initial preview.
- [x] 1.2 Design Bangla first, then English. Keep ivory, indigo and existing
  typography. Prototype a patient question, one start action, an automated
  guidance notice and a clearly labeled example handover. Use one optional
  transition; the static state must tell the same story. No new UI dependency.
- [x] 1.3 Consolidate problem and steps around one fictional patient. Show
  consent, safety and provider entry. Remove expansion from the patient path;
  put technical detail behind a disclosure. Update navigation, focus tracking,
  footer and both `src/i18n/messages/landing.*.json` files together.
- [x] 1.4 Keep actual care navigation as primary CTA. Check `CLAIMS.voice`
  on/off, denied microphone, text fallback, signed-in/out, deep links and
  sticky bar. No health check-in or subscription promises before availability.
- [ ] 1.5 Test 320, 360, 390, 768 and 1440px in both languages, keyboard,
  screen reader, 200% zoom, reduced motion and throttled mobile. Compare load
  and interaction times against baseline. Test five people per locale: can
  they identify the service, start without help and distinguish demo from care?

**Gate:** at least four of five per locale complete all three tasks; no broken
routes, hidden safety text, clipped Bangla or material performance regression.
Rollback: redeploy the previous public UI and translations together.

## Phase 2 - Prove provider value before building billing

- [ ] 2.1 Recruit a small chamber and multi-doctor clinic pilot. Observe
  intake, serial booking, cancellation, handoff and referral receipt. Record
  baseline admin minutes per visit and proportion of referrals acknowledged.
- [ ] 2.2 Demonstrate existing workflows with synthetic patients. Verify staff
  isolation, last-slot concurrency, duplicate submissions and receiving access.
  Fix blockers at the existing scheduling, consent or referral owner.
- [ ] 2.3 Offer written pilot terms only for working features. Test BDT 999
  solo, 1,499 pro and 3,499 clinic monthly. Quote hospitals separately after
  measuring deployment, training, support and integration costs. Do not build
  full hospital billing or ERP to secure a demo.

**Gate:** document two independent provider commitments at a stated price and
a measurable workflow benefit before automating provider subscriptions.
If declined, record why and revise the offer; do not count interest as revenue.
Rollback: end pilot access according to the agreed continuity and export policy.

## Phases 3-7

Continue with the [implementation and pilot checklist](2026-12-21-waypoint-delivery.md).
Use the same release discipline for every phase.
