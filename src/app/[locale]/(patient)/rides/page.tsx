"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CalendarDays, Car, Plus } from "lucide-react";
import { usePageLocale } from "../../../usePageLocale";
import { formatDhakaDateTime, t } from "../../../../i18n/format";
import { useAppointments, useRides } from "../../../../api/queries/hooks";
import type { Appointment } from "../../../../api/queries/types";
import { APPOINTMENT_IN_PROGRESS } from "../../../../features/patient/display";
import { RideTrackerCard } from "../../../../components/rides/RideTrackerCard";
import { ScheduleRideModal } from "../../../../components/rides/ScheduleRideModal";
import { Button } from "../../../../components/ui/button";
import { EmptyState, ErrorState, Skeleton } from "../../../../components/ui/states";
import { PageHeader } from "../../../../components/ui/surfaces";

function PatientRidesContent() {
  const locale = usePageLocale(undefined, "bn");
  const isBn = locale === "bn";
  const L = (k: string) => t(locale, `rides.${k}`);
  const searchParams = useSearchParams();

  const ridesQuery = useRides();
  const apptsQuery = useAppointments({ limit: "50" });

  const [modalOpen, setModalOpen] = useState(false);
  const [selectedAppt, setSelectedAppt] = useState<Appointment | null>(null);
  const [handledQueryOpen, setHandledQueryOpen] = useState(false);

  const rides = ridesQuery.data ?? [];
  const appointments = apptsQuery.data?.results ?? [];

  const activeRides = useMemo(
    () => rides.filter((r) => !["COMPLETED", "CANCELLED"].includes(r.state)),
    [rides],
  );
  const pastRides = useMemo(
    () => rides.filter((r) => ["COMPLETED", "CANCELLED"].includes(r.state)),
    [rides],
  );

  // Upcoming appointments that don't yet have an active ride
  const upcomingWithoutRide = useMemo(() => {
    const activeApptIds = new Set(activeRides.map((r) => r.appointment_id).filter(Boolean));
    return appointments.filter(
      (a) =>
        (APPOINTMENT_IN_PROGRESS as readonly string[]).includes(a.state) &&
        !activeApptIds.has(a.id),
    );
  }, [appointments, activeRides]);

  // Support deep linking from Musa'id AI or Appointment cards: /rides?book=1&appointment=<uuid>
  useEffect(() => {
    if (handledQueryOpen) return;
    const bookFlag = searchParams?.get("book");
    const apptParam = searchParams?.get("appointment");
    if (!bookFlag && !apptParam) return;
    if (apptParam && apptsQuery.isLoading) return;
    const found = apptParam ? appointments.find((a) => a.id === apptParam) ?? null : null;
    setSelectedAppt(found);
    setModalOpen(true);
    setHandledQueryOpen(true);
  }, [searchParams, appointments, apptsQuery.isLoading, handledQueryOpen]);

  function openStandaloneModal() {
    setSelectedAppt(null);
    setModalOpen(true);
  }

  function openAppointmentModal(appt: Appointment) {
    setSelectedAppt(appt);
    setModalOpen(true);
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        serif
        title={L("title")}
        context={L("subtitle")}
        actions={
          <Button type="button" variant="primary" onClick={openStandaloneModal} className="gap-2">
            <Plus aria-hidden className="size-4" />
            {L("scheduleCta")}
          </Button>
        }
      />

      {/* Quick 1-click booking strip for upcoming doctor appointments without a ride */}
      {upcomingWithoutRide.length > 0 && (
        <section className="flex flex-col gap-3 rounded-tile border border-indigo/25 bg-indigo-wash/45 p-4 sm:p-5">
          <div className="flex items-center gap-2">
            <CalendarDays aria-hidden className="size-5 text-indigo" />
            <h2 className="m-0 text-subheading font-semibold text-ink">{L("scheduleForVisit")}</h2>
          </div>
          <p className="m-0 text-dense text-ink-muted">{L("scheduleForVisitDesc")}</p>
          <div className="grid gap-3 sm:grid-cols-2">
            {upcomingWithoutRide.slice(0, 4).map((a) => (
              <div
                key={a.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-panel border border-line bg-surface p-3.5 shadow-raised"
              >
                <div className="min-w-0">
                  <p className="m-0 truncate text-dense font-semibold text-ink">{a.facility_name}</p>
                  <p className="m-0 text-caption text-ink-muted">
                    {a.practitioner_name} · {formatDhakaDateTime(a.slot.start, locale)}
                  </p>
                </div>
                <Button type="button" variant="primary" size="sm" onClick={() => openAppointmentModal(a)} className="gap-1.5">
                  <Car aria-hidden className="size-4" />
                  {isBn ? "রাইড বুক করুন" : "Book ride"}
                </Button>
              </div>
            ))}
          </div>
        </section>
      )}

      {ridesQuery.isLoading && <Skeleton label={L("loading")} className="h-44" />}
      {ridesQuery.isError && (
        <ErrorState message={L("error")} locale={locale} onRetry={() => ridesQuery.refetch()} />
      )}

      {!ridesQuery.isLoading && !ridesQuery.isError && (
        <>
          <section className="flex flex-col gap-3">
            <h2 className="m-0 text-heading font-semibold text-ink">{L("activeHeading")}</h2>
            {activeRides.length === 0 ? (
              <EmptyState message={L("emptyActive")} />
            ) : (
              <div className="flex flex-col gap-4">
                {activeRides.map((ride) => (
                  <RideTrackerCard key={ride.id} ride={ride} locale={locale} />
                ))}
              </div>
            )}
          </section>

          <section className="flex flex-col gap-3">
            <h2 className="m-0 text-heading font-semibold text-ink">{L("pastHeading")}</h2>
            {pastRides.length === 0 ? (
              <EmptyState message={L("emptyPast")} />
            ) : (
              <div className="flex flex-col gap-4">
                {pastRides.map((ride) => (
                  <RideTrackerCard key={ride.id} ride={ride} locale={locale} />
                ))}
              </div>
            )}
          </section>
        </>
      )}

      <ScheduleRideModal
        open={modalOpen}
        onOpenChange={setModalOpen}
        locale={locale}
        appointment={selectedAppt}
      />
    </div>
  );
}

export default function PatientRidesPage() {
  return (
    <Suspense fallback={<Skeleton label="Loading rides" className="h-44" />}>
      <PatientRidesContent />
    </Suspense>
  );
}
