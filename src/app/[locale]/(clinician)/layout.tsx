import React from "react";
import { RequireArea } from "../../../components/shell/RequireArea";
import { OfflineSyncBar } from "../../../components/offline/OfflineSyncBar";

export default function ClinicianLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireArea area="clinical">
      <OfflineSyncBar />
      {children}
    </RequireArea>
  );
}
