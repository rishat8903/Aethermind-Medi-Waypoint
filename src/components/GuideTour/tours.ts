import {
  Activity,
  CalendarCheck2,
  Car,
  ClipboardList,
  FileText,
  Inbox,
  LayoutDashboard,
  Mic,
  ShieldCheck,
  Siren,
  SlidersHorizontal,
  Sparkles,
  UserCheck,
  UserRound,
} from "lucide-react";
import type { TourStep } from "./types";

export const PATIENT_DASHBOARD_TOUR: TourStep[] = [
  {
    id: "patient-next-step",
    target: '[data-tour="patient-next-step"]',
    title: "Your Care Hub",
    description:
      "This main card always highlights your most important next step—whether starting a symptom check, viewing a confirmed appointment, or answering a sharing request.",
    placement: "bottom",
    icon: Sparkles,
    padding: 8,
  },
  {
    id: "patient-describe",
    target: '[data-tour="patient-describe"]',
    title: "Quick Symptom Check",
    description:
      "Need help with a new health concern? Start a Bangla or English voice call—or type your symptoms—to get guided toward the right nearest specialist.",
    placement: "left",
    icon: Mic,
    padding: 8,
  },
  {
    id: "patient-appointments",
    target: '[data-tour="patient-card-appointments"]',
    title: "Appointments & Handover",
    description:
      "Track active and past appointment requests, follow doctor confirmations step-by-step, and rate your doctor after a completed visit.",
    placement: "top",
    icon: CalendarCheck2,
    padding: 8,
  },
  {
    id: "patient-rides",
    target: '[data-tour="patient-card-rides"]',
    title: "Medi-Ride to Your Doctor",
    description:
      "Schedule a verified CNG, AC car, microbus, or medical ambulance on appointment day—with transparent BDT fares, live route progress, and a 4-digit boarding PIN.",
    placement: "top",
    icon: Car,
    padding: 8,
  },
  {
    id: "patient-reports",
    target: '[data-tour="patient-card-reports"]',
    title: "Medical Reports & AI Summaries",
    description:
      "Upload lab reports or prescriptions anytime to see AI-assisted summaries and keep clinician-verified results organized in one place.",
    placement: "top",
    icon: FileText,
    padding: 8,
  },
  {
    id: "patient-consents",
    target: '[data-tour="patient-card-consents"]',
    title: "Record Sharing Permissions",
    description:
      "Your health data stays private by default. Review, approve, or revoke any hospital or doctor's request to view your record here.",
    placement: "top",
    icon: ShieldCheck,
    padding: 8,
  },
  {
    id: "patient-header-controls",
    target: '[data-tour="patient-header-controls"]',
    title: "Language, Alerts & Your Profile",
    description:
      "Switch between Bangla and English, check notifications, or open your account menu to visit My Profile.",
    tip: "Set your Division, District & Upazila in My Profile so Medi Waypoint recommends the nearest matching specialist.",
    placement: "bottom",
    icon: UserRound,
    padding: 8,
  },
];

export const DOCTOR_DASHBOARD_TOUR: TourStep[] = [
  {
    id: "clinician-sidebar-nav",
    target: '[data-tour="clinician-sidebar-nav"]',
    title: "Clinical Workspace Navigation",
    description:
      "Move quickly between your daily Queue, Patient charts, incoming and outgoing hospital Referrals, and the Emergency Department board.",
    placement: "right",
    icon: LayoutDashboard,
    padding: 8,
  },
  {
    id: "clinician-emergency",
    target: '[data-tour="clinician-emergency"]',
    title: "Offline-Ready Emergency Referral",
    description:
      "When a patient needs urgent hospital transfer, create a printable emergency referral slip in one click—saved encrypted offline even on weak connections.",
    placement: "right",
    icon: Siren,
    padding: 8,
  },
  {
    id: "clinician-queue-tabs",
    target: '[data-tour="clinician-queue-tabs"]',
    title: "Queue Filter Tabs",
    description:
      "Organize your inbox across four buckets: cases needing your decision, incoming hospital referrals, reports to verify, and outgoing referrals.",
    placement: "bottom",
    icon: SlidersHorizontal,
    padding: 8,
  },
  {
    id: "clinician-queue-list",
    target: '[data-tour="clinician-queue-list"]',
    title: "Prioritized Case Queue",
    description:
      "Each entry displays the patient's name, urgency badge, and live waiting time. Click any row to inspect full details and take clinical action.",
    placement: "right",
    icon: Inbox,
    padding: 8,
  },
  {
    id: "clinician-queue-detail",
    target: '[data-tour="clinician-queue-detail"]',
    title: "Case Details & Action Bar",
    description:
      "Review confirmed triage summaries and handover progress, then confirm, reschedule, mark visits completed, or respond to referrals right here.",
    placement: "left",
    icon: ClipboardList,
    padding: 8,
  },
  {
    id: "clinician-patient-pane",
    target: '[data-tour="clinician-patient-pane"]',
    title: "Patient Snapshot",
    description:
      "Check patient demographics and recent visits at a glance, or jump directly into their complete longitudinal medical chart.",
    placement: "left",
    icon: UserCheck,
    padding: 8,
  },
  {
    id: "clinician-sidebar-footer",
    target: '[data-tour="clinician-sidebar-footer"]',
    title: "Language, Profile & Specialties",
    description:
      "Toggle Bangla/English, check notifications, or open My Profile to update your clinical specialties and credentials.",
    tip: "Keeping your specialties updated ensures patients and triage referrals match you accurately.",
    placement: "right",
    icon: Activity,
    padding: 8,
  },
];
