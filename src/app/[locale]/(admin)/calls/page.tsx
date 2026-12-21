"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";

interface CallRow {
  id: string;
  status: string;
  mode: string;
  language: string;
  started_at: string;
  duration_seconds: number | null;
  handoff_reason: string;
  restricted: boolean;
}

const FILTERS = [
  { key: "", label: "All" },
  { key: "needs_person", label: "Needs a person" },
  { key: "live", label: "Live" },
  { key: "completed", label: "Completed" },
  { key: "failed", label: "Failed" },
];

export default function AdminCallsPage() {
  const params = useParams<{ locale: string }>();
  const searchParams = useSearchParams();
  const locale = params?.locale || "bn";
  const [statusFilter, setStatusFilter] = useState(searchParams?.get("status") || "");
  const [rows, setRows] = useState<CallRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
      try {
        const res = await fetch(`/api/v1/triage/admin/calls${qs}`, { credentials: "same-origin" });
        if (res.ok) {
          const json = (await res.json()) as { results: CallRow[] };
          if (active) setRows(json.results || []);
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    const id = setInterval(load, 5000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, [statusFilter]);

  return (
    <div className="mx-auto max-w-5xl space-y-5 text-ink">
      <header>
        <h1 className="m-0 text-title font-semibold text-ink">Calls</h1>
        <p className="m-0 text-dense text-ink-muted">Live, completed, failed, and human-handoff calls</p>
      </header>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            type="button"
            onClick={() => setStatusFilter(f.key)}
            className={`min-h-10 rounded-pill px-4 text-dense font-medium border ${
              statusFilter === f.key
                ? "border-indigo bg-indigo text-surface"
                : "border-line-strong bg-surface text-ink hover:bg-sunken"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <section className="divide-y divide-line rounded-tile border border-line bg-surface">
        {loading && <p className="p-4 text-dense text-ink-muted">Loading calls…</p>}
        {!loading && rows.length === 0 && <p className="p-4 text-dense text-ink-muted">No matching calls.</p>}
        {rows.map((r) => (
          <Link
            key={r.id}
            href={`/${locale}/calls/${r.id}`}
            className="flex min-h-16 flex-col justify-between gap-2 p-4 text-ink no-underline hover:bg-sunken/40 sm:flex-row sm:items-center"
          >
            <div>
              <p className="m-0 text-dense font-semibold">
                {r.id.slice(0, 8)}… · {r.mode === "voice" ? "Web call" : "Text"} ({r.language.toUpperCase()})
              </p>
              <p className="m-0 text-caption text-ink-muted">
                {new Date(r.started_at).toLocaleString()}
                {r.duration_seconds !== null ? ` · ${r.duration_seconds}s` : ""}
                {r.handoff_reason ? ` · ${r.handoff_reason}` : ""}
              </p>
            </div>
            <span className="self-start rounded-pill border border-line px-3 py-1 text-caption font-medium sm:self-auto">
              {r.status.replace("_", " ")}
            </span>
          </Link>
        ))}
      </section>
    </div>
  );
}
