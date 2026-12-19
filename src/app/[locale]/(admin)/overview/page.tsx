"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { PhoneCall, AlertCircle, CalendarCheck, Activity } from "lucide-react";

interface OverviewData {
  live: number;
  calls_today: number;
  booked_today: number;
  needs_person_open: number;
  trend_7d: { date: string; calls: number; needs_person: number }[];
  latest: {
    id: string;
    status: string;
    started_at: string;
    duration_seconds: number | null;
    handoff_reason: string;
    restricted: boolean;
  }[];
}

export default function AdminOverviewPage() {
  const params = useParams<{ locale: string }>();
  const locale = params?.locale || "bn";
  const [data, setData] = useState<OverviewData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const res = await fetch("/api/v1/triage/admin/overview", { credentials: "same-origin" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = (await res.json()) as OverviewData;
        if (active) setData(json);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Failed to load overview");
      }
    };
    load();
    const id = setInterval(load, 5000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, []);

  const maxCalls = Math.max(1, ...(data?.trend_7d.map((d) => d.calls) ?? [1]));

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 text-ink leading-relaxed">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Overview</h1>
          <p className="text-sm text-ink-muted">Today&apos;s voice front-desk activity</p>
        </div>
        <Link
          href={`/${locale}/calls`}
          className="inline-flex min-h-12 items-center rounded-xl bg-indigo px-4 text-sm font-medium text-white hover:bg-indigo-hover"
        >
          All Calls
        </Link>
      </header>

      {error && (
        <div className="rounded-xl border border-line bg-surface p-4 text-sm text-ink">
          Unable to load overview ({error}).
        </div>
      )}

      {data && (
        <>
          <Link
            href={`/${locale}/calls?status=needs_person`}
            className="flex min-h-16 items-center justify-between rounded-2xl border border-line bg-surface p-4 shadow-sm hover:border-indigo"
          >
            <div className="flex items-center gap-3">
              <AlertCircle className="h-5 w-5 text-indigo" />
              <div>
                <p className="text-sm font-medium text-ink">Needs a person</p>
                <p className="text-xs text-ink-muted">Review pending human handoffs</p>
              </div>
            </div>
            <span className="text-2xl font-bold text-indigo">{data.needs_person_open}</span>
          </Link>

          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-line bg-surface p-4">
              <div className="flex items-center gap-2 text-xs text-ink-muted">
                <Activity className="h-4 w-4" /> Live
              </div>
              <p className="mt-2 text-2xl font-bold">{data.live}</p>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-4">
              <div className="flex items-center gap-2 text-xs text-ink-muted">
                <PhoneCall className="h-4 w-4" /> Calls today
              </div>
              <p className="mt-2 text-2xl font-bold">{data.calls_today}</p>
            </div>
            <Link
              href={`/${locale}/serials`}
              className="col-span-2 rounded-2xl border border-line bg-surface p-4 hover:border-indigo sm:col-span-1"
            >
              <div className="flex items-center gap-2 text-xs text-ink-muted">
                <CalendarCheck className="h-4 w-4" /> Serials today
              </div>
              <p className="mt-2 text-2xl font-bold">{data.booked_today}</p>
            </Link>
          </section>

          <section className="rounded-2xl border border-line bg-surface p-4">
            <h2 className="text-sm font-semibold">Call activity · Last 7 days</h2>
            <div className="mt-4 flex h-28 items-end gap-2">
              {data.trend_7d.map((d) => (
                <div key={d.date} className="flex flex-1 flex-col items-center gap-1">
                  <div
                    className="w-full rounded-t-md bg-indigo/80"
                    style={{ height: `${Math.max(8, Math.round((d.calls / maxCalls) * 80))}px` }}
                    title={`${d.date}: ${d.calls} calls`}
                  />
                  <span className="text-[11px] text-ink-muted">{d.date.slice(5)}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-line bg-surface p-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Recent calls</h2>
              <Link href={`/${locale}/calls`} className="text-xs font-medium text-indigo">
                See all
              </Link>
            </div>
            <div className="mt-3 divide-y divide-line">
              {data.latest.length === 0 && (
                <p className="py-4 text-sm text-ink-muted">No calls recorded yet.</p>
              )}
              {data.latest.map((c) => (
                <Link
                  key={c.id}
                  href={`/${locale}/calls/${c.id}`}
                  className="flex min-h-12 items-center justify-between py-3 text-sm hover:bg-sunken/40"
                >
                  <div>
                    <p className="font-medium">{c.id.slice(0, 8)}…</p>
                    <p className="text-xs text-ink-muted">
                      {new Date(c.started_at).toLocaleString()}
                      {c.duration_seconds !== null ? ` · ${c.duration_seconds}s` : ""}
                    </p>
                  </div>
                  <span className="rounded-full border border-line px-2.5 py-1 text-xs font-medium">
                    {c.status.replace("_", " ")}
                  </span>
                </Link>
              ))}
            </div>
          </section>
        </>
      )}
    </main>
  );
}
