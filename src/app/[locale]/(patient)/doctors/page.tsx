"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ChevronDown, MapPin } from "lucide-react";
import { usePageLocale } from "../../../usePageLocale";
import { ApiError, createIntentIdempotencyKey } from "../../../../api/client";
import { t, formatDhakaDateTime, formatTimeAgo } from "../../../../i18n/format";
import { useFacilityDirectory, usePractitionerSlots, usePractitioners, useRequestAppointment, useSpecialties } from "../../../../api/queries/hooks";
import type { DirectoryFacilityEntry, DirectoryPractitioner } from "../../../../api/queries/types";
import { useMe } from "../../../../auth/me";
import { fill, pickName } from "../../../../features/patient/display";
import { AreaPicker } from "../../../../components/AreaPicker/AreaPicker";
import { Column } from "../../../../components/QueryBoundary";
import { DoctorPublicReviews } from "../../../../components/reputation/DoctorPublicReviews";
import { Button, buttonVariants } from "../../../../components/ui/button";
import { Alert, EmptyState, ErrorState, Skeleton } from "../../../../components/ui/states";
import { PageHeader } from "../../../../components/ui/surfaces";
import { cn } from "../../../../lib/cn";

interface SpecialtyOption {
  code: string;
  name_en: string;
  name_bn: string;
}

function formatCapacitySource(source: string, locale: "bn" | "en"): string {
  const key = `doctors.sources.${source.toLowerCase()}`;
  const label = t(locale, key);
  return label === key ? source : label;
}

function CapacityLine({ facility, locale }: { facility?: DirectoryFacilityEntry; locale: "bn" | "en" }) {
  const c = facility?.latest_capacity;
  if (!c) return null;

  return (
    <span className="block text-caption text-ink-muted">
      {fill(t(locale, "doctors.reported"), { ago: formatTimeAgo(c.reported_at, locale), source: formatCapacitySource(c.source, locale) })}
      {c.is_stale && ` ${t(locale, "doctors.stale")}`}
    </span>
  );
}

function DoctorRow({
  doctor,
  facilities,
  locale,
  triageSessionId,
  specialtyFilter,
}: {
  doctor: DirectoryPractitioner;
  facilities: Map<string, DirectoryFacilityEntry>;
  locale: "bn" | "en";
  triageSessionId?: string;
  specialtyFilter?: string;
}) {
  const L = (k: string) => t(locale, `doctors.${k}`);
  const { me } = useMe();
  const [open, setOpen] = useState(false);
  const [slotId, setSlotId] = useState<string | null>(null);
  const [sentId, setSentId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const facility = doctor.facilities[0];
  const slots = usePractitionerSlots(doctor.id, facility?.id, open);
  const request = useRequestAppointment();
  const specialty = doctor.specialties.map((s) => pickName(locale, s.name_en, s.name_bn)).join(", ");
  const panelId = `doctor-${doctor.id}`;

  async function send() {
    if (!slotId || request.isPending) return;
    setMessage(null);
    try {
      const appt = await request.mutateAsync({
        slotId,
        ...(triageSessionId ? { triageSessionId } : {}),
        idempotencyKey: createIntentIdempotencyKey(),
      });
      setSentId(appt.id);
    } catch (e) {
      if (e instanceof ApiError && e.code === "slot_unavailable") {
        setMessage(L("taken"));
        setSlotId(null);
        await slots.refetch();
      } else {
        setMessage(L("requestError"));
      }
    }
  }

  return (
    <li className="m-0 list-none rounded-[20px] border border-line/80 bg-surface transition-colors duration-[var(--motion-feedback-duration)] hover:border-indigo/30">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-16 w-full cursor-pointer items-center gap-3 bg-transparent px-5 py-4 text-start"
      >
        <span className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="flex flex-wrap items-center gap-2">
            <span className="text-body font-semibold text-ink">{pickName(locale, doctor.name, doctor.name_bn)}</span>
            {doctor.proximity && (
              <span
                className={cn(
                  "inline-flex items-center gap-1 rounded-pill px-2.5 py-0.5 text-caption font-semibold",
                  doctor.proximity.tier === 0
                    ? "bg-positive-wash text-positive"
                    : doctor.proximity.tier === 1
                      ? "bg-indigo-wash text-indigo"
                      : "bg-sunken text-ink-muted",
                )}
              >
                <MapPin aria-hidden className="size-3 shrink-0" />
                {locale === "bn" ? doctor.proximity.label_bn : doctor.proximity.label_en}
              </span>
            )}
          </span>
          <span className="text-caption text-ink-muted">
            {[
              specialty,
              facility && (
                facility.type === "private_chamber"
                  ? `${pickName(locale, facility.name, facility.name_bn)} (${t(locale, "doctors.privateChamber")})`
                  : pickName(locale, facility.name, facility.name_bn)
              ),
              facility && (locale === "bn" ? facility.area_name_bn || facility.area_name : facility.area_name),
            ].filter(Boolean).join(" · ")}
          </span>
          <CapacityLine facility={facility && facilities.get(facility.id)} locale={locale} />
        </span>
        <ChevronDown aria-hidden className={cn("size-5 shrink-0 text-ink-muted transition-transform duration-[var(--motion-state-duration)]", open && "rotate-180 text-indigo")} />
      </button>

      {open && (
        <div id={panelId} className="flex flex-col gap-4 border-t border-line/70 px-5 py-4">
          {sentId ? (
            <Alert tone="positive" title={L("sent")} action={<Link href={`/${locale}/appointments/${sentId}`} className="text-indigo underline underline-offset-2">{L("viewRequest")}</Link>} />
          ) : slots.isLoading ? (
            <Skeleton label={L("loading")} />
          ) : slots.isError ? (
            <ErrorState message={L("errorSlots")} locale={locale} variant="inline" onRetry={() => slots.refetch()} />
          ) : (slots.data ?? []).filter((s) => s.state === "AVAILABLE").length === 0 ? (
            <p className="m-0 text-dense text-ink-muted">{L("noTimes")}</p>
          ) : (
            <>
              <p className="m-0 text-dense font-semibold" id={`${panelId}-label`}>{L("chooseTime")}</p>
              <div role="radiogroup" aria-labelledby={`${panelId}-label`} className="flex flex-wrap gap-2">
                {(slots.data ?? []).filter((s) => s.state === "AVAILABLE").map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    role="radio"
                    aria-checked={slotId === s.id}
                    onClick={() => setSlotId(s.id)}
                    className={cn(
                      "min-h-11 cursor-pointer rounded-pill border px-4 text-dense transition-colors duration-[var(--motion-feedback-duration)]",
                      slotId === s.id
                        ? "border-indigo bg-indigo text-surface font-semibold"
                        : "border-line-strong bg-surface text-ink hover:border-indigo hover:bg-sunken",
                    )}
                  >
                    {formatDhakaDateTime(s.start, locale)}
                  </button>
                ))}
              </div>
              {message && <Alert tone="attention" title={message} />}
              {me === null ? (
                <Link
                  href={`/${locale}/login?next=${encodeURIComponent(
                    `/${locale}/doctors${
                      specialtyFilter || triageSessionId
                        ? `?${new URLSearchParams({
                            ...(specialtyFilter ? { specialty: specialtyFilter } : {}),
                            ...(triageSessionId ? { triage_session_id: triageSessionId } : {}),
                          }).toString()}`
                        : ""
                    }`,
                  )}`}
                  className={buttonVariants({ size: "lg", className: "w-full sm:w-fit" })}
                >
                  {t(locale, "shell.signIn")}
                </Link>
              ) : (
                <Button size="lg" disabled={!slotId} loading={request.isPending} loadingLabel={L("requesting")} onClick={send} className="w-full sm:w-fit">
                  {L("request")}
                </Button>
              )}
            </>
          )}
          <DoctorPublicReviews practitionerId={doctor.id} locale={locale} />
        </div>
      )}
    </li>
  );
}

export default function DoctorDiscoveryPage() {
  const locale = usePageLocale(undefined, "bn");
  const isBn = locale === "bn";
  const L = (k: string) => t(locale, `doctors.${k}`);
  const { me } = useMe();
  let initialSpecialty = "";
  let initialArea: string | null = null;
  let triageSessionId: string | undefined;
  try {
    const sp = useSearchParams();
    initialSpecialty = sp?.get("specialty") ?? "";
    initialArea = sp?.get("area") ?? null;
    triageSessionId = sp?.get("triage_session_id") ?? undefined;
  } catch {
    initialSpecialty = "";
    initialArea = null;
    triageSessionId = undefined;
  }
  const [area, setArea] = useState<string | null>(initialArea);
  const [specialty, setSpecialty] = useState(initialSpecialty);
  const [pickerKey, setPickerKey] = useState(0);

  React.useEffect(() => {
    setSpecialty(initialSpecialty);
    setArea(initialArea);
  }, [initialSpecialty, initialArea]);
  const filters = useMemo(
    () => ({
      ...(area ? { area, near_area: area } : me?.patient_area ? { near_area: "me" } : {}),
      ...(specialty ? { specialty } : {}),
    }),
    [area, specialty, me?.patient_area],
  );
  const list = usePractitioners(filters);
  const doctors = list.data?.pages.flatMap((p) => p.results) ?? [];

  // When an explicit area filter yields 0 exact matches, fetch nearest matching specialists ranked from that area outward.
  const needsNearbyFallback = Boolean(area && !list.isLoading && !list.isError && doctors.length === 0);
  const nearbyFilters = useMemo(
    () => ({
      ...(area ? { near_area: area } : {}),
      ...(specialty ? { specialty } : {}),
      limit: "10",
    }),
    [area, specialty],
  );
  const nearbyList = usePractitioners(nearbyFilters, needsNearbyFallback);
  const nearbyDoctors = nearbyList.data?.pages.flatMap((p) => p.results) ?? [];

  const facilities = useFacilityDirectory();
  const specialties = useSpecialties();
  const facilityMap = useMemo(() => new Map((facilities.data ?? []).map((f) => [f.id, f])), [facilities.data]);
  const filtered = !!(area || specialty);

  return (
    <Column>
      <PageHeader serif title={L("title")} />
      {triageSessionId && <Alert tone="info" title={t(locale, "triage.triageAttached")} />}
      {me && me.roles.includes("patient") && (
        me.patient_area ? (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-panel border border-indigo/25 bg-indigo-wash px-4 py-3 text-dense text-ink">
            <span className="inline-flex items-center gap-2">
              <MapPin aria-hidden className="size-4 shrink-0 text-indigo" />
              <span>
                {isBn ? "আপনার সংরক্ষিত এলাকার সবচেয়ে কাছের ডাক্তার আগে দেখানো হচ্ছে: " : "Sorted by nearest to your location: "}
                <strong>{isBn ? me.patient_area.label_bn : me.patient_area.label_en}</strong>
              </span>
            </span>
            <Link href={`/${locale}/profile`} className="text-dense font-semibold text-indigo underline underline-offset-2">
              {isBn ? "এলাকা পরিবর্তন করুন" : "Change location"}
            </Link>
          </div>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-panel border border-line bg-sunken/70 px-4 py-3 text-dense text-ink">
            <span className="inline-flex items-center gap-2 text-ink-muted">
              <MapPin aria-hidden className="size-4 shrink-0 text-indigo" />
              <span>
                {isBn
                  ? "সবচেয়ে কাছের সঠিক বিশেষজ্ঞ ডাক্তার দেখতে আপনার প্রোফাইলে এলাকা সংরক্ষণ করুন।"
                  : "Save your location in your profile to automatically rank the nearest matching specialists."}
              </span>
            </span>
            <Link href={`/${locale}/profile`} className="text-dense font-semibold text-indigo underline underline-offset-2">
              {isBn ? "এলাকা সেট করুন" : "Set my location"}
            </Link>
          </div>
        )
      )}
      <details className="rounded-[20px] border border-line/80 bg-sunken/70 p-5" open={filtered || undefined}>
        <summary className="cursor-pointer text-dense font-semibold text-ink">{L("filters")}</summary>
        <div className="mt-4 flex flex-col gap-4">
          <AreaPicker key={pickerKey} locale={locale} onChange={setArea} />
          <label className="flex flex-col gap-1.5 text-dense font-semibold">
            {L("specialty")}
            <select value={specialty} onChange={(e) => setSpecialty(e.target.value)} className="h-12 rounded-panel border border-line-strong bg-surface px-3.5 text-body font-normal">
              <option value="">{L("anySpecialty")}</option>
              {((specialties.data ?? []) as SpecialtyOption[]).map((s) => (
                <option key={s.code} value={s.code}>{pickName(locale, s.name_en, s.name_bn)}</option>
              ))}
            </select>
          </label>
          {filtered && (
            <Button variant="secondary" onClick={() => { setArea(null); setSpecialty(""); setPickerKey((k) => k + 1); }}>{L("clear")}</Button>
          )}
        </div>
      </details>

      {list.isLoading ? (
        <Skeleton label={L("loading")} />
      ) : list.isError ? (
        <ErrorState message={L("error")} locale={locale} onRetry={() => list.refetch()} requestId={list.error instanceof ApiError ? list.error.requestId : undefined} />
      ) : doctors.length === 0 ? (
        <div className="flex flex-col gap-4">
          <EmptyState message={L("empty")} />
          {needsNearbyFallback && nearbyDoctors.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="m-0 text-subheading font-semibold text-ink">
                {isBn
                  ? "এই এলাকায় সরাসরি ডাক্তার নেই — নিকটতম বিশেষজ্ঞ ডাক্তারগণ:"
                  : "No exact match in this area — nearest available specialists nearby:"}
              </h2>
              <ul className="m-0 flex flex-col gap-3 p-0">
                {nearbyDoctors.map((d) => (
                  <DoctorRow
                    key={d.id}
                    doctor={d}
                    facilities={facilityMap}
                    locale={locale}
                    triageSessionId={triageSessionId}
                    specialtyFilter={specialty || undefined}
                  />
                ))}
              </ul>
            </section>
          )}
        </div>
      ) : (
        <>
          <ul className="m-0 flex flex-col gap-3 p-0">
            {doctors.map((d) => <DoctorRow key={d.id} doctor={d} facilities={facilityMap} locale={locale} triageSessionId={triageSessionId} specialtyFilter={specialty || undefined} />)}
          </ul>
          {list.hasNextPage && (
            <Button variant="secondary" loading={list.isFetchingNextPage} onClick={() => list.fetchNextPage()}>{L("more")}</Button>
          )}
        </>
      )}
    </Column>
  );
}
