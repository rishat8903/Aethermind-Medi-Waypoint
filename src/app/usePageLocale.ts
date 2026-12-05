"use client";

import { useParams, usePathname } from "next/navigation";
import type { Locale } from "../i18n/config";
import { resolveSyncLocale } from "./resolveLocale";

export function usePageLocale(params: unknown, fallback: Locale): Locale {
  try {
    const routeParams = useParams<{ locale?: string }>();
    const raw = routeParams?.locale;
    const candidate = Array.isArray(raw) ? raw[0] : raw;
    if (candidate === "bn" || candidate === "en") {
      return candidate;
    }
  } catch {

  }

  try {
    const pathname = usePathname();
    if (pathname) {
      const firstSeg = pathname.split("/").filter(Boolean)[0];
      if (firstSeg === "bn" || firstSeg === "en") {
        return firstSeg;
      }
    }
  } catch {

  }

  return resolveSyncLocale(params, fallback);
}
