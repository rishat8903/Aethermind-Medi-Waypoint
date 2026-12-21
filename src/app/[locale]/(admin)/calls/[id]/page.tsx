"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

interface TranscriptTurn {
  id: string;
  role: string;
  text: string;
  at: string;
  llm_model: string | null;
  stt_model: string | null;
  tts_model: string | null;
  latency_ms: number | null;
}

interface CallDetail {
  id: string;
  status: string;
  mode: string;
  language: string;
  started_at: string;
  duration_seconds: number | null;
  needs_human: boolean;
  handoff_reason: string;
  claimed_by: string | null;
  resolved_at: string | null;
  restricted: boolean;
  staff_summary: string | null;
  recording: { key: string; seconds: number | null } | null;
  transcript: TranscriptTurn[] | null;
  events: { kind: string; detail: Record<string, unknown>; at: string }[] | null;
}

function getCsrfToken(): string {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

export default function AdminCallDetailPage() {
  const params = useParams<{ locale: string; id: string }>();
  const locale = params?.locale || "bn";
  const id = params?.id || "";
  const [call, setCall] = useState<CallDetail | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const res = await fetch(`/api/v1/triage/admin/calls/${id}`, { credentials: "same-origin" });
    if (res.ok) setCall((await res.json()) as CallDetail);
  };

  useEffect(() => {
    if (id) load();
  }, [id]);

  const act = async (action: "claim" | "release" | "resolve") => {
    setBusy(true);
    try {
      await fetch(`/api/v1/triage/admin/calls/${id}/${action}`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "X-CSRFToken": getCsrfToken() },
      });
      await load();
    } finally {
      setBusy(false);
    }
  };

  if (!call) {
    return <div className="mx-auto max-w-3xl py-6 text-dense text-ink-muted">Loading call…</div>;
  }

  return (
    <div className="mx-auto max-w-3xl space-y-5 text-ink leading-relaxed">
      <div className="flex items-center justify-between">
        <Link href={`/${locale}/calls`} className="text-dense font-medium text-indigo">
          ← Back to Calls
        </Link>
        <span className="rounded-pill border border-line bg-surface px-3 py-1 text-caption font-medium">
          {call.status.replace("_", " ")}
        </span>
      </div>

      {call.needs_human && !call.resolved_at && !call.restricted && (
        <section className="space-y-3 rounded-tile border border-indigo bg-indigo-wash p-4">
          <p className="m-0 text-dense font-semibold">
            Needs a person {call.handoff_reason ? `(${call.handoff_reason})` : ""}
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => act("claim")}
              className="min-h-11 rounded-pill bg-indigo px-4 text-dense font-medium text-surface"
            >
              Claim
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => act("release")}
              className="min-h-11 rounded-pill border border-line-strong bg-surface px-4 text-dense font-medium"
            >
              Release
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => act("resolve")}
              className="min-h-11 rounded-pill border border-indigo bg-surface px-4 text-dense font-medium text-indigo"
            >
              Mark resolved
            </button>
          </div>
        </section>
      )}

      {call.restricted ? (
        <section className="rounded-tile border border-line bg-surface p-4 text-dense text-ink-muted">
          Transcript available only for calls booked, referred or handed off to your hospital.
        </section>
      ) : (
        <>
          <section className="space-y-2 rounded-tile border border-line bg-surface p-4">
            <h2 className="m-0 text-dense font-semibold">AI Summary</h2>
            <p className="m-0 text-dense">{call.staff_summary || "No summary generated yet."}</p>
          </section>

          <section className="space-y-2 rounded-tile border border-line bg-surface p-4">
            <h2 className="m-0 text-dense font-semibold">Recording</h2>
            {call.recording ? (
              <div className="space-y-2">
                <audio
                  controls
                  preload="metadata"
                  src={`/api/v1/triage/admin/calls/${call.id}/recording`}
                  className="w-full"
                />
                <a
                  href={`/api/v1/triage/admin/calls/${call.id}/recording`}
                  download={`call-${call.id.slice(0, 8)}.wav`}
                  className="inline-block text-caption font-medium text-indigo underline"
                >
                  Download recording
                </a>
              </div>
            ) : (
              <p className="m-0 text-dense text-ink-muted">Not recorded (no caller consent or unavailable).</p>
            )}
          </section>

          <section className="space-y-3 rounded-tile border border-line bg-surface p-4">
            <h2 className="m-0 text-dense font-semibold">Transcript</h2>
            {(call.transcript || []).map((t) => (
              <div key={t.id} className="space-y-1 rounded-panel border border-line p-3">
                <div className="flex items-center justify-between text-caption text-ink-muted">
                  <span className="font-semibold uppercase">{t.role}</span>
                  <span>{new Date(t.at).toLocaleTimeString()}</span>
                </div>
                <p className="m-0 text-dense">{t.text}</p>
                {(t.stt_model || t.llm_model || t.tts_model || t.latency_ms !== null) && (
                  <p className="m-0 text-[11px] text-ink-muted">
                    {[
                      t.stt_model ? `STT: ${t.stt_model}` : null,
                      t.llm_model ? `LLM: ${t.llm_model}` : null,
                      t.tts_model ? `TTS: ${t.tts_model}` : null,
                      t.latency_ms !== null ? `Reply: ${t.latency_ms}ms` : null,
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                )}
              </div>
            ))}
          </section>

          <section className="space-y-2 rounded-tile border border-line bg-surface p-4">
            <h2 className="m-0 text-dense font-semibold">Agent Actions</h2>
            <ul className="space-y-1 text-caption text-ink-muted">
              {(call.events || []).map((e, idx) => (
                <li key={idx}>
                  {new Date(e.at).toLocaleTimeString()} — <strong className="text-ink">{e.kind}</strong>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
