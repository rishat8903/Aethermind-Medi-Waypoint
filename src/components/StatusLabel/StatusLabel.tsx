"use client";

import React from "react";
import type { Locale } from "../../i18n/config";
import { t } from "../../i18n/format";
import type { StopStatus } from "../../state/routes";
import { cn } from "../../lib/cn";

export interface StatusLabelProps {
  entity: "appointment" | "referral" | "triage_session" | "document" | "consent_request" | "consent";
  state: string;
  stopStatus?: StopStatus | "exception" | "emergency";
  locale: Locale;
}

export function StatusLabel({
  entity,
  state,
  stopStatus = "current",
  locale,
}: StatusLabelProps) {
  const shape =
    stopStatus === "completed"
      ? "●"
      : stopStatus === "current"
        ? "◉"
        : stopStatus === "exception" || stopStatus === "emergency"
          ? "▪"
          : "○";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-pill border px-2.5 py-0.5 text-caption font-medium",
        stopStatus === "completed" && "border-positive bg-positive-wash text-positive",
        stopStatus === "current" && "border-indigo bg-indigo-wash text-indigo",
        (stopStatus === "exception" || stopStatus === "emergency") && "border-signal bg-signal-wash text-signal",
        stopStatus === "upcoming" && "border-line bg-surface text-ink-muted"
      )}
    >
      <span aria-hidden="true">{shape}</span>
      <span>{t(locale, `state.${entity}.${state}`)}</span>
    </span>
  );
}
