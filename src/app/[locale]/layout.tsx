import React from "react";
import type { Metadata } from "next";
import { Hind_Siliguri, Tiro_Bangla } from "next/font/google";
import "../globals.css";
import { Toaster } from "../../components/Toast/Toast";
import { AppProviders } from "../../api/queries/provider";
import { resolveSyncLocale, type LocaleLayoutProps } from "../resolveLocale";

export async function generateMetadata({ params }: LocaleLayoutProps): Promise<Metadata> {
  const resolved =
    params && typeof (params as Promise<unknown>).then === "function"
      ? await params
      : params;
  const locale = resolveSyncLocale(resolved, "bn");
  return {
    title:
      locale === "bn"
        ? "Medi Waypoint — স্বাস্থ্যসেবা, ট্রায়াজ ও রেফারেল"
        : "Medi Waypoint — Healthcare Triage & Referrals",
    description:
      locale === "bn"
        ? "বাংলাদেশের রোগী, ডাক্তার ও হাসপাতালের জন্য নিরাপদ স্বাস্থ্য ট্রায়াজ, অ্যাপয়েন্টমেন্ট ও রেফারেল প্ল্যাটফর্ম।"
        : "Safe healthcare triage, appointments, and clinical referrals for patients, clinicians, and hospitals in Bangladesh.",
  };
}

const hindSiliguri = Hind_Siliguri({
  subsets: ["bengali", "latin"],
  weight: ["400", "500", "600"],
  display: "swap",
  variable: "--font-hind-siliguri",
});

const tiroBangla = Tiro_Bangla({
  subsets: ["bengali", "latin"],
  weight: "400",
  display: "swap",
  variable: "--font-tiro-bangla",
});

export default async function LocaleRootLayout({
  children,
  params,
}: LocaleLayoutProps) {
  const resolved =
    params && typeof (params as Promise<unknown>).then === "function"
      ? await params
      : params;
  const locale = resolveSyncLocale(resolved, "bn");
  return (
    <html
      lang={locale}
      data-scroll-behavior="smooth"
      className={`${hindSiliguri.variable} ${tiroBangla.variable}`}
      suppressHydrationWarning
    >
      <body suppressHydrationWarning>
        <AppProviders>
          <Toaster>
            {children}
          </Toaster>
        </AppProviders>
      </body>
    </html>
  );
}
