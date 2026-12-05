"use client";

import React, { useEffect } from "react";
import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { usePageLocale } from "../../app/usePageLocale";
import { t } from "../../i18n/format";
import { canEnter, isOpenPath, type Area } from "../../auth/access";
import { useMe } from "../../auth/me";
import { setDemoRole } from "../../data/mockClient";
import { DEMO_USERS, type DemoRoleKey } from "../../data/fixtures";
import { queryKeys } from "../../api/queries";
import { Skeleton } from "../ui/states";
import { PatientShell } from "./PatientShell";

const WorkspaceShell = dynamic(() => import("./WorkspaceShell").then((m) => m.WorkspaceShell), {
  loading: () => (
    <div className="mx-auto max-w-md p-6">
      <Skeleton />
    </div>
  ),
});

function defaultRoleForArea(area: Area, subPath: string): DemoRoleKey {
  if (area === "patient") return "patient";
  if (area === "admin") return "admin";
  if (subPath.startsWith("/referrals/incoming")) return "receiving";
  return "clinician";
}

export function RequireArea({ area, children }: { area: Area; children: React.ReactNode }) {
  const locale = usePageLocale(undefined, area === "patient" ? "bn" : "en");
  const pathname = usePathname() ?? "";
  const qc = useQueryClient();
  const { me, isLoading } = useMe();

  const subPath = pathname.replace(/^\/(bn|en)(?=\/|$)/, "") || "/";
  const signedOutAllowed = area === "patient" && isOpenPath(subPath);
  const needsRoleSwitch = !isLoading && (!me || !canEnter(me, area)) && !signedOutAllowed;

  useEffect(() => {
    if (needsRoleSwitch) {
      const target = defaultRoleForArea(area, subPath);
      setDemoRole(target);
      qc.setQueryData(queryKeys.me, DEMO_USERS[target]);
      qc.invalidateQueries();
    }
  }, [needsRoleSwitch, area, subPath, qc]);

  if (isLoading || needsRoleSwitch) {
    return (
      <div className="mx-auto max-w-md p-6">
        <Skeleton label={t(locale, "shell.loading")} />
      </div>
    );
  }
  if (!me) return <PatientShell>{children}</PatientShell>;
  return area === "patient" ? <PatientShell>{children}</PatientShell> : <WorkspaceShell me={me} area={area}>{children}</WorkspaceShell>;
}
