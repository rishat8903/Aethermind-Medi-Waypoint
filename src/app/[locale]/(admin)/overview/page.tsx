"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { PhoneCall, AlertCircle, CalendarCheck, Activity } from "lucide-react";
import { usePageLocale } from "../../../usePageLocale";
import { formatDhakaDateTime, formatDisplayNumber } from "../../../../i18n/format";
import { buttonVariants } from "../../../../components/ui/button";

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

function formatCallStatus(status: string, isBn: boolean): string {
  const map: Record<string, [string, string]> = {
    live: ["লাইভ", "Live"],
    needs_person: ["মানুষের সহায়তা প্রয়োজন", "Needs a person"],
    completed: ["সম্পন্ন", "Completed"],
    failed: ["ব্যর্থ", "Failed"],
  };
  const pair = map[status];
  return pair ? (isBn ? pair[0] : pair[1]) : status.replace("_", " ");
}

export default function AdminOverviewPage() {
  const locale = usePageLocale(undefined, "bn");
  const isBn = locale === "bn";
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
  const num = (v: number) => formatDisplayNumber(v, locale);

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 text-ink leading-relaxed">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="m-0 font-serif text-title tracking-tight text-ink">
            {isBn ? "সংক্ষিপ্ত চিত্র" : "Overview"}
          </h1>
          <p className="m-0 mt-1 text-dense text-ink-muted">
            {isBn ? "আজকের ভয়েস ফ্রন্ট-ডেস্ক ও কল কার্যক্রম" : "Today's voice front-desk activity"}
          </p>
        </div>
        <Link
          href={`/${locale}/calls`}
          className={buttonVariants({ variant: "primary", size: "md" })}
        >
          {isBn ? "সব কল দেখুন" : "All Calls"}
        </Link>
      </header>

      {error && (
        <div className="rounded-panel border border-line bg-surface p-4 text-dense text-ink">
          {isBn ? `তথ্য লোড করা যায়নি (${error})।` : `Unable to load overview (${error}).`}
        </div>
      )}

      {data && (
        <>
          <Link
            href={`/${locale}/calls?status=needs_person`}
            className="flex min-h-16 items-center justify-between rounded-[20px] border border-line bg-surface p-4 text-ink no-underline transition-colors hover:border-indigo"
          >
            <div className="flex items-center gap-3">
              <AlertCircle className="h-5 w-5 shrink-0 text-indigo" />
              <div>
                <p className="m-0 text-dense font-semibold text-ink">
                  {isBn ? "মানুষের সহায়তা প্রয়োজন" : "Needs a person"}
                </p>
                <p className="m-0 text-caption text-ink-muted">
                  {isBn ? "অপেক্ষমাণ হ্যান্ডঅফগুলো পর্যালোচনা করুন" : "Review pending human handoffs"}
                </p>
              </div>
            </div>
            <span className="text-heading font-bold text-indigo tabular-nums">{num(data.needs_person_open)}</span>
          </Link>

          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <div className="rounded-[20px] border border-line bg-surface p-4">
              <div className="flex items-center gap-2 text-caption text-ink-muted">
                <Activity className="h-4 w-4" /> {isBn ? "লাইভ" : "Live"}
              </div>
              <p className="m-0 mt-2 text-heading font-bold text-ink tabular-nums">{num(data.live)}</p>
            </div>
            <div className="rounded-[20px] border border-line bg-surface p-4">
              <div className="flex items-center gap-2 text-caption text-ink-muted">
                <PhoneCall className="h-4 w-4" /> {isBn ? "আজকের কল" : "Calls today"}
              </div>
              <p className="m-0 mt-2 text-heading font-bold text-ink tabular-nums">{num(data.calls_today)}</p>
            </div>
            <Link
              href={`/${locale}/serials`}
              className="col-span-2 rounded-[20px] border border-line bg-surface p-4 text-ink no-underline transition-colors hover:border-indigo sm:col-span-1"
            >
              <div className="flex items-center gap-2 text-caption text-ink-muted">
                <CalendarCheck className="h-4 w-4" /> {isBn ? "আজকের সিরিয়াল" : "Serials today"}
              </div>
              <p className="m-0 mt-2 text-heading font-bold text-ink tabular-nums">{num(data.booked_today)}</p>
            </Link>
          </section>

          <section className="rounded-[20px] border border-line bg-surface p-4">
            <h2 className="m-0 text-dense font-semibold text-ink">
              {isBn ? "কল কার্যক্রম · গত ৭ দিন" : "Call activity · Last 7 days"}
            </h2>
            <div className="mt-4 flex h-28 items-end gap-2">
              {data.trend_7d.map((d) => (
                <div key={d.date} className="flex flex-1 flex-col items-center gap-1">
                  <div
                    className="w-full rounded-t-md bg-indigo/80"
                    style={{ height: `${Math.max(8, Math.round((d.calls / maxCalls) * 80))}px` }}
                    title={`${d.date}: ${d.calls} ${isBn ? "টি কল" : "calls"}`}
                  />
                  <span className="text-[11px] text-ink-muted tabular-nums">
                    {formatDisplayNumber(d.date.slice(5), locale)}
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-[20px] border border-line bg-surface p-4">
            <div className="flex items-center justify-between">
              <h2 className="m-0 text-dense font-semibold text-ink">
                {isBn ? "সাম্প্রতিক কল" : "Recent calls"}
              </h2>
              <Link href={`/${locale}/calls`} className="text-caption font-semibold text-indigo no-underline hover:underline">
                {isBn ? "সব দেখুন" : "See all"}
              </Link>
            </div>
            <div className="mt-3 divide-y divide-line">
              {data.latest.length === 0 && (
                <p className="m-0 py-4 text-dense text-ink-muted">
                  {isBn ? "এখনো কোনো কল রেকর্ড হয়নি।" : "No calls recorded yet."}
                </p>
              )}
              {data.latest.map((c) => (
                <Link
                  key={c.id}
                  href={`/${locale}/calls/${c.id}`}
                  className="flex min-h-12 items-center justify-between py-3 text-dense text-ink no-underline hover:bg-sunken/40"
                >
                  <div>
                    <p className="m-0 font-medium text-ink">{c.id.slice(0, 8)}…</p>
                    <p className="m-0 text-caption text-ink-muted">
                      {formatDhakaDateTime(c.started_at, locale)}
                      {c.duration_seconds !== null ? ` · ${num(c.duration_seconds)}${isBn ? " সে." : "s"}` : ""}
                    </p>
                  </div>
                  <span className="rounded-pill border border-line px-2.5 py-1 text-caption font-medium text-ink">
                    {formatCallStatus(c.status, isBn)}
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
