"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Car, Navigation } from "lucide-react";
import { usePageLocale } from "../../../../usePageLocale";
import { ApiError } from "../../../../../api/client";
import { useApi } from "../../../../../api/queries/provider";
import { t, formatDhakaDateTime } from "../../../../../i18n/format";
import { useAppointment, useRides, useTransition } from "../../../../../api/queries/hooks";
import { APPOINTMENT_IN_PROGRESS, fill } from "../../../../../features/patient/display";
import { ActionBar, type ActionPayload } from "../../../../../components/ActionBar/ActionBar";
import { HandoverTracker } from "../../../../../components/HandoverTracker/HandoverTracker";
import { Column, QueryBoundary } from "../../../../../components/QueryBoundary";
import { DoctorReviewForm } from "../../../../../components/reputation/DoctorReviewForm";
import { RideTrackerCard } from "../../../../../components/rides/RideTrackerCard";
import { ScheduleRideModal } from "../../../../../components/rides/ScheduleRideModal";
import { SyncBadge } from "../../../../../components/SyncBadge/SyncBadge";
import { useToast } from "../../../../../components/Toast/Toast";
import { Button } from "../../../../../components/ui/button";
import { Alert } from "../../../../../components/ui/states";
import { DescriptionList } from "../../../../../components/ui/surfaces";

const ConfirmDialog = dynamic(() => import("../../../../../components/ConfirmDialog").then((m) => m.ConfirmDialog), { ssr: false });

export default function AppointmentDetailPage() {
  const locale = usePageLocale(undefined, "bn");
  const id = String(useParams<{ id: string }>()?.id ?? "");
  const api = useApi();
  const query = useAppointment(id);
  const ridesQuery = useRides({ appointment: id }, Boolean(id));
  const transition = useTransition("appointments");
  const toast = useToast();
  const [confirmCancel, setConfirmCancel] = useState<ActionPayload | null>(null);
  const [rideModalOpen, setRideModalOpen] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [existingReview, setExistingReview] = useState<{ id: string; rating: number; comment: string } | null>(null);
  const L = (k: string) => t(locale, `appointments.${k}`);
  const linkedRides = ridesQuery.data ?? [];
  const activeRide = linkedRides.find((r) => !["COMPLETED", "CANCELLED"].includes(r.state)) ?? null;
  const completedRide = !activeRide ? linkedRides.find((r) => r.state === "COMPLETED") ?? null : null;

  useEffect(() => {
    if (query.data?.state !== "COMPLETED") return;
    let active = true;
    api
      .get<{ results: Array<{ id: string; appointment_id: string; rating: number; comment: string }> }>("/reputation/reviews/mine")
      .then(({ data }) => {
        if (!active) return;
        const found = (data.results ?? []).find((r) => r.appointment_id === query.data?.id);
        if (found) setExistingReview({ id: found.id, rating: found.rating, comment: found.comment });
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [api, query.data?.id, query.data?.state]);

  async function run(action: string, payload: ActionPayload) {
    const a = query.data;
    if (!a) return;
    setNotice(null);
    try {
      const { pending } = await transition.mutateAsync({
        id: a.id,
        action,
        version: a.version,
        idempotencyKey: payload.idempotencyKey,
        body: { ...(payload.reason ? { reason: payload.reason } : {}), ...(payload.alternateSlotId ? { alternate_slot_id: payload.alternateSlotId } : {}) },
      });

      if (!pending) toast({ message: t(locale, `toast.appointment.${action}`) });
    } catch (e) {
      const api = e instanceof ApiError ? e : null;

      if (api && (api.status === 412 || api.status === 423)) await query.refetch();
      setNotice(t(locale, api?.i18nKey ?? "error.generic"));
    }
  }

  return (
    <Column>
      <Link href={`/${locale}/appointments`} className="text-dense text-indigo underline underline-offset-2">{L("back")}</Link>
      <QueryBoundary query={query} locale={locale} loadingLabel={L("loading")} errorMessage={L("error")} notFoundMessage={L("notFound")}>
        {(a) => (
          <>
            <HandoverTracker entity="appointment" currentState={a.state} objectId={a.id} locale={locale} holderName={a.practitioner_name} />
            {(a.fhir_sync_status === "PENDING" || a.pending_action) && (
              <SyncBadge fhirSyncStatus={a.fhir_sync_status as "PENDING"} pendingAction={a.pending_action ?? null} locale={locale} />
            )}
            {notice && <Alert tone="attention" title={notice} />}
            <DescriptionList
              items={[
                { label: t(locale, "holderName.practitioner"), value: a.practitioner_name },
                { label: t(locale, "common.facility"), value: a.facility_name },
                { label: L("when"), value: formatDhakaDateTime(a.slot.start, locale) },
              ]}
            />

            {a.expires_at && <p className="m-0 text-dense text-ink-muted">{fill(L("expires"), { date: formatDhakaDateTime(a.expires_at, locale) })}</p>}
            <ActionBar
              entity="appointment"
              allowedActions={a.allowed_actions}
              isPending={transition.isPending}
              locale={locale}
              onAction={(action, payload) => (action === "cancel" ? setConfirmCancel(payload) : run(action, payload))}
            />
            {activeRide ? (
              <section aria-label={t(locale, "rides.title")} className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="m-0 flex items-center gap-2 text-subheading font-semibold text-ink">
                    <Navigation aria-hidden className="size-4 text-indigo" />
                    {t(locale, "rides.title")}
                  </h2>
                  <Link href={`/${locale}/rides`} className="text-caption font-semibold text-indigo underline underline-offset-2">
                    {t(locale, "nav.rides")}
                  </Link>
                </div>
                <RideTrackerCard ride={activeRide} locale={locale} />
              </section>
            ) : (APPOINTMENT_IN_PROGRESS as readonly string[]).includes(a.state) ? (
              <section
                aria-label={t(locale, "rides.scheduleForVisit")}
                className="flex flex-wrap items-center justify-between gap-4 rounded-tile border border-indigo/30 bg-indigo-wash/50 p-5"
              >
                <div className="min-w-0 flex-1">
                  <h2 className="m-0 flex items-center gap-2 text-subheading font-semibold text-ink">
                    <Car aria-hidden className="size-5 text-indigo" />
                    {t(locale, "rides.scheduleForVisit")}
                  </h2>
                  <p className="m-0 mt-1 text-dense text-ink-muted">{t(locale, "rides.scheduleForVisitDesc")}</p>
                </div>
                <Button type="button" variant="primary" onClick={() => setRideModalOpen(true)} className="gap-2 shrink-0">
                  <Car aria-hidden className="size-4" />
                  {t(locale, "rides.scheduleCta")}
                </Button>
              </section>
            ) : completedRide ? (
              <RideTrackerCard ride={completedRide} locale={locale} />
            ) : null}
            <ScheduleRideModal
              open={rideModalOpen}
              onOpenChange={setRideModalOpen}
              locale={locale}
              appointment={a}
            />
            {a.state === "COMPLETED" && (
              <DoctorReviewForm
                appointmentId={a.id}
                doctorName={a.practitioner_name}
                locale={locale}
                existingReviewId={existingReview?.id}
                initialRating={existingReview?.rating ?? 0}
                initialComment={existingReview?.comment ?? ""}
                onSubmitted={(rev) => setExistingReview(rev)}
              />
            )}
            {a.triage_session_id && (
              <details className="text-dense">
                <summary className="cursor-pointer font-semibold">{L("summary")}</summary>
                <Link href={`/${locale}/triage/summary/${a.triage_session_id}`} className="text-indigo underline underline-offset-2">{L("summary")}</Link>
              </details>
            )}
            {confirmCancel && (
              <ConfirmDialog
                title={L("cancelTitle")}
                description={L("cancelBody")}
                cancelLabel={L("keep")}
                confirmLabel={t(locale, "action.appointment.cancel")}
                onCancel={() => setConfirmCancel(null)}
                onConfirm={() => { const p = confirmCancel; setConfirmCancel(null); run("cancel", p); }}
              />
            )}
          </>
        )}
      </QueryBoundary>
    </Column>
  );
}
