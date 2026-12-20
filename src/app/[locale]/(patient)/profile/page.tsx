"use client";

import React from "react";
import { usePageLocale } from "../../../usePageLocale";
import { PatientProfileEditor } from "../../../../components/profile/PatientProfileEditor";

export default function PatientProfilePage() {
  const locale = usePageLocale(undefined, "bn");
  return <PatientProfileEditor locale={locale} />;
}
