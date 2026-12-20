"use client";

import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, ArrowRight, Check, Lightbulb, X } from "lucide-react";
import { cn } from "../../lib/cn";
import type { TourPlacement, TourStep } from "./types";

interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
  radius: number;
}

interface PopoverPos {
  top: number;
  left: number;
  placement: Exclude<TourPlacement, "auto">;
  arrowOffset: number;
}

const POPOVER_WIDTH = 340;
const GAP = 16;
const VIEWPORT_MARGIN = 14;

function isElementVisible(el: Element | null): el is HTMLElement {
  if (!el || !(el instanceof HTMLElement)) return false;
  const style = window.getComputedStyle(el);
  if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") {
    return false;
  }
  const rect = el.getBoundingClientRect();
  return rect.width > 4 && rect.height > 4;
}

function findVisibleTarget(selector: string): HTMLElement | null {
  const nodes = document.querySelectorAll(selector);
  for (let i = 0; i < nodes.length; i += 1) {
    const node = nodes[i];
    if (isElementVisible(node)) return node;
  }
  return null;
}

function measureTarget(el: HTMLElement, padding: number): Rect {
  const r = el.getBoundingClientRect();
  const cs = window.getComputedStyle(el);
  const parsedRadius = parseFloat(cs.borderTopLeftRadius || "12") || 12;
  const radius = Math.min(24, Math.max(8, parsedRadius + 2));
  return {
    top: Math.max(4, r.top - padding),
    left: Math.max(4, r.left - padding),
    width: Math.min(window.innerWidth - 8, r.width + padding * 2),
    height: Math.min(window.innerHeight - 8, r.height + padding * 2),
    radius,
  };
}

function computePopoverPosition(
  rect: Rect,
  popWidth: number,
  popHeight: number,
  preferred: TourPlacement = "auto",
): PopoverPos {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const safeW = Math.min(popWidth, vw - VIEWPORT_MARGIN * 2);

  const spaceTop = rect.top - VIEWPORT_MARGIN;
  const spaceBottom = vh - (rect.top + rect.height) - VIEWPORT_MARGIN;
  const spaceLeft = rect.left - VIEWPORT_MARGIN;
  const spaceRight = vw - (rect.left + rect.width) - VIEWPORT_MARGIN;

  const fits: Record<Exclude<TourPlacement, "auto">, boolean> = {
    bottom: spaceBottom >= popHeight + GAP,
    top: spaceTop >= popHeight + GAP,
    right: spaceRight >= safeW + GAP,
    left: spaceLeft >= safeW + GAP,
  };

  const order: Exclude<TourPlacement, "auto">[] =
    preferred !== "auto"
      ? [preferred, "bottom", "top", "right", "left"]
      : ["bottom", "right", "top", "left"];

  let chosen: Exclude<TourPlacement, "auto"> = order.find((p) => fits[p]) ?? "bottom";
  if (!fits[chosen]) {
    // Pick the side with the largest available clearance
    const scores: Array<[Exclude<TourPlacement, "auto">, number]> = [
      ["bottom", spaceBottom],
      ["top", spaceTop],
      ["right", spaceRight],
      ["left", spaceLeft],
    ];
    scores.sort((a, b) => b[1] - a[1]);
    chosen = scores[0][0];
  }

  let top = 0;
  let left = 0;

  if (chosen === "bottom") {
    top = rect.top + rect.height + GAP;
    left = rect.left + rect.width / 2 - safeW / 2;
  } else if (chosen === "top") {
    top = rect.top - popHeight - GAP;
    left = rect.left + rect.width / 2 - safeW / 2;
  } else if (chosen === "right") {
    top = rect.top + rect.height / 2 - popHeight / 2;
    left = rect.left + rect.width + GAP;
  } else {
    top = rect.top + rect.height / 2 - popHeight / 2;
    left = rect.left - safeW - GAP;
  }

  // Clamp inside viewport
  left = Math.max(VIEWPORT_MARGIN, Math.min(vw - safeW - VIEWPORT_MARGIN, left));
  top = Math.max(VIEWPORT_MARGIN, Math.min(vh - popHeight - VIEWPORT_MARGIN, top));

  // Arrow offset along the popover edge facing the target
  const targetCenterX = rect.left + rect.width / 2;
  const targetCenterY = rect.top + rect.height / 2;
  const arrowOffset =
    chosen === "top" || chosen === "bottom"
      ? Math.max(24, Math.min(safeW - 24, targetCenterX - left))
      : Math.max(24, Math.min(popHeight - 24, targetCenterY - top));

  return { top, left, placement: chosen, arrowOffset };
}

export function GuideTourOverlay({
  open,
  steps,
  onClose,
}: {
  open: boolean;
  steps: TourStep[];
  onClose: () => void;
}) {
  const maskId = useId();
  const [mounted, setMounted] = useState(false);
  const [activeSteps, setActiveSteps] = useState<TourStep[]>([]);
  const [index, setIndex] = useState(0);
  const [targetRect, setTargetRect] = useState<Rect | null>(null);
  const [popPos, setPopPos] = useState<PopoverPos | null>(null);
  const popoverRef = useRef<HTMLDivElement | null>(null);
  const lastScrolledStepId = useRef<string | null>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Filter steps to only currently mounted & visible elements when the tour opens
  useEffect(() => {
    if (!open) {
      lastScrolledStepId.current = null;
      return;
    }
    const visible = steps.filter((s) => Boolean(findVisibleTarget(s.target)));
    if (visible.length === 0) {
      onClose();
      return;
    }
    setActiveSteps(visible);
    setIndex(0);
  }, [open, steps, onClose]);

  const currentStep = useMemo(
    () => (open && activeSteps.length > 0 ? activeSteps[Math.min(index, activeSteps.length - 1)] : null),
    [open, activeSteps, index],
  );

  const updateMeasurements = useCallback(() => {
    if (!currentStep) return;
    const el = findVisibleTarget(currentStep.target);
    if (!el) return;
    const rect = measureTarget(el, currentStep.padding ?? 8);
    setTargetRect(rect);
    const popEl = popoverRef.current;
    const popW = popEl ? popEl.offsetWidth : POPOVER_WIDTH;
    const popH = popEl ? popEl.offsetHeight : 210;
    setPopPos(computePopoverPosition(rect, popW, popH, currentStep.placement ?? "auto"));
  }, [currentStep]);

  // Scroll target smoothly into view when step changes, then measure
  useEffect(() => {
    if (!open || !currentStep) return;
    const el = findVisibleTarget(currentStep.target);
    if (!el) return;

    if (lastScrolledStepId.current !== currentStep.id) {
      lastScrolledStepId.current = currentStep.id;
      const r = el.getBoundingClientRect();
      const outOfView = r.top < 72 || r.bottom > window.innerHeight - 72;
      if (outOfView) {
        el.scrollIntoView({ behavior: "smooth", block: "center", inline: "nearest" });
      }
    }

    updateMeasurements();
    const timer1 = window.setTimeout(updateMeasurements, 120);
    const timer2 = window.setTimeout(updateMeasurements, 360);

    let raf = 0;
    const onViewportChange = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(updateMeasurements);
    };
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("scroll", onViewportChange, true);

    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(onViewportChange) : null;
    ro?.observe(el);
    if (popoverRef.current) ro?.observe(popoverRef.current);

    return () => {
      window.clearTimeout(timer1);
      window.clearTimeout(timer2);
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onViewportChange);
      window.removeEventListener("scroll", onViewportChange, true);
      ro?.disconnect();
    };
  }, [open, currentStep, updateMeasurements]);

  const goNext = useCallback(() => {
    if (index + 1 >= activeSteps.length) {
      onClose();
    } else {
      setIndex((i) => i + 1);
    }
  }, [index, activeSteps.length, onClose]);

  const goPrev = useCallback(() => {
    setIndex((i) => Math.max(0, i - 1));
  }, []);

  // Keyboard navigation
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        goNext();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        goPrev();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose, goNext, goPrev]);

  if (!mounted || !open || !currentStep || !targetRect) return null;

  const total = activeSteps.length;
  const isFirst = index === 0;
  const isLast = index === total - 1;
  const progressPct = Math.round(((index + 1) / total) * 100);
  const Icon = currentStep.icon;

  return createPortal(
    <div
      className="fixed inset-0 z-[100]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="guide-tour-title"
      aria-describedby="guide-tour-desc"
    >
      {/* Dimmed backdrop with crisp SVG spotlight cutout */}
      <svg
        aria-hidden="true"
        onClick={onClose}
        className="fixed inset-0 h-full w-full cursor-pointer"
      >
        <defs>
          <mask id={maskId}>
            <rect x="0" y="0" width="100%" height="100%" fill="white" />
            <rect
              x={targetRect.left}
              y={targetRect.top}
              width={targetRect.width}
              height={targetRect.height}
              rx={targetRect.radius}
              ry={targetRect.radius}
              fill="black"
              style={{ transition: "all 220ms cubic-bezier(.2,.8,.2,1)" }}
            />
          </mask>
        </defs>
        <rect
          x="0"
          y="0"
          width="100%"
          height="100%"
          fill="rgba(21, 26, 69, 0.64)"
          mask={`url(#${maskId})`}
        />
      </svg>

      {/* Crisp dashed accent frame hugging the spotlighted target */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed"
        style={{
          top: targetRect.top - 2,
          left: targetRect.left - 2,
          width: targetRect.width + 4,
          height: targetRect.height + 4,
          borderRadius: targetRect.radius + 2,
          border: "2px dashed #B9E36B",
          boxShadow: "0 0 0 4px rgba(185, 227, 107, 0.18)",
          transition: "all 220ms cubic-bezier(.2,.8,.2,1)",
        }}
      />

      {/* Floating Popover Card */}
      <div
        ref={popoverRef}
        className="fixed z-[101] w-[min(344px,calc(100vw-28px))] rounded-[18px] border border-line bg-surface shadow-float"
        style={{
          top: popPos?.top ?? Math.min(window.innerHeight - 240, targetRect.top + targetRect.height + GAP),
          left: popPos?.left ?? VIEWPORT_MARGIN,
          transition: "top 220ms cubic-bezier(.2,.8,.2,1), left 220ms cubic-bezier(.2,.8,.2,1)",
        }}
      >
        {/* Directional Caret Arrow */}
        {popPos && (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute size-3.5 rotate-45 bg-surface"
            style={
              popPos.placement === "bottom"
                ? { top: -7, left: popPos.arrowOffset - 7, borderTop: "1px solid var(--color-line)", borderLeft: "1px solid var(--color-line)" }
                : popPos.placement === "top"
                  ? { bottom: -7, left: popPos.arrowOffset - 7, borderBottom: "1px solid var(--color-line)", borderRight: "1px solid var(--color-line)" }
                  : popPos.placement === "right"
                    ? { left: -7, top: popPos.arrowOffset - 7, borderBottom: "1px solid var(--color-line)", borderLeft: "1px solid var(--color-line)" }
                    : { right: -7, top: popPos.arrowOffset - 7, borderTop: "1px solid var(--color-line)", borderRight: "1px solid var(--color-line)" }
            }
          />
        )}

        {/* Clipped inner container keeps progress bar clean while letting the caret protrude */}
        <div className="overflow-hidden rounded-[17px]">
          <div className="h-1 w-full bg-sunken">
            <div
              className="h-full bg-indigo transition-all duration-200"
              style={{ width: `${progressPct}%` }}
            />
          </div>

          <div className="flex flex-col gap-3 p-5">
          {/* Header */}
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2.5">
              {Icon && (
                <span className="flex size-8 shrink-0 items-center justify-center rounded-pill bg-indigo-wash text-indigo">
                  <Icon aria-hidden className="size-4" />
                </span>
              )}
              <h2 id="guide-tour-title" className="m-0 text-subheading font-semibold leading-snug text-ink">
                {currentStep.title}
              </h2>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close guide tour"
              className="flex size-8 shrink-0 items-center justify-center rounded-pill text-ink-muted transition-colors hover:bg-sunken hover:text-ink"
            >
              <X aria-hidden className="size-4" />
            </button>
          </div>

          {/* Description */}
          <p id="guide-tour-desc" className="m-0 text-dense leading-relaxed text-ink-muted">
            {currentStep.description}
          </p>

          {/* Optional helpful tip */}
          {currentStep.tip && (
            <div className="flex items-start gap-2 rounded-control bg-indigo-wash/70 px-3 py-2 text-caption leading-snug text-indigo-deep">
              <Lightbulb aria-hidden className="mt-0.5 size-3.5 shrink-0 text-indigo" />
              <span>{currentStep.tip}</span>
            </div>
          )}

          {/* Footer: step counter + navigation controls */}
          <div className="mt-1 flex items-center justify-between gap-2 border-t border-line pt-3">
            <div className="flex items-center gap-3">
              <span className="text-caption font-medium text-ink-muted tabular-nums">
                {index + 1} of {total}
              </span>
              {!isLast && (
                <button
                  type="button"
                  onClick={onClose}
                  className="text-caption font-medium text-ink-muted underline-offset-2 hover:text-ink hover:underline"
                >
                  Skip
                </button>
              )}
            </div>

            <div className="flex items-center gap-1.5">
              {!isFirst && (
                <button
                  type="button"
                  onClick={goPrev}
                  className="inline-flex h-9 items-center gap-1 rounded-pill px-3 text-dense font-medium text-ink-muted transition-colors hover:bg-sunken hover:text-ink"
                >
                  <ArrowLeft aria-hidden className="size-3.5" />
                  <span>Back</span>
                </button>
              )}
              <button
                type="button"
                onClick={goNext}
                className={cn(
                  "inline-flex h-9 items-center gap-1.5 rounded-pill px-4 text-dense font-semibold transition-colors",
                  isLast
                    ? "bg-positive text-surface hover:opacity-90"
                    : "bg-indigo text-surface hover:bg-indigo-hover",
                )}
              >
                <span>{isLast ? "Done" : "Next"}</span>
                {isLast ? <Check aria-hidden className="size-3.5" /> : <ArrowRight aria-hidden className="size-3.5" />}
              </button>
            </div>
          </div>
        </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}
