import "../../i18n/landing";
import React from "react";
import { ArrowRight, Check, Mic } from "lucide-react";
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

  const cues = ["words", "see", "control"] as const;

  return (
    <section
      aria-labelledby="hero-title"
      className="relative overflow-x-clip bg-paper"
    >
      <div className="mx-auto grid max-w-[1200px] items-center gap-10 px-4 pt-5 pb-12 sm:px-6 sm:pt-6 sm:pb-14 lg:grid-cols-[1.05fr_0.95fr] lg:gap-14 lg:pt-8 lg:pb-16">
        <div className="flex flex-col gap-6">
          <h1
            id="hero-title"
            className="m-0 font-serif text-display tracking-[-0.025em] text-balance text-ink xl:text-[62px] xl:leading-[1.08]"
          >
            <BlurText text={L("hero.headline")} />
          </h1>

          <p className="m-0 max-w-xl text-body leading-relaxed text-ink-muted sm:text-subheading">
            {L("hero.text")}
          </p>

          <div id="hero-cta" className="flex flex-col gap-3 pt-2 sm:flex-row sm:flex-wrap sm:items-center">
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
            {claims.voice && (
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
            )}
          </div>

          <p className="m-0 max-w-xl text-dense text-ink-muted">
            {t(locale, "patient.automatedGuideNotice")}
          </p>

          <ul className="m-0 mt-3 grid list-none gap-3 border-t border-line p-0 pt-6 sm:grid-cols-3 sm:gap-5">
            {cues.map((k) => (
              <li key={k} className="flex items-start gap-2.5 text-dense text-ink-muted">
                <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-pill bg-positive-wash text-positive">
                  <Check aria-hidden className="size-3.5" strokeWidth={2.5} />
                </span>
                <span className="leading-snug text-ink">{L(`audiences.patient.points.${k}`)}</span>
              </li>
            ))}
          </ul>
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
        </div>
      </div>
    </section>
  );
}
