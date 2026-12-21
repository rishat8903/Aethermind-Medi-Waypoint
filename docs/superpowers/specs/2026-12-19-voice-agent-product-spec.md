# Voice Triage Agent with Doctor Booking: Product Spec

Status: draft for review · Date: 2026-12-19 · Owner: product team

This spec covers what the product owner asked for across one working session. It compares a reference demo video (an 11-minute Bangla hospital voice receptionist, "Shefa General Hospital / সাথী") with the current Aethermind Medi-Waypoint code.

## 1. What we are building

A Bangla-first, mobile-first **voice triage agent**. A patient talks to it in a web call. The agent:

1. interviews the patient about their symptoms (the existing triage interview, unchanged in substance);
2. detects emergencies and sensitive situations and flags them for staff;
3. **recommends a real doctor from our database** with specialty, fee, chamber and next free time;
4. **books a serial appointment** with that doctor if the patient agrees, after collecting a name and mobile number;
5. **reschedules or cancels** an appointment when given its booking code and the matching phone number.

Staff run everything from an admin console modelled on the video: Overview, Calls, Serials, Doctors, Knowledge base, Agent settings. Each doctor sees their own serial list on their dashboard.

## 2. Decisions taken in the conversation

| # | Decision | Source |
|---|---|---|
| D1 | The agent's spoken language is Bangla. The greeting opens with "আসসালামু আলাইকুম" and the service's welcome. | Owner |
| D2 | Mobile first, then laptop and desktop. | Owner |
| D3 | The call shows a WhatsApp-style live transcript, and the transcript is stored. | Owner + video |
| D4 | The audio is recorded, played and downloadable in the admin console. | Video |
| D5 | Doctors are **not** embedded into the vector knowledge base. The agent reads them live from the database, so a doctor added in the admin is known immediately and stale data is impossible. | Analysis (owner asked that doctors added in the Doctors section reach the agent) |
| D6 | Davidson stays in the existing PDF RAG pipeline. It is improved with section-aware chunking, and short admin-written Bangla articles are added. | Owner + analysis |
| D7 | An admin call log lists live, ended, failed and needs-a-person calls. Many calls run at the same time. | Owner |
| D8 | A needs-a-person flag is raised for emergency, sensitive, asked-for-person, not-understanding, off-topic and system-failure cases. | Owner + video |
| D9 | **The agent books appointments by voice.** This reverses the old rule "booking is done by the patient in the app" (prompt.md §0, D-23). | Owner (this request) |
| D10 | Booking flow: offer doctor → patient may ask fee and details → patient agrees → agent asks for name and mobile number → agent reads both back and asks for confirmation → booking is created → agent tells serial number, time and booking code, and says to arrive 30 minutes early. | Owner |
| D11 | Serial times follow the doctor's chamber session. Each serial lasts `minutes_per_patient` (default 10): serial 1 starts at the session start and serial N at start + (N−1) × minutes. Doctors sit at different hours (e.g. 3–6 pm, 5–10 pm). | Owner |
| D12 | Every appointment carries a serial number and a booking code. Reschedule or cancel by voice requires the code **and** the phone number it was booked with. | Owner (phone check added for safety) |
| D13 | Appointments are fully traceable: who booked (agent, desk, app), which call, which doctor. They appear on that doctor's dashboard in serial order. | Owner |
| D14 | No step may break atomicity or consistency. There must be no double-booked serial, no lost booking, and no booking without a record of who made it. | Owner |

## 3. Behaviour of the reference video we copy

- **Admin console:** sidebar with Overview, Calls, Serials, Doctors, Knowledge base, Agent settings, plus "Open call page".
- **Overview:** On a call now, Calls today, Serials booked by voice, Passed to a person (with average call length), the last 8 calls, and serials booked today. It refreshes every few seconds by polling.
- **Calls list:** Started, Status (Live, Completed, Needs a person, Failed), Length, Turns, an English one-line Summary, a status filter, and paging.
- **Call detail:**
  - summary, recording with download, and a transcript with per-bubble time and service labels;
  - right column: "Call back this caller" (reason), "What the agent did" (event log: `appointment.book`, `handoff`, `call.end`), and Details (length, channel, average reply time, services used).
- **Serials page:** date, doctor and status filters, plus "Book a serial" for the front desk. Rows are grouped by doctor session with Serial, Around (time), Patient, Phone, Code, Status, and the actions Seen, No-show and Cancel.
- **Doctors page:** doctors grouped by department, with Bangla name, qualifications, chamber sessions (day, from, to, max serials), fee, a "Taking serials" toggle, and leave dates.
- **Knowledge base:** short Bangla articles with a title, answer, category and a "use this to answer callers" toggle, plus a "Test a caller's question" box.
- **Agent settings:** agent name, greeting (under 10 seconds), extra instructions, front-desk number.
- **Public call page:** sample prompts, a disclaimer (transcribed; use made-up details; call 999 in an emergency), a call ring with speaking/listening status, Mute and End call.
- **Agent manners:** it reads the phone number back digit by digit, repeats the booking and asks "ঠিক আছে কি?" before booking, and hands off on out-of-scope questions.

### Bugs visible in the video that we must not repeat

- Calls that dropped stay "Live" for hours.
- A recording player showing 0:00 / 0:00.

## 4. Deliberate differences from the video

- **Lab results by phone:** not built. Matching only a phone number is too weak to release health data.
- **A freed serial is offered again.** When an appointment is cancelled or moved, its slot (same serial number and time) becomes free for the next caller. The video never reuses numbers. We reuse them because a serial's number and its time are the same fact here: reusing keeps "serial 3 = 3:20" true, and avoids patients arriving at times nobody holds.
- **Booking is offered only on the non-emergency path.** On the emergency path the agent gives the emergency instruction and stops.
- **The agent never invents doctors, fees or times.** Every doctor fact and every booking sentence is spoken from a fixed template filled with database values, not written by the language model.

## 5. Consistency and safety invariants

- **I1:** At most one active appointment per slot. This already exists as `unique_active_appointment_per_slot`.
- **I2:** A slot's serial number and start time never change after the slot is created.
- **I3:** Booking, rescheduling and cancelling each run in one database transaction. Slot and appointment states change together or not at all.
- **I4:** Booking codes are unique 6-digit numbers with a Luhn check digit, read out digit by digit (Bangla speech-to-text handles digits reliably but letters poorly).
- **I5:** A slot is only bookable if:
  - the doctor's role is `taking_serials`;
  - the date is not a leave day;
  - the slot starts at least 60 minutes from now (the 30-minute arrival advice plus travel);
  - the slot is `AVAILABLE`.
- **I6:** Repeating a booking request (a webhook retry, or the patient saying yes twice) never creates a second appointment. Each request carries an idempotency key, and the agent books exactly the serial it quoted, or quotes again. Family members may book with the same phone.
- **I7:** Reschedule and cancel need the booking code and a phone number that matches after normalisation (Bangla digits → ASCII, +88 removed). Failures reveal nothing and are audited; after 5 failures in an hour the code is locked for an hour.
- **I8:** Every booking, reschedule, cancel and handoff writes an audit event and a call event linked to the triage session.
- **I9:** The confirmation SMS contains no clinical words. This already exists as `validate_sms_body_non_clinical`.
- **I10:** A call with no activity for 120 s is closed as `ABANDONED`.

## 6. Out of scope for now

Online payment, lab results, phone (PSTN) calls, and changing a doctor's schedule in a way that moves booked serials. A schedule change never moves existing bookings; staff move them by hand.

## 7. Delivery split

| Plan | Contents |
|---|---|
| **A: Doctors and serial booking** | Doctor data, chamber sessions, serial engine, voice booking/reschedule/cancel, doctor dashboard, Serials page, Doctors page. This is the riskiest work and comes first. |
| B: Call log and handoff | Needs-a-person flag, call events, staff summary, closing abandoned calls, recording, Overview and Calls pages. |
| C: Knowledge | Admin articles, test box, Davidson section-aware re-chunking. |
| D: Call experience and settings | Mobile-first call screen, public call page, Agent settings page, Vapi configuration and the greeting. |

## 8. Product direction, rev 2 (owner, later in the same session)

The owner clarified who the product is for, and how triage, referral and emergency care fit together. These decisions override anything earlier in this spec that conflicts with them.

| # | Decision |
|---|---|
| D15 | **Target:** doctors who run chambers. In Bangladesh one doctor often sits at several hospitals or chambers. Each place is its own `PractitionerRole` (facility), with its own chamber sessions, fee and serial list, and that structure stays as it is. |
| D16 | **Matching seniority to severity.** Patients want senior doctors, and the platform sends each patient to the right seniority, not always the most senior. Every doctor gets a `tier`: `medical_officer` (MBBS), `specialist` (FCPS/MD/MS, consultant), `senior` (senior consultant, associate professor) or `professor`. A **fixed platform rule**, not the AI, maps the triage level to the doctors offered (see the table below). Within the allowed tiers, the earliest free serial wins. |
| D17 | **Doctor-to-doctor referral reuses the existing `referrals` app**: patient consent, summary, records, the receiving doctor and facility, and the outcome returned. What's new: (a) the referring doctor can book the receiving doctor's serial from inside the referral; (b) in the receiving doctor's serial list, a referred patient opens the referral packet, with the previous doctor's notes, tests with their dates and results, and the existing AI report summary (`documents.PatientReportHistory`). The platform **shows** recent results with their dates. It never tells a doctor to skip a test: that is the doctor's decision. If the receiving doctor isn't on the platform, the referral is still recorded with a free-text receiver, outside this system. |
| D18 | **Emergency-department continuity reuses `emergency_dept` (`EDVisit`), `records` (`Encounter`, observations, orders) and the existing record-continuity rules.** A repeat emergency visit at an integrated hospital shows the patient's known conditions (such as diabetes) and earlier results straight away, with consent. When the voice agent escalates an emergency, it names integrated emergency departments with their live capacity status (the existing `CapacityReport`), plus 999. A pre-arrival notice to the emergency department is a later step. |
| D19 | **Hospital staff see the calls connected to their hospital.** A call is connected to a facility when one of that facility's doctors was offered, booked or referred, or when a handoff concerns that facility (`CallFacilityLink`). Staff see counts and rows: calls, calls that wanted a booking, booked, dropped and needs-a-person. They see the **transcript only** when the call produced a booking, referral or handoff at their facility, which is a care relationship (the same idea as `triage.services._clinician_has_appointment_relationship`). Platform admins see every call. This replaces Plan B's earlier platform-admin-only decision. |
| D20 | **"Dropped" for a facility:** a booking was offered for that facility's doctor, and the call ended without a booking. |

**The D16 rule:**

| Triage level | Doctors offered | Fallback |
|---|---|---|
| LOW | `specialist` or above, in the inferred specialty, within 7 days | If none are free, a `medical_officer` within 3 days |
| MODERATE | `specialist` or above, `senior`/`professor` ranked first when equally early, within 3 days | Specialist within 7 days |
| HIGH | `senior`/`professor`, within 24 hours | No booking: "go to the hospital's outpatient or emergency department today" |
| EMERGENCY | No booking | Emergency path, integrated emergency departments, 999 |

The triage level is an AI draft checked by the clinician-approved rules. It is not a diagnosis. Davidson is used through retrieval (RAG); no model is trained on it.

**Delivery split, rev 2:**
- **A:** gains doctor tiers and the D16 rule.
- **B:** becomes platform plus hospital call views (D19, D20).
- **C, D:** unchanged in scope.
- **E (new):** booking a serial from a referral, the referral packet, referrals to doctors outside the platform, the emergency path with live emergency-department capacity, and emergency-department continuity gaps.

**Build order:** A → (B, C, E in parallel) → D.
