import "../../i18n/landing";
import React from "react";
import { ArrowDown, ArrowRight, Mic } from "lucide-react";
import type { Locale } from "../../i18n/config";
import { t } from "../../i18n/format";
import { buttonVariants } from "../ui/button";
import { BlurText } from "../marketing/BlurText";
import { PhoneMockup } from "./PhoneMockup";
import type { LandingClaims } from "./LandingPage";

export function Hero({ locale, claims }: { locale: Locale; claims: LandingClaims }) {
  const L = (k: string) => t(locale, `landing.${k}`);
  const base = `/${locale}/triage`;

  const primary = claims.voice
    ? { label: t(locale, "patient.startTalking"), href: `${base}?mode=voice` }
    : { label: t(locale, "shell.describeProblem"), href: base };

  return (
    <section
      aria-labelledby="hero-title"
      className="relative overflow-x-clip bg-paper"
    >
      <div className="mx-auto grid max-w-[1200px] items-center gap-10 px-4 pt-6 pb-14 sm:px-6 sm:pt-8 sm:pb-16 lg:grid-cols-[1.08fr_0.92fr] lg:gap-16 lg:pt-12 lg:pb-20">
        <div className="flex flex-col gap-6">
          <p className="m-0 inline-flex w-fit items-center gap-2 rounded-pill border border-line bg-surface px-3.5 py-1.5 text-caption font-semibold tracking-wide text-indigo">
            <span aria-hidden="true" className="size-2 rounded-pill bg-paddy ring-2 ring-indigo/25" />
            <span>{L("hero.eyebrow")}</span>
          </p>

          <h1
            id="hero-title"
            className="m-0 font-serif text-[clamp(2.25rem,1.6rem+2.8vw,4.15rem)] leading-[1.08] tracking-[-0.025em] text-balance text-ink"
          >
            <BlurText text={L("hero.headline")} />
          </h1>

          <p className="m-0 max-w-xl text-body leading-relaxed text-ink-muted sm:text-subheading">
            {L("hero.text")}
          </p>

          <div id="hero-cta" className="flex flex-col gap-3 pt-1 sm:flex-row sm:flex-wrap sm:items-center">
            <a
              href={primary.href}
              className={buttonVariants({
                size: "lg",
                className: "group w-full sm:w-auto",
              })}
            >
              {claims.voice && <Mic aria-hidden className="size-5 shrink-0" />}
              <span>{primary.label}</span>
              {!claims.voice && (
                <ArrowRight
                  aria-hidden
                  className="size-4 shrink-0 transition-transform duration-[var(--motion-state-duration)] group-hover:translate-x-1"
                />
              )}
            </a>
            {claims.voice ? (
              <a
                href={`${base}?mode=text`}
                className={buttonVariants({
                  variant: "secondary",
                  size: "lg",
                  className: "w-full sm:w-auto",
                })}
              >
                {t(locale, "patient.typeInstead")}
              </a>
            ) : (
              <a
                href="#how"
                className="inline-flex min-h-11 items-center justify-center gap-1.5 px-3 text-body font-medium text-indigo no-underline transition-colors hover:text-indigo-hover sm:justify-start"
              >
                <span>{L("hero.secondary")}</span>
                <ArrowDown aria-hidden className="size-4 shrink-0" />
              </a>
            )}
          </div>

          <p className="m-0 max-w-xl text-dense text-ink-muted">
            {t(locale, "patient.automatedGuideNotice")}
          </p>

          <div
            aria-hidden="true"
            className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2 border-t border-line pt-5 text-caption text-ink-muted"
          >
            <span className="inline-flex items-center gap-2 font-medium text-ink">
              <span className="size-2 rounded-pill bg-indigo" />
              {L("hero.routeStart")}
            </span>
            <span className="h-px w-6 bg-line" />
            <span className="inline-flex items-center gap-2 rounded-pill bg-brand px-2.5 py-1 font-semibold text-brand-foreground">
              <span className="size-2 rounded-pill bg-paddy" />
              {L("hero.routeCurrent")}
            </span>
            <span className="h-px w-6 bg-line" />
            <span className="inline-flex items-center gap-2">
              <span className="size-2 rounded-pill border border-indigo bg-surface" />
              {L("hero.routeEnd")}
            </span>
          </div>
        </div>

        <div className="relative rounded-[2rem] bg-sunken px-4 py-7 ring-1 ring-line/70 sm:px-8 sm:py-9">
          <PhoneMockup
            locale={locale}
            doctor={L("hero.sampleDoctor")}
            facility={L("hero.sampleFacility")}
            purpose={L("hero.samplePurpose")}
            categories={[L("hero.sampleCategoryVisit"), L("hero.sampleCategoryLabs")]}
            sampleCaption={L("hero.sample")}
          />
          <p className="m-0 mt-4 text-center text-caption font-medium text-ink-muted">
            {L("hero.sample")}
          </p>
        </div>
      </div>
    </section>
  );
}
