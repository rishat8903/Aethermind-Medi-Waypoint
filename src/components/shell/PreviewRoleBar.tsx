"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { usePageLocale } from "../../app/usePageLocale";
import { setDemoRole } from "../../data/mockClient";
import { DEMO_USERS, type DemoRoleKey } from "../../data/fixtures";
import { queryKeys } from "../../api/queries";
import { cn } from "../../lib/cn";

const PRESETS: Array<{
  id: string;
  label: string;
  labelBn: string;
  role: DemoRoleKey | null;
  path: string;
  match: (sub: string) => boolean;
}> = [
  {
    id: "landing",
    label: "Landing",
    labelBn: "মূল পাতা",
    role: null,
    path: "",
    match: (sub) => sub === "/" || sub === "",
  },
  {
    id: "patient",
    label: "Patient",
    labelBn: "রোগী",
    role: "patient",
    path: "/home",
    match: (sub) => /^\/(home|triage|doctors|appointments|reports|consents)/.test(sub),
  },
  {
    id: "clinician",
    label: "Doctor",
    labelBn: "ডাক্তার",
    role: "clinician",
    path: "/dashboard",
    match: (sub) => /^\/(dashboard|patients(?!\/new)|referrals(?!\/incoming))/.test(sub),
  },
  {
    id: "receiving",
    label: "Receiving ER",
    labelBn: "হাসপাতাল",
    role: "receiving",
    path: "/referrals/incoming",
    match: (sub) => /^\/(referrals\/incoming|ed)/.test(sub),
  },
  {
    id: "staff",
    label: "CHW / Staff",
    labelBn: "স্বাস্থ্যকর্মী",
    role: "staff",
    path: "/patients/new",
    match: (sub) => sub === "/patients/new",
  },
  {
    id: "emergency",
    label: "Emergency",
    labelBn: "জরুরি",
    role: "clinician",
    path: "/emergency",
    match: (sub) => sub.startsWith("/emergency"),
  },
  {
    id: "admin",
    label: "Admin",
    labelBn: "অ্যাডমিন",
    role: "admin",
    path: "/facility",
    match: (sub) => /^\/(facility|schedules|capacity|staff)/.test(sub),
  },
];

export function PreviewRoleBar() {
  const locale = usePageLocale(undefined, "bn");
  const pathname = usePathname() ?? "";
  const router = useRouter();
  const qc = useQueryClient();
  const subPath = pathname.replace(/^\/(bn|en)(?=\/|$)/, "") || "/";

  function switchView(role: DemoRoleKey | null, targetPath: string) {
    setDemoRole(role);
    qc.setQueryData(queryKeys.me, role ? DEMO_USERS[role] : null);
    qc.invalidateQueries();
    router.push(`/${locale}${targetPath}`);
  }

  return (
    <div className="border-b border-surface/15 bg-brand text-brand-foreground">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-end gap-2 px-4 py-2 sm:px-6">
        <nav aria-label="Portal views" className="flex flex-wrap items-center gap-1.5">
          {PRESETS.map((item) => {
            const active = item.match(subPath);
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => switchView(item.role, item.path)}
                className={cn(
                  "cursor-pointer appearance-none rounded-pill border border-solid px-3 py-1 text-caption font-medium transition-colors",
                  active
                    ? "border-brand-accent bg-brand-accent font-semibold text-brand"
                    : "border-surface/30 bg-brand text-surface hover:border-surface/60 hover:bg-indigo"
                )}
              >
                {locale === "bn" ? item.labelBn : item.label}
              </button>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
