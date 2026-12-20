"use client";

import React, { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Compass } from "lucide-react";
import { Button } from "../ui/button";
import { GuideTourOverlay } from "./GuideTourOverlay";
import type { TourStep } from "./types";

export function GuideTourButton({
  steps,
  label = "Guide Tour",
  className,
}: {
  steps: TourStep[];
  label?: string;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  let tourParam: string | null = null;
  try {
    tourParam = useSearchParams()?.get("tour") ?? null;
  } catch {
    tourParam = null;
  }

  useEffect(() => {
    if (tourParam === "1") {
      setOpen(true);
    }
  }, [tourParam]);

  useEffect(() => {
    const onStart = () => setOpen(true);
    window.addEventListener("mw:start-guide-tour", onStart);
    return () => window.removeEventListener("mw:start-guide-tour", onStart);
  }, []);

  return (
    <>
      <Button
        type="button"
        variant="secondary"
        size="sm"
        onClick={() => setOpen(true)}
        className={className}
      >
        <span className="inline-flex items-center gap-1.5">
          <Compass aria-hidden className="size-4 shrink-0" />
          <span>{label}</span>
        </span>
      </Button>
      <GuideTourOverlay open={open} steps={steps} onClose={() => setOpen(false)} />
    </>
  );
}
