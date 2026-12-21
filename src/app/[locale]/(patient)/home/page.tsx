"use client";

import React from "react";
import Link from "next/link";
import { Car, Mic } from "lucide-react";
import { usePageLocale } from "../../../usePageLocale";
import { t, formatDhakaDateTime, formatDisplayNumber } from "../../../../i18n/format";
import { useAppointments, useChart, useConsents, useRides, useTriageSessions } from "../../../../api/queries/hooks";
import { useMe } from "../../../../auth/me";
import { pickNextStep } from "../../../../features/patient/nextStep";
import { APPOINTMENT_IN_PROGRESS, fill } from "../../../../features/patient/display";
import { HandoverTracker } from "../../../../components/HandoverTracker/HandoverTracker";
import { GuideTourButton } from "../../../../components/GuideTour/GuideTourButton";
import { PATIENT_DASHBOARD_TOUR } from "../../../../components/GuideTour/tours";
import { buttonVariants } from "../../../../components/ui/button";
import { ErrorState, Skeleton } from "../../../../components/ui/states";
import { Tile } from "../../../../components/ui/surfaces";
import { WellnessCheckInCard } from "../../../../features/patient/WellnessCheckInCard";

export default function PatientHomePage() {
  const locale = usePageLocale(undefined, "bn");
  const { me } = useMe();
  const appts = useAppointments({ limit: "100" });
  const consents = useConsents();
  const rides = useRides();
  const openTriage = useTriageSessions({ state: "ACTIVE,PAUSED,SUMMARY_PENDING_REVIEW", limit: "5" });
  const chart = useChart(me?.patient_id ?? "", Boolean(me?.patient_id));
  const L = (k: string) => t(locale, `home.${k}`);
  const base = `/${locale}`;
  const activeRidesCount = (rides.data ?? []).filter((r) => !["COMPLETED", "CANCELLED"].includes(r.state)).length;

  const loading = appts.isLoading || consents.isLoading;
  const failed = appts.isError || consents.isError;
  const appointments = appts.data?.results ?? [];
  const triageSessions = openTriage.data?.results ?? [];
  const next = appts.data && consents.data ? pickNextStep(appointments, consents.data, triageSessions) : null;
  const showStart = !!next && next.kind === "none";

  const start = (
    <div className={showStart ? "flex flex-col gap-3 sm:flex-row sm:items-center" : "flex flex-col items-start gap-3"}>
      <Link
        href={`${base}/triage?mode=voice`}
        className={buttonVariants({
          variant: showStart ? "on-brand" : "primary",
          size: "lg",
          className: showStart ? "w-full whitespace-nowrap sm:w-auto" : "w-full whitespace-nowrap",
        })}
      >
        <Mic aria-hidden className="size-5 shrink-0" />
        {t(locale, "patient.startTalking")}
      </Link>
      <Link href={`${base}/triage?mode=text`} className={showStart ? "text-body text-brand-foreground underline underline-offset-2" : "px-1 text-body text-indigo underline underline-offset-2"}>
        {t(locale, "patient.typeInstead")}
      </Link>
    </div>
  );

  let main: React.ReactNode;
  if (loading) {
    main = <Skeleton label={L("loading")} className="h-40" />;
  } else if (failed) {

    main = (
      <div className="rounded-panel bg-surface p-4 text-ink">
        <ErrorState message={t(locale, "appointments.error")} locale={locale} variant="inline" onRetry={() => { appts.refetch(); consents.refetch(); }} />
      </div>
    );
  } else if (next && next.kind === "consent") {
    const who = next.request.recipient_practitioner_name || next.request.recipient_facility_name;
    main = (
      <>
        <p className="m-0 font-serif text-title">{fill(L("consent.line"), { name: who })}</p>
        <Link href={`${base}/consents/${next.request.id}`} className={buttonVariants({ variant: "on-brand", size: "lg", className: "w-full sm:w-fit" })}>{L("consent.button")}</Link>
      </>
    );
  } else if (next && next.kind === "triage") {
    const href =
      next.session.state === "SUMMARY_PENDING_REVIEW"
        ? `${base}/triage/summary/${next.session.id}`
        : `${base}/triage/session/${next.session.id}`;
    main = (
      <>
        <p className="m-0 font-serif text-title">{L("triage.line")}</p>
        <Link href={href} className={buttonVariants({ variant: "on-brand", size: "lg", className: "w-full sm:w-fit" })}>{L("triage.button")}</Link>
      </>
    );
  } else if (next && next.kind !== "none") {
    const a = next.appointment;
    const key = next.kind;
    const line =
      key === "confirmed"
        ? fill(L("confirmed.line"), { when: formatDhakaDateTime(a.slot.start, locale), facility: a.facility_name })
        : key === "alternate"
          ? L("alternate.line")
          : fill(L("requested.line"), { name: a.practitioner_name });
    main = (
      <>
        <p className="m-0 font-serif text-title">{line}</p>
        <div className="rounded-panel bg-surface p-4 text-ink">
          <HandoverTracker entity="appointment" currentState={a.state} objectId={a.id} locale={locale} holderName={a.practitioner_name} variant="clinical" />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Link href={`${base}/appointments/${a.id}`} className={buttonVariants({ variant: "on-brand", size: "lg", className: "w-full sm:w-fit" })}>{L(`${key}.button`)}</Link>
          <Link
            href={a.active_ride ? `${base}/rides` : `${base}/rides?book=1&appointment=${a.id}`}
            className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-pill border border-surface/35 bg-surface/10 px-5 text-dense font-semibold text-brand-foreground no-underline transition-colors hover:bg-surface/20 sm:w-fit"
          >
            <Car aria-hidden className="size-4 shrink-0" />
            {a.active_ride
              ? t(locale, `rides.states.${a.active_ride.state}`)
              : t(locale, "rides.scheduleForVisit")}
          </Link>
        </div>
      </>
    );
  } else {
    main = (
      <>
        <p className="m-0 font-serif text-title">{t(locale, "patient.homeTitle")}</p>
        {start}
      </>
    );
  }

  const inProgress = appointments.filter((a) => (APPOINTMENT_IN_PROGRESS as readonly string[]).includes(a.state)).length;
  const waiting = consents.data?.pending_requests.filter((r) => r.state === "PENDING").length ?? 0;
  const active = consents.data?.consents.filter((c) => c.state === "ACTIVE").length ?? 0;
  const reportCount = chart.data?.documents?.length ?? 0;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center justify-between gap-3">
        <h1 className="sr-only">{L("title")}</h1>
        <span className="text-dense font-medium text-ink-muted">
          {me?.display_name ? `${locale === "bn" ? "স্বাগতম" : "Welcome"}, ${me.display_name}` : L("title")}
        </span>
        <GuideTourButton steps={PATIENT_DASHBOARD_TOUR} label={locale === "bn" ? "গাইড ট্যুর" : "Guide Tour"} />
      </div>
      <div className="grid gap-5 lg:grid-cols-12">
        <Tile
          data-tour="patient-next-step"
          tone="brand"
          className={showStart ? "p-7 sm:p-9 lg:col-span-12" : "p-7 sm:p-8 lg:col-span-8"}
        >
          <section aria-label={L("nextStep")} className="flex flex-col gap-5">{main}</section>
        </Tile>
        {!showStart && (
          <Tile
            data-tour="patient-describe"
            className="flex flex-col justify-between gap-5 border-0 bg-sunken p-7 lg:col-span-4"
          >
            <div className="flex flex-col gap-2">
              <h2 className="m-0 text-heading font-semibold">{L("describe")}</h2>
              <p className="m-0 text-dense leading-relaxed text-ink-muted">{t(locale, "triage.pageContext")}</p>
            </div>
            {start}
          </Tile>
        )}
        <Tile data-tour="patient-card-appointments" href={`${base}/appointments`} className="border-0 bg-sunken p-6 lg:col-span-3">
          <h2 className="m-0 text-subheading font-semibold">{t(locale, "nav.appointments")}</h2>
          <p className="m-0 mt-2 text-dense leading-relaxed text-ink-muted">{inProgress > 0 ? fill(L("appointmentsInProgress"), { n: formatDisplayNumber(inProgress, locale) }) : L("appointmentsEmpty")}</p>
        </Tile>
        <Tile data-tour="patient-card-rides" href={`${base}/rides`} className="border-0 bg-sunken p-6 lg:col-span-3">
          <h2 className="m-0 flex items-center gap-2 text-subheading font-semibold">
            <Car aria-hidden className="size-4 text-indigo" />
            {t(locale, "rides.homeTileTitle")}
          </h2>
          <p className="m-0 mt-2 text-dense leading-relaxed text-ink-muted">
            {activeRidesCount > 0
              ? fill(t(locale, "rides.homeTileActive"), { n: formatDisplayNumber(activeRidesCount, locale) })
              : t(locale, "rides.homeTileEmpty")}
          </p>
        </Tile>
        <Tile data-tour="patient-card-reports" href={`${base}/reports`} className="border-0 bg-sunken p-6 lg:col-span-3">
          <h2 className="m-0 text-subheading font-semibold">{t(locale, "nav.reports")}</h2>
          <p className="m-0 mt-2 text-dense leading-relaxed text-ink-muted">
            {reportCount > 0 ? fill(L("reportsCount"), { n: formatDisplayNumber(reportCount, locale) }) : L("reportsEmpty")}
          </p>
        </Tile>
        <Tile data-tour="patient-card-consents" href={`${base}/consents`} className="border-0 bg-sunken p-6 lg:col-span-3">
          <h2 className="m-0 text-subheading font-semibold">{t(locale, "nav.consents")}</h2>
          <p className="m-0 mt-2 text-dense leading-relaxed text-ink-muted">
            {waiting > 0 ? fill(L("consentsWaiting"), { n: formatDisplayNumber(waiting, locale) }) : active > 0 ? fill(L("consentsActive"), { n: formatDisplayNumber(active, locale) }) : L("consentsEmpty")}
          </p>
        </Tile>
        <WellnessCheckInCard locale={locale} />
      </div>
      <p className="m-0 text-dense text-ink-muted">{t(locale, "patient.automatedGuideNotice")}</p>
    </div>
  );
}
