"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell } from "lucide-react";
import { usePageLocale } from "../../app/usePageLocale";
import { t } from "../../i18n/format";
import { useConsents, useNotifications } from "../../api/queries/hooks";
import { fill } from "../../features/patient/display";
import { visibleNav } from "../../auth/nav";
import { useMe } from "../../auth/me";
import { cn } from "../../lib/cn";
import { buttonVariants } from "../ui/button";
import { LanguageSwitch } from "../LanguageSwitch/LanguageSwitch";
import { MusaidAiWidget } from "../AiAssistant/MusaidAiWidget";
import dynamic from "next/dynamic";
import { CircleUser } from "lucide-react";
import { NavGlyph } from "./icons";
import { Wordmark } from "./Mark";

const AccountMenu = dynamic(() => import("./AccountMenu").then((m) => m.AccountMenu), {
  ssr: false,
  loading: () => <span aria-hidden className="flex min-h-11 items-center px-2"><CircleUser className="size-6" /></span>,
});

export function PatientShell({ children }: { children: React.ReactNode }) {
  const locale = usePageLocale(undefined, "bn");
  const pathname = usePathname() ?? "";
  const { me } = useMe();
  const subPath = pathname.replace(/^\/(bn|en)(?=\/|$)/, "") || "/";
  const isFocus = subPath === "/triage" || subPath.startsWith("/triage/session/");
  const isSignedInPatient = Boolean(me && me.roles.includes("patient") && !isFocus);
  const notifications = useNotifications(isSignedInPatient);
  const consents = useConsents(isSignedInPatient);
  const unreadCount = (notifications.data?.results ?? []).filter((n) => !n.read_at && n.state !== "READ").length;
  const pendingConsentCount = (consents.data?.pending_requests ?? []).filter((r) => r.state === "PENDING").length;
  const items = isFocus ? [] : visibleNav(me, "patient");
  const mobileItems = items.filter((item) => !item.desktopOnly);
  const isCurrent = (href: string) => pathname === `/${locale}${href}` || pathname.startsWith(`/${locale}${href}/`);

  if (isFocus) {
    const exitHref = `/${locale}${me ? "/home" : ""}`;
    return (
      <div data-route-group="patient" data-shell="focus" className="flex min-h-dvh flex-col bg-paper">
        <a
          href="#main"
          className="sr-only focus-visible:not-sr-only focus-visible:fixed focus-visible:left-3 focus-visible:top-3 focus-visible:z-50 focus-visible:rounded-control focus-visible:bg-surface focus-visible:px-3 focus-visible:py-2 focus-visible:text-dense focus-visible:font-medium focus-visible:text-ink focus-visible:no-underline focus-visible:shadow-float"
        >
          {t(locale, "shell.skipToContent")}
        </a>
        <header className="sticky top-0 z-30 bg-paper/95 backdrop-blur-sm">
          <div className="mx-auto flex w-full max-w-[1040px] items-center justify-between gap-1.5 border-b border-line px-3 py-2.5 sm:gap-3 sm:px-6 sm:py-3">
            <Link href={exitHref} className="shrink-0 no-underline transition-opacity hover:opacity-80" aria-label="Medi Waypoint">
              <Wordmark />
            </Link>
            <div data-tour="patient-header-controls" className="flex shrink-0 items-center gap-1.5 sm:gap-2">
              <LanguageSwitch locale={locale} size="sm" />
              {!me && (
                <Link href={`/${locale}/login`} className={buttonVariants({ variant: "quiet", size: "sm", className: "whitespace-nowrap shrink-0 px-2.5 sm:px-4" })}>
                  {t(locale, "shell.signIn")}
                </Link>
              )}
              <Link href={exitHref} className={buttonVariants({ variant: "secondary", size: "sm", className: "whitespace-nowrap shrink-0 px-2.5 text-caption sm:px-4 sm:text-dense" })}>
                {t(locale, "shell.exitFocus")}
              </Link>
            </div>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-[1040px] flex-1 px-4 pt-4 pb-6 sm:px-6 lg:pt-5 lg:pb-8">
          {children}
        </main>
      </div>
    );
  }

  return (
    <div data-route-group="patient" className="flex min-h-dvh flex-col bg-paper">
      <a
        href="#main"
        className="sr-only focus-visible:not-sr-only focus-visible:fixed focus-visible:left-3 focus-visible:top-3 focus-visible:z-50 focus-visible:rounded-control focus-visible:bg-surface focus-visible:px-3 focus-visible:py-2 focus-visible:text-dense focus-visible:font-medium focus-visible:text-ink focus-visible:no-underline focus-visible:shadow-float"
      >
        {t(locale, "shell.skipToContent")}
      </a>
      <header className="sticky top-0 z-30 bg-paper/95 backdrop-blur-sm">
        <div className="mx-auto flex w-full max-w-[1040px] items-center justify-between gap-1.5 border-b border-line px-3 py-2.5 sm:gap-3 sm:px-6 sm:py-3">
          <Link href={`/${locale}${me ? "/home" : ""}`} className="shrink-0 no-underline transition-opacity hover:opacity-80" aria-label="Medi Waypoint">
            <Wordmark />
          </Link>
          {items.length > 0 && (
            <nav aria-label={t(locale, "shell.mainNav")} className="hidden items-center gap-1.5 lg:flex">
              {items.map((item) => (
                <Link
                  key={item.id}
                  href={`/${locale}${item.href}`}
                  aria-current={isCurrent(item.href) ? "page" : undefined}
                  className={cn(
                    "flex min-h-11 items-center rounded-pill px-4 text-dense no-underline transition-colors duration-[var(--motion-feedback-duration)]",
                    isCurrent(item.href) ? "bg-indigo-wash font-semibold text-indigo" : "font-medium text-ink hover:bg-sunken",
                  )}
                >
                  {t(locale, item.labelKey)}
                </Link>
              ))}
            </nav>
          )}
          <div data-tour="patient-header-controls" className="flex shrink-0 items-center gap-1 sm:gap-2">
            <LanguageSwitch locale={locale} size="sm" />
            {me ? (
              <>
                <Link
                  href={`/${locale}/notifications`}
                  aria-label={t(locale, "nav.notifications")}
                  className="relative flex size-9 items-center justify-center rounded-pill transition-colors hover:bg-sunken sm:size-11"
                >
                  <Bell aria-hidden className="size-5" />
                  {unreadCount > 0 && (
                    <>
                      <span aria-hidden="true" className="absolute end-2 top-2 size-2 rounded-pill bg-indigo" />
                      <span className="sr-only">{fill(t(locale, "shell.unreadNotifications"), { n: unreadCount })}</span>
                    </>
                  )}
                </Link>
                <div className="relative">
                  <AccountMenu
                    me={me}
                    locale={locale}
                    area="patient"
                    extraItems={[
                      { href: "/rides", label: t(locale, "nav.rides") },
                      { href: "/profile", label: t(locale, "nav.profile") },
                      { href: "/consents", label: t(locale, "nav.consents") },
                    ]}
                  />
                  {pendingConsentCount > 0 && (
                    <>
                      <span aria-hidden="true" className="pointer-events-none absolute end-1 top-1 size-2 rounded-pill bg-indigo" />
                      <span className="sr-only">{fill(t(locale, "shell.pendingConsents"), { n: pendingConsentCount })}</span>
                    </>
                  )}
                </div>
              </>
            ) : (
              <Link href={`/${locale}/login`} className={buttonVariants({ variant: "secondary", size: "sm" })}>
                {t(locale, "shell.signIn")}
              </Link>
            )}
          </div>
        </div>
      </header>

      <main
        id="main"
        className={cn(
          "mx-auto w-full max-w-[1040px] flex-1 px-4 pt-5 pb-8 sm:px-6",
          items.length > 0 && (isSignedInPatient ? "pb-36 lg:pb-24" : "pb-24 lg:pb-10"),
        )}
      >
        {children}
      </main>

      {isSignedInPatient && <MusaidAiWidget roleArea="patient" locale={locale} />}

      {mobileItems.length > 0 && (
        <nav aria-label={t(locale, "shell.mainNav")} className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-line bg-surface/95 px-2 pt-1.5 pb-[max(0.375rem,env(safe-area-inset-bottom))] backdrop-blur-sm lg:hidden">
          {mobileItems.map((item) => (
            <Link
              key={item.id}
              href={`/${locale}${item.href}`}
              aria-current={isCurrent(item.href) ? "page" : undefined}
              className={cn(
                "flex min-h-14 flex-col items-center justify-center gap-0.5 rounded-[14px] text-caption no-underline transition-colors",
                isCurrent(item.href) ? "bg-indigo-wash font-semibold text-indigo" : "text-ink-muted hover:bg-sunken/60",
              )}
            >
              <NavGlyph icon={item.icon} />
              <span>{t(locale, item.labelKey)}</span>
            </Link>
          ))}
        </nav>
      )}
    </div>
  );
}
