"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../../../../api/client";
import { useApi } from "../../../../api/queries/provider";
import { usePageLocale } from "../../../usePageLocale";
import { formatDisplayNumber } from "../../../../i18n/format";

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

interface AccountabilityEventItem {
  id: string;
  event_type: string;
  points_delta: number;
  score_after: number;
  reason: string;
  created_at: string;
  is_reversed: boolean;
}

interface DoctorScoreRow {
  practitioner_id: string;
  practitioner_name: string;
  practitioner_name_bn: string;
  registration_number: string;
  score: number;
  internal_band: string;
  average_rating: number | null;
  review_count: number;
  recent_events: AccountabilityEventItem[];
}

const PENALTY_OPTIONS = [
  { value: "PENALTY_OUTSIDE_SCOPE", labelEn: "Treating outside expertise (-15)", labelBn: "দক্ষতার বাইরে চিকিৎসা (-১৫)" },
  { value: "PENALTY_IGNORED_REFERRAL", labelEn: "Ignored necessary referral (-20)", labelBn: "প্রয়োজনীয় রেফারেল উপেক্ষা (-২০)" },
  { value: "PENALTY_UNNECESSARY_REFERRAL", labelEn: "Unnecessary referral (-5)", labelBn: "অপ্রয়োজনীয় রেফারেল (-৫)" },
  { value: "PENALTY_REPEATED_MISCONDUCT", labelEn: "Repeated confirmed misconduct (-30)", labelBn: "পুনরাবৃত্ত নিশ্চিত অনিয়ম (-৩০)" },
];

const STATUS_LABELS: Record<string, [string, string]> = {
  PENDING: ["অপেক্ষমাণ", "Pending"],
  CONFIRMED: ["নিশ্চিত", "Confirmed"],
  DISMISSED: ["বাতিল", "Dismissed"],
  "": ["সব", "All"],
};

const BAND_LABELS: Record<string, [string, string]> = {
  high: ["উচ্চ", "High"],
  standard: ["স্বাভাবিক", "Standard"],
  watch: ["পর্যবেক্ষণে", "Watch"],
  restricted: ["সীমিত", "Restricted"],
};

export default function ClinicalReviewsAdminPage() {
  const locale = usePageLocale(undefined, "en");
  const isBn = locale === "bn";
  const api = useApi();

  const [cases, setCases] = useState<ClinicalReviewCase[]>([]);
  const [scores, setScores] = useState<DoctorScoreRow[]>([]);
  const [filter, setFilter] = useState<string>("PENDING");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [flagDoctorId, setFlagDoctorId] = useState("");
  const [flagReason, setFlagReason] = useState("");
  const [flagging, setFlagging] = useState(false);

  const [penaltyType, setPenaltyType] = useState("PENALTY_OUTSIDE_SCOPE");
  const [decisionNote, setDecisionNote] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = filter ? `?status=${filter}` : "";
      const [casesRes, scoresRes] = await Promise.all([
        api.get<{ results: ClinicalReviewCase[] }>(`/reputation/admin/clinical-reviews${qs}`),
        api.get<{ results: DoctorScoreRow[] }>("/reputation/admin/scores"),
      ]);
      setCases(casesRes.data.results || []);
      const scoreRows = scoresRes.data.results || [];
      setScores(scoreRows);
      setFlagDoctorId((prev) => prev || scoreRows[0]?.practitioner_id || "");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : err instanceof Error ? err.message : "Failed to load data.");
    } finally {
      setLoading(false);
    }
  }, [api, filter]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleFlagCase(e: React.FormEvent) {
    e.preventDefault();
    if (!flagDoctorId || !flagReason.trim()) return;
    setFlagging(true);
    setError(null);
    setNotice(null);
    try {
      await api.post("/reputation/admin/clinical-reviews", {
        body: { practitioner_id: flagDoctorId, reason: flagReason.trim() },
      });
      setFlagReason("");
      setFilter("PENDING");
      setNotice(isBn ? "নতুন ক্লিনিক্যাল রিভিউ কেস তৈরি হয়েছে (পয়েন্ট এখনো কাটা হয়নি)।" : "Clinical review case flagged (no points deducted yet).");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to flag case.");
    } finally {
      setFlagging(false);
    }
  }

  async function resolveCase(id: string, confirm: boolean) {
    setBusyId(id);
    setError(null);
    setNotice(null);
    try {
      await api.post(`/reputation/admin/clinical-reviews/${id}/resolve`, {
        body: {
          confirm,
          penalty_type: penaltyType,
          decision_note: decisionNote,
        },
      });
      setDecisionNote("");
      setNotice(
        confirm
          ? isBn
            ? "অনিয়ম নিশ্চিত হয়েছে এবং পেনাল্টি পয়েন্ট কাটা হয়েছে।"
            : "Misconduct confirmed and penalty points deducted."
          : isBn
            ? "কেসটি বাতিল করা হয়েছে (কোনো পয়েন্ট কাটা হয়নি)।"
            : "Case dismissed with no score deduction.",
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to resolve case.");
    } finally {
      setBusyId(null);
    }
  }

  async function reversePenalty(eventId: string) {
    setBusyId(eventId);
    setError(null);
    setNotice(null);
    try {
      await api.post(`/reputation/admin/events/${eventId}/reverse`, {
        body: { reason: isBn ? "আপিল গৃহীত — পেনাল্টি বাতিল" : "Appeal upheld — penalty reversed" },
      });
      setNotice(isBn ? "পেনাল্টি বাতিল করে পয়েন্ট ফেরত দেওয়া হয়েছে।" : "Penalty reversed and deducted points restored.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to reverse penalty.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="space-y-1">
        <h1 className="m-0 font-sans text-title font-semibold text-ink">
          {isBn ? "ক্লিনিক্যাল জবাবদিহিতা ও রিভিউ" : "Clinical Accountability & Reviews"}
        </h1>
        <p className="m-0 text-dense text-ink-muted">
          {isBn
            ? "ডাক্তারদের ব্যক্তিগত জবাবদিহিতা স্কোর (শুধুমাত্র অ্যাডমিন), রেফারেল রিওয়ার্ড ও পেনাল্টি রিভিউ পরিচালনা করুন।"
            : "Manage private doctor accountability scores (admin-only), referral rewards (+5/+8), and misconduct review penalties."}
        </p>
      </header>

      {error && (
        <div role="alert" className="rounded-panel border border-signal bg-signal-wash p-3 text-dense text-signal">
          {error}
        </div>
      )}
      {notice && (
        <div role="status" className="rounded-panel border border-positive bg-positive-wash p-3 text-dense text-positive">
          {notice}
        </div>
      )}

      {/* Flag a doctor for clinical review */}
      <section className="rounded-[20px] border border-line bg-surface p-5 space-y-3">
        <h2 className="m-0 text-subheading font-semibold text-ink">
          {isBn ? "নতুন ক্লিনিক্যাল রিভিউ ফ্ল্যাগ করুন" : "Flag Doctor for Clinical Review"}
        </h2>
        <form onSubmit={handleFlagCase} className="grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)_auto]">
          <select
            aria-label={isBn ? "ডাক্তার নির্বাচন করুন" : "Select doctor"}
            value={flagDoctorId}
            onChange={(e) => setFlagDoctorId(e.target.value)}
            className="min-h-11 w-full min-w-0 truncate rounded-control border border-line-strong bg-paper px-3 py-2 text-dense text-ink"
          >
            <option value="">{isBn ? "ডাক্তার নির্বাচন করুন..." : "Select doctor…"}</option>
            {scores.map((s) => (
              <option key={s.practitioner_id} value={s.practitioner_id}>
                {isBn && s.practitioner_name_bn ? s.practitioner_name_bn : s.practitioner_name} ({s.registration_number})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={flagReason}
            onChange={(e) => setFlagReason(e.target.value)}
            placeholder={
              isBn
                ? "কারণ লিখুন (যেমন: প্রয়োজনীয় রেফারেল না দেওয়া)"
                : "Reason (e.g., Ignored clinically necessary specialist referral)"
            }
            className="min-h-11 w-full min-w-0 rounded-control border border-line-strong bg-paper px-3 py-2 text-dense text-ink"
          />
          <button
            type="submit"
            disabled={flagging || !flagDoctorId || !flagReason.trim()}
            className="appearance-none border-0 cursor-pointer min-h-11 whitespace-nowrap rounded-pill bg-indigo px-5 text-dense font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            {flagging ? (isBn ? "ফ্ল্যাগ হচ্ছে..." : "Flagging...") : isBn ? "রিভিউ ফ্ল্যাগ করুন" : "Flag Case"}
          </button>
        </form>
      </section>

      {/* Review cases list */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="m-0 text-subheading font-semibold text-ink">
            {isBn ? "ক্লিনিক্যাল রিভিউ কেসসমূহ" : "Clinical Review Cases"}
          </h2>
          <div className="flex flex-wrap gap-2">
            {["PENDING", "CONFIRMED", "DISMISSED", ""].map((st) => (
              <button
                key={st || "ALL"}
                type="button"
                onClick={() => setFilter(st)}
                className={`appearance-none cursor-pointer rounded-pill px-3.5 py-1.5 text-caption font-semibold border transition-colors ${
                  filter === st
                    ? "bg-indigo text-primary-foreground border-indigo"
                    : "bg-surface text-ink border-line-strong hover:bg-sunken"
                }`}
              >
                {STATUS_LABELS[st] ? (isBn ? STATUS_LABELS[st][0] : STATUS_LABELS[st][1]) : st}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <p className="text-dense text-ink-muted">{isBn ? "লোড হচ্ছে..." : "Loading..."}</p>
        ) : cases.length === 0 ? (
          <p className="rounded-panel border border-line bg-surface p-4 text-dense text-ink-muted">
            {isBn ? "কোনো ক্লিনিক্যাল রিভিউ কেস পাওয়া যায়নি।" : "No clinical review cases found."}
          </p>
        ) : (
          <div className="space-y-3">
            {cases.map((c) => (
              <article key={c.id} className="rounded-[20px] border border-line bg-surface p-5 space-y-3">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h3 className="m-0 text-body font-semibold text-ink">
                      {c.practitioner_name} ({c.practitioner_registration})
                    </h3>
                    <p className="m-0 mt-1 text-dense text-ink">{c.reason}</p>
                  </div>
                  <span className="rounded-pill bg-sunken px-3 py-1 text-caption font-semibold text-ink">
                    {STATUS_LABELS[c.status] ? (isBn ? STATUS_LABELS[c.status][0] : STATUS_LABELS[c.status][1]) : c.status}
                  </span>
                </div>

                {c.decision_note && (
                  <p className="m-0 text-caption text-ink-muted">
                    {isBn ? "সিদ্ধান্তের নোট:" : "Decision note:"} {c.decision_note}
                  </p>
                )}

                {c.status === "PENDING" && (
                  <div className="pt-3 border-t border-line space-y-3">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <select
                        aria-label="Penalty category"
                        value={penaltyType}
                        onChange={(e) => setPenaltyType(e.target.value)}
                        className="h-10 rounded-control border border-line-strong bg-paper px-3 text-dense text-ink"
                      >
                        {PENALTY_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {isBn ? opt.labelBn : opt.labelEn}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={decisionNote}
                        onChange={(e) => setDecisionNote(e.target.value)}
                        placeholder={isBn ? "ক্লিনিক্যাল ব্যাখ্যা / নোট" : "Clinical justification / decision note"}
                        className="h-10 rounded-control border border-line-strong bg-paper px-3 text-dense text-ink"
                      />
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={busyId === c.id}
                        onClick={() => resolveCase(c.id, true)}
                        className="appearance-none border-0 cursor-pointer rounded-pill bg-destructive px-4 py-2 text-dense font-semibold text-destructive-foreground hover:opacity-90 disabled:opacity-50"
                      >
                        {isBn ? "অনিয়ম নিশ্চিত ও পেনাল্টি দিন" : "Confirm Misconduct & Apply Penalty"}
                      </button>
                      <button
                        type="button"
                        disabled={busyId === c.id}
                        onClick={() => resolveCase(c.id, false)}
                        className="appearance-none cursor-pointer rounded-pill border border-line-strong bg-surface px-4 py-2 text-dense font-medium text-ink hover:bg-sunken disabled:opacity-50"
                      >
                        {isBn ? "কেস বাতিল করুন" : "Dismiss Case"}
                      </button>
                    </div>
                  </div>
                )}

                {c.status === "CONFIRMED" && c.penalty_event_id && (
                  <div className="pt-2 border-t border-line">
                    <button
                      type="button"
                      disabled={busyId === c.penalty_event_id}
                      onClick={() => reversePenalty(c.penalty_event_id!)}
                      className="appearance-none cursor-pointer rounded-pill border border-line-strong bg-paper px-4 py-1.5 text-caption font-semibold text-ink hover:bg-sunken disabled:opacity-50"
                    >
                      {isBn ? "পেনাল্টি বাতিল করে পয়েন্ট ফেরত দিন" : "Overturn & Restore Points"}
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Private Doctor Accountability Scores & Audit Trail */}
      <section className="space-y-3">
        <h2 className="m-0 text-subheading font-semibold text-ink">
          {isBn ? "ডাক্তারদের ব্যক্তিগত জবাবদিহিতা স্কোর ও ইভেন্ট" : "Private Doctor Accountability Scores & Events"}
        </h2>
        <div className="space-y-3">
          {scores.map((doc) => (
            <div key={doc.practitioner_id} className="rounded-[20px] border border-line bg-surface p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-body font-semibold text-ink">
                    {isBn && doc.practitioner_name_bn ? doc.practitioner_name_bn : doc.practitioner_name}
                  </span>
                  <span className="ms-2 text-caption text-ink-muted">({doc.registration_number})</span>
                </div>
                <div className="flex flex-wrap items-center gap-2 text-caption">
                  <span className="rounded-pill bg-indigo-wash px-3 py-1 font-semibold text-indigo tabular-nums">
                    {isBn
                      ? `স্কোর: ${formatDisplayNumber(doc.score, locale)}/${formatDisplayNumber(150, locale)}`
                      : `Score: ${doc.score}/150`}{" "}
                    ({BAND_LABELS[doc.internal_band] ? (isBn ? BAND_LABELS[doc.internal_band][0] : BAND_LABELS[doc.internal_band][1]) : doc.internal_band})
                  </span>
                  <span className="rounded-pill bg-sunken px-3 py-1 font-medium text-ink tabular-nums">
                    ★ {doc.average_rating != null ? formatDisplayNumber(doc.average_rating.toFixed(1), locale) : "—"} ({formatDisplayNumber(doc.review_count, locale)})
                  </span>
                </div>
              </div>

              {doc.recent_events.length > 0 && (
                <ul className="m-0 list-none divide-y divide-line/60 border-t border-line/60 pt-2 p-0 text-caption">
                  {doc.recent_events.map((ev) => (
                    <li key={ev.id} className="flex flex-wrap items-center justify-between gap-2 py-1.5">
                      <span className="text-ink">
                        <strong className={ev.points_delta >= 0 ? "text-positive" : "text-signal"}>
                          {ev.points_delta >= 0 ? `+${ev.points_delta}` : ev.points_delta}
                        </strong>{" "}
                        · {ev.event_type} — {ev.reason} ({isBn ? "পরে:" : "after:"} {ev.score_after})
                      </span>
                      {ev.points_delta < 0 && !ev.is_reversed && (
                        <button
                          type="button"
                          disabled={busyId === ev.id}
                          onClick={() => reversePenalty(ev.id)}
                          className="appearance-none cursor-pointer rounded-pill border border-line-strong bg-paper px-2.5 py-1 text-caption font-medium text-ink hover:bg-sunken disabled:opacity-50"
                        >
                          {isBn ? "পয়েন্ট ফেরত" : "Reverse"}
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
