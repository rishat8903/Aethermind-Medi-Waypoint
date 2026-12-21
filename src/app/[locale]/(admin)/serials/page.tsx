"use client";

import React, { useEffect, useState } from "react";
import { usePageLocale } from "../../../usePageLocale";
import { PageHeader } from "../../../../components/ui/surfaces";

interface SerialRow {
  id: string;
  serial_number: number;
  slot_date: string;
  estimated_time: string;
  doctor_name: string;
  doctor_name_bn: string;
  patient_name: string;
  phone: string;
  booking_code: string | null;
  source: string;
  state: string;
}

function formatDoctorLabel(name: string, nameBn: string, locale: "bn" | "en"): string {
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

export default function AdminSerialsPage() {
  const locale = usePageLocale(undefined, "en");
  const isBn = locale === "bn";
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [rows, setRows] = useState<SerialRow[]>([]);

  const load = async () => {
    const res = await fetch(`/api/v1/scheduling/admin/serials?date=${encodeURIComponent(date)}`, {
      credentials: "same-origin",
    });
    if (res.ok) {
      const json = (await res.json()) as { results: SerialRow[] };
      setRows(json.results || []);
    }
  };

  useEffect(() => {
    void load();
  }, [date]);

  const act = async (id: string, action: "seen" | "no_show" | "cancel") => {
    await fetch(`/api/v1/scheduling/admin/serials/${id}/${action}`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRFToken": getCsrfToken() },
    });
    await load();
  };

  return (
    <div className="mx-auto max-w-5xl space-y-5 text-ink">
      <PageHeader
        title={isBn ? "সিরিয়াল তালিকা" : "Serials"}
        context={
          isBn
            ? "ভয়েস, ডেস্ক এবং অ্যাপ অ্যাপয়েন্টমেন্ট সিরিয়াল ক্রমানুসারে"
            : "Voice, desk, and app appointments in serial order"
        }
        actions={
          <input
            type="date"
            aria-label={isBn ? "তারিখ নির্বাচন করুন" : "Select date"}
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="min-h-11 rounded-control border border-line-strong bg-surface px-3 text-dense text-ink"
          />
        }
      />

      <section className="space-y-3">
        {rows.length === 0 && (
          <div className="rounded-tile border border-line bg-surface p-6 text-dense text-ink-muted">
            {isBn ? `${date} তারিখে কোনো সিরিয়াল বুক করা নেই।` : `No serials booked for ${date}.`}
          </div>
        )}
        {rows.map((r) => (
          <div key={r.id} className="space-y-3 rounded-tile border border-line bg-surface p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="m-0 text-subheading font-semibold text-ink">
                  Serial #{r.serial_number} · {r.patient_name}
                </p>
                <p className="m-0 text-dense text-ink-muted">
                  {formatDoctorLabel(r.doctor_name, r.doctor_name_bn, locale)} ·{" "}
                  {new Date(r.estimated_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                </p>
                <p className="m-0 text-caption text-ink-muted">
                  Phone: {r.phone} · Code: {r.booking_code || "—"} · Source: {r.source}
                </p>
              </div>
              <span className="rounded-pill border border-line px-2.5 py-1 text-caption font-medium text-ink">
                {r.state}
              </span>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => void act(r.id, "seen")}
                className="min-h-10 rounded-pill bg-indigo px-4 text-caption font-semibold text-surface hover:bg-indigo-hover"
              >
                Seen
              </button>
              <button
                type="button"
                onClick={() => void act(r.id, "no_show")}
                className="min-h-10 rounded-pill border border-line-strong bg-surface px-4 text-caption font-medium text-ink hover:bg-sunken"
              >
                No-show
              </button>
              <button
                type="button"
                onClick={() => void act(r.id, "cancel")}
                className="min-h-10 rounded-pill border border-line-strong bg-surface px-4 text-caption font-medium text-ink hover:bg-sunken"
              >
                Cancel
              </button>
            </div>
          </div>
        ))}
      </section>
    </div>
  );
}
