import type { ComponentType } from "react";

export type TourPlacement = "top" | "bottom" | "left" | "right" | "auto";

export interface TourStep {
  id: string;
  /** CSS selector for the DOM element to spotlight (e.g. `[data-tour="patient-next-step"]`). */
  target: string;
  title: string;
  description: string;
  tip?: string;
  placement?: TourPlacement;
  icon?: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  /** Extra padding around the spotlight cutout in pixels (default 8). */
  padding?: number;
}
