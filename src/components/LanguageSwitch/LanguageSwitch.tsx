"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import type { Locale } from "../../i18n/config";
import { cn } from "../../lib/cn";

export interface LanguageSwitchProps {
  locale: Locale;
  onChange?: (nextLocale: Locale) => void;

  skipNavigation?: boolean;
}

const OPTIONS: { value: Locale; label: string }[] = [
  { value: "bn", label: "বাংলা" },
  { value: "en", label: "English" },
];

export function LanguageSwitch({ locale, onChange, skipNavigation = false }: LanguageSwitchProps) {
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

  return (
    <div role="group" aria-label="Language" className="inline-flex rounded-pill border border-line-strong bg-surface p-0.5">
      {OPTIONS.map((o) => (
        <button
          key={o.value}
          type="button"
          lang={o.value}
          aria-pressed={locale === o.value}
          onClick={() => handleSelect(o.value)}
          className={cn(
            "min-h-10 min-w-16 rounded-pill px-3 text-dense",
            locale === o.value ? "bg-indigo font-semibold text-primary-foreground" : "text-ink hover:bg-sunken",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
