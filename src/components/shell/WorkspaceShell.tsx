"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bell, CircleUser, Menu, Siren } from "lucide-react";
import { usePageLocale } from "../../app/usePageLocale";
import type { Locale } from "../../i18n/config";
import { t } from "../../i18n/format";
import type { Area } from "../../auth/access";
import { visibleNav } from "../../auth/nav";
import { IdleTimeout } from "../../auth/IdleTimeout";
import { useAuth } from "../../auth/me";
import type { UserMe } from "../../auth/types";
import { cn } from "../../lib/cn";
import { LanguageSwitch } from "../LanguageSwitch/LanguageSwitch";
import { MusaidAiWidget } from "../AiAssistant/MusaidAiWidget";
import { Button } from "../ui/button";
import { Dialog, DialogTrigger, SheetContent } from "../ui/overlays";
import { AccountMenu, roleLabel } from "./AccountMenu";
import { NavGlyph } from "./icons";
import { Mark } from "./Mark";

type WorkspaceArea = Exclude<Area, "patient">;

function facilityName(me: UserMe, locale: Locale): string {
  const f = me.active_facility;
  if (!f) return t(locale, me.roles.includes("platform_admin") ? "shell.allFacilities" : "shell.noFacility");
  return locale === "bn" && f.name_bn ? f.name_bn : f.name;
}

function SidebarContent({ me, locale, area, onNavigate }: { me: UserMe; locale: Locale; area: WorkspaceArea; onNavigate?: () => void }) {
  const pathname = usePathname() ?? "";
  const router = useRouter();
  const { signOut } = useAuth();
  const items = visibleNav(me, area);
  const main = items.filter((i) => !i.set_apart);
  const apart = items.filter((i) => i.set_apart);
  const current = (href: string) => pathname === `/${locale}${href}` || pathname.startsWith(`/${locale}${href}/`);

  const link = (item: (typeof items)[number]) => (
    <Link
      key={item.id}
      href={`/${locale}${item.href}`}
      onClick={onNavigate}
      aria-current={current(item.href) ? "page" : undefined}
      className={cn(
        "flex min-h-11 items-center gap-3 rounded-pill px-4 text-dense no-underline transition-colors duration-[var(--motion-feedback-duration)]",
        current(item.href) ? "bg-indigo font-semibold text-surface" : "text-brand-foreground/90 hover:bg-indigo/70 hover:text-surface",
        item.id === "emergency" && "border border-paddy",
      )}
    >
      <NavGlyph icon={item.icon} />
      <span>{t(locale, item.labelKey)}</span>
    </Link>
  );

  return (
    <div className="flex min-h-full flex-col gap-4 overflow-y-auto bg-brand p-4 text-brand-foreground">
      <div className="flex items-center gap-2.5 pe-10 ps-2 pt-1">
        <Mark tile />
        <p className="m-0 text-dense font-semibold">{facilityName(me, locale)}</p>
      </div>
      <nav aria-label={t(locale, "shell.mainNav")} className="flex flex-1 flex-col gap-1">
        <div data-tour="clinician-sidebar-nav" className="flex flex-col gap-1">
          {main.map(link)}
        </div>
        {apart.length > 0 && <hr className="my-2.5 border-0 border-t border-surface/15" />}
        {apart.length > 0 && (
          <div data-tour="clinician-emergency" className="flex flex-col gap-1">
            {apart.map(link)}
          </div>
        )}
      </nav>
      <div data-tour="clinician-sidebar-footer" className="flex shrink-0 flex-col gap-2.5 border-t border-surface/15 pt-3.5 pb-[max(0.5rem,env(safe-area-inset-bottom))]">
        <LanguageSwitch locale={locale} variant="on-brand" size="sm" fullWidth onChange={() => onNavigate?.()} />
        {area === "clinical" && me.roles.includes("clinician") && (
          <Link
            href={`/${locale}/doctor-profile`}
            onClick={onNavigate}
            aria-current={current("/doctor-profile") ? "page" : undefined}
            className={cn(
              "flex min-h-11 items-center gap-3 rounded-pill px-4 text-dense no-underline transition-colors",
              current("/doctor-profile")
                ? "bg-indigo font-semibold text-surface"
                : "text-brand-foreground/90 hover:bg-indigo/70 hover:text-surface",
            )}
          >
            <CircleUser aria-hidden className="size-5" />
            {t(locale, "nav.profile")}
          </Link>
        )}
        {area === "clinical" && (
          <Link
            href={`/${locale}/clinical-notifications`}
            onClick={onNavigate}
            aria-current={current("/clinical-notifications") ? "page" : undefined}
            className={cn(
              "flex min-h-11 items-center gap-3 rounded-pill px-4 text-dense no-underline transition-colors",
              current("/clinical-notifications")
                ? "bg-indigo font-semibold text-surface"
                : "text-brand-foreground/90 hover:bg-indigo/70 hover:text-surface",
            )}
          >
            <Bell aria-hidden className="size-5" />
            {t(locale, "nav.notifications")}
          </Link>
        )}
        <p className="m-0 px-3 text-caption">
          {me.display_name}
          <span className="block opacity-80">{roleLabel(me, locale)}</span>
        </p>

        <Button
          variant="on-brand"
          size="sm"
          onClick={async () => {
            await signOut();
            router.replace(`/${locale}/signed-out`);
          }}
        >
          {t(locale, "shell.signOut")}
        </Button>
      </div>
    </div>
  );
}

export function WorkspaceShell({ me, area, children }: { me: UserMe; area: WorkspaceArea; children: React.ReactNode }) {
  const locale = usePageLocale(undefined, "en");
  const pathname = usePathname() ?? "";
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const { signOut, refreshMe } = useAuth();
  const hasEmergency = visibleNav(me, area).some((i) => i.id === "emergency");

  if (/\/emergency(\/|$)/.test(pathname)) {
    return (
      <div data-route-group="focus" className="min-h-dvh bg-paper">
        <header className="flex items-center justify-between gap-2 border-b border-line bg-surface px-4 py-2">
          <p className="m-0 text-dense font-semibold">{facilityName(me, locale)}</p>
          <div className="flex items-center gap-3">
            <LanguageSwitch locale={locale} size="sm" />
            <Link href={`/${locale}/dashboard`} className="flex min-h-11 items-center text-dense text-indigo underline underline-offset-2">{t(locale, "emergencyForm.exit")}</Link>
          </div>
        </header>
        <main id="main" className="p-4">{children}</main>
        <IdleTimeout locale={locale} onStay={() => refreshMe()} onTimeout={async () => { await signOut(); router.replace(`/${locale}/signed-out?reason=expired`); }} />
      </div>
    );
  }

  return (
    <div data-route-group={area === "clinical" ? "clinician" : "admin"} className="min-h-dvh bg-paper lg:grid lg:grid-cols-[248px_1fr]">
      <a
        href="#main"
        className="sr-only focus-visible:not-sr-only focus-visible:fixed focus-visible:left-3 focus-visible:top-3 focus-visible:z-50 focus-visible:rounded-control focus-visible:bg-surface focus-visible:px-3 focus-visible:py-2 focus-visible:text-dense focus-visible:font-medium focus-visible:text-ink focus-visible:no-underline focus-visible:shadow-float"
      >
        {t(locale, "shell.skipToContent")}
      </a>
      <aside className="sticky top-0 hidden h-dvh lg:block">
        <SidebarContent me={me} locale={locale} area={area} />
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="flex items-center justify-between gap-2 border-b border-line bg-surface px-3 py-2 lg:hidden">
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button variant="quiet" aria-label={t(locale, "shell.menu")}>
                <Menu aria-hidden className="size-5" />
              </Button>
            </DialogTrigger>
            <SheetContent side="right" variant="brand" title={t(locale, "shell.menu")} closeLabel={t(locale, "common.close")} className="p-0">
              <SidebarContent me={me} locale={locale} area={area} onNavigate={() => setOpen(false)} />
            </SheetContent>
          </Dialog>
          <p className="m-0 min-w-0 flex-1 truncate text-dense font-semibold">{facilityName(me, locale)}</p>
          {hasEmergency && (
            <Link
              data-tour="clinician-emergency"
              href={`/${locale}/emergency`}
              aria-label={t(locale, "nav.emergency")}
              className="flex size-11 items-center justify-center rounded-control border border-signal text-signal"
            >
              <Siren aria-hidden className="size-5" />
            </Link>
          )}
          <div data-tour="clinician-sidebar-footer" className="flex items-center gap-2">
            <LanguageSwitch locale={locale} size="sm" />
            <AccountMenu
              me={me}
              locale={locale}
              area={area}
              extraItems={
                area === "clinical" && me.roles.includes("clinician")
                  ? [{ href: "/doctor-profile", label: t(locale, "nav.profile") }]
                  : []
              }
            />
          </div>
        </header>
        <main id="main" className={cn("min-w-0 flex-1 p-4 lg:p-6", area === "clinical" && "pb-28 lg:pb-24")}>
          {children}
        </main>
        {area === "clinical" && <MusaidAiWidget roleArea="clinical" locale={locale} />}
        <IdleTimeout
          locale={locale}
          onStay={() => refreshMe()}
          onTimeout={async () => {
            await signOut();
            router.replace(`/${locale}/signed-out?reason=expired`);
          }}
        />
      </div>
    </div>
  );
}
