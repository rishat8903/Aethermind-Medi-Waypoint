"use client";

import React, { useEffect, useState } from "react";
import { usePageLocale } from "../../../usePageLocale";
import { PageHeader } from "../../../../components/ui/surfaces";

interface DoctorRole {
  id: string;
  name: string;
  name_bn: string;
  designation: string;
  qualifications: string;
  tier: string;
  specialty_name: string;
  consultation_fee: number | null;
  minutes_per_patient: number;
  taking_serials: boolean;
  sessions: { id: number; weekday: number; start_time: string; end_time: string; max_serials: number }[];
}

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function formatDoctorHeading(name: string, nameBn: string, locale: "bn" | "en"): string {
  const raw = (locale === "bn" ? nameBn || name : name || nameBn).trim();
  if (!raw) return "—";
  if (/^(dr\.?|prof\.?|ডা[.:ঃ]?|অধ্যাপক)\s*/i.test(raw)) return raw;
  return locale === "bn" ? `ডা. ${raw}` : `Dr. ${raw}`;
}

function getCsrfToken(): string {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

export default function AdminDoctorsPage() {
  const locale = usePageLocale(undefined, "en");
  const isBn = locale === "bn";
  const [doctors, setDoctors] = useState<DoctorRole[]>([]);

  const load = async () => {
    const res = await fetch("/api/v1/scheduling/admin/doctors", { credentials: "same-origin" });
    if (res.ok) {
      const json = (await res.json()) as { results: DoctorRole[] };
      setDoctors(json.results || []);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggleSerials = async (doc: DoctorRole) => {
    await fetch(`/api/v1/scheduling/admin/doctors/${doc.id}`, {
      method: "PATCH",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
      body: JSON.stringify({ taking_serials: !doc.taking_serials }),
    });
    await load();
  };

  return (
    <div className="mx-auto max-w-5xl space-y-5 text-ink">
      <PageHeader
        title={isBn ? "চিকিৎসক তালিকা" : "Doctors"}
        context={
          isBn
            ? "ডাক্তারদের প্রোফাইল, পরামর্শ ফি এবং চেম্বার সেশন পরিচালনা করুন"
            : "Live doctor profiles, consultation fees, and chamber sessions"
        }
      />

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {doctors.length === 0 && (
          <div className="rounded-tile border border-line bg-surface p-6 text-dense text-ink-muted">
            {isBn ? "এখনো কোনো ডাক্তার কনফিগার করা হয়নি।" : "No doctors configured yet."}
          </div>
        )}
        {doctors.map((d) => (
          <article key={d.id} className="space-y-3 rounded-tile border border-line bg-surface p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <h2 className="m-0 text-subheading font-semibold text-ink">
                  {formatDoctorHeading(d.name, d.name_bn, locale)}
                </h2>
                <p className="m-0 text-caption text-ink-muted">
                  {d.specialty_name} · {d.designation || d.tier}
                </p>
                {d.qualifications && <p className="m-0 text-caption text-ink-muted">{d.qualifications}</p>}
              </div>
              <span className="shrink-0 text-dense font-semibold text-indigo tabular-nums">
                {d.consultation_fee !== null ? `৳${d.consultation_fee}` : "—"}
              </span>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {d.sessions.map((s) => (
                <span key={s.id} className="rounded-control bg-sunken px-2 py-1 text-caption text-ink">
                  {WEEKDAYS[s.weekday]} {s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)}
                </span>
              ))}
            </div>

            <div className="flex items-center justify-between gap-2 border-t border-line pt-3">
              <span className="text-caption text-ink-muted">{d.minutes_per_patient} min / patient</span>
              <button
                type="button"
                onClick={() => void toggleSerials(d)}
                className={`min-h-10 rounded-pill px-3.5 text-caption font-semibold transition-colors ${
                  d.taking_serials
                    ? "bg-indigo text-surface hover:bg-indigo-hover"
                    : "border border-line-strong bg-surface text-ink hover:bg-sunken"
                }`}
              >
                {d.taking_serials ? (isBn ? "সিরিয়াল চালু" : "Taking serials") : isBn ? "বিরতিতে" : "Paused"}
              </button>
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
