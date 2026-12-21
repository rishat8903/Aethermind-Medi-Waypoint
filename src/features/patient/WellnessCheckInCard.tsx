"use client";

import React, { useCallback, useEffect, useState } from "react";
import type { Locale } from "../../i18n/config";
import { createIntentIdempotencyKey } from "../../api/client";
import { buttonVariants } from "../../components/ui/button";
import { Tile } from "../../components/ui/surfaces";
import { WellnessAudit } from "./WellnessAudit";

interface WellnessProfile {
  id: string;
  opted_in: boolean;
  primary_goal: string;
  opening: Record<"bn" | "en", string>;
  preferred_locale: "bn" | "en";
  version: number;
}

interface WellnessCheckIn {
  id: string;
  observed_date: string;
  sleep_minutes: number | null;
  activity_minutes: number | null;
  goal_focus: string;
  note: string;
  version: number;
}

interface WeeklySummary {
  start_date: string;
  end_date: string;
  days_logged: number;
  missing_days: number;
  avg_sleep_minutes: number | null;
  total_activity_minutes: number | null;
  meal_entries_count: number;
  uncertain_portions_count: number;
}

interface MealEntry {
  id: string;
  observed_date: string;
  meal_type: "breakfast" | "lunch" | "dinner" | "snack";
  description: string;
  portion_note: string;
  portion_certainty: "confirmed" | "uncertain";
  version: number;
}

const MEAL_TYPES = [
  { id: "breakfast", bn: "সকালের নাস্তা", en: "Breakfast" },
  { id: "lunch", bn: "দুপুরের খাবার", en: "Lunch" },
  { id: "dinner", bn: "রাতের খাবার", en: "Dinner" },
  { id: "snack", bn: "বিকেলের নাস্তা", en: "Snack" },
] as const;

const GOALS = [
  { id: "sleep", bn: "নিয়মিত ঘুম", en: "Sleep routine" },
  { id: "activity", bn: "দৈনন্দিন হাঁটা বা ব্যায়াম", en: "Daily activity" },
  { id: "nutrition", bn: "সুষম খাবার", en: "Balanced meals" },
  { id: "hydration", bn: "পর্যাপ্ত পানি পান", en: "Hydration" },
  { id: "routine", bn: "দৈনন্দিন রুটিন", en: "Everyday routine" },
] as const;

function readCsrfToken(): string {
  if (typeof document === "undefined") return "";
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

async function wellnessFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? "GET").toUpperCase();
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers["Content-Type"] = "application/json";
    const csrf = readCsrfToken();
    if (csrf) headers["X-CSRFToken"] = csrf;
  }
  const res = await fetch(path, { ...init, credentials: "same-origin", headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw Object.assign(new Error(body?.message || body?.detail || `Request failed (${res.status})`), { status: res.status });
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export function WellnessCheckInCard({ locale }: { locale: Locale }) {
  const isBn = locale === "bn";
  const [profile, setProfile] = useState<WellnessProfile | null>(null);
  const [checkins, setCheckins] = useState<WellnessCheckIn[]>([]);
  const [summary, setSummary] = useState<WeeklySummary | null>(null);
  const [meals, setMeals] = useState<MealEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [goal, setGoal] = useState("sleep");
  const [sleepMinutes, setSleepMinutes] = useState("");
  const [activityMinutes, setActivityMinutes] = useState("");
  const [note, setNote] = useState("");
  const [mealType, setMealType] = useState<"breakfast" | "lunch" | "dinner" | "snack">("lunch");
  const [mealDesc, setMealDesc] = useState("");
  const [portionCertainty, setPortionCertainty] = useState<"confirmed" | "uncertain">("uncertain");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, weekly, mealRes] = await Promise.all([
        wellnessFetch<{ profile: WellnessProfile; results: WellnessCheckIn[] }>("/api/v1/wellness/check-ins"),
        wellnessFetch<WeeklySummary>("/api/v1/wellness/weekly-summary"),
        wellnessFetch<{ results: MealEntry[] }>("/api/v1/wellness/meals"),
      ]);
      setProfile(data.profile);
      setCheckins(data.results);
      setSummary(weekly);
      setMeals(mealRes.results);
      if (data.profile.primary_goal) setGoal(data.profile.primary_goal);
    } catch {
      setError(isBn ? "চেক-ইন তথ্য লোড করা যায়নি।" : "Could not load wellness check-in.");
    } finally {
      setLoading(false);
    }
  }, [isBn]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleOptIn = async () => {
    setBusy(true);
    setError(null);
    try {
      const updated = await wellnessFetch<WellnessProfile>("/api/v1/wellness/profile", {
        method: "PUT",
        headers: { "Idempotency-Key": createIntentIdempotencyKey() },
        body: JSON.stringify({
          opted_in: true,
          primary_goal: goal,
          preferred_locale: locale,
          expected_version: profile?.version,
        }),
      });
      setProfile(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save preference.");
    } finally {
      setBusy(false);
    }
  };

  const handleSaveCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const today = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Dhaka" });
    const existingToday = checkins.find((c) => c.observed_date === today);
    const parsedSleep = sleepMinutes.trim() === "" ? null : Number(sleepMinutes);
    const parsedActivity = activityMinutes.trim() === "" ? null : Number(activityMinutes);
    try {
      await wellnessFetch<WellnessCheckIn>("/api/v1/wellness/check-ins", {
        method: "POST",
        headers: { "Idempotency-Key": createIntentIdempotencyKey() },
        body: JSON.stringify({
          observed_date: today,
          sleep_minutes: parsedSleep ?? existingToday?.sleep_minutes,
          activity_minutes: parsedActivity ?? existingToday?.activity_minutes,
          goal_focus: goal,
          note: note.trim() || existingToday?.note,
          expected_version: existingToday?.version,
        }),
      });
      setSleepMinutes("");
      setActivityMinutes("");
      setNote("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save check-in.");
    } finally {
      setBusy(false);
    }
  };

  const handleSaveMeal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mealDesc.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await wellnessFetch<MealEntry>("/api/v1/wellness/meals", {
        method: "POST",
        headers: { "Idempotency-Key": createIntentIdempotencyKey() },
        body: JSON.stringify({
          meal_type: mealType,
          description: mealDesc.trim(),
          portion_certainty: portionCertainty,
        }),
      });
      setMealDesc("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save meal entry.");
    } finally {
      setBusy(false);
    }
  };

  const handleWithdraw = async () => {
    setBusy(true);
    setError(null);
    try {
      await wellnessFetch("/api/v1/wellness/profile", { method: "DELETE" });
      await load();
    } catch {
      setError(isBn ? "তথ্য সরানো যায়নি।" : "Could not remove wellness data.");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return null;

  return (
    <Tile className="border border-line bg-surface p-6 sm:p-7 lg:col-span-12">
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="m-0 text-heading font-semibold text-ink">
              {isBn ? "ব্যক্তিগত স্বাস্থ্য চেক-ইন" : "Personal health check-in"}
            </h2>
            <p className="m-0 mt-1 text-dense text-ink-muted">
              {isBn
                ? "শুধুমাত্র আপনার নিজের দেখার জন্য। এটি কোনো চিকিৎসকের রোগ নির্ণয় নয়, এবং আপনি যেকোনো সময় তথ্য মুছে ফেলতে পারেন।"
                : "Visible only to you. Not a medical diagnosis, and you can edit or remove your entries at any time."}
            </p>
          </div>
          {profile?.opted_in && (
            <button
              type="button"
              disabled={busy}
              onClick={handleWithdraw}
              className="cursor-pointer rounded-pill border border-line bg-transparent px-3 py-1.5 text-caption font-medium text-ink-muted hover:text-ink"
            >
              {isBn ? "তথ্য মুছুন ও বন্ধ করুন" : "Withdraw & remove"}
            </button>
          )}
        </div>

        {error && <p className="m-0 text-dense font-medium text-signal">{error}</p>}

        {profile?.opted_in && !busy && (
          <WellnessAudit
            key={`${profile.primary_goal}-${locale}`}
            topic={GOALS.find(g => g.id === profile.primary_goal)?.[locale]}
            opening={profile.opening[locale]}
            locale={locale}
            onTurn={(payload) => wellnessFetch("/api/v1/wellness/audit", {
              method: "POST", body: JSON.stringify({ language: locale, ...payload }),
            })}
            onReview={({ sleep, activity }, meal) => {
              if (sleep != null) setSleepMinutes(String(sleep));
              if (activity != null) setActivityMinutes(String(activity));
              if (meal) {
                setMealDesc(meal);
                setPortionCertainty("uncertain");
              }
            }}
          />
        )}

        {!profile?.opted_in ? (
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
            <label className="flex flex-col gap-1.5 text-dense font-medium text-ink">
              <span>{isBn ? "একটি লক্ষ্য বেছে নিন (ঐচ্ছিক)" : "Choose a focus goal (optional)"}</span>
              <select
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                className="min-h-11 rounded-control border border-line bg-paper px-3 text-body text-ink"
              >
                {GOALS.map((g) => (
                  <option key={g.id} value={g.id}>
                    {isBn ? g.bn : g.en}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              disabled={busy}
              onClick={handleOptIn}
              className={buttonVariants({ size: "md" })}
            >
              {isBn ? "বিনামূল্যে চেক-ইন শুরু করুন" : "Opt in to free check-in"}
            </button>
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
            <form onSubmit={handleSaveCheckIn} className="grid gap-3 sm:grid-cols-2">
              <label className="flex flex-col gap-1 text-dense text-ink">
                <span>{isBn ? "ঘুম (মিনিট, খালি রাখতে পারেন)" : "Sleep (minutes, optional)"}</span>
                <input
                  type="number"
                  min={0}
                  max={1440}
                  value={sleepMinutes}
                  onChange={(e) => setSleepMinutes(e.target.value)}
                  placeholder={isBn ? "যেমন ৪২০" : "e.g. 420"}
                  className="min-h-11 rounded-control border border-line bg-paper px-3 text-body text-ink"
                />
              </label>
              <label className="flex flex-col gap-1 text-dense text-ink">
                <span>{isBn ? "হাঁটা বা ব্যায়াম (মিনিট, ঐচ্ছিক)" : "Activity (minutes, optional)"}</span>
                <input
                  type="number"
                  min={0}
                  max={1440}
                  value={activityMinutes}
                  onChange={(e) => setActivityMinutes(e.target.value)}
                  placeholder={isBn ? "যেমন ৩০" : "e.g. 30"}
                  className="min-h-11 rounded-control border border-line bg-paper px-3 text-body text-ink"
                />
              </label>
              <label className="flex flex-col gap-1 text-dense text-ink sm:col-span-2">
                <span>{isBn ? "সংক্ষিপ্ত নোট (ঐচ্ছিক)" : "Short note (optional)"}</span>
                <input
                  type="text"
                  maxLength={500}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="min-h-11 rounded-control border border-line bg-paper px-3 text-body text-ink"
                />
              </label>
              <div className="sm:col-span-2">
                <button type="submit" disabled={busy} className={buttonVariants({ size: "md" })}>
                  {isBn ? "আজকের চেক-ইন সংরক্ষণ করুন" : "Save today's check-in"}
                </button>
              </div>
            </form>

            <div className="flex flex-col gap-4">
              {summary && (
                <div className="rounded-panel bg-indigo-wash p-4">
                  <p className="m-0 text-caption font-semibold text-indigo">
                    {isBn ? "গত ৭ দিনের সারাংশ" : "7-day summary"} ({summary.start_date} – {summary.end_date})
                  </p>
                  <p className="m-0 mt-1.5 text-dense text-ink">
                    {isBn
                      ? `${summary.days_logged}/৭ দিন লগ · ${summary.missing_days} দিন বাকি · ${summary.meal_entries_count}টি খাবার`
                      : `${summary.days_logged}/7 days logged · ${summary.missing_days} missing · ${summary.meal_entries_count} meals`}
                  </p>
                  <p className="m-0 mt-1 text-caption text-ink-muted">
                    {isBn ? "গড় ঘুম:" : "Avg sleep:"}{" "}
                    {summary.avg_sleep_minutes !== null ? `${summary.avg_sleep_minutes}m` : "—"} ·{" "}
                    {isBn ? "মোট ব্যায়াম:" : "Total activity:"}{" "}
                    {summary.total_activity_minutes !== null ? `${summary.total_activity_minutes}m` : "—"}
                  </p>
                </div>
              )}

              <form onSubmit={handleSaveMeal} className="flex flex-col gap-2.5 rounded-panel border border-line bg-paper p-4">
                <p className="m-0 text-caption font-semibold text-ink">
                  {isBn ? "খাবারের ডায়েরি (পরিমাণ অনিশ্চিত হলে তাই রাখুন)" : "Meal diary (leave uncertain portions marked)"}
                </p>
                <div className="grid gap-2 sm:grid-cols-2">
                  <select
                    aria-label={isBn ? "খাবারের সময়" : "Meal type"}
                    value={mealType}
                    onChange={(e) => setMealType(e.target.value as typeof mealType)}
                    className="min-h-10 rounded-control border border-line bg-surface px-2.5 text-dense text-ink"
                  >
                    {MEAL_TYPES.map((m) => (
                      <option key={m.id} value={m.id}>
                        {isBn ? m.bn : m.en}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label={isBn ? "পরিমাণের নিশ্চয়তা" : "Portion certainty"}
                    value={portionCertainty}
                    onChange={(e) => setPortionCertainty(e.target.value as typeof portionCertainty)}
                    className="min-h-10 rounded-control border border-line bg-surface px-2.5 text-dense text-ink"
                  >
                    <option value="uncertain">{isBn ? "পরিমাণ আনুমানিক" : "Portion uncertain"}</option>
                    <option value="confirmed">{isBn ? "পরিমাণ নিশ্চিত" : "Portion confirmed"}</option>
                  </select>
                </div>
                <div className="flex gap-2">
                  <input
                    aria-label={isBn ? "খাবারের বিবরণ" : "Meal description"}
                    type="text"
                    maxLength={300}
                    value={mealDesc}
                    onChange={(e) => setMealDesc(e.target.value)}
                    placeholder={isBn ? "যেমন ১ প্লেট ভাত, ডাল, রুই মাছ" : "e.g. 1 plate rice, dal, rui fish"}
                    className="min-h-10 flex-1 rounded-control border border-line bg-surface px-3 text-dense text-ink"
                  />
                  <button type="submit" disabled={busy} className={buttonVariants({ size: "sm" })}>
                    {isBn ? "যোগ করুন" : "Add"}
                  </button>
                </div>
                {meals.length > 0 && (
                  <ul className="m-0 mt-1 flex list-none flex-col gap-1.5 p-0 text-caption text-ink-muted">
                    {meals.slice(0, 3).map((m) => (
                      <li key={m.id} className="flex items-center justify-between gap-2">
                        <span className="truncate text-ink">{m.description}</span>
                        <span className="shrink-0">{m.portion_certainty}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </form>

              <div className="flex flex-col gap-2 rounded-panel bg-sunken p-4">
                <p className="m-0 text-caption font-semibold text-ink-muted">
                  {isBn ? "সাম্প্রতিক চেক-ইন" : "Recent check-ins"} ({checkins.length})
                </p>
                {checkins.length === 0 ? (
                  <p className="m-0 text-dense text-ink-muted">
                    {isBn ? "এখনো কোনো চেক-ইন সংরক্ষিত নেই।" : "No check-ins saved yet."}
                  </p>
                ) : (
                  <ul className="m-0 flex list-none flex-col gap-2 p-0 text-dense text-ink">
                    {checkins.slice(0, 5).map((c) => (
                      <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-1.5 last:border-b-0 last:pb-0">
                        <span className="font-medium">{c.observed_date}</span>
                        <span className="text-ink-muted">
                          {c.sleep_minutes !== null ? `${c.sleep_minutes}m ${isBn ? "ঘুম" : "sleep"}` : "—"} ·{" "}
                          {c.activity_minutes !== null ? `${c.activity_minutes}m ${isBn ? "ব্যায়াম" : "activity"}` : "—"}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </Tile>
  );
}
