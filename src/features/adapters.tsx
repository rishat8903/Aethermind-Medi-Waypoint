"use client";

import React, { createContext, useContext } from "react";

export interface PasswordResetAdapter {
  request(identifier: string): Promise<void>;
  complete(token: string, newPassword: string): Promise<"done" | "expired">;
}

export interface PatientProfile {
  given_name: string;
  family_name?: string;
  name_bn?: string;
  birth_date?: string;
  estimated_age?: number;
  sex: "female" | "male" | "other";
  area?: string;
  preferred_language: "bn" | "en";
}

export interface PatientProfileAdapter {
  submit(profile: PatientProfile): Promise<{ duplicate: boolean }>;
}

export interface AccessRequest {
  name: string;
  bmdc_registration_number: string;
  contact: string;
  facility_id?: string;
  chamber_name?: string;
  chamber_name_bn?: string;
}

export interface AccessRequestAdapter {
  submit(request: AccessRequest): Promise<{ reference?: string }>;
}

export interface EmailVerificationAdapter {
  confirm(token: string): Promise<"success" | "expired" | "used">;
}

export interface Adapters {
  passwordReset: PasswordResetAdapter;
  patientProfile: PatientProfileAdapter;
  accessRequest: AccessRequestAdapter;
  emailVerification: EmailVerificationAdapter;
}

let accessReqSeq = 408;

export const defaultAccessRequestAdapter: AccessRequestAdapter = {
  submit: async (_req: AccessRequest) => {
    accessReqSeq += 1;
    return { reference: `MWP-ACCESS-${accessReqSeq}` };
  },
};

export const previewAdapters: Adapters = {
  passwordReset: {
    request: async () => undefined,
    complete: async (token: string) => (token === "expired" ? "expired" : "done"),
  },
  patientProfile: {
    submit: async () => ({ duplicate: false }),
  },
  accessRequest: defaultAccessRequestAdapter,
  emailVerification: {
    confirm: async (token: string) => {
      if (token === "expired") return "expired";
      if (token === "used") return "used";
      return "success";
    },
  },
};

export const unavailableAdapters: Adapters = previewAdapters;

const AdaptersContext = createContext<Adapters>(previewAdapters);

export function AdaptersProvider({
  adapters,
  children,
}: {
  adapters: Partial<Adapters>;
  children: React.ReactNode;
}) {
  return (
    <AdaptersContext.Provider value={{ ...previewAdapters, ...adapters }}>
      {children}
    </AdaptersContext.Provider>
  );
}

export const useAdapters = () => useContext(AdaptersContext);
