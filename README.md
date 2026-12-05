# Medi-Waypoint (Round 1 Static Frontend Mockup)

**Team Aethermind** - Department of CSE, International Islamic University Chittagong (IIUC)  
Mushfiqur Rahman | Shahriar Ahmed | Khondaker Ashiqur Rahman

Medi-Waypoint is a bilingual (Bangla and English) patient navigation and closed-loop referral web platform for Bangladesh. It guides patients at first contact to a suitable nearby doctor and carries records, reports, consent, and referral outcomes across clinics and hospitals.

> **Round 1 Scope Notice:** Per the competition rules (Section 3.2), this repository contains **only the static Round 1 frontend UI mockup and project documentation**. No backend server, database, or AI code is included prior to December 11 at 12:00 PM. All screens run on local static sample data in the browser.

## What You Can Explore in This Prototype

Use the top **Round 1 Static UI Prototype** switcher bar to jump straight into any portal without a backend login:

- **Landing Page (`/bn` or `/en`):** Bilingual overview of the problem, 4-step handover workflow, safety principles, and audience views.
- **Patient Portal (`/bn/home`, `/bn/triage`, `/bn/doctors`, `/bn/appointments`, `/bn/reports`, `/bn/consents`):**
  - Static Bangla/English voice and text triage UI preview (including sample emergency alert view and reviewable summary)
  - Right-tier doctor search by area and specialty with slot request preview
  - Active appointment Handover Tracker, lab report wallet, and explicit sharing consent cards
- **Doctor and Receiving Hospital Portal (`/en/dashboard`, `/en/patients`, `/en/referrals`, `/en/ed`):**
  - Clinician queue for pending appointments, incoming referrals, and outgoing referrals
  - Patient chart with prior lab timeline and side-by-side OCR report verification preview
  - 8-state closed-loop referral tracking from sent to outcome returned
  - Hospital Emergency Department arrival and triage board
- **CHW / Staff Intake and Emergency Mode (`/en/patients/new`, `/en/referrals/new`, `/en/emergency`):**
  - Phone-less patient registration preview (`MWP-XXXXXXXX`) and assisted consent UI
  - 5-field emergency referral form with printable zero-PII QR referral slip (`MW-REF`)
- **Facility Admin (`/en/facility`, `/en/schedules`, `/en/capacity`, `/en/staff`):**
  - Facility directory, schedules, dated capacity reports, and staff overview

## Local Development

```bash
npm install
npm run dev
```

Open `http://localhost:3000` (redirects automatically to `/bn`; switch between Bangla and English anytime using the language toggle).

## Static Build & Deployment

```bash
npm run build
npm run start
```

Deploy directly to Vercel or Netlify as a standard Next.js frontend project with zero environment variables required.

## Project Documentation

- [Idea Report](docs/IDEA_REPORT.md)
- [7-Slide Lean Canvas and Pitch Deck Contents](docs/PITCH_DECK.md)
- [3-Minute Video Pitch Script](docs/VIDEO_SCRIPT.md)
