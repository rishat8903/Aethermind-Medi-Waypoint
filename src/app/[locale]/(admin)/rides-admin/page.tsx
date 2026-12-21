"use client";

import React, { useMemo, useState } from "react";
import {
  Ambulance,
  BadgeCheck,
  Car,
  CarFront,
  Clock,
  MapPin,
  Navigation,
  Phone,
  Star,
  Users,
} from "lucide-react";
import { usePageLocale } from "../../../usePageLocale";
import { formatDhakaDateTime, formatDisplayNumber, t } from "../../../../i18n/format";
import { fill } from "../../../../features/patient/display";
import { ApiError } from "../../../../api/client";
import {
  useAdminRideDrivers,
  useAdminRidesOverview,
  useRideAction,
  useToggleRideDriver,
} from "../../../../api/queries/hooks";
import type { RideBookingItem, RideVehicleType } from "../../../../api/queries/types";
import { cn } from "../../../../lib/cn";
import { Button } from "../../../../components/ui/button";
import { Alert, EmptyState, ErrorState, Skeleton } from "../../../../components/ui/states";
import { PageHeader } from "../../../../components/ui/surfaces";
import { useToast } from "../../../../components/Toast/Toast";

function VehicleIcon({ type }: { type: RideVehicleType }) {
  if (type === "ambulance") return <Ambulance aria-hidden className="size-4" />;
  if (type === "microbus") return <Users aria-hidden className="size-4" />;
  if (type === "car") return <CarFront aria-hidden className="size-4" />;
  return <Car aria-hidden className="size-4" />;
}

const DISPATCH_BUTTON_LABELS: Record<string, { en: string; bn: string }> = {
  assign_driver: { en: "Assign driver", bn: "ড্রাইভার যুক্ত করুন" },
  en_route: { en: "Mark en route", bn: "রওনা হয়েছে" },
  arrived: { en: "Arrived at pickup", bn: "পিকআপে পৌঁছেছে" },
  start_trip: { en: "Start trip to clinic", bn: "যাত্রা শুরু" },
  complete: { en: "Mark arrived at hospital", bn: "হাসপাতালে পৌঁছেছে" },
};

export default function AdminRidesDispatchPage() {
  const locale = usePageLocale(undefined, "en");
  const isBn = locale === "bn";
  const L = (k: string) => t(locale, `rides.${k}`);
  const LA = (k: string) => t(locale, `rides.admin.${k}`);
  const toast = useToast();

  const overview = useAdminRidesOverview();
  const driversQuery = useAdminRideDrivers();
  const rideAction = useRideAction();
  const toggleDriver = useToggleRideDriver();

  const [tab, setTab] = useState<"dispatch" | "drivers">("dispatch");
  const [filter, setFilter] = useState<"all" | "active" | "completed" | "cancelled">("all");
  const [notice, setNotice] = useState<string | null>(null);

  const rides = overview.data?.results ?? [];
  const stats = overview.data?.stats;
  const drivers = driversQuery.data ?? [];

  const filteredRides = useMemo(() => {
    if (filter === "active") return rides.filter((r) => !["COMPLETED", "CANCELLED"].includes(r.state));
    if (filter === "completed") return rides.filter((r) => r.state === "COMPLETED");
    if (filter === "cancelled") return rides.filter((r) => r.state === "CANCELLED");
    return rides;
  }, [rides, filter]);

  async function handleDispatchAction(ride: RideBookingItem, action: string) {
    setNotice(null);
    try {
      await rideAction.mutateAsync({ id: ride.id, action, version: ride.version });
      toast({ message: isBn ? "রাইডের অবস্থা হালনাগাদ হয়েছে।" : "Ride dispatch state updated." });
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : t(locale, "error.generic"));
    }
  }

  async function handleDriverToggle(driverId: string, nextActive: boolean) {
    setNotice(null);
    try {
      await toggleDriver.mutateAsync({ id: driverId, active: nextActive });
      toast({
        message: nextActive
          ? isBn
            ? "ড্রাইভার অনলাইন করা হয়েছে।"
            : "Driver marked online."
          : isBn
            ? "ড্রাইভার অফলাইন করা হয়েছে।"
            : "Driver marked offline.",
      });
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : t(locale, "error.generic"));
    }
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 text-ink">
      <PageHeader title={LA("title")} context={LA("subtitle")} />

      {/* KPI Stat Strip */}
      {stats && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-tile border border-line bg-surface p-4 shadow-raised">
            <p className="m-0 text-caption font-medium text-ink-muted">{LA("statActive")}</p>
            <p className="m-0 mt-1 text-title font-semibold text-indigo">
              {formatDisplayNumber(stats.active, locale)}
            </p>
          </div>
          <div className="rounded-tile border border-line bg-surface p-4 shadow-raised">
            <p className="m-0 text-caption font-medium text-ink-muted">{LA("statInTransit")}</p>
            <p className="m-0 mt-1 text-title font-semibold text-ochre">
              {formatDisplayNumber(stats.in_transit, locale)}
            </p>
          </div>
          <div className="rounded-tile border border-line bg-surface p-4 shadow-raised">
            <p className="m-0 text-caption font-medium text-ink-muted">{LA("statCompletedToday")}</p>
            <p className="m-0 mt-1 text-title font-semibold text-positive">
              {formatDisplayNumber(stats.completed_today, locale)}
            </p>
          </div>
          <div className="rounded-tile border border-line bg-surface p-4 shadow-raised">
            <p className="m-0 text-caption font-medium text-ink-muted">{LA("statDriversOnline")}</p>
            <p className="m-0 mt-1 text-title font-semibold text-ink">
              {formatDisplayNumber(stats.drivers_online, locale)} / {formatDisplayNumber(stats.total_drivers, locale)}
            </p>
          </div>
        </div>
      )}

      {/* Primary View Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab("dispatch")}
            className={cn(
              "min-h-10 rounded-pill px-4 text-dense font-semibold transition-colors",
              tab === "dispatch" ? "bg-indigo text-primary-foreground" : "bg-sunken text-ink hover:bg-indigo-wash",
            )}
          >
            {LA("tabDispatch")} ({formatDisplayNumber(rides.length, locale)})
          </button>
          <button
            type="button"
            onClick={() => setTab("drivers")}
            className={cn(
              "min-h-10 rounded-pill px-4 text-dense font-semibold transition-colors",
              tab === "drivers" ? "bg-indigo text-primary-foreground" : "bg-sunken text-ink hover:bg-indigo-wash",
            )}
          >
            {LA("tabDrivers")} ({formatDisplayNumber(drivers.length, locale)})
          </button>
        </div>

        {tab === "dispatch" && (
          <div className="flex flex-wrap gap-1.5">
            {(["all", "active", "completed", "cancelled"] as const).map((f) => {
              const labelKey =
                f === "all"
                  ? "filterAll"
                  : f === "active"
                    ? "filterActive"
                    : f === "completed"
                      ? "filterCompleted"
                      : "filterCancelled";
              return (
                <button
                  key={f}
                  type="button"
                  onClick={() => setFilter(f)}
                  className={cn(
                    "min-h-9 rounded-pill border px-3 text-caption font-medium transition-colors",
                    filter === f
                      ? "border-indigo bg-indigo-wash text-indigo font-semibold"
                      : "border-line bg-surface text-ink-muted hover:bg-sunken",
                  )}
                >
                  {LA(labelKey)}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {notice && <Alert tone="attention" title={notice} />}

      {tab === "dispatch" ? (
        overview.isLoading ? (
          <Skeleton label={L("loading")} className="h-44" />
        ) : overview.isError ? (
          <ErrorState message={L("error")} locale={locale} onRetry={() => overview.refetch()} />
        ) : filteredRides.length === 0 ? (
          <EmptyState message={LA("emptyRides")} />
        ) : (
          <div className="flex flex-col gap-3">
            {filteredRides.map((ride) => {
              const nextAction = ride.next_demo_action;
              const nextBtn = nextAction ? DISPATCH_BUTTON_LABELS[nextAction] : null;
              const tone =
                ride.state === "COMPLETED"
                  ? "bg-positive-wash text-positive"
                  : ride.state === "CANCELLED"
                    ? "bg-signal-wash text-signal"
                    : "bg-indigo-wash text-indigo";

              return (
                <article
                  key={ride.id}
                  className="flex flex-col gap-3 rounded-tile border border-line bg-surface p-4 shadow-raised"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-subheading font-semibold text-ink">{ride.patient_name}</span>
                        <span className={cn("inline-flex items-center gap-1 rounded-pill px-2.5 py-0.5 text-caption font-semibold", tone)}>
                          <Navigation aria-hidden className="size-3" />
                          {L(`states.${ride.state}`)}
                        </span>
                        <span className="inline-flex items-center gap-1 rounded-pill bg-sunken px-2.5 py-0.5 text-caption font-medium text-ink">
                          <VehicleIcon type={ride.vehicle_type} />
                          {L(`vehicles.${ride.vehicle_type}`)}
                        </span>
                      </div>
                      <p className="m-0 flex flex-wrap items-center gap-x-3 gap-y-1 text-dense text-ink-muted">
                        <span className="inline-flex items-center gap-1">
                          <MapPin aria-hidden className="size-3.5 text-indigo" />
                          {ride.pickup_address}
                        </span>
                        <span>→</span>
                        <strong className="text-ink">
                          {isBn && ride.facility_name_bn ? ride.facility_name_bn : ride.facility_name}
                        </strong>
                      </p>
                      <p className="m-0 flex flex-wrap items-center gap-x-3 gap-y-1 text-caption text-ink-muted">
                        <span className="inline-flex items-center gap-1">
                          <Clock aria-hidden className="size-3.5" />
                          {formatDhakaDateTime(ride.scheduled_pickup_at, locale)}
                        </span>
                        {ride.pickup_phone && (
                          <span className="inline-flex items-center gap-1">
                            <Phone aria-hidden className="size-3.5" />
                            {ride.pickup_phone}
                          </span>
                        )}
                        <span>PIN: <strong className="font-mono text-ink">{ride.pickup_pin}</strong></span>
                        <span>৳{formatDisplayNumber(ride.estimated_fare_bdt, locale)}</span>
                      </p>
                    </div>

                    {ride.driver && (
                      <div className="rounded-panel border border-line bg-paper px-3 py-2 text-caption">
                        <p className="m-0 font-semibold text-ink">
                          {isBn && ride.driver.name_bn ? ride.driver.name_bn : ride.driver.name}
                        </p>
                        <p className="m-0 text-ink-muted">
                          {ride.driver.vehicle_plate} · ★ {ride.driver.rating_avg}
                        </p>
                      </div>
                    )}
                  </div>

                  {(nextBtn || ride.allowed_actions.includes("cancel")) && (
                    <div className="flex flex-wrap items-center gap-2 border-t border-line pt-3">
                      {nextAction && nextBtn && (
                        <Button
                          type="button"
                          variant="primary"
                          size="sm"
                          disabled={rideAction.isPending}
                          onClick={() => void handleDispatchAction(ride, nextAction)}
                        >
                          {isBn ? nextBtn.bn : nextBtn.en}
                        </Button>
                      )}
                      {ride.allowed_actions.includes("cancel") && (
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          disabled={rideAction.isPending}
                          onClick={() => void handleDispatchAction(ride, "cancel")}
                          className="text-signal"
                        >
                          {L("cancelRide")}
                        </Button>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )
      ) : driversQuery.isLoading ? (
        <Skeleton label={L("loading")} className="h-44" />
      ) : driversQuery.isError ? (
        <ErrorState message={L("error")} locale={locale} onRetry={() => driversQuery.refetch()} />
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {drivers.map((drv) => (
            <div
              key={drv.id}
              className="flex flex-col justify-between gap-3 rounded-tile border border-line bg-surface p-4 shadow-raised"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-subheading font-semibold text-ink">
                    {isBn && drv.name_bn ? drv.name_bn : drv.name}
                  </span>
                  {drv.verified && (
                    <span className="inline-flex items-center gap-1 rounded-pill bg-positive-wash px-2 py-0.5 text-[11px] font-semibold text-positive">
                      <BadgeCheck aria-hidden className="size-3.5" />
                      {L("driverVerified")}
                    </span>
                  )}
                </div>
                <p className="m-0 flex flex-wrap items-center gap-2 text-dense text-ink-muted">
                  <span className="inline-flex items-center gap-1 font-medium text-ink">
                    <VehicleIcon type={drv.vehicle_type} />
                    {drv.vehicle_model}
                  </span>
                  <span>· {drv.vehicle_plate}</span>
                </p>
                <p className="m-0 text-caption text-ink-muted">
                  {drv.area ? (isBn ? drv.area.label_bn : drv.area.label_en) : "Bangladesh"} · {drv.phone}
                </p>
                <div className="flex flex-wrap items-center gap-2 pt-1 text-caption">
                  <span className="inline-flex items-center gap-1 font-semibold text-ink">
                    <Star aria-hidden className="size-3.5 text-ochre" style={{ color: "#D97706", fill: "#D97706" }} />
                    {drv.rating_avg}
                  </span>
                  <span className="text-ink-muted">
                    {fill(LA("tripsCount"), { n: formatDisplayNumber(drv.trips_completed, locale) })}
                  </span>
                  {drv.wheelchair_accessible && (
                    <span className="rounded-pill bg-indigo-wash px-2 py-0.5 text-[11px] font-medium text-indigo">
                      {L("wheelchairBadge")}
                    </span>
                  )}
                  {drv.oxygen_equipped && (
                    <span className="rounded-pill bg-signal-wash px-2 py-0.5 text-[11px] font-medium text-signal">
                      {L("oxygenBadge")}
                    </span>
                  )}
                </div>
              </div>

              <div className="flex items-center justify-between gap-2 border-t border-line pt-3">
                <span
                  className={cn(
                    "rounded-pill px-2.5 py-1 text-caption font-semibold",
                    drv.active ? "bg-positive-wash text-positive" : "bg-sunken text-ink-muted",
                  )}
                >
                  {drv.active ? LA("driverOnline") : LA("driverOffline")}
                </span>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  disabled={toggleDriver.isPending}
                  onClick={() => void handleDriverToggle(drv.id, !drv.active)}
                >
                  {drv.active ? LA("setOffline") : LA("setOnline")}
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
