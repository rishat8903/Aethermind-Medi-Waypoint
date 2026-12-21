"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import type { Locale } from "../../i18n/config";
import { cn } from "../../lib/cn";

export interface LanguageSwitchProps {
  locale: Locale;
  onChange?: (nextLocale: Locale) => void;

  skipNavigation?: boolean;
  variant?: "surface" | "on-brand";
  size?: "md" | "sm";
  fullWidth?: boolean;
  className?: string;
}

const OPTIONS: { value: Locale; label: string }[] = [
  { value: "bn", label: "বাংলা" },
  { value: "en", label: "English" },
];

export function LanguageSwitch({
  locale,
  onChange,
  skipNavigation = false,
  variant = "surface",
  size = "md",
  fullWidth = false,
  className,
}: LanguageSwitchProps) {
  let pathname: string | null = null;
  let router: ReturnType<typeof useRouter> | null = null;
  try {
    pathname = usePathname();
    router = useRouter();
  } catch {
    pathname = null;
    router = null;
  }

  function handleSelect(nextLocale: Locale) {
    onChange?.(nextLocale);
    if (!skipNavigation && pathname && router) {
      const search = typeof window !== "undefined" ? window.location.search : "";
      const segments = pathname.split("/").filter(Boolean);
      if (segments[0] === "bn" || segments[0] === "en") {
        segments[0] = nextLocale;
        router.push(`/${segments.join("/")}${search}`);
      } else {
        router.push(`/${nextLocale}${pathname === "/" ? "" : pathname}${search}`);
      }
    }
  }

  const onBrand = variant === "on-brand";

  return (
    <div
      role="group"
      aria-label="Language"
      className={cn(
        "inline-flex shrink-0 items-center gap-0.5 rounded-pill border",
        size === "sm" ? "p-0.5" : "p-1",
        onBrand ? "border-surface/20 bg-surface/10" : "border-line-strong bg-surface",
        fullWidth && "grid w-full grid-cols-2",
        className,
      )}
    >
      {OPTIONS.map((o) => {
        const active = locale === o.value;
        return (
          <button
            key={o.value}
            type="button"
            lang={o.value}
            aria-pressed={active}
            onClick={() => handleSelect(o.value)}
            className={cn(
              "appearance-none border-0 cursor-pointer rounded-pill transition-colors duration-[var(--motion-feedback-duration)]",
              size === "sm" ? "min-h-8 min-w-11 px-2 text-caption sm:min-w-14 sm:px-2.5" : "min-h-10 min-w-16 px-3 text-dense",
              fullWidth && "min-w-0 w-full",
              onBrand
                ? active
                  ? "bg-surface font-semibold text-brand"
                  : "bg-transparent text-brand-foreground/90 hover:bg-surface/15 hover:text-surface"
                : active
                  ? "bg-indigo font-semibold text-primary-foreground"
                  : "bg-transparent text-ink hover:bg-sunken",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
