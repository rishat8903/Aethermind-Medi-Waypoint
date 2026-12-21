"use client";

import React, { useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import {
  Ambulance,
  BadgeCheck,
  Car,
  CarFront,
  Check,
  Clock,
  KeyRound,
  MapPin,
  Navigation,
  Phone,
  Repeat,
  ShieldCheck,
  Sparkles,
  Star,
  Users,
} from "lucide-react";
import type { Locale } from "../../i18n/config";
import { formatDhakaDateTime, formatDisplayNumber, t } from "../../i18n/format";
import { ApiError } from "../../api/client";
import { useRateRide, useRideAction } from "../../api/queries/hooks";
import type { RideBookingItem, RideState, RideVehicleType } from "../../api/queries/types";
import { cn } from "../../lib/cn";
import { Button } from "../ui/button";
import { Alert } from "../ui/states";
import { useToast } from "../Toast/Toast";

const ConfirmDialog = dynamic(() => import("../ConfirmDialog").then((m) => m.ConfirmDialog), { ssr: false });

const TIMELINE_STEPS: Array<{ state: RideState; key: string }> = [
  { state: "DRIVER_ASSIGNED", key: "assigned" },
  { state: "DRIVER_EN_ROUTE", key: "enRoute" },
  { state: "ARRIVED_AT_PICKUP", key: "arrived" },
  { state: "IN_TRANSIT", key: "inTransit" },
  { state: "COMPLETED", key: "completed" },
];

function stateStepIndex(state: RideState): number {
  const idx = TIMELINE_STEPS.findIndex((s) => s.state === state);
  return idx;
}

function VehicleBadgeIcon({ type }: { type: RideVehicleType }) {
  if (type === "ambulance") return <Ambulance aria-hidden className="size-4" />;
  if (type === "microbus") return <Users aria-hidden className="size-4" />;
  if (type === "car") return <CarFront aria-hidden className="size-4" />;
  return <Car aria-hidden className="size-4" />;
}

export function RideTrackerCard({
  ride,
  locale,
  compact = false,
}: {
  ride: RideBookingItem;
  locale: Locale;
  compact?: boolean;
}) {
  const isBn = locale === "bn";
  const L = (k: string) => t(locale, `rides.${k}`);
  const toast = useToast();
  const actionMut = useRideAction();
  const rateMut = useRateRide();

  const [confirmCancel, setConfirmCancel] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [rating, setRating] = useState<number>(ride.driver_rating ?? 0);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [feedback, setFeedback] = useState<string>(ride.driver_feedback ?? "");
  const [rateSaved, setRateSaved] = useState(false);

  const isActive = !["COMPLETED", "CANCELLED"].includes(ride.state);
  const isCompleted = ride.state === "COMPLETED";
  const isCancelled = ride.state === "CANCELLED";
  const currentIdx = stateStepIndex(ride.state);

  const facilityDisplay = isBn && ride.facility_name_bn ? ride.facility_name_bn : ride.facility_name;
  const pickupAreaDisplay = ride.pickup_area
    ? isBn
      ? ride.pickup_area.label_bn
      : ride.pickup_area.label_en
    : "";
  const driverDisplay = ride.driver
    ? isBn && ride.driver.name_bn
      ? ride.driver.name_bn
      : ride.driver.name
    : null;

  async function runAction(action: string, reason?: string) {
    setNotice(null);
    try {
      await actionMut.mutateAsync({
        id: ride.id,
        action,
        reason,
        version: ride.version,
      });
      toast({
        message:
          action === "cancel"
            ? isBn
              ? "মেডিকেল রাইড বাতিল করা হয়েছে।"
              : "Medical ride cancelled."
            : isBn
              ? "রাইডের অবস্থা হালনাগাদ হয়েছে।"
              : "Ride status updated.",
      });
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : t(locale, "error.generic"));
    }
  }

  async function submitRating(e: React.FormEvent) {
    e.preventDefault();
    if (rating < 1 || rating > 5) return;
    setNotice(null);
    setRateSaved(false);
    try {
      await rateMut.mutateAsync({ id: ride.id, rating, feedback });
      setRateSaved(true);
      toast({ message: L("rateSaved") });
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : t(locale, "error.generic"));
    }
  }

  const stateToneClass = isCompleted
    ? "bg-positive-wash text-positive border-positive/25"
    : isCancelled
      ? "bg-signal-wash text-signal border-signal/25"
      : "bg-indigo-wash text-indigo border-indigo/25";

  const displayStars = hoverRating || rating;

  return (
    <article className="flex flex-col gap-4 rounded-tile border border-line bg-surface p-5 shadow-raised">
      {/* Top Status + Vehicle + Fare Row */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className={cn("inline-flex items-center gap-1.5 rounded-pill border px-3 py-1 text-caption font-semibold", stateToneClass)}>
            <Navigation aria-hidden className="size-3.5" />
            {L(`states.${ride.state}`)}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-pill bg-sunken px-3 py-1 text-caption font-medium text-ink">
            <VehicleBadgeIcon type={ride.vehicle_type} />
            {L(`vehicles.${ride.vehicle_type}`)}
          </span>
          {ride.round_trip && (
            <span className="inline-flex items-center gap-1 rounded-pill bg-ochre-wash px-2.5 py-1 text-caption font-medium text-ochre">
              <Repeat aria-hidden className="size-3.5" />
              {L("roundTripBadge")}
            </span>
          )}
          {ride.needs_wheelchair && (
            <span className="rounded-pill bg-indigo-wash px-2.5 py-1 text-caption font-medium text-indigo">
              {L("wheelchairBadge")}
            </span>
          )}
          {ride.needs_oxygen && (
            <span className="rounded-pill bg-signal-wash px-2.5 py-1 text-caption font-medium text-signal">
              {L("oxygenBadge")}
            </span>
          )}
        </div>
        <div className="text-end">
          <p className="m-0 text-heading font-semibold text-indigo">
            ৳{formatDisplayNumber(ride.estimated_fare_bdt, locale)}
          </p>
          <p className="m-0 text-caption text-ink-muted">
            ~{formatDisplayNumber(Number(ride.estimated_distance_km), locale)} {isBn ? "কিমি" : "km"} · ~
            {formatDisplayNumber(ride.estimated_duration_min, locale)} {isBn ? "মিনিট" : "min"}
          </p>
        </div>
      </div>

      {/* Schematic Visual Route Strip (Pickup -> Hospital) */}
      <div className="rounded-panel border border-line bg-paper p-4">
        <div className="grid gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
          <div className="flex items-start gap-2.5 min-w-0">
            <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-pill bg-indigo text-primary-foreground">
              <MapPin aria-hidden className="size-4" />
            </span>
            <div className="min-w-0">
              <p className="m-0 text-caption font-semibold text-ink-muted">{L("pickupLocation")}</p>
              <p className="m-0 break-words text-dense font-semibold text-ink">{ride.pickup_address}</p>
              {pickupAreaDisplay && <p className="m-0 text-caption text-ink-muted">{pickupAreaDisplay}</p>}
            </div>
          </div>

          <div className="hidden items-center gap-1 text-indigo sm:flex" aria-hidden="true">
            <span className="h-0.5 w-8 rounded-pill bg-indigo/35" />
            <Car aria-hidden className="size-4" />
            <span className="h-0.5 w-8 rounded-pill bg-indigo/35" />
          </div>

          <div className="flex items-start gap-2.5 min-w-0">
            <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-pill bg-positive text-primary-foreground">
              <ShieldCheck aria-hidden className="size-4" />
            </span>
            <div className="min-w-0">
              <p className="m-0 text-caption font-semibold text-ink-muted">{L("destinationHospital")}</p>
              <p className="m-0 break-words text-dense font-semibold text-ink">{facilityDisplay}</p>
              {ride.practitioner_name && ride.appointment_id && (
                <Link
                  href={`/${locale}/appointments/${ride.appointment_id}`}
                  className="text-caption font-medium text-indigo underline underline-offset-2"
                >
                  {ride.practitioner_name}
                </Link>
              )}
            </div>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-line pt-2.5 text-caption text-ink-muted">
          <span className="inline-flex items-center gap-1.5 font-medium text-ink">
            <Clock aria-hidden className="size-3.5 text-indigo" />
            {formatDhakaDateTime(ride.scheduled_pickup_at, locale)}
          </span>
          {ride.notes && <span>· {ride.notes}</span>}
        </div>
      </div>

      {/* 5-Milestone Live Trip Progress Timeline */}
      {!isCancelled && (
        <ol className="m-0 grid list-none grid-cols-5 gap-1.5 p-0" aria-label={L("activeHeading")}>
          {TIMELINE_STEPS.map((step, i) => {
            const done = currentIdx >= i;
            const current = currentIdx === i;
            return (
              <li key={step.state} className="flex flex-col items-center gap-1.5 text-center">
                <div className="flex w-full items-center">
                  <span
                    className={cn(
                      "h-1 flex-1 rounded-pill",
                      i === 0 ? "bg-transparent" : currentIdx >= i ? "bg-indigo" : "bg-line",
                    )}
                  />
                  <span
                    className={cn(
                      "flex size-6 shrink-0 items-center justify-center rounded-pill text-[11px] font-semibold transition-colors",
                      current
                        ? "bg-indigo text-primary-foreground ring-4 ring-indigo-wash"
                        : done
                          ? "bg-positive text-primary-foreground"
                          : "bg-sunken text-ink-muted",
                    )}
                  >
                    {done && !current ? <Check aria-hidden className="size-3.5" /> : formatDisplayNumber(i + 1, locale)}
                  </span>
                  <span
                    className={cn(
                      "h-1 flex-1 rounded-pill",
                      i === TIMELINE_STEPS.length - 1 ? "bg-transparent" : currentIdx > i ? "bg-indigo" : "bg-line",
                    )}
                  />
                </div>
                <span className={cn("text-[11px] leading-tight sm:text-caption", current ? "font-semibold text-indigo" : "text-ink-muted")}>
                  {L(`steps.${step.key}`)}
                </span>
              </li>
            );
          })}
        </ol>
      )}

      {/* Verified Driver Card + 4-Digit Boarding PIN */}
      {ride.driver && (
        <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-center">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-panel border border-line bg-sunken/50 p-3.5">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-dense font-semibold text-ink">{driverDisplay}</span>
                {ride.driver.verified && (
                  <span className="inline-flex items-center gap-1 rounded-pill bg-positive-wash px-2 py-0.5 text-[11px] font-semibold text-positive">
                    <BadgeCheck aria-hidden className="size-3.5" />
                    {L("driverVerified")}
                  </span>
                )}
              </div>
              <p className="m-0 mt-0.5 text-caption text-ink-muted">
                {ride.driver.vehicle_model} · <strong className="text-ink">{ride.driver.vehicle_plate}</strong>
              </p>
              <p className="m-0 mt-0.5 flex items-center gap-1.5 text-caption text-ink-muted">
                <Star aria-hidden className="size-3.5 text-ochre" style={{ color: "#D97706", fill: "#D97706" }} />
                <strong className="text-ink">{ride.driver.rating_avg}</strong>
                <span>· {formatDisplayNumber(ride.driver.trips_completed, locale)} {isBn ? "ট্রিপ" : "trips"}</span>
              </p>
            </div>
            {isActive && ride.driver.phone && (
              <a
                href={`tel:${ride.driver.phone.replace(/\s+/g, "")}`}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-pill border border-line-strong bg-surface px-3.5 text-caption font-semibold text-indigo no-underline transition-colors hover:bg-indigo-wash"
              >
                <Phone aria-hidden className="size-3.5" />
                {L("callDriver")}
              </a>
            )}
          </div>

          {isActive && (
            <div className="flex items-center justify-between gap-3 rounded-panel bg-brand px-4 py-3 text-brand-foreground sm:flex-col sm:items-center sm:justify-center sm:text-center">
              <span className="flex items-center gap-1 text-caption opacity-85">
                <KeyRound aria-hidden className="size-3.5" />
                {L("boardingPin")}
              </span>
              <span className="font-mono text-code font-bold tracking-widest text-paddy">{ride.pickup_pin}</span>
              <span className="hidden text-[11px] opacity-80 sm:block">{L("pinHint")}</span>
            </div>
          )}
        </div>
      )}

      {notice && <Alert tone="attention" title={notice} />}

      {/* Active Controls: Live Demo Stepper + Cancel */}
      {isActive && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3">
          {ride.next_demo_action ? (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={actionMut.isPending}
              onClick={() => runAction("advance")}
              className="gap-1.5"
            >
              <Sparkles aria-hidden className="size-3.5 text-indigo" />
              {actionMut.isPending ? L("advancing") : L("simulateNext")}
            </Button>
          ) : (
            <span />
          )}
          {ride.allowed_actions.includes("cancel") && (
            <Button
              type="button"
              variant="quiet"
              size="sm"
              disabled={actionMut.isPending}
              onClick={() => setConfirmCancel(true)}
              className="text-signal hover:bg-signal-wash"
            >
              {L("cancelRide")}
            </Button>
          )}
        </div>
      )}

      {/* Post-Trip Driver Rating Widget */}
      {isCompleted && !compact && (
        <div className="rounded-panel border border-line bg-paper p-4">
          {ride.driver_rating && !rateSaved ? (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-dense font-semibold text-ink">{L("ratedLabel")}</span>
              <span className="inline-flex items-center gap-1 text-dense font-semibold text-ochre" style={{ color: "#D97706" }}>
                {"★".repeat(ride.driver_rating)} ({formatDisplayNumber(ride.driver_rating, locale)}/5)
              </span>
              {ride.driver_feedback && <p className="m-0 w-full text-caption text-ink-muted">{ride.driver_feedback}</p>}
            </div>
          ) : (
            <form onSubmit={submitRating} className="flex flex-col gap-3">
              <div>
                <h4 className="m-0 text-dense font-semibold text-ink">{L("rateTitle")}</h4>
                <p className="m-0 text-caption text-ink-muted">{L("rateSubtitle")}</p>
              </div>
              <div role="radiogroup" aria-label={L("rateTitle")} className="flex items-center gap-1">
                {[1, 2, 3, 4, 5].map((star) => {
                  const lit = star <= displayStars;
                  return (
                    <button
                      key={star}
                      type="button"
                      role="radio"
                      aria-checked={rating === star}
                      aria-label={`${star} / 5`}
                      onClick={() => setRating(star)}
                      onMouseEnter={() => setHoverRating(star)}
                      onMouseLeave={() => setHoverRating(0)}
                      className="appearance-none border-0 bg-transparent p-1 text-[24px] leading-none"
                    >
                      <span className={lit ? "text-ochre" : "text-line-strong"} style={lit ? { color: "#D97706" } : undefined}>
                        ★
                      </span>
                    </button>
                  );
                })}
              </div>
              <input
                type="text"
                maxLength={500}
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                placeholder={isBn ? "ড্রাইভারের ব্যবহার ও সময়ানুবর্তিতা সম্পর্কে লিখুন (ঐচ্ছিক)..." : "Share feedback on punctuality & safety (optional)..."}
                className="min-h-10 w-full rounded-control border border-line-strong bg-surface px-3 text-dense text-ink focus:border-indigo focus:outline-none"
              />
              {rateSaved && <p className="m-0 text-caption font-semibold text-positive">{L("rateSaved")}</p>}
              <div>
                <Button type="submit" variant="primary" size="sm" disabled={rating < 1 || rateMut.isPending}>
                  {L("rateSubmit")}
                </Button>
              </div>
            </form>
          )}
        </div>
      )}

      {confirmCancel && (
        <ConfirmDialog
          title={L("cancelConfirmTitle")}
          description={L("cancelConfirmBody")}
          cancelLabel={L("keepRide")}
          confirmLabel={L("cancelRide")}
          onCancel={() => setConfirmCancel(false)}
          onConfirm={() => {
            setConfirmCancel(false);
            void runAction("cancel", "Cancelled by patient");
          }}
        />
      )}
    </article>
  );
}
