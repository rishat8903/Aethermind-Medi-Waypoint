"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";
import { usePageLocale } from "../app/usePageLocale";
import { landingFor, resolveNext } from "./access";
import { getLastArea } from "./lastArea";
import type { UserMe } from "./types";

export function useSignInRedirect() {
  const router = useRouter();
  const params = useSearchParams();
  const locale = usePageLocale(undefined, "bn");

  return useCallback(
    (me: UserMe): "redirected" | "none" => {
      const next = resolveNext(params?.get("next"), me);
      if (next) {
        router.replace(next);
        return "redirected";
      }
      const landing = landingFor(me, getLastArea());
      if (landing.kind === "none") return "none";
      const nextParam = params?.get("next");
      router.replace(
        landing.kind === "home"
          ? `/${locale}${landing.path}`
          : `/${locale}/login/choose${nextParam ? `?next=${encodeURIComponent(nextParam)}` : ""}`,
      );
      return "redirected";
    },
    [router, params, locale],
  );
}
