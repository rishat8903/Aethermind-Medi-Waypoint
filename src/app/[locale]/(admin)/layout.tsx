import React from "react";
import { RequireArea } from "../../../components/shell/RequireArea";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <RequireArea area="admin">{children}</RequireArea>;
}
