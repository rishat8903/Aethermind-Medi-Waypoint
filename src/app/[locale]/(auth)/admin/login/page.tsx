import React, { Suspense } from "react";
import type { Metadata } from "next";
import { StaffSignIn } from "../../../../../components/auth/StaffSignIn";

export const metadata: Metadata = { robots: { index: false, follow: false }, title: "Medi Waypoint" };

export default function AdminLoginPage() {
  return (
    <Suspense>
      <StaffSignIn admin />
    </Suspense>
  );
}
