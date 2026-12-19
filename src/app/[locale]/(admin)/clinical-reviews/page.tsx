"use client";

import { useCallback, useEffect, useState } from "react";

interface ClinicalReviewCase {
  id: string;
  practitioner_id: string;
  practitioner_name: string;
  practitioner_registration: string;
  reason: string;
  status: "PENDING" | "CONFIRMED" | "DISMISSED";
  decision_note: string;
  reviewed_at: string | null;
  penalty_event_id: string | null;
  created_at: string;
}

const PENALTY_OPTIONS = [
  { value: "PENALTY_OUTSIDE_SCOPE", label: "Treating outside expertise (-15)" },
  { value: "PENALTY_IGNORED_REFERRAL", label: "Ignored necessary referral (-20)" },
  { value: "PENALTY_UNNECESSARY_REFERRAL", label: "Unnecessary referral (-5)" },
  { value: "PENALTY_REPEATED_MISCONDUCT", label: "Repeated confirmed misconduct (-30)" },
];

export default function ClinicalReviewsAdminPage() {
  const [cases, setCases] = useState<ClinicalReviewCase[]>([]);
  const [filter, setFilter] = useState<string>("PENDING");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [penaltyType, setPenaltyType] = useState("PENALTY_OUTSIDE_SCOPE");
  const [decisionNote, setDecisionNote] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadCases = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = filter ? `?status=${filter}` : "";
      const res = await fetch(`/api/v1/reputation/admin/clinical-reviews${qs}`, {
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.error?.message || "Failed to load clinical review cases.");
      setCases(data.results || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load cases.");
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    void loadCases();
  }, [loadCases]);

  async function resolveCase(id: string, confirm: boolean) {
    setBusyId(id);
    setError(null);
    try {
      const res = await fetch(`/api/v1/reputation/admin/clinical-reviews/${id}/resolve`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          confirm,
          penalty_type: penaltyType,
          decision_note: decisionNote,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.error?.message || "Failed to resolve case.");
      setDecisionNote("");
      await loadCases();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve case.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
      <header className="space-y-1">
        <h1 className="text-2xl font-bold text-slate-900">Clinical Accountability Reviews</h1>
        <p className="text-sm text-slate-600">
          Review suspected referral misconduct cases. No accountability points are deducted until a qualified reviewer confirms misconduct.
        </p>
      </header>

      <div className="flex gap-2">
        {["PENDING", "CONFIRMED", "DISMISSED", ""].map((st) => (
          <button
            key={st || "ALL"}
            type="button"
            onClick={() => setFilter(st)}
            className={`rounded-lg px-3 py-1.5 text-sm font-medium border transition-colors ${
              filter === st
                ? "bg-teal-700 text-white border-teal-700"
                : "bg-white text-slate-700 border-slate-300 hover:bg-slate-50"
            }`}
          >
            {st || "All"}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-sm text-slate-500">Loading cases...</p>
      ) : cases.length === 0 ? (
        <p className="text-sm text-slate-500">No clinical review cases found.</p>
      ) : (
        <div className="space-y-4">
          {cases.map((c) => (
            <article key={c.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    {c.practitioner_name} ({c.practitioner_registration})
                  </h2>
                  <p className="text-sm text-slate-700 mt-1">{c.reason}</p>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  {c.status}
                </span>
              </div>

              {c.decision_note && (
                <p className="text-xs text-slate-600">Decision note: {c.decision_note}</p>
              )}

              {c.status === "PENDING" && (
                <div className="pt-2 border-t border-slate-100 space-y-3">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <select
                      aria-label="Penalty category"
                      value={penaltyType}
                      onChange={(e) => setPenaltyType(e.target.value)}
                      className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    >
                      {PENALTY_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                    <input
                      type="text"
                      value={decisionNote}
                      onChange={(e) => setDecisionNote(e.target.value)}
                      placeholder="Clinical justification / decision note"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={busyId === c.id}
                      onClick={() => resolveCase(c.id, true)}
                      className="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
                    >
                      Confirm Misconduct
                    </button>
                    <button
                      type="button"
                      disabled={busyId === c.id}
                      onClick={() => resolveCase(c.id, false)}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                    >
                      Dismiss Case
                    </button>
                  </div>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
