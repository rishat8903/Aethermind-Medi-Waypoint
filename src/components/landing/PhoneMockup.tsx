"use client";

import React, { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  Bell,
  CalendarDays,
  CircleUser,
  FilePenLine,
  FileText,
  Home,
  MessageSquareText,
  Stethoscope,
} from "lucide-react";
import type { Locale } from "../../i18n/config";
import { t } from "../../i18n/format";
import { cn } from "../../lib/cn";
import { HandoverTracker } from "../HandoverTracker/HandoverTracker";
import { StatusBadge } from "../StatusBadge/StatusBadge";
import { Mark } from "../shell/Mark";

export interface PhoneMockupProps {
  locale: Locale;
  doctor: string;
  facility: string;
  purpose: string;
  categories: string[];
  sampleCaption: string;
}

type PreviewScreen = "handover" | "guide" | "doctor";

export function PhoneMockup({
  locale,
  doctor,
  facility,
  purpose,
  categories,
  sampleCaption,
}: PhoneMockupProps) {
  const prefersReduced = useReducedMotion();
  const [screen, setScreen] = useState<PreviewScreen>("handover");

  const screenOptions: { id: PreviewScreen; label: string }[] = [
    { id: "handover", label: t(locale, "nav.appointments") },
    { id: "guide", label: t(locale, "nav.home") },
    { id: "doctor", label: t(locale, "nav.doctors") },
  ];

  const tabs = [
    { id: "home", label: t(locale, "nav.home"), Icon: Home, active: screen === "guide" },
    { id: "doctors", label: t(locale, "nav.doctors"), Icon: Stethoscope, active: screen === "doctor" },
    { id: "appointments", label: t(locale, "nav.appointments"), Icon: CalendarDays, active: screen === "handover" },
    { id: "reports", label: t(locale, "nav.reports"), Icon: FileText, active: false },
  ] as const;

  return (
    <div className="relative mx-auto flex w-full max-w-[320px] flex-col items-center sm:max-w-[344px]">

      <div
        role="group"
        aria-label={sampleCaption}
        className="mb-5 inline-flex max-w-full flex-wrap items-center justify-center gap-1 rounded-pill border border-line bg-surface p-1"
      >
        {screenOptions.map((opt) => {
          const active = screen === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              aria-pressed={active}
              onClick={() => setScreen(opt.id)}
              className={cn(
                "min-h-9 cursor-pointer rounded-pill border-0 px-3.5 text-caption font-semibold transition-all duration-[var(--motion-feedback-duration)]",
                active
                  ? "bg-indigo text-surface"
                  : "bg-transparent text-ink-muted hover:bg-sunken hover:text-ink",
              )}
            >
              {opt.label}
            </button>
          );
        })}
      </div>

      <motion.div
        initial={prefersReduced ? false : { opacity: 0, y: 14 }}
        animate={
          prefersReduced
            ? { opacity: 1 }
            : { opacity: 1, y: [0, -6, 0] }
        }
        transition={
          prefersReduced
            ? { duration: 0 }
            : {
                opacity: { duration: 0.5, ease: [0.22, 1, 0.36, 1] },
                y: { duration: 6, repeat: Infinity, ease: "easeInOut", delay: 0.5 },
              }
        }
        className="relative w-full"
      >

        <span aria-hidden="true" className="hidden sm:block absolute -start-[3px] top-24 h-8 w-[3px] rounded-s-control bg-indigo-deep/85" />
        <span aria-hidden="true" className="hidden sm:block absolute -start-[3px] top-36 h-12 w-[3px] rounded-s-control bg-indigo-deep/85" />
        <span aria-hidden="true" className="hidden sm:block absolute -end-[3px] top-32 h-14 w-[3px] rounded-e-control bg-indigo-deep/85" />

        <div className="rounded-[2.65rem] bg-indigo-deep p-[10px] shadow-float ring-1 ring-ink/20">

          <div
            inert
            aria-hidden="true"
            className="flex flex-col overflow-hidden rounded-[2.05rem] bg-paper text-ink ring-1 ring-surface/15"
          >

            <div className="relative flex items-center justify-between bg-paper px-5 pb-1.5 pt-2.5 text-[11px] font-semibold text-ink">
              <span>9:41</span>
              <span className="h-[18px] w-[76px] rounded-pill bg-indigo-deep" />
              <span className="flex items-center gap-1.5">
                <svg viewBox="0 0 16 12" className="h-2.5 w-3.5 fill-ink" aria-hidden="true">
                  <rect x="0" y="7" width="2.5" height="5" rx="0.8" />
                  <rect x="4" y="5" width="2.5" height="7" rx="0.8" />
                  <rect x="8" y="2.5" width="2.5" height="9.5" rx="0.8" />
                  <rect x="12" y="0" width="2.5" height="12" rx="0.8" />
                </svg>
                <span className="inline-flex h-2.5 w-5 items-center rounded-[3px] border border-ink/70 p-[1.5px]">
                  <span className="h-full w-3.5 rounded-[1px] bg-ink" />
                </span>
              </span>
            </div>

            <div className="flex items-center justify-between border-b border-line bg-paper px-3.5 py-2">
              <span className="inline-flex items-center gap-1.5 font-sans text-dense font-semibold text-ink">
                <Mark className="size-4" />
                <span>Medi Waypoint</span>
              </span>
              <span className="flex items-center gap-2 text-ink-muted">
                <span className="relative inline-flex size-7 items-center justify-center rounded-control bg-sunken/70">
                  <Bell className="size-3.5 text-ink" />
                  <span className="absolute end-1.5 top-1.5 size-1.5 rounded-pill bg-indigo" />
                </span>
                <CircleUser className="size-5 text-ink-muted" />
              </span>
            </div>

            <div className="h-[388px] overflow-hidden bg-paper px-3 py-2.5">
              <AnimatePresence mode="wait" initial={false}>
                {screen === "handover" && (
                  <motion.div
                    key="handover"
                    initial={prefersReduced ? false : { opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={prefersReduced ? undefined : { opacity: 0, y: -6 }}
                    transition={{ duration: 0.2 }}
                    className="flex flex-col gap-2"
                  >
                    <div className="rounded-panel border border-line bg-surface p-2.5 [&_p.font-serif]:mb-1.5 [&_p.font-serif]:text-[15px] [&_p.font-serif]:leading-snug [&_ol>li]:px-2.5 [&_ol>li]:py-1 [&_li]:text-[12px] [&_li]:leading-snug [&_p.text-caption]:text-[11px] [&_p.text-caption]:leading-snug">
                      <HandoverTracker
                        entity="appointment"
                        currentState="REQUESTED"
                        objectId="landing-preview"
                        locale={locale}
                        holderName={doctor}
                      />
                    </div>
                    <section className="flex flex-col gap-1.5 rounded-panel border border-line bg-surface p-2.5 text-ink">
                      <h2 className="m-0 font-sans text-[13px] leading-snug font-semibold text-ink">
                        {locale === "bn" ? "চিকিৎসা তথ্য শেয়ারের অনুমতি" : "Permission to share record"}
                      </h2>
                      <div className="flex flex-col gap-0.5 text-[11.5px] leading-snug">
                        <p className="m-0 truncate text-ink">
                          <span className="text-ink-muted">{locale === "bn" ? "যিনি পাবেন: " : "Recipient: "}</span>
                          <span className="font-medium">{doctor}</span>
                        </p>
                        <p className="m-0 truncate text-ink-muted">
                          {facility} ({purpose})
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-1 pt-0.5">
                        {categories.map((cat) => (
                          <span
                            key={cat}
                            className="rounded-pill bg-sunken px-2 py-0.5 text-[11px] leading-snug font-medium text-ink"
                          >
                            {cat}
                          </span>
                        ))}
                      </div>
                      <div className="mt-1 grid grid-cols-2 gap-1.5">
                        <span className="inline-flex h-8 items-center justify-center rounded-pill border border-solid border-line-strong bg-surface px-2 text-center text-[11.5px] font-semibold text-ink">
                          {locale === "bn" ? "শেয়ার করবেন না" : "Don't share"}
                        </span>
                        <span className="inline-flex h-8 items-center justify-center rounded-pill border border-solid border-indigo bg-indigo px-2 text-center text-[11.5px] font-semibold text-surface">
                          {locale === "bn" ? "অনুমতি দিন" : "Allow sharing"}
                        </span>
                      </div>
                    </section>
                  </motion.div>
                )}

                {screen === "guide" && (
                  <motion.div
                    key="guide"
                    initial={prefersReduced ? false : { opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={prefersReduced ? undefined : { opacity: 0, y: -6 }}
                    transition={{ duration: 0.2 }}
                    className="flex flex-col gap-3"
                  >
                    <div className="rounded-panel bg-brand p-3.5 text-brand-foreground">
                      <div className="flex items-center gap-2 text-caption font-semibold text-paddy">
                        <MessageSquareText className="size-3.5" />
                        <span>{t(locale, "landing.how.steps.tell.sample")}</span>
                      </div>
                      <p className="m-0 mt-1.5 font-serif text-subheading leading-snug">
                        {t(locale, "landing.how.steps.tell.title")}
                      </p>
                    </div>
                    <div className="flex flex-col gap-2.5 rounded-panel border border-line bg-surface p-3.5">
                      <p className="m-0 max-w-[88%] rounded-panel bg-sunken px-3 py-2 text-caption font-medium text-ink">
                        {t(locale, "landing.how.steps.tell.assistant")}
                      </p>
                      <p className="m-0 ms-auto max-w-[88%] rounded-panel bg-indigo-wash px-3 py-2 text-caption text-ink">
                        {t(locale, "landing.how.steps.tell.patient")}
                      </p>
                    </div>
                    <div className="flex flex-col gap-2 rounded-panel border border-line bg-surface p-3.5">
                      <div className="flex items-start justify-between gap-2">
                        <p className="m-0 text-dense font-semibold text-ink">
                          {t(locale, "landing.how.steps.check.sample")}
                        </p>
                        <FilePenLine className="size-4 shrink-0 text-indigo" />
                      </div>
                      <span className="w-fit rounded-pill bg-indigo-wash px-2.5 py-0.5 text-caption font-semibold text-indigo">
                        {t(locale, "patient.changedByYou")}
                      </span>
                    </div>
                  </motion.div>
                )}

                {screen === "doctor" && (
                  <motion.div
                    key="doctor"
                    initial={prefersReduced ? false : { opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={prefersReduced ? undefined : { opacity: 0, y: -6 }}
                    transition={{ duration: 0.2 }}
                    className="flex flex-col gap-3"
                  >
                    <div className="rounded-panel border border-line bg-surface p-3.5">
                      <p className="m-0 text-dense font-semibold text-ink">{doctor}</p>
                      <p className="m-0 mt-0.5 text-caption text-ink-muted">
                        {t(locale, "landing.how.steps.choose.sampleSpecialty")}
                      </p>
                      <p className="m-0 mt-0.5 text-caption text-ink-muted">{facility}</p>
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        <span className="rounded-pill border border-indigo bg-indigo-wash px-3 py-1 text-caption font-semibold text-indigo">
                          {t(locale, "landing.how.steps.choose.sampleSlot")}
                        </span>
                      </div>
                    </div>
                    <div className="flex flex-col gap-2.5 rounded-panel border border-line bg-surface p-3.5">
                      <p className="m-0 text-caption font-semibold text-ink-muted">
                        {t(locale, "landing.how.steps.decide.title")}
                      </p>
                      <StatusBadge entity="appointment" state="REQUESTED" tone="active" locale={locale} />
                      <p className="m-0 text-caption leading-snug text-ink-muted">
                        {t(locale, "landing.how.steps.decide.text")}
                      </p>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            <div className="border-t border-line bg-surface px-1 pt-1.5 pb-2">
              <div className="grid grid-cols-4 gap-0.5">
                {tabs.map(({ id, label, Icon, active }) => (
                  <span
                    key={id}
                    className={
                      active
                        ? "flex flex-col items-center justify-center gap-0.5 rounded-control bg-indigo-wash px-1 py-1.5 text-[10px] font-semibold text-indigo"
                        : "flex flex-col items-center justify-center gap-0.5 rounded-control px-1 py-1.5 text-[10px] font-medium text-ink-muted"
                    }
                  >
                    <Icon className="size-3.5" />
                    <span className="max-w-full truncate">{label}</span>
                  </span>
                ))}
              </div>
              <div className="mx-auto mt-2 h-1 w-24 rounded-pill bg-ink/20" />
            </div>
          </div>
        </div>
      </motion.div>

      <p className="m-0 mt-4 text-center text-caption text-ink-muted">{sampleCaption}</p>
    </div>
  );
}
