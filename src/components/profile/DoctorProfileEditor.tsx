"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, CheckCircle2, Stethoscope } from "lucide-react";
import type { Locale } from "../../i18n/config";
import { ApiError } from "../../api/client";
import { useProfile, useSpecialties, useUpdateProfile } from "../../api/queries/hooks";
import { useAuth } from "../../auth/me";
import { pickName } from "../../features/patient/display";
import { Button, buttonVariants } from "../ui/button";
import { Field, Input, Select } from "../ui/field";
import { Alert, ErrorState, Skeleton } from "../ui/states";
import { PageHeader, Panel } from "../ui/surfaces";
import { cn } from "../../lib/cn";

interface SpecialtyOption {
  id: string;
  code: string;
  name_en: string;
  name_bn: string;
}

const TIER_OPTIONS = [
  { value: "medical_officer", en: "Medical Officer (MBBS)", bn: "মেডিকেল অফিসার (এমবিবিএস)" },
  { value: "specialist", en: "Specialist / Consultant", bn: "বিশেষজ্ঞ / কনসালটেন্ট" },
  { value: "senior", en: "Senior Consultant / Associate Professor", bn: "সিনিয়র কনসালটেন্ট / সহযোগী অধ্যাপক" },
  { value: "professor", en: "Professor", bn: "অধ্যাপক" },
] as const;

export function DoctorProfileEditor({ locale }: { locale: Locale }) {
  const isBn = locale === "bn";
  const profile = useProfile();
  const specialtiesQuery = useSpecialties();
  const update = useUpdateProfile();
  const { refreshMe } = useAuth();

  const [name, setName] = useState("");
  const [nameBn, setNameBn] = useState("");
  const [designation, setDesignation] = useState("");
  const [qualifications, setQualifications] = useState("");
  const [tier, setTier] = useState<"medical_officer" | "specialist" | "senior" | "professor">("specialist");
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [saved, setSaved] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const prac = profile.data?.practitioner;
    if (!prac) return;
    setName(prac.name || "");
    setNameBn(prac.name_bn || "");
    setDesignation(prac.designation || "");
    setQualifications(prac.qualifications || "");
    setTier(prac.tier || "specialist");
    setSelectedCodes(prac.specialty_codes || []);
  }, [profile.data]);

  function toggleSpecialty(code: string) {
    setSelectedCodes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code],
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaved(false);
    setErrorMsg(null);
    if (!name.trim()) {
      setErrorMsg(isBn ? "আপনার নাম লিখুন।" : "Please enter your name.");
      return;
    }
    if (selectedCodes.length === 0) {
      setErrorMsg(isBn ? "কমপক্ষে একটি বিশেষত্ব নির্বাচন করুন।" : "Please select at least one specialty.");
      return;
    }
    try {
      await update.mutateAsync({
        practitioner_name: name.trim(),
        practitioner_name_bn: nameBn.trim(),
        designation: designation.trim(),
        qualifications: qualifications.trim(),
        tier,
        specialty_codes: selectedCodes,
      });
      await refreshMe();
      setSaved(true);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : isBn
            ? "ডাক্তার প্রোফাইল সংরক্ষণ করা যায়নি।"
            : "Could not save your clinician profile.",
      );
    }
  }

  if (profile.isLoading) {
    return <Skeleton label={isBn ? "প্রোফাইল লোড হচ্ছে..." : "Loading profile..."} className="h-64" />;
  }
  if (profile.isError) {
    return (
      <ErrorState
        message={isBn ? "প্রোফাইল লোড করা যায়নি।" : "Could not load clinician profile."}
        locale={locale}
        onRetry={() => profile.refetch()}
      />
    );
  }

  const prac = profile.data?.practitioner;
  if (!prac) {
    return (
      <div className="mx-auto max-w-2xl">
        <Alert
          tone="info"
          title={
            isBn
              ? "এই অ্যাকাউন্টের সাথে কোনো চিকিৎসক প্রোফাইল যুক্ত নেই।"
              : "No clinician profile is linked to this account."
          }
        />
      </div>
    );
  }

  const allSpecialties = (specialtiesQuery.data ?? []) as SpecialtyOption[];

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-5">
      <PageHeader
        serif
        title={isBn ? "চিকিৎসক প্রোফাইল ও বিশেষত্ব" : "Clinician Profile & Specialties"}
        context={
          isBn
            ? "আপনার প্রোফাইল ও বিশেষত্ব হালনাগাদ করুন। নির্বাচিত প্রতিটি বিশেষত্ব রোগীদের ডাক্তার খোঁজার তালিকায় ও ট্রায়াজ রেফারেলে যুক্ত হবে।"
            : "Update your professional profile and specialties. Every selected specialty becomes discoverable in patient triage referrals and doctor search with open slots."
        }
      />

      {saved && (
        <Alert
          tone="positive"
          title={
            isBn
              ? "আপনার চিকিৎসক প্রোফাইল ও বিশেষত্ব সংরক্ষিত হয়েছে।"
              : "Your clinician profile and specialties have been saved."
          }
        />
      )}
      {errorMsg && <Alert tone="attention" title={errorMsg} />}

      <div className="flex flex-wrap items-center gap-3 rounded-panel border border-line bg-sunken/70 px-4 py-3 text-dense text-ink">
        <span className="inline-flex items-center gap-1.5 font-semibold">
          <Stethoscope aria-hidden className="size-4 text-indigo" />
          BMDC: {prac.registration_number}
        </span>
        {prac.facility && (
          <span className="inline-flex items-center gap-1.5 text-ink-muted">
            <Building2 aria-hidden className="size-4 text-indigo" />
            {pickName(locale, prac.facility.name, prac.facility.name_bn)}
            {prac.facility.area && ` (${isBn ? prac.facility.area.label_bn : prac.facility.area.label_en})`}
          </span>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-5">
        <Panel title={isBn ? "পেশাগত তথ্য" : "Professional Information"}>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label={isBn ? "পূর্ণ নাম (ইংরেজি)" : "Full name (English)"} required locale={locale}>
              {(p) => <Input {...p} value={name} onChange={(e) => setName(e.target.value)} />}
            </Field>
            <Field label={isBn ? "পূর্ণ নাম (বাংলা)" : "Full name (Bangla)"} locale={locale}>
              {(p) => <Input {...p} value={nameBn} onChange={(e) => setNameBn(e.target.value)} placeholder="যেমন: ডাঃ আনিসুর রহমান" />}
            </Field>
            <Field label={isBn ? "পদবি" : "Designation"} locale={locale}>
              {(p) => <Input {...p} value={designation} onChange={(e) => setDesignation(e.target.value)} placeholder={isBn ? "যেমন: কনসালটেন্ট, হৃদরোগ" : "e.g., Consultant, Cardiology"} />}
            </Field>
            <Field label={isBn ? "শিক্ষাগত যোগ্যতা" : "Qualifications"} locale={locale}>
              {(p) => <Input {...p} value={qualifications} onChange={(e) => setQualifications(e.target.value)} placeholder="MBBS, FCPS, MD" />}
            </Field>
            <Field label={isBn ? "চিকিৎসক স্তর" : "Clinical tier"} locale={locale}>
              {(p) => (
                <Select {...p} value={tier} onChange={(e) => setTier(e.target.value as typeof tier)}>
                  {TIER_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {isBn ? opt.bn : opt.en}
                    </option>
                  ))}
                </Select>
              )}
            </Field>
          </div>
        </Panel>

        <Panel title={isBn ? "বিশেষত্ব নির্বাচন করুন" : "Select Specialties"}>
          <p className="m-0 mb-3 text-dense text-ink-muted">
            {isBn
              ? "আপনি যে বিশেষত্বগুলোতে রোগী দেখেন সেগুলো বেছে নিন (এক বা একাধিক):"
              : "Choose one or more specialties you practice at your active facility:"}
          </p>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {allSpecialties.map((spec) => {
              const checked = selectedCodes.includes(spec.code);
              return (
                <label
                  key={spec.code}
                  className={cn(
                    "flex cursor-pointer items-center gap-2.5 rounded-control border px-3 py-2.5 text-dense transition-colors",
                    checked
                      ? "border-indigo bg-indigo-wash font-semibold text-indigo"
                      : "border-line bg-paper text-ink hover:border-indigo/40",
                  )}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleSpecialty(spec.code)}
                    className="size-4 shrink-0 accent-indigo"
                  />
                  <span>{pickName(locale, spec.name_en, spec.name_bn)}</span>
                </label>
              );
            })}
          </div>
        </Panel>

        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" size="lg" loading={update.isPending} loadingLabel={isBn ? "সংরক্ষণ হচ্ছে..." : "Saving..."}>
            <CheckCircle2 aria-hidden className="size-4" />
            {isBn ? "প্রোফাইল সংরক্ষণ করুন" : "Save clinician profile"}
          </Button>
          <Link href={`/${locale}/dashboard`} className={buttonVariants({ variant: "secondary", size: "lg" })}>
            {isBn ? "কিউতে ফিরে যান" : "Back to queue"}
          </Link>
        </div>
      </form>
    </div>
  );
}
