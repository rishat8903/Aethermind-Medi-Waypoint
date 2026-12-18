"use client";

import "../../i18n/landing";
import React, { useEffect, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { ChevronDown, Menu, Stethoscope, User } from "lucide-react";
import { usePageLocale } from "../../app/usePageLocale";
import { t } from "../../i18n/format";
import { landingFor } from "../../auth/access";
import { useMe } from "../../auth/me";
import { cn } from "../../lib/cn";
import { buttonVariants } from "../ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "../ui/overlays";
import { LanguageSwitch } from "../LanguageSwitch/LanguageSwitch";
import { Wordmark } from "./Mark";

const MobileMenu = dynamic(() => import("./MobileMenu").then((m) => m.MobileMenu), {
  ssr: false,
  loading: () => <span aria-hidden className="flex size-11 items-center justify-center"><Menu className="size-5" /></span>,
});

const SECTIONS = [
  { id: "how", key: "landing.nav.how" },
  { id: "features", key: "landing.nav.features" },
  { id: "safety", key: "landing.nav.safety" },
  { id: "for-doctors", key: "landing.nav.forDoctors" },
] as const;

export function PublicHeader() {
  const locale = usePageLocale(undefined, "bn");
  const pathname = usePathname() ?? "";
  const { me } = useMe();
  const isLanding = /^\/(bn|en)\/?$/.test(pathname);
  const landing = me ? landingFor(me) : null;
  const homeHref = landing?.kind === "home" ? `/${locale}${landing.path}` : `/${locale}/login/choose`;
  const sections = SECTIONS.map((s) => ({ id: s.id, href: `#${s.id}`, label: t(locale, s.key) }));

  const [activeId, setActiveId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (!isLanding || typeof window === "undefined") return;

    const onScroll = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      setProgress(scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });

    if (typeof IntersectionObserver === "undefined") {
      return () => window.removeEventListener("scroll", onScroll);
    }

    const targets = SECTIONS.map((s) => document.getElementById(s.id)).filter(Boolean) as HTMLElement[];
    const obs = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]?.target.id) {
          setActiveId(visible[0].target.id);
        }
      },
      { rootMargin: "-20% 0px -65% 0px", threshold: 0 },
    );
    targets.forEach((el) => obs.observe(el));

    return () => {
      window.removeEventListener("scroll", onScroll);
      obs.disconnect();
    };
  }, [isLanding]);

  return (
    <header className="sticky top-0 z-30 bg-paper/95 backdrop-blur-sm transition-colors duration-[var(--motion-state-duration)]">
      <div className="mx-auto w-full max-w-[1200px] px-4 sm:px-6">
        <div className="relative flex items-center justify-between gap-2 border-b border-line py-3.5 sm:gap-4">
          <Link
            href={`/${locale}`}
            className="shrink-0 rounded-control py-1 no-underline transition-opacity duration-[var(--motion-feedback-duration)] hover:opacity-80"
            aria-label="Medi Waypoint"
          >
            <Wordmark />
          </Link>
          {isLanding && (
            <nav aria-label={t(locale, "landing.nav.label")} className="hidden items-center gap-1.5 lg:flex">
              {sections.map((s) => {
                const isActive = activeId === s.id;
                return (
                  <a
                    key={s.href}
                    href={s.href}
                    aria-current={isActive ? "location" : undefined}
                    className={cn(
                      "flex min-h-11 items-center rounded-pill px-4 text-dense no-underline transition-colors duration-[var(--motion-feedback-duration)]",
                      isActive
                        ? "bg-indigo-wash font-semibold text-indigo"
                        : "font-medium text-ink hover:bg-sunken hover:text-indigo",
                    )}
                  >
                    {s.label}
                  </a>
                );
              })}
            </nav>
          )}
          <div className="flex shrink-0 items-center gap-2">
            <LanguageSwitch locale={locale} />
            {me ? (
              <Link
                href={homeHref}
                className={buttonVariants({
                  variant: isLanding ? "secondary" : "primary",
                })}
              >
                {t(locale, "shell.goHome")}
              </Link>
            ) : (
              <>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <button
                      type="button"
                      className={cn(
                        buttonVariants({ variant: "quiet" }),
                        "hidden appearance-none border-0 md:inline-flex",
                      )}
                    >
                      <span>{t(locale, "shell.signIn")}</span>
                      <ChevronDown aria-hidden className="size-4" />
                    </button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end">
                    <DropdownMenuItem asChild>
                      <Link href={`/${locale}/login`} className="font-medium text-ink no-underline">
                        <User aria-hidden className="size-4 text-indigo" />
                        <span>{t(locale, "shell.patientSignIn")}</span>
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href={`/${locale}/login/staff`} className="font-medium text-ink no-underline">
                        <Stethoscope aria-hidden className="size-4 text-indigo" />
                        <span>{t(locale, "shell.doctorStaffSignIn")}</span>
                      </Link>
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
                <Link
                  href={`/${locale}/register`}
                  className={cn(buttonVariants({ variant: "primary" }), "hidden md:inline-flex")}
                >
                  {t(locale, "shell.getStarted")}
                </Link>
              </>
            )}
            {isLanding && (
              <div className="lg:hidden">
                <MobileMenu locale={locale} signedIn={!!me} sections={sections} />
              </div>
            )}
          </div>
          {isLanding && (
            <span
              aria-hidden="true"
              className="pointer-events-none absolute inset-x-0 -bottom-px h-[2px] origin-left bg-indigo transition-transform duration-150 ease-out"
              style={{ transform: `scaleX(${progress})` }}
            />
          )}
        </div>
      </div>
    </header>
  );
}
