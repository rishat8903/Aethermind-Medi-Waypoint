"use client";

import React from "react";
import { usePageLocale } from "../../../usePageLocale";
import { DoctorProfileEditor } from "../../../../components/profile/DoctorProfileEditor";

export default function DoctorProfilePage() {
  const locale = usePageLocale(undefined, "en");
  return <DoctorProfileEditor locale={locale} />;
}
