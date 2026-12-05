import React from "react";
import { RequireArea } from "../../../components/shell/RequireArea";

export default function PatientLayout({ children }: { children: React.ReactNode }) {
  return <RequireArea area="patient">{children}</RequireArea>;
}
