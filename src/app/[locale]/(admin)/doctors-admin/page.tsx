"use client";

import React, { useEffect, useState } from "react";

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

function getCsrfToken(): string {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

export default function AdminDoctorsPage() {
  const [doctors, setDoctors] = useState<DoctorRole[]>([]);

  const load = async () => {
    const res = await fetch("/api/v1/scheduling/admin/doctors", { credentials: "same-origin" });
    if (res.ok) {
      const json = (await res.json()) as { results: DoctorRole[] };
      setDoctors(json.results || []);
    }
  };

  useEffect(() => {
    load();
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
    <main className="mx-auto max-w-5xl space-y-5 px-4 py-6 text-ink">
      <header>
        <h1 className="text-2xl font-semibold">Doctors</h1>
        <p className="text-sm text-ink-muted">Live doctor profiles, consultation fees, and chamber sessions</p>
      </header>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {doctors.length === 0 && (
          <div className="rounded-2xl border border-line bg-surface p-6 text-sm text-ink-muted">
            No doctors configured yet.
          </div>
        )}
        {doctors.map((d) => (
          <article key={d.id} className="rounded-2xl border border-line bg-surface p-4 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold">Dr. {d.name_bn || d.name}</h2>
                <p className="text-xs text-ink-muted">
                  {d.specialty_name} · {d.designation || d.tier}
                </p>
                {d.qualifications && <p className="text-xs text-ink-muted">{d.qualifications}</p>}
              </div>
              <span className="text-sm font-semibold text-indigo">
                {d.consultation_fee !== null ? `৳${d.consultation_fee}` : "—"}
              </span>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {d.sessions.map((s) => (
                <span key={s.id} className="rounded-lg bg-sunken px-2 py-1 text-xs">
                  {WEEKDAYS[s.weekday]} {s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)}
                </span>
              ))}
            </div>

            <div className="flex items-center justify-between border-t border-line pt-3">
              <span className="text-xs text-ink-muted">{d.minutes_per_patient} min / patient</span>
              <button
                type="button"
                onClick={() => toggleSerials(d)}
                className={`min-h-11 rounded-xl px-3 text-xs font-medium ${
                  d.taking_serials ? "bg-indigo text-surface" : "border border-line bg-surface text-ink"
                }`}
              >
                {d.taking_serials ? "Taking serials" : "Paused"}
              </button>
            </div>
          </article>
        ))}
      </section>
    </main>
  );
}
