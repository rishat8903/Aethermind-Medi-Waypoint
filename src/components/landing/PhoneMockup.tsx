"use client";

import React, { useEffect, useRef, useState } from "react";
import { useReducedMotion } from "motion/react";
import { Pause, Play } from "lucide-react";
import type { Locale } from "../../i18n/config";

export interface PhoneMockupProps {
  locale: Locale;
  /** Describes what the recording shows, for screen readers. */
  description: string;
  caption: string;
  pauseLabel: string;
  playLabel: string;
}

/**
 * A phone frame playing a real screen recording of the typed triage flow,
 * one per locale (recorded with scripts/hero-video). Reduced motion shows
 * the final frame as a still and never autoplays.
 */
export function PhoneMockup({ locale, description, caption, pauseLabel, playLabel }: PhoneMockupProps) {
  const prefersReduced = useReducedMotion();
  const videoRef = useRef<HTMLVideoElement>(null);
  const [paused, setPaused] = useState(false);
  const src = `/landing/hero-${locale}`;

  // Play only while the phone is on screen, and never after the visitor paused it.
  useEffect(() => {
    const v = videoRef.current;
    if (!v || prefersReduced || paused) {
      v?.pause();
      return;
    }
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) v.play().catch(() => {});
      else v.pause();
    });
    io.observe(v);
    return () => io.disconnect();
  }, [prefersReduced, paused]);

  return (
    <div className="relative mx-auto w-full max-w-[240px] sm:max-w-[290px] lg:max-w-[310px]">
      <span aria-hidden="true" className="absolute -start-[3px] top-24 hidden h-8 w-[3px] rounded-s-control bg-indigo-deep/85 sm:block" />
      <span aria-hidden="true" className="absolute -start-[3px] top-36 hidden h-12 w-[3px] rounded-s-control bg-indigo-deep/85 sm:block" />
      <span aria-hidden="true" className="absolute -end-[3px] top-32 hidden h-14 w-[3px] rounded-e-control bg-indigo-deep/85 sm:block" />

      <figure className="m-0 rounded-[2.65rem] bg-indigo-deep p-[10px] shadow-float ring-1 ring-ink/20">
        <div className="flex flex-col overflow-hidden rounded-[2.05rem] bg-paper ring-1 ring-surface/15">
          <div aria-hidden="true" className="flex items-center justify-between bg-paper px-5 pt-2.5 pb-1.5 text-[11px] font-semibold text-ink">
            <span>9:41</span>
            <span className="h-[18px] w-[76px] rounded-pill bg-indigo-deep" />
            <span className="flex items-center gap-1.5">
              <svg viewBox="0 0 16 12" className="h-2.5 w-3.5 fill-ink">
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

          <div className="relative aspect-[390/700] w-full bg-paper">
            {prefersReduced ? (
              <img src={`${src}.jpg`} alt={description} className="block size-full object-contain" />
            ) : (
              <video
                key={locale}
                ref={videoRef}
                className="block size-full object-contain"
                poster={`${src}.jpg`}
                muted
                loop
                playsInline
                preload="metadata"
                aria-label={description}
              >
                <source src={`${src}.webm`} type="video/webm" />
                <source src={`${src}.mp4`} type="video/mp4" />
              </video>
            )}
          </div>
        </div>
        <figcaption className="sr-only">{caption}</figcaption>
      </figure>

      <div className="mt-4 flex items-center justify-center gap-2 text-caption font-medium text-ink-muted">
        {!prefersReduced && (
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            aria-label={paused ? playLabel : pauseLabel}
            className="inline-flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-pill border border-line bg-surface text-indigo transition-colors hover:bg-indigo-wash focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo"
          >
            {paused ? <Play aria-hidden className="size-4" /> : <Pause aria-hidden className="size-4" />}
          </button>
        )}
        <span aria-hidden="true">{caption}</span>
      </div>
    </div>
  );
}
