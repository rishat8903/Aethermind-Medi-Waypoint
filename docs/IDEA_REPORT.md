Medi-Waypoint: From First Symptom to Referral Outcome

UN SDG Target 3.8

1. Executive Summary

Bangladesh's public health system is organized into five tiers, working alongside thousands of private chambers and clinics, so patients move up only when they need higher care. In daily life, that setup breaks at both ends. People rarely have reliable guidance when a symptom starts, so three out of five patients (~60%) go straight to specialists or tertiary hospitals on their own (The Daily Star, July 2024). On the referral side, when a doctor or rural clinic actually sends a patient upward, the handover still relies on a handwritten slip or a quick phone call. Four things get lost in the process: the patient's clinical history, an advance alert to the hospital, a check on whether the receiving site can treat them, and any follow-up back to the first doctor. Patients end up repeating lab tests and spending even more out of pocket, in a country where families already pay 68.5%-74% of total healthcare costs themselves (BNHA/WHO).

Medi-Waypoint joins both ends into a single shared record on a mobile-friendly Bangla and English web app built on HL7 FHIR R4 data models. At the front door, patients (or Community Health Workers helping people without phones) use a voice and text triage guide that checks fixed danger rules first, answers strictly from approved WHO and DGHS guidelines, and matches them to a nearby doctor at the right tier. After that, doctors use an 8-stage closed-loop referral workspace with side-by-side clinician-verified OCR for lab reports, separate patient sharing consent, and a Handover Tracker that follows the case until the outcome returns to the referring doctor. If rural mobile data goes down during an emergency, staff use a 5-field offline mode that stores encrypted records locally (AES-GCM 256) and prints a zero-PII QR slip so treatment never stalls.

2. Problem Statement and Solution

2.1 Why This Problem Matters Right Now in Bangladesh

Bangladesh already has a large physical network of facilities: 14,396 Community Clinics, 490+ Upazila Health Complexes, 60-64 District Hospitals, tertiary Medical College Hospitals, and 5,300-9,400+ registered private clinics, hospitals, and diagnostic centers (DGHS). Even with all those facilities in place, everyday care still breaks down in five clear ways.

First, too many patients skip primary care and crowd major hospitals. A July 2024 Daily Star editorial cites a study showing that 3 in 5 patients (~60%) refer themselves straight to specialists and tertiary hospitals like DMCH and CMCH. A 2023 study cited in the same editorial estimates that a functioning referral system could handle up to 65% of patients at upazila and district facilities instead.

Second, earlier paper-based referral pilots failed to stick. Government efforts to introduce referral pathways in Rangpur (2014), and later in 2016 and 2019, all collapsed because lower-tier centers lacked simple coordination tools, visibility into hospital capacity, and extra staff time to manage paperwork (The Daily Star, July 2024).

Third, every paper referral loses information at four points. A handwritten note or verbal instruction drops medical history, vitals, and urgency. Families then arrange transport without knowing if the destination has the right specialist or bed. The receiving emergency room gets zero advance warning, so clinicians retake the history and reorder tests. Finally, no outcome ever comes back to the referring clinic or doctor.

Fourth, these gaps hit household budgets hard. According to the Bangladesh National Health Accounts (BNHA) and WHO, families pay 68.5%-74% of all health expenses directly out of pocket, and WHO tracking under SDG Indicator 3.8.2 shows 41.7% of the population faces serious financial hardship from medical costs. Repeating recent lab tests and making unnecessary trips to Dhaka or Chattogram makes that strain much worse.

Fifth, urban smartphone apps leave rural citizens behind. Millions of people in rural upazilas do not own a personal smartphone, find English medical forms difficult, or deal with weak mobile data during emergencies. Any digital health tool built only for fast city internet misses the exact communities where referrals fail most often.

2.2 Gap Analysis: Current Practice vs. Medi-Waypoint

| Layer | What Exists Today in Bangladesh | Where It Falls Short | What Medi-Waypoint Adds |
| --- | --- | --- | --- |
| First Contact | Patients pick a doctor or hospital on their own; 3 in 5 jump straight to specialists or tertiary hospitals | No safe, bilingual guide at first symptom to point patients to the right tier | Bangla and English voice and text triage backed by fixed red-flag rules and approved-book RAG, matched to the right tier and open slots |
| Referral Workflow | Five public tiers (Community Clinic up to Medical College Hospital) plus private chambers | No tracked referral flow between tiers; the 2014, 2016, and 2019 pilots broke down | A fixed 8-state digital referral workflow with a Handover Tracker showing who holds the case right now |
| National Records | DGHS Health ID, registries, and the FHIR-based Shareable Health Record (SHR) | Lists better referrals as a goal, but does not give clinics a day-to-day referral flow | Native HL7 FHIR R4 mapping (ServiceRequest, Task, Consent, Observation) ready to connect with DGHS SHR when approved |
| Rural & Offline | Patchy rural connectivity; millions do not have personal smartphones or NIDs on hand | Cloud-only software fails during outages and locks out phone-less patients | 5-field AES-GCM 256 offline queue, zero-PII QR slip (MW-REF:<code>), partial intake matching, and CHW registration (MWP-XXXXXXXX) |
| Lab Reports | Paper printouts carried around in plastic files | The next doctor starts over and reorders tests that were already done | Immutable PDF/photo upload, side-by-side clinician-verified OCR, and a dated prior-test timeline with lab names (INV-15) |
| Outcome Feedback | Almost non-existent across public and private care | Referring doctors never find out the diagnosis or follow-up plan | Closed-loop outcome return (OUTCOME_RETURNED -> CLOSED) before a referral is marked finished |

2.3 How Medi-Waypoint Works: Two Stages, One Shared Record

Stage 1 (Primary Care Voice and Text Front Door): Patients open the website on any mobile browser, or a Community Health Worker registers a phone-less patient under a system ID (MWP-XXXXXXXX). They describe symptoms in Bangla or English using a phone-call-style voice screen with live captions, or switch to text whenever needed. Fixed red-flag rules written by clinicians run before any language model gets called, checking for danger signs like chest pain, stroke signs, heavy bleeding, breathing trouble, or pregnancy and child emergencies (INV-8). If a red flag triggers, routine questions stop immediately and the screen directs the person to call 999 and visit the nearest emergency room. For non-emergency cases, hybrid retrieval (pgvector 1,024-dimension cosine search combined with PostgreSQL full-text search via Reciprocal Rank Fusion) draws only from clinician-approved WHO and DGHS guidelines. Output checks block any diagnosis, medicine suggestion, or dosage (INV-7), and the assistant declines whenever the approved books do not cover a question. The patient then reviews their summary and requests an open slot with a nearby doctor at the right care tier.

Stage 2 (Closed-Loop Referral, OCR Records, and Offline Emergency Handover): Before the appointment starts, the doctor can already read the patient's triage summary. Any lab PDF or phone photo uploaded during care is kept untouched, while background OCR pulls out the test name, value, unit, reference range, date, and lab as unverified drafts (marked in ochre dashed boxes) right next to the original scan until the doctor verifies them. Past verified tests show up in chronological order with dates and lab names so the next clinician can decide what actually needs to be repeated (INV-15). When an onward referral is required, the AI writes a brief source-cited draft without ever seeing patient identity details. The sending doctor edits and approves it inside the dashboard (INV-4), while the patient gives separate sharing consent in the app or in person with a witness through a CHW (INV-10). Every referral passes through 8 tracked states displayed on the Handover Tracker until the outcome returns to the sender. If rural internet cuts out during an emergency, clinic staff fill in just 5 fields, store it in an AES-GCM 256 encrypted IndexedDB queue, and print a zero-PII QR slip (MW-REF:<code>) for immediate partial intake and automatic reconciliation once online (INV-16).

3. Market Research and Target Audience

3.1 Validated Bangladesh Market Sizing (TAM -> SAM -> SOM)

Bangladesh has roughly 175.7 million people and a $14 billion healthcare market that analysts expect to reach $23 billion by 2030-2033. According to BTRC data, there are 135+ million internet subscribers (about 73%-77% penetration, including 122M+ 4G mobile users) and roughly 75% smartphone reach across households. On the provider side, DGHS and BMDC records show 14,396 Community Clinics, 490+ Upazila Health Complexes, 60-64 District Hospitals, 5,300-9,400+ private clinics, hospitals, and diagnostic centers, and 110,000+ registered doctors (about 70K-75K active).

| Market Tier | Scope and Bangladesh Evidence Base | Estimated Annual Value |
| --- | --- | --- |
| TAM (Total Addressable) | Overall Bangladesh digital health, clinical software, and telemedicine market (6Wresearch and Ken Research estimates; 5%-9% CAGR across public and private facilities) | $277M - $500M / yr (BDT 3,300 - 6,000 Cr) |
| SAM (Serviceable Addressable) | ~35,000 active private solo doctor chambers, ~5,300 licensed private clinics and hospitals, plus divisional NGO and public referral clusters across all 8 divisions | $42M - $55M / yr (BDT 500 - 660 Cr) |
| SOM (Year 3 Obtainable) | Focused rollout starting in Chattogram and Dhaka divisions before expanding: 500 solo chambers (BDT 1,500/mo) + 60 private clinics (BDT 12,000/mo) + 2-4 NGO or public clusters | $200K - $265K ARR (BDT 2.4 - 3.2 Cr / yr) |

3.2 Existing Alternatives and Where Gaps Remain

| Capability | Shastho Batayon 16263 | DocTime (1M+ Users) | Praava Health | DGHS SHR / Paper | Medi-Waypoint |
| --- | --- | --- | --- | --- | --- |
| Instant Fenced Bangla Voice Triage | Human call queue | No | No | No | Yes (INV-7/8) |
| Pre-Visit Structured Summary | No (verbal only) | In-app only | Praava hubs only | No | Yes (Any Facility) |
| Closed-Loop Cross-Facility Referral | No | No | Closed brand | Paper / Goal only | Yes (8-State Tracker) |
| Offline ER + Zero-PII QR + No-Phone ID | Phone voice only | No | No | Paper slip only | Yes (AES-GCM + MWP-ID) |
| Open HL7 FHIR R4 (Private + Public) | No | No | No | Public SHR only | Yes (Native FHIR R4) |

3.3 Target Audience Segments and Pain Points

Our user base breaks down into three clear groups, starting with everyday patients and rural CHWs who use the app for free. Patients across urban, peri-urban, and rural areas often guess which specialist to see, spend heavily traveling to tertiary hospitals, lose paper lab slips, and carry 68.5%-74% out-of-pocket costs. Medi-Waypoint gives them free Bangla symptom guidance, right-tier booking, a permanent digital report history, clear Handover Tracker status, and CHW support without needing a personal phone.

Our first paying B2B customers are BMDC-verified solo private chambers and 15-100 bed private clinics in Chattogram and Dhaka. Right now, unscreened walk-ins (60% self-referral) eat into their consultation time, disorganized paper lab reports slow down checkups, and sending a complex patient to a specialist leaves them with zero feedback afterward. Medi-Waypoint delivers pre-visit triage summaries, quick OCR report digitization, drafted referral notes, and returned outcomes that build peer and patient trust.

At institutional scale, we serve Upazila Health Complexes, District Hospitals, NGO health programs (such as BRAC Health or Friendship), and DGHS pilots. These sites struggle with crowded tertiary ERs, unannounced rural emergency transfers, and no reliable way to see where referrals get stuck. Medi-Waypoint gives them 5-field offline emergency handovers with zero-PII QR intake, dated facility capacity views, escalation alerts, and anonymized district-level reporting.

4. Business Model, Lean Canvas

4.1 Nine-Block Lean Canvas

| Lean Canvas Block | Medi-Waypoint Details |
| --- | --- |
| 1. Problem | 3 in 5 patients skip primary care and crowd tertiary ERs; paper referrals lose information at 4 points; 68.5%-74% out-of-pocket spending made worse by repeat lab tests; 2014, 2016, and 2019 paper referral pilots collapsed. |
| 2. Customer Segments | Free end users: patients and rural CHWs. Early paying segment: BMDC solo private chambers and private clinics in Chattogram and Dhaka. Scale buyers: NGO health networks, UHCs, District Hospitals, and DGHS. |
| 3. Unique Value Prop | One patient thread from first symptom to referral outcome, built for Bangladesh's real languages, connectivity limits, and health tiers. 'Your care, handed over properly.' |
| 4. Solution | Stage 1: fixed red-flag rules + approved-book RAG Bangla voice/text triage and right-tier booking. Stage 2: clinician-verified OCR, consented AI referral drafts, 8-state Handover Tracker, and AES-GCM offline QR emergency mode. |
| 5. Channels | Direct field onboarding in Chattogram and Dhaka medical hubs; natural doctor-to-doctor referral links (every outgoing referral introduces a receiving specialist); medical alumni networks, NGO CHW teams, and DGHS pilots. |
| 6. Revenue Streams | Patients and CHWs: BDT 0 forever (no ads, never sell patient data). Solo private chamber: BDT 1,500/mo (~$12.50). Private clinic or hospital: BDT 12,000/mo (~$100). B2G/NGO district cluster: BDT 2.5L-5.0L/yr (~$2.1K-$4.2K). |
| 7. Cost Structure | LLM and RAG tokens (qwen-3.8-27b + Gemini embeddings, protected by a daily budget cap), voice STT/TTS (moving to locally hosted open-source Bangla models), Bangladesh cloud hosting, clinical review, and field onboarding. |
| 8. Key Metrics | Right lower-tier routing rate (>=60%), closed-loop outcome return (>=85%), ER acknowledgment time (<15 min), repeat tests avoided (>=30%), monthly recurring revenue from chambers/clinics, and 12-month retention. |
| 9. Unfair Advantage | Safety built into the code (INV-7 and INV-8), real rural inclusion (offline AES-GCM queue, zero-PII QR slip, and phone-less MWP-ID), and HL7 FHIR R4 interoperability bridging private chambers with public tiers. |

4.2 Pricing and Realistic Unit Economics (Codebase Token Pricing, $1 = BDT 120)

| Unit Metric | Solo Private Chamber | Private Clinic (up to 15 Clinicians) | Basis and Cost Controls |
| --- | --- | --- | --- |
| Monthly Price (ARPU) | BDT 1,500 / mo ($12.50) | BDT 12,000 / mo ($100) | 30-day free pilot; 2 months free on annual prepay |
| Text Triage + OCR + Draft COGS | ~BDT 180 / mo (120 sess.) | ~BDT 1,200 / mo (800 sess.) | Cerebras qwen-3.8-27b ($0.99/$1.49 per 1M tokens) ~BDT 1.50/sess; Tesseract = $0 |
| Voice Triage Transport COGS | ~BDT 180 / mo (15 calls) | ~BDT 900 / mo (75 calls) | ~BDT 12/call initially; drops ~70% (~BDT 4) after shifting to self-hosted Bangla STT/TTS |
| Bangladesh Cloud & Storage | ~BDT 120 / mo | ~BDT 500 / mo | Shared Bangladesh VPS, PostgreSQL + pgvector, and private object storage |
| Total COGS / Gross Margin | BDT 480 / mo | 68% GM | BDT 2,600 / mo | 78% GM | Reaches 80%-85% gross margin after Phase 2 local voice migration |
| CAC & Payback Period | BDT 4,500 | ~4.4 mos | BDT 18,000 | ~1.9 mos | Blended ARPU BDT 2,800, blended CAC BDT 6,500, blended payback ~2.8-3.2 mos |
| 24-Mo LTV & LTV:CAC | BDT 24,480 | 5.4x | BDT 2,25,600 | 12.5x | Blended LTV:CAC ~7.4x; break-even around Month 15 (25 clinics + 100 chambers) |

With lean monthly operating expenses of around BDT 3.5 Lakh (3 founding engineers, 2 field onboarding reps, hosting, and clinical review), Medi-Waypoint breaks even around Month 14-16. Customer acquisition also stays low because every outgoing referral acts as a product introduction: when a paying chamber doctor sends a referral to an outside specialist, that specialist opens a clean digital handover link and immediately sees the workflow in action.

5. Technical Feasibility and Architecture

Rather than splitting the app into heavy microservices, we designed a single modular monolith so our 3-person team can build and ship the working system in 10 days during Round 2 (Dec 11-21, 2026). Following Section 3.2 of the competition rules, our Round 1 submission holds ONLY the deployed static Next.js/React/Tailwind frontend mockup and documentation, with zero backend, database, or AI code before December 11 at 12:00 PM.

| Layer | Technology Stack | Why It Works for a 10-Day Build |
| --- | --- | --- |
| Frontend & Offline PWA | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, IndexedDB + Web Crypto AES-GCM 256 | One bilingual (bn/en) app covers patient, CHW, clinician, and admin views using 'Handover' tokens; native browser crypto handles offline emergency queuing without extra libraries |
| Backend Monolith | Django, Django REST Framework, Channels (WebSockets) | Built-in ORM, migrations, session/CSRF auth, and 3-layer RBAC let us ship fixed red-flag rules (INV-8), 8-state referrals, INV-7 filters, and daily spend caps quickly |
| Unified Data & Workers | PostgreSQL 16 + pgvector, Redis, Celery, Private Object Storage | One database runs relational tables, audit logs, 1,024-dim HNSW vector search, and GIN full-text RAG; Celery handles OCR, AI drafting, and escalations in the background |
| AI, Voice & FHIR | Vapi / Web Speech adapter, Cerebras qwen-3.8-27b, Gemini embeddings, Tesseract OCR, HL7 FHIR R4 JSON Mapper | Zero patient PII sent to external voice or LLM vendors; native FHIR R4 JSON validation keeps Round 2 fast while staying ready for Phase 2 HAPI FHIR and DGHS SHR |

6. UN SDG Alignment and Measurable Impact

Medi-Waypoint maps directly to UN SDG 3 (Good Health and Well-Being), specifically Target 3.8 (Universal Health Coverage) and its official indicators 3.8.1 and 3.8.2. It also supports Target 3.d (early warning and health risk management) and Target 10.2 (inclusive access for rural and low-literacy citizens). Every KPI below is logged automatically from platform timestamps.

| SDG Target / Indicator | Official UN Focus | How Medi-Waypoint Measures It (From Platform Logs) | 6-Month Pilot Target |
| --- | --- | --- | --- |
| SDG Target 3.8 / Indicator 3.8.1 | Coverage of essential health services | % of triage sessions routed to an appropriate primary or secondary tier instead of self-referring to a tertiary hospital | >= 60% right-tier routing (vs. ~40% baseline) |
| SDG Target 3.8 / Indicator 3.8.1 | Continuity of essential care | % of sent referrals that reach OUTCOME_RETURNED -> CLOSED with a documented outcome for the sender | >= 85% outcome return (vs. ~0% paper baseline) |
| SDG Target 3.8 / Indicator 3.8.2 | Financial risk protection (reducing 68.5%-74% OOPE) | % of referral visits where the receiving doctor opened verified prior lab results and avoided repeating recent tests | >= 30% reduction in duplicate diagnostic tests |

7. Risk Mitigation, Privacy and Team

| Key Risk | How Medi-Waypoint Handles It |
| --- | --- |
| AI gives unsafe advice or tries to diagnose | Fixed clinician red-flag rules run first (INV-8); regex and schema checks block diagnoses and doses (INV-7); RAG pulls only from approved guidelines and declines when unsure |
| Rural network outage at upazila clinics | 5-field AES-GCM 256 encrypted IndexedDB offline queue, printable zero-PII QR slip (MW-REF:<code>), and deterministic partial-intake reconciliation (INV-16) |
| Patient data exposed or viewed without permission | 3-layer server-side RBAC (role + facility + active care relationship); out-of-scope lookups return 404 (INV-9); separate explicit consent (INV-10); append-only audit log; zero PII sent to AI or voice vendors |
| OCR misreads stamped or handwritten lab reports | Original image stays untouched beside extracted draft fields (ochre dashed border); a clinician must verify or edit values before they become verified clinical records |

| Role | Team Member | Core Responsibilities | Institution |
| --- | --- | --- | --- |
| Lead Developer (Backend & AI) | Mushfiqur Rahman | System architecture, Django/DRF state machines, fixed red-flag engine, LLM safety filters, and spend cap | Dept. of CSE, IIUC |
| Frontend & UI/UX Lead | Shahriar Ahmed | 'Handover' design system, Next.js 15 bilingual (bn/en) portals, voice call UI, and AES-GCM offline queue | Dept. of CSE, IIUC |
| Researcher & Full-Stack Dev | Khondaker Ashiqur Rahman | Bangladesh healthcare and market research, pgvector RAG ingestion, OCR verification flow, HL7 FHIR R4 mapping, and QA | Dept. of CSE, IIUC |

8. Key References

- The Daily Star Editorial (July 2024): 'Develop a patient referral system' - citing the 3-in-5 self-referral study, the 2023 study estimating 65% lower-tier retention, and the collapse of the 2014 (Rangpur), 2016, and 2019 referral pilots.

- Bangladesh National Health Accounts (BNHA) & WHO: Out-of-pocket health expenditure (68.5%-74%) and SDG Indicator 3.8.2 financial hardship tracking (41.7% population burden).

- Directorate General of Health Services (DGHS): Health Bulletin, Facility Registry (14,396 Community Clinics, 490+ Upazila Health Complexes, 60-64 District Hospitals, 5,300+ licensed private clinics and hospitals), and Shareable Health Record (SHR) HL7 FHIR documentation.

- Bangladesh Medical & Dental Council (BMDC) & BTRC: National doctor registry (~110,000+ cumulative registered doctors), telecom data (135M+ internet subscribers, 122M+ 4G users), and Bangladesh Digital Health Strategy 2023-2027.

- 6Wresearch & Ken Research: Bangladesh healthcare market size ($14B growing to $23B by 2030-2033) and digital health/telemedicine market estimates ($277M-$500M).

- United Nations DESA / WHO & HL7 International: Official UN SDG Target 3.8 (Indicators 3.8.1 and 3.8.2), Target 3.d, Target 10.2, HL7 FHIR R4 specification, and International Patient Summary (IPS) Implementation Guide.
