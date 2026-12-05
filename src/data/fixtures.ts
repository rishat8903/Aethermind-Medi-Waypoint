import type { UserMe } from "../auth/types";
import type {
  AccessRequestItem,
  Appointment,
  Chart,
  ConsentRecord,
  ConsentRequest,
  DirectoryFacilityEntry,
  DirectoryPractitioner,
  DocumentMeta,
  EDVisitItem,
  ExtractionResponse,
  NotificationItem,
  Patient,
  Referral,
  Slot,
  TriageSessionDetail,
} from "../api/queries/types";
import type {
  AdminCapacityReport,
  AdminFacility,
  AdminSchedule,
  AdminStaffMember,
  DirectoryArea,
  PriorResult,
} from "../api/queries/hooks";

export type DemoRoleKey = "patient" | "clinician" | "receiving" | "staff" | "admin";

export const DEMO_USERS: Record<DemoRoleKey, UserMe> = {
  patient: {
    id: "user-patient-1",
    patient_id: "pat-karim",
    email: "patient@demo.com",
    phone: "+8801700000001",
    display_name: "Karim Ahmed",
    preferred_language: "bn",
    roles: ["patient"],
    active_facility: null,
    permissions: [],
    is_platform_admin: false,
  },
  clinician: {
    id: "user-doc-1",
    patient_id: null,
    email: "doctor@demo.com",
    phone: "+8801711223344",
    display_name: "Dr. Anisur Rahman",
    preferred_language: "en",
    roles: ["clinician"],
    active_facility: {
      id: "fac-savar",
      name: "Savar Upazila Health Complex",
      name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
      role: "clinician",
    },
    permissions: ["referral.create", "referral.acknowledge", "schedule.manage", "emergency.create", "ed.manage", "consent.record_assisted"],
    is_platform_admin: false,
  },
  receiving: {
    id: "user-doc-2",
    patient_id: null,
    email: "receiving.doctor@demo.com",
    phone: "+8801711223355",
    display_name: "Dr. Farhana Islam",
    preferred_language: "en",
    roles: ["clinician"],
    active_facility: {
      id: "fac-dmch",
      name: "Dhaka Medical College Hospital",
      name_bn: "ঢাকা মেডিকেল কলেজ হাসপাতাল",
      role: "clinician",
    },
    permissions: ["referral.create", "referral.acknowledge", "schedule.manage", "emergency.create", "ed.manage"],
    is_platform_admin: false,
  },
  staff: {
    id: "user-staff-1",
    patient_id: null,
    email: "staff@demo.com",
    phone: "+8801711223366",
    display_name: "Rina Akter (CHW & Desk)",
    preferred_language: "bn",
    roles: ["facility_staff"],
    active_facility: {
      id: "fac-savar",
      name: "Savar Upazila Health Complex",
      name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
      role: "facility_staff",
    },
    permissions: ["schedule.manage", "referral.create", "emergency.create", "consent.record_assisted"],
    is_platform_admin: false,
  },
  admin: {
    id: "user-admin-1",
    patient_id: null,
    email: "facility.admin@demo.com",
    phone: "+8801711223377",
    display_name: "Hasan Mahmud",
    preferred_language: "en",
    roles: ["facility_admin"],
    active_facility: {
      id: "fac-savar",
      name: "Savar Upazila Health Complex",
      name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
      role: "facility_admin",
    },
    permissions: [],
    is_platform_admin: false,
  },
};

export const INITIAL_AREAS: DirectoryArea[] = [
  { id: "area-div-dhaka", level: "division", parent_id: null, name_en: "Dhaka Division", name_bn: "ঢাকা বিভাগ", code: "30" },
  { id: "area-div-ctg", level: "division", parent_id: null, name_en: "Chattogram Division", name_bn: "চট্টগ্রাম বিভাগ", code: "20" },
  { id: "area-dist-dhaka", level: "district", parent_id: "area-div-dhaka", name_en: "Dhaka District", name_bn: "ঢাকা জেলা", code: "26" },
  { id: "area-dist-ctg", level: "district", parent_id: "area-div-ctg", name_en: "Chattogram District", name_bn: "চট্টগ্রাম জেলা", code: "15" },
  { id: "area-up-savar", level: "upazila", parent_id: "area-dist-dhaka", name_en: "Savar", name_bn: "সাভার", code: "2672" },
  { id: "area-up-dhanmondi", level: "upazila", parent_id: "area-dist-dhaka", name_en: "Dhanmondi", name_bn: "ধানমন্ডি", code: "2616" },
  { id: "area-up-hathazari", level: "upazila", parent_id: "area-dist-ctg", name_en: "Hathazari", name_bn: "হাটহাজারী", code: "1537" },
];

export const INITIAL_SPECIALTIES = [
  { id: "spec-gen", code: "general_medicine", name_en: "General Medicine", name_bn: "সাধারণ মেডিসিন" },
  { id: "spec-cardio", code: "cardiology", name_en: "Cardiology", name_bn: "হৃদরোগ" },
  { id: "spec-pedia", code: "pediatrics", name_en: "Pediatrics", name_bn: "শিশুরোগ" },
  { id: "spec-nephro", code: "nephrology", name_en: "Nephrology", name_bn: "কিডনি রোগ" },
  { id: "spec-gyne", code: "gynecology", name_en: "Gynecology & Obstetrics", name_bn: "স্ত্রীরোগ ও প্রসূতিবিদ্যা" },
];

export const INITIAL_FACILITIES: DirectoryFacilityEntry[] = [
  {
    id: "fac-savar",
    name: "Savar Upazila Health Complex",
    name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
    type: "upazila_health_complex",
    area_name: "Savar, Dhaka",
    area_name_bn: "সাভার, ঢাকা",
    address: "Savar Bazar Road, Savar, Dhaka",
    phone: "+8801711000001",
    services: [
      { id: "srv-1", code: "emergency", name: "24/7 Emergency Care", name_bn: "জরুরী বিভাগ" },
      { id: "srv-2", code: "outpatient", name: "Outpatient Clinic", name_bn: "বহির্বিভাগ" },
    ],
    latest_capacity: {
      reported_value: { general_beds: 50, vacant_beds: 12 },
      reported_at: "2026-12-04T09:00:00Z",
      source: "Facility Desk",
      is_stale: false,
    },
  },
  {
    id: "fac-dmch",
    name: "Dhaka Medical College Hospital",
    name_bn: "ঢাকা মেডিকেল কলেজ হাসপাতাল",
    type: "medical_college_hospital",
    area_name: "Dhaka District",
    area_name_bn: "ঢাকা জেলা",
    address: "Secretariat Road, Dhaka 1000",
    phone: "+8801711000002",
    services: [
      { id: "srv-3", code: "emergency", name: "24/7 Tertiary Emergency", name_bn: "২৪/৭ জরুরী বিভাগ" },
      { id: "srv-4", code: "cardiology", name: "Cardiology & CCU", name_bn: "হৃদরোগ ও সিসিইউ" },
    ],
    latest_capacity: {
      reported_value: { general_beds: 220, vacant_beds: 18 },
      reported_at: "2026-12-04T08:30:00Z",
      source: "Emergency Coordinator",
      is_stale: false,
    },
  },
  {
    id: "fac-ctg",
    name: "Chattogram General Hospital",
    name_bn: "চট্টগ্রাম জেনারেল হাসপাতাল",
    type: "district_hospital",
    area_name: "Chattogram District",
    area_name_bn: "চট্টগ্রাম জেলা",
    address: "Anderkilla, Chattogram",
    phone: "+8801711000004",
    services: [
      { id: "srv-5", code: "emergency", name: "24/7 Emergency Care", name_bn: "জরুরী বিভাগ" },
      { id: "srv-6", code: "outpatient", name: "District Outpatient", name_bn: "বহির্বিভাগ" },
    ],
    latest_capacity: {
      reported_value: { general_beds: 140, vacant_beds: 24 },
      reported_at: "2026-12-04T07:45:00Z",
      source: "Ward Supervisor",
      is_stale: false,
    },
  },
  {
    id: "fac-chamber",
    name: "Dr. Nusrat Chamber",
    name_bn: "ডাঃ নুসরাত চেম্বার",
    type: "private_chamber",
    area_name: "Dhanmondi, Dhaka",
    area_name_bn: "ধানমন্ডি, ঢাকা",
    address: "Road 7/A, Dhanmondi, Dhaka",
    phone: "+8801711000003",
    services: [
      { id: "srv-7", code: "outpatient", name: "Evening Chamber", name_bn: "সান্ধ্যকালীন চেম্বার" },
    ],
    latest_capacity: null,
  },
];

export const INITIAL_PRACTITIONERS: DirectoryPractitioner[] = [
  {
    id: "prac-anisur",
    registration_number: "BMDC-A-45892",
    name: "Dr. Anisur Rahman",
    name_bn: "ডাঃ আনিসুর রহমান",
    specialties: [INITIAL_SPECIALTIES[0]],
    facilities: [{ id: "fac-savar", name: "Savar Upazila Health Complex", name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স", type: "upazila_health_complex" }],
  },
  {
    id: "prac-farhana",
    registration_number: "BMDC-A-51377",
    name: "Dr. Farhana Islam",
    name_bn: "ডাঃ ফারহানা ইসলাম",
    specialties: [INITIAL_SPECIALTIES[1], INITIAL_SPECIALTIES[3]],
    facilities: [{ id: "fac-dmch", name: "Dhaka Medical College Hospital", name_bn: "ঢাকা মেডিকেল কলেজ হাসপাতাল", type: "medical_college_hospital" }],
  },
  {
    id: "prac-nusrat",
    registration_number: "BMDC-A-60214",
    name: "Dr. Nusrat Jahan",
    name_bn: "ডাঃ নুসরাত জাহান",
    specialties: [INITIAL_SPECIALTIES[2]],
    facilities: [{ id: "fac-chamber", name: "Dr. Nusrat Chamber", name_bn: "ডাঃ নুসরাত চেম্বার", type: "private_chamber" }],
  },
  {
    id: "prac-tariq",
    registration_number: "BMDC-A-49201",
    name: "Dr. Tariqul Alam",
    name_bn: "ডাঃ তারিকুল আলম",
    specialties: [INITIAL_SPECIALTIES[0]],
    facilities: [{ id: "fac-ctg", name: "Chattogram General Hospital", name_bn: "চট্টগ্রাম জেনারেল হাসপাতাল", type: "district_hospital" }],
  },
];

export const INITIAL_SLOTS: Record<string, Slot[]> = {
  "prac-anisur": [
    { id: "slot-a1", start: "2026-12-06T04:00:00Z", end: "2026-12-06T04:30:00Z", state: "AVAILABLE" },
    { id: "slot-a2", start: "2026-12-06T04:30:00Z", end: "2026-12-06T05:00:00Z", state: "AVAILABLE" },
    { id: "slot-a3", start: "2026-12-06T10:00:00Z", end: "2026-12-06T10:30:00Z", state: "AVAILABLE" },
    { id: "slot-a4", start: "2026-12-07T04:00:00Z", end: "2026-12-07T04:30:00Z", state: "AVAILABLE" },
  ],
  "prac-farhana": [
    { id: "slot-f1", start: "2026-12-06T05:00:00Z", end: "2026-12-06T05:30:00Z", state: "AVAILABLE" },
    { id: "slot-f2", start: "2026-12-06T06:00:00Z", end: "2026-12-06T06:30:00Z", state: "AVAILABLE" },
    { id: "slot-f3", start: "2026-12-07T05:00:00Z", end: "2026-12-07T05:30:00Z", state: "AVAILABLE" },
  ],
  "prac-nusrat": [
    { id: "slot-n1", start: "2026-12-06T11:00:00Z", end: "2026-12-06T11:30:00Z", state: "AVAILABLE" },
    { id: "slot-n2", start: "2026-12-06T11:30:00Z", end: "2026-12-06T12:00:00Z", state: "AVAILABLE" },
  ],
  "prac-tariq": [
    { id: "slot-t1", start: "2026-12-06T04:30:00Z", end: "2026-12-06T05:00:00Z", state: "AVAILABLE" },
    { id: "slot-t2", start: "2026-12-07T04:30:00Z", end: "2026-12-07T05:00:00Z", state: "AVAILABLE" },
  ],
};

export const INITIAL_PATIENTS: Patient[] = [
  {
    id: "pat-karim",
    system_id: "MWP-10482911",
    has_account: true,
    given_name: "Karim",
    family_name: "Ahmed",
    name_bn: "করিম আহমেদ",
    estimated_age: 58,
    sex: "male",
    phone: "+8801700000001",
    area_id: "area-up-savar",
    identifiers: [
      { id: "id-1", system: "system_id", value: "MWP-10482911", verified: true },
      { id: "id-2", system: "phone", value: "+8801700000001", verified: true },
    ],
    version: 1,
  },
  {
    id: "pat-rahima",
    system_id: "MWP-20941833",
    has_account: true,
    given_name: "Rahima",
    family_name: "Begum",
    name_bn: "রহিমা বেগম",
    estimated_age: 52,
    sex: "female",
    phone: "+8801700000002",
    area_id: "area-up-savar",
    identifiers: [
      { id: "id-3", system: "system_id", value: "MWP-20941833", verified: true },
    ],
    version: 1,
  },
  {
    id: "pat-malek",
    system_id: "MWP-84920174",
    has_account: false,
    given_name: "Abdul",
    family_name: "Malek",
    name_bn: "আব্দুল মালেক",
    estimated_age: 64,
    sex: "male",
    phone: "",
    area_id: "area-up-savar",
    identifiers: [
      { id: "id-4", system: "system_id", value: "MWP-84920174", verified: true },
    ],
    version: 1,
  },
];

export const INITIAL_TRIAGE_SESSIONS: TriageSessionDetail[] = [
  {
    id: "triage-sample-1",
    state: "CONFIRMED_BY_PATIENT",
    allowed_actions: [],
    version: 2,
    language: "bn",
    mode: "voice",
    ruleset_version: "sample-ui-1.0",
    interview: { target: 7, max: 10 },
    started_at: "2026-12-03T10:15:00Z",
    ended_at: "2026-12-03T10:19:00Z",
    turns: [
      {
        id: "turn-1",
        role: "assistant",
        text: "আসসালামু আলাইকুম। আজ আপনার কী শারীরিক সমস্যা হচ্ছে, বলুন।",
        language_detected: "bn",
        response_policy: "question",
        at: "2026-12-03T10:15:05Z",
      },
      {
        id: "turn-2",
        role: "patient",
        text: "তিন সপ্তাহ ধরে আমার দুই পা ফুলে আছে আর খুব দুর্বল লাগে। আমার ডায়াবেটিস আছে।",
        language_detected: "bn",
        at: "2026-12-03T10:15:30Z",
      },
      {
        id: "turn-3",
        role: "assistant",
        text: "শ্বাসকষ্ট, বুকে ব্যথা বা হঠাৎ প্রস্রাব বন্ধ হওয়ার মতো কোনো লক্ষণ কি আছে?",
        language_detected: "bn",
        response_policy: "question",
        at: "2026-12-03T10:15:45Z",
      },
      {
        id: "turn-4",
        role: "patient",
        text: "না, বুকে ব্যথা বা শ্বাসকষ্ট নেই। তবে সন্ধ্যার দিকে পা বেশি ফুলে যায়।",
        language_detected: "bn",
        at: "2026-12-03T10:16:15Z",
      },
    ],
    summary: {
      patient_words: "তিন সপ্তাহ ধরে দুই পা ফোলা এবং দুর্বলতা। আগে থেকেই ডায়াবেটিস রয়েছে। বুকে ব্যথা বা শ্বাসকষ্ট নেই।",
      structured_fields: {
        chief_complaint: "Bilateral pedal edema and fatigue",
        duration: "3 weeks",
        severity: "Moderate",
        additional_notes: "Known diabetes mellitus, worsening swelling in the evening, no chest pain or dyspnea.",
        red_flag_check: "No immediate emergency danger sign detected",
        suggested_specialty_code: "general_medicine",
        suggested_specialty_en: "General Medicine",
        suggested_specialty_bn: "সাধারণ মেডিসিন",
        triage_level: "MODERATE",
        report_status: "ready",
        guidance_sources: [
          { title: "WHO PEN Primary Care Protocol", publisher: "WHO", version: "2024" },
        ],
        report: {
          conversation_summary: {
            overview: "58-year-old patient with known diabetes reports progressive bilateral leg swelling and fatigue over 3 weeks. No acute chest pain, shortness of breath, or neurological warning signs.",
            missing_information: ["Recent fasting blood sugar", "Current antihypertensive doses"],
          },
          health_assessment: {
            primary_concern: "Progressive lower-limb swelling with fatigue in a diabetic patient.",
            possible_explanations: [
              { text: "Requires primary evaluation of renal and cardiovascular function.", document: "WHO PEN Primary Care Protocol", page: 42 },
            ],
            triage_level: "MODERATE",
            triage_reasoning: "No emergency warning signs found; outpatient physician evaluation is recommended within 24 to 48 hours.",
            medical_evidence: [
              { document: "WHO PEN Primary Care Protocol", page: 42, relevant_information: "Patients with diabetes presenting with peripheral edema require blood pressure, urine protein, and serum creatinine review." },
            ],
            recommended_actions: [
              "Book a nearby General Medicine physician at the Upazila or local clinic tier.",
              "Bring recent blood sugar and kidney lab reports to the visit.",
            ],
            warning_signs: [
              "Sudden shortness of breath or chest discomfort",
              "Rapid drop in urine output or confusion",
            ],
            recommended_specialization: "General Medicine",
            follow_up_guidance: "Seek urgent emergency care immediately if breathing difficulty or chest pain develops.",
            emergency_instructions: null,
            missing_information: ["Latest HbA1c value"],
            requires_clinician_review: true,
            disclaimer: "Sample UI summary for demonstration only. This guide does not diagnose or prescribe.",
          },
        },
      },
      patient_confirmed_at: "2026-12-03T10:19:00Z",
    },
  },
];

export const INITIAL_DOCUMENTS: DocumentMeta[] = [
  {
    id: "doc-cbc",
    patient_id: "pat-karim",
    original_filename: "CBC_Blood_Report.pdf",
    content_type: "application/pdf",
    size: 245760,
    state: "VERIFIED",
    fields_count: 2,
    positive_count: 0,
    uploaded_by_role: "clinician",
    created_at: "2026-11-24T08:15:00Z",
    ai_report: {
      summary: "Complete blood count from Savar Upazila Health Complex Lab shows normal hemoglobin and white blood cell counts.",
      tests_performed: ["Hemoglobin", "WBC Count"],
      positive_or_abnormal_findings: [],
      negative_or_normal_findings: [
        { test: "Hemoglobin", value: "13.4 g/dL", status: "normal", reference_range: "13.0-17.0 g/dL", lab: "Savar UHC Lab" },
        { test: "WBC Count", value: "7.2 10^9/L", status: "normal", reference_range: "4.0-11.0 10^9/L", lab: "Savar UHC Lab" },
      ],
      rag_references: [],
      questions_for_doctor: ["Should a repeat CBC be skipped during the specialist visit?"],
      missing_information: [],
      requires_clinician_review: false,
      verified: true,
      disclaimer: "Verified lab values match the source diagnostic report.",
    },
  },
  {
    id: "doc-creat",
    patient_id: "pat-karim",
    original_filename: "Serum_Creatinine_Report.pdf",
    content_type: "application/pdf",
    size: 192400,
    state: "EXTRACTED_UNVERIFIED",
    fields_count: 2,
    positive_count: 1,
    uploaded_by_role: "patient",
    created_at: "2026-12-03T11:20:00Z",
    ai_report: {
      summary: "Draft extraction shows elevated serum creatinine requiring clinician verification alongside the original report image.",
      tests_performed: ["Serum Creatinine", "Fasting Blood Glucose"],
      positive_or_abnormal_findings: [
        { test: "Serum Creatinine", value: "1.9 mg/dL", status: "high", reference_range: "0.7-1.3 mg/dL", lab: "Popular Diagnostic Savar" },
      ],
      negative_or_normal_findings: [
        { test: "Fasting Blood Glucose", value: "6.8 mmol/L", status: "normal", reference_range: "3.9-7.0 mmol/L", lab: "Popular Diagnostic Savar" },
      ],
      rag_references: [
        { document: "WHO PEN Primary Care Protocol", page: 42, relevant_information: "Elevated serum creatinine with bilateral edema warrants nephrology referral." },
      ],
      questions_for_doctor: ["Does this creatinine level need specialist referral?"],
      missing_information: ["Urine albumin-to-creatinine ratio"],
      requires_clinician_review: true,
      verified: false,
      disclaimer: "Draft sample values shown for clinician verification.",
    },
  },
  {
    id: "doc-hba1c",
    patient_id: "pat-rahima",
    original_filename: "HbA1c_Lab_Slip.jpg",
    content_type: "image/jpeg",
    size: 318000,
    state: "EXTRACTED_UNVERIFIED",
    fields_count: 1,
    positive_count: 1,
    uploaded_by_role: "clinician",
    created_at: "2026-12-03T14:00:00Z",
  },
];

export const INITIAL_EXTRACTIONS: Record<string, ExtractionResponse> = {
  "doc-cbc": {
    document_id: "doc-cbc",
    state: "VERIFIED",
    raw_text: "SAVAR UPAZILA HEALTH COMPLEX LAB\nPatient: Karim Ahmed\nHemoglobin: 13.4 g/dL (Ref 13.0-17.0)\nWBC Count: 7.2 10^9/L (Ref 4.0-11.0)",
    fields: [
      { id: "ef-1", name: "Hemoglobin", value: "13.4", unit: "g/dL", reference_range: "13.0-17.0", interpretation: "normal", observed_date: "2026-11-24", lab: "Savar UHC Lab", confidence: 0.97, page: 1, bbox: [0.1, 0.25, 0.85, 0.34], status: "accepted" },
      { id: "ef-2", name: "WBC Count", value: "7.2", unit: "10^9/L", reference_range: "4.0-11.0", interpretation: "normal", observed_date: "2026-11-24", lab: "Savar UHC Lab", confidence: 0.95, page: 1, bbox: [0.1, 0.38, 0.85, 0.47], status: "accepted" },
    ],
    ai_report: INITIAL_DOCUMENTS[0].ai_report,
  },
  "doc-creat": {
    document_id: "doc-creat",
    state: "EXTRACTED_UNVERIFIED",
    raw_text: "POPULAR DIAGNOSTIC SAVAR\nPatient: Karim Ahmed\nDate: 2026-12-03\nSerum Creatinine: 1.9 mg/dL (Ref 0.7-1.3) [HIGH]\nFasting Blood Glucose: 6.8 mmol/L (Ref 3.9-7.0)",
    fields: [
      { id: "ef-3", name: "Serum Creatinine", value: "1.9", unit: "mg/dL", reference_range: "0.7-1.3", interpretation: "high", observed_date: "2026-12-03", lab: "Popular Diagnostic Savar", confidence: 0.94, page: 1, bbox: [0.1, 0.28, 0.86, 0.38], status: "pending" },
      { id: "ef-4", name: "Fasting Blood Glucose", value: "6.8", unit: "mmol/L", reference_range: "3.9-7.0", interpretation: "normal", observed_date: "2026-12-03", lab: "Popular Diagnostic Savar", confidence: 0.91, page: 1, bbox: [0.1, 0.42, 0.86, 0.52], status: "pending" },
    ],
    ai_report: INITIAL_DOCUMENTS[1].ai_report,
  },
  "doc-hba1c": {
    document_id: "doc-hba1c",
    state: "EXTRACTED_UNVERIFIED",
    raw_text: "SAVAR DIAGNOSTIC CENTER\nPatient: Rahima Begum\nHbA1c: 8.4 % (Ref < 6.5%)",
    fields: [
      { id: "ef-5", name: "HbA1c", value: "8.4", unit: "%", reference_range: "< 6.5", interpretation: "high", observed_date: "2026-12-03", lab: "Savar Diagnostic Center", confidence: 0.92, page: 1, bbox: [0.12, 0.30, 0.82, 0.42], status: "pending" },
    ],
  },
};

export const INITIAL_PRIOR_RESULTS: Record<string, PriorResult[]> = {
  "pat-karim": [
    { id: "pr-1", code: "HGB", display_name: "Hemoglobin", value: "13.4", unit: "g/dL", observed_date: "2026-11-24", lab: "Savar UHC Lab" },
    { id: "pr-2", code: "WBC", display_name: "WBC Count", value: "7.2", unit: "10^9/L", observed_date: "2026-11-24", lab: "Savar UHC Lab" },
    { id: "pr-3", code: "CREAT", display_name: "Serum Creatinine", value: "1.9", unit: "mg/dL", observed_date: "2026-12-03", lab: "Popular Diagnostic Savar" },
  ],
  "pat-rahima": [
    { id: "pr-4", code: "HBA1C", display_name: "HbA1c", value: "8.4", unit: "%", observed_date: "2026-12-03", lab: "Savar Diagnostic Center" },
  ],
  "pat-malek": [],
};

export const INITIAL_CHARTS: Record<string, Chart> = {
  "pat-karim": {
    patient_id: "pat-karim",
    encounters: [
      {
        id: "enc-1",
        patient_id: "pat-karim",
        facility_id: "fac-savar",
        facility_name: "Savar Upazila Health Complex",
        practitioner_name: "Dr. Anisur Rahman",
        period_start: "2026-12-03T11:00:00Z",
        encounter_type: "outpatient",
        reason: "Bilateral leg swelling and fatigue follow-up",
        observations: [
          { id: "obs-1", code: "BP", display_name: "Blood Pressure", value_string: "148/92", unit: "mmHg", observed_date: "2026-12-03" },
          { id: "obs-2", code: "HR", display_name: "Pulse Rate", value_numeric: 84, unit: "bpm", observed_date: "2026-12-03" },
        ],
      },
    ],
    active_allergies: [
      { id: "alg-1", name: "Penicillin", reaction: "Skin rash", observed_date: "2024-05-10" },
    ],
    active_medications: [
      { id: "med-1", name: "Metformin", dosage: "500 mg twice daily", observed_date: "2025-01-12" },
      { id: "med-2", name: "Amlodipine", dosage: "5 mg once daily", observed_date: "2025-08-03" },
    ],
    active_problems: [
      { encounter_id: "enc-1", reason: "Type 2 Diabetes with bilateral pedal edema", period_start: "2026-12-03T11:00:00Z" },
    ],
    documents: INITIAL_DOCUMENTS.filter((d) => d.patient_id === "pat-karim"),
    triage_sessions: [
      {
        id: "triage-sample-1",
        started_at: "2026-12-03T10:15:00Z",
        ended_at: "2026-12-03T10:19:00Z",
        state: "CONFIRMED_BY_PATIENT",
        mode: "voice",
        triage_level: "MODERATE",
        summary: INITIAL_TRIAGE_SESSIONS[0].summary,
      },
    ],
    report_history: {
      reports_count: 2,
      verified_reports_count: 1,
      concise_summary: "Verified CBC normal (2026-11-24). Draft Serum Creatinine elevated at 1.9 mg/dL (2026-12-03).",
      positive_or_abnormal: [
        { name: "Serum Creatinine", value: "1.9", unit: "mg/dL", reference_range: "0.7-1.3", interpretation: "high", lab: "Popular Diagnostic Savar", date: "2026-12-03", document_id: "doc-creat", filename: "Serum_Creatinine_Report.pdf", page: 1, verified: false },
      ],
      negative_or_normal: [
        { name: "Hemoglobin", value: "13.4", unit: "g/dL", reference_range: "13.0-17.0", interpretation: "normal", lab: "Savar UHC Lab", date: "2026-11-24", document_id: "doc-cbc", filename: "CBC_Blood_Report.pdf", page: 1, verified: true },
        { name: "WBC Count", value: "7.2", unit: "10^9/L", reference_range: "4.0-11.0", interpretation: "normal", lab: "Savar UHC Lab", date: "2026-11-24", document_id: "doc-cbc", filename: "CBC_Blood_Report.pdf", page: 1, verified: true },
      ],
      tests_performed: [
        { name: "Serum Creatinine", value: "1.9", unit: "mg/dL", reference_range: "0.7-1.3", interpretation: "high", lab: "Popular Diagnostic Savar", date: "2026-12-03", document_id: "doc-creat", filename: "Serum_Creatinine_Report.pdf", page: 1, verified: false },
        { name: "Hemoglobin", value: "13.4", unit: "g/dL", reference_range: "13.0-17.0", interpretation: "normal", lab: "Savar UHC Lab", date: "2026-11-24", document_id: "doc-cbc", filename: "CBC_Blood_Report.pdf", page: 1, verified: true },
      ],
      documents: [
        { id: "doc-cbc", filename: "CBC_Blood_Report.pdf", state: "VERIFIED", verified: true, uploaded_at: "2026-11-24T08:15:00Z", summary: "Normal CBC", fields_count: 2 },
        { id: "doc-creat", filename: "Serum_Creatinine_Report.pdf", state: "EXTRACTED_UNVERIFIED", verified: false, uploaded_at: "2026-12-03T11:20:00Z", summary: "Elevated Creatinine draft", fields_count: 2 },
      ],
      disclaimer: "Diagnostic report history for clinician review.",
    },
  },
  "pat-rahima": {
    patient_id: "pat-rahima",
    encounters: [
      {
        id: "enc-2",
        patient_id: "pat-rahima",
        facility_id: "fac-savar",
        facility_name: "Savar Upazila Health Complex",
        practitioner_name: "Dr. Anisur Rahman",
        period_start: "2026-12-03T13:30:00Z",
        encounter_type: "outpatient",
        reason: "Uncontrolled blood sugar review",
        observations: [
          { id: "obs-3", code: "BP", display_name: "Blood Pressure", value_string: "136/86", unit: "mmHg", observed_date: "2026-12-03" },
        ],
      },
    ],
    active_allergies: [],
    active_medications: [
      { id: "med-3", name: "Gliclazide", dosage: "40 mg daily", observed_date: "2025-10-01" },
    ],
    active_problems: [
      { encounter_id: "enc-2", reason: "Suboptimal glycemic control", period_start: "2026-12-03T13:30:00Z" },
    ],
    documents: INITIAL_DOCUMENTS.filter((d) => d.patient_id === "pat-rahima"),
    triage_sessions: [],
  },
  "pat-malek": {
    patient_id: "pat-malek",
    encounters: [],
    active_allergies: [],
    active_medications: [],
    active_problems: [],
    documents: [],
    triage_sessions: [],
  },
};

export const INITIAL_APPOINTMENTS: Appointment[] = [
  {
    id: "appt-1",
    patient_id: "pat-karim",
    practitioner_id: "prac-anisur",
    practitioner_name: "Dr. Anisur Rahman",
    facility_id: "fac-savar",
    facility_name: "Savar Upazila Health Complex",
    slot: { id: "slot-a1", start: "2026-12-06T04:00:00Z", end: "2026-12-06T04:30:00Z", state: "HELD" },
    triage_session_id: "triage-sample-1",
    triage_level: "MODERATE",
    state: "REQUESTED",
    allowed_actions: ["accept", "propose_alternate", "decline", "cancel"],
    version: 1,
    created_at: "2026-12-04T09:10:00Z",
    updated_at: "2026-12-04T09:10:00Z",
    history: [
      { action: "request", from_state: "NEW", to_state: "REQUESTED", actor: { id: "user-patient-1", name: "Karim Ahmed", role: "patient" }, at: "2026-12-04T09:10:00Z" },
    ],
  },
  {
    id: "appt-2",
    patient_id: "pat-rahima",
    practitioner_id: "prac-anisur",
    practitioner_name: "Dr. Anisur Rahman",
    facility_id: "fac-savar",
    facility_name: "Savar Upazila Health Complex",
    slot: { id: "slot-a2", start: "2026-12-06T04:30:00Z", end: "2026-12-06T05:00:00Z", state: "BOOKED" },
    triage_level: "LOW",
    state: "CONFIRMED",
    allowed_actions: ["complete", "cancel", "mark_no_show"],
    version: 2,
    created_at: "2026-12-03T08:00:00Z",
    updated_at: "2026-12-03T09:20:00Z",
    history: [
      { action: "request", from_state: "NEW", to_state: "REQUESTED", actor: { id: "pat-rahima", name: "Rahima Begum", role: "patient" }, at: "2026-12-03T08:00:00Z" },
      { action: "accept", from_state: "REQUESTED", to_state: "CONFIRMED", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-12-03T09:20:00Z" },
    ],
  },
];

export const INITIAL_REFERRALS: Referral[] = [
  {
    id: "ref-1",
    reference_code: "MW-84K2",
    provisional_code: "SAV-84K2",
    urgency: "urgent",
    emergency_mode: false,
    reason: "Diabetic patient with 3-week bilateral pedal edema and elevated serum creatinine (1.9 mg/dL); specialist nephrology evaluation requested.",
    patient_id: "pat-karim",
    patient_name: "Karim Ahmed",
    patient_system_id: "MWP-10482911",
    patient_has_account: true,
    sender_facility_id: "fac-savar",
    sender_facility_name: "Savar Upazila Health Complex",
    sender_practitioner_name: "Dr. Anisur Rahman",
    receiver_facility_id: "fac-dmch",
    receiver_facility_name: "Dhaka Medical College Hospital",
    state: "SENT",
    allowed_actions: ["acknowledge", "decline", "close_with_exception"],
    version: 4,
    consent_state: "active",
    triage_session_id: "triage-sample-1",
    summary: {
      sections: [
        {
          name: "Clinical Summary",
          statements: [
            { text: "58-year-old diabetic male presenting with 3 weeks of bilateral leg swelling and fatigue.", source_refs: ["triage-sample-1"] },
            { text: "BP 148/92 mmHg on visit; prior CBC normal (Hb 13.4 g/dL, Savar UHC Lab).", source_refs: ["doc-cbc"] },
            { text: "Recent Serum Creatinine elevated at 1.9 mg/dL (Popular Diagnostic Savar, 2026-12-03).", source_refs: ["doc-creat"] },
          ],
        },
      ],
    },
    report_history: INITIAL_CHARTS["pat-karim"].report_history,
    sent_at: "2026-12-04T09:40:00Z",
    created_at: "2026-12-04T09:15:00Z",
    updated_at: "2026-12-04T09:40:00Z",
    history: [
      { action: "request_consent", from_state: "DRAFT", to_state: "AWAITING_PATIENT_CONSENT", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-12-04T09:20:00Z" },
      { action: "consent_granted", from_state: "AWAITING_PATIENT_CONSENT", to_state: "READY_FOR_SENDER_APPROVAL", actor: { id: "user-patient-1", name: "Karim Ahmed", role: "patient" }, at: "2026-12-04T09:28:00Z" },
      { action: "approve", from_state: "READY_FOR_SENDER_APPROVAL", to_state: "APPROVED_BY_SENDER", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-12-04T09:35:00Z" },
      { action: "send", from_state: "APPROVED_BY_SENDER", to_state: "SENT", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-12-04T09:40:00Z" },
    ],
  },
  {
    id: "ref-2",
    reference_code: "MW-31P9",
    urgency: "routine",
    emergency_mode: false,
    reason: "Persistent elevated HbA1c (8.4%) needing endocrinology medication review.",
    patient_id: "pat-rahima",
    patient_name: "Rahima Begum",
    patient_system_id: "MWP-20941833",
    patient_has_account: true,
    consent_request_id: "cr-2",
    sender_facility_id: "fac-savar",
    sender_facility_name: "Savar Upazila Health Complex",
    sender_practitioner_name: "Dr. Anisur Rahman",
    receiver_facility_id: "fac-dmch",
    receiver_facility_name: "Dhaka Medical College Hospital",
    state: "AWAITING_PATIENT_CONSENT",
    allowed_actions: ["reopen_draft", "cancel"],
    version: 2,
    consent_state: "pending",
    summary: {
      sections: [
        {
          name: "Referral Note",
          statements: [
            { text: "52-year-old patient with HbA1c 8.4% on oral sulfonylurea therapy.", source_refs: ["doc-hba1c"] },
          ],
        },
      ],
    },
    created_at: "2026-12-04T08:10:00Z",
    updated_at: "2026-12-04T08:15:00Z",
    history: [
      { action: "request_consent", from_state: "DRAFT", to_state: "AWAITING_PATIENT_CONSENT", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-12-04T08:15:00Z" },
    ],
  },
  {
    id: "ref-3",
    reference_code: "MW-92M4",
    provisional_code: "SAV-92M4",
    urgency: "urgent",
    emergency_mode: false,
    reason: "Phone-less rural patient registered by CHW; persistent hypertension (172/102) needing district cardiology review.",
    patient_id: "pat-malek",
    patient_name: "Abdul Malek",
    patient_system_id: "MWP-84920174",
    patient_has_account: false,
    consent_request_id: "cr-3",
    sender_facility_id: "fac-savar",
    sender_facility_name: "Savar Upazila Health Complex",
    sender_practitioner_name: "Dr. Anisur Rahman",
    receiver_facility_id: "fac-dmch",
    receiver_facility_name: "Dhaka Medical College Hospital",
    state: "AWAITING_PATIENT_CONSENT",
    allowed_actions: ["reopen_draft", "cancel"],
    version: 1,
    consent_state: "pending",
    summary: {
      sections: [
        {
          name: "CHW Intake Summary",
          statements: [
            { text: "Registered without personal phone under system ID MWP-84920174. Assisted verbal or paper consent ready.", source_refs: [] },
          ],
        },
      ],
    },
    created_at: "2026-12-04T07:30:00Z",
    updated_at: "2026-12-04T07:35:00Z",
    history: [
      { action: "request_consent", from_state: "DRAFT", to_state: "AWAITING_PATIENT_CONSENT", actor: { id: "user-staff-1", name: "Rina Akter (CHW & Desk)", role: "facility_staff" }, at: "2026-12-04T07:35:00Z" },
    ],
  },
  {
    id: "ref-4",
    reference_code: "MW-55C1",
    urgency: "routine",
    emergency_mode: false,
    reason: "Follow-up cardiac screening prior to adjusting blood pressure medicine.",
    patient_id: "pat-karim",
    patient_name: "Karim Ahmed",
    patient_system_id: "MWP-10482911",
    patient_has_account: true,
    sender_facility_id: "fac-savar",
    sender_facility_name: "Savar Upazila Health Complex",
    sender_practitioner_name: "Dr. Anisur Rahman",
    receiver_facility_id: "fac-ctg",
    receiver_facility_name: "Chattogram General Hospital",
    state: "OUTCOME_RETURNED",
    allowed_actions: ["close"],
    version: 6,
    consent_state: "active",
    summary: {
      sections: [
        {
          name: "Summary",
          statements: [
            { text: "Routine ECG and lipid evaluation requested; prior CBC attached to avoid repeating tests.", source_refs: ["doc-cbc"] },
          ],
        },
      ],
    },
    outcome: {
      summary: "ECG sinus rhythm, no ischemic changes. Prior CBC reviewed without repeat blood draw. Continue Amlodipine 5 mg daily and monitor blood pressure at Savar UHC.",
      follow_up_plan: "Re-check BP and renal profile in 4 weeks at primary clinic.",
    },
    sent_at: "2026-11-26T06:00:00Z",
    acknowledged_at: "2026-11-26T06:12:00Z",
    created_at: "2026-11-26T05:30:00Z",
    updated_at: "2026-11-28T11:10:00Z",
    history: [
      { action: "send", from_state: "APPROVED_BY_SENDER", to_state: "SENT", actor: { id: "user-doc-1", name: "Dr. Anisur Rahman", role: "clinician" }, at: "2026-11-26T06:00:00Z" },
      { action: "acknowledge", from_state: "SENT", to_state: "ACKNOWLEDGED_BY_RECEIVER", actor: { id: "prac-tariq", name: "Dr. Tariqul Alam", role: "clinician" }, at: "2026-11-26T06:12:00Z" },
      { action: "record_outcome", from_state: "IN_PROGRESS", to_state: "OUTCOME_RETURNED", actor: { id: "prac-tariq", name: "Dr. Tariqul Alam", role: "clinician" }, at: "2026-11-28T11:10:00Z" },
    ],
  },
];

export const INITIAL_CONSENT_REQUESTS: ConsentRequest[] = [
  {
    id: "cr-1",
    patient_id: "pat-karim",
    recipient_facility_id: "fac-dmch",
    recipient_facility_name: "Dhaka Medical College Hospital",
    recipient_practitioner_name: "Dr. Farhana Islam",
    purpose: "Share your triage summary and recent lab reports for specialist cardiology and kidney evaluation.",
    categories: ["Triage summary", "Verified CBC report", "Serum Creatinine report", "Current medicines"],
    content_hash: "sha256-sample-karim-1",
    state: "PENDING",
    created_at: "2026-12-04T09:18:00Z",
  },
  {
    id: "cr-2",
    patient_id: "pat-rahima",
    recipient_facility_id: "fac-dmch",
    recipient_facility_name: "Dhaka Medical College Hospital",
    recipient_practitioner_name: "Dr. Farhana Islam",
    purpose: "Share HbA1c lab report and clinic note for specialist follow-up.",
    categories: ["Clinic encounter note", "HbA1c lab report"],
    content_hash: "sha256-sample-rahima-2",
    state: "PENDING",
    created_at: "2026-12-04T08:15:00Z",
  },
  {
    id: "cr-3",
    patient_id: "pat-malek",
    recipient_facility_id: "fac-dmch",
    recipient_facility_name: "Dhaka Medical College Hospital",
    recipient_practitioner_name: "Dr. Farhana Islam",
    purpose: "Assisted verbal or paper consent for phone-less rural patient referral.",
    categories: ["Vital signs", "Referral reason"],
    content_hash: "sha256-sample-malek-3",
    state: "PENDING",
    created_at: "2026-12-04T07:35:00Z",
  },
];

export const INITIAL_CONSENTS: ConsentRecord[] = [
  {
    id: "con-1",
    patient_id: "pat-karim",
    recipient_facility_id: "fac-savar",
    recipient_facility_name: "Savar Upazila Health Complex",
    purpose: "Outpatient consultation and diagnostic record continuity.",
    categories: ["Triage summary", "Lab reports"],
    content_hash: "sha256-sample-savar",
    method: "in_app",
    state: "ACTIVE",
    revoked_at: null,
    created_at: "2026-12-03T10:25:00Z",
  },
];

export const INITIAL_NOTIFICATIONS: NotificationItem[] = [
  {
    id: "notif-1",
    type: "referral.outcome_returned",
    title: "Referral outcome returned",
    body: "Chattogram General Hospital returned the outcome for referral MW-55C1.",
    object_ref: "ref-4",
    channel: "in_app",
    state: "SENT",
    read_at: null,
    created_at: "2026-12-04T08:00:00Z",
  },
  {
    id: "notif-2",
    type: "consent.requested",
    title: "Sharing request awaiting your review",
    body: "Dr. Farhana Islam at Dhaka Medical College Hospital requested access to your referral record.",
    object_ref: "cr-1",
    channel: "in_app",
    state: "SENT",
    read_at: null,
    created_at: "2026-12-04T09:18:00Z",
  },
];

export const INITIAL_ED_VISITS: EDVisitItem[] = [
  {
    id: "ed-1",
    facility_id: "fac-savar",
    facility_name: "Savar Upazila Health Complex",
    facility_name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
    patient_id: "pat-malek",
    patient_name: "Abdul Malek",
    patient_name_bn: "আব্দুল মালেক",
    patient_sex: "male",
    state: "TRIAGED",
    triage_category: "ORANGE",
    chief_complaint: "Severe headache with BP 172/102 mmHg",
    arrival_mode: "REFERRAL",
    arrived_at: "2026-12-04T07:10:00Z",
    triaged_at: "2026-12-04T07:16:00Z",
    triaged_by_name: "Dr. Anisur Rahman",
    observations: [
      { code: "BP", display_name: "Blood Pressure", value_string: "172/102", unit: "mmHg", observed_date: "2026-12-04" },
      { code: "SPO2", display_name: "SpO2", value_numeric: 97, unit: "%", observed_date: "2026-12-04" },
    ],
    version: 2,
    allowed_actions: ["start_care", "admit", "transfer", "mark_left"],
    created_at: "2026-12-04T07:10:00Z",
  },
  {
    id: "ed-2",
    facility_id: "fac-dmch",
    facility_name: "Dhaka Medical College Hospital",
    facility_name_bn: "ঢাকা মেডিকেল কলেজ হাসপাতাল",
    patient_id: "pat-karim",
    patient_name: "Karim Ahmed",
    patient_name_bn: "করিম আহমেদ",
    patient_phone: "+8801700000001",
    patient_sex: "male",
    state: "ARRIVED",
    triage_category: "YELLOW",
    chief_complaint: "Referred from Savar UHC for bilateral pedal edema and elevated creatinine",
    arrival_mode: "REFERRAL",
    arrived_at: "2026-12-04T09:50:00Z",
    observations: [
      { code: "BP", display_name: "Blood Pressure", value_string: "148/92", unit: "mmHg", observed_date: "2026-12-04" },
    ],
    version: 1,
    allowed_actions: ["triage", "start_care", "transfer"],
    created_at: "2026-12-04T09:50:00Z",
  },
];

export const INITIAL_ADMIN_FACILITIES: AdminFacility[] = [
  {
    id: "fac-savar",
    name: "Savar Upazila Health Complex",
    name_bn: "সাভার উপজেলা স্বাস্থ্য কমপ্লেক্স",
    type: "upazila_health_complex",
    address: "Savar Bazar Road, Savar, Dhaka",
    phone: "+8801711000001",
    area: { id: "area-up-savar", name_en: "Savar", name_bn: "সাভার" },
    departments: [
      { id: "dept-1", name: "General Medicine", name_bn: "সাধারণ মেডিসিন" },
      { id: "dept-2", name: "Emergency Desk", name_bn: "জরুরী বিভাগ" },
    ],
  },
  {
    id: "fac-dmch",
    name: "Dhaka Medical College Hospital",
    name_bn: "ঢাকা মেডিকেল কলেজ হাসপাতাল",
    type: "medical_college_hospital",
    address: "Secretariat Road, Dhaka 1000",
    phone: "+8801711000002",
    area: { id: "area-dist-dhaka", name_en: "Dhaka District", name_bn: "ঢাকা জেলা" },
    departments: [
      { id: "dept-3", name: "Cardiology", name_bn: "হৃদরোগ" },
      { id: "dept-4", name: "Nephrology", name_bn: "কিডনি রোগ" },
    ],
  },
];

export const INITIAL_ADMIN_SCHEDULES: AdminSchedule[] = [
  { id: "sch-1", practitioner_id: "prac-anisur", practitioner_name: "Dr. Anisur Rahman", specialty: "General Medicine", facility_id: "fac-savar", facility_name: "Savar Upazila Health Complex", slots_count: 16 },
  { id: "sch-2", practitioner_id: "prac-farhana", practitioner_name: "Dr. Farhana Islam", specialty: "Cardiology", facility_id: "fac-dmch", facility_name: "Dhaka Medical College Hospital", slots_count: 12 },
];

export const INITIAL_ADMIN_CAPACITY: AdminCapacityReport[] = [
  { id: "cap-1", facility: "fac-savar", facility_name: "Savar Upazila Health Complex", reported_at: "2026-12-04T09:00:00Z", general_medicine_beds: 12, emergency_status: "Open (24/7)" },
  { id: "cap-2", facility: "fac-dmch", facility_name: "Dhaka Medical College Hospital", reported_at: "2026-12-04T08:30:00Z", general_medicine_beds: 18, emergency_status: "High Load - Accepting Referrals" },
];

export const INITIAL_ADMIN_STAFF: AdminStaffMember[] = [
  { id: "mem-1", user_id: "user-doc-1", name: "Dr. Anisur Rahman", email: "doctor@demo.com", phone: "+8801711223344", facility_id: "fac-savar", facility_name: "Savar Upazila Health Complex", role: "clinician", permissions: ["referral.create", "referral.acknowledge", "schedule.manage", "emergency.create"], active: true, mfa_enabled: true, active_from: "2026-01-01T00:00:00Z", active_to: null },
  { id: "mem-2", user_id: "user-staff-1", name: "Rina Akter (CHW & Desk)", email: "staff@demo.com", phone: "+8801711223366", facility_id: "fac-savar", facility_name: "Savar Upazila Health Complex", role: "facility_staff", permissions: ["schedule.manage", "referral.create", "emergency.create"], active: true, mfa_enabled: false, active_from: "2026-02-01T00:00:00Z", active_to: null },
];

export const INITIAL_ACCESS_REQUESTS: AccessRequestItem[] = [
  {
    id: "ar-1",
    name: "Dr. Mahmudul Hasan",
    bmdc_registration_number: "BMDC-A-71840",
    contact: "+8801812000444",
    chamber_name: "Chattogram Care Chamber",
    chamber_name_bn: "চট্টগ্রাম কেয়ার চেম্বার",
    status: "PENDING",
    created_at: "2026-12-03T16:00:00Z",
  },
];
