"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { MapPin, CheckCircle2 } from "lucide-react";
import type { Locale } from "../../i18n/config";
import { ApiError } from "../../api/client";
import { useProfile, useUpdateProfile } from "../../api/queries/hooks";
import { useAuth } from "../../auth/me";
import { AreaPicker } from "../AreaPicker/AreaPicker";
import { Button, buttonVariants } from "../ui/button";
import { Field, Input, Select } from "../ui/field";
import { Alert, ErrorState, Skeleton } from "../ui/states";
import { PageHeader, Panel } from "../ui/surfaces";

export function PatientProfileEditor({ locale }: { locale: Locale }) {
  const isBn = locale === "bn";
  const profile = useProfile();
  const update = useUpdateProfile();
  const { refreshMe } = useAuth();

  const [givenName, setGivenName] = useState("");
  const [familyName, setFamilyName] = useState("");
  const [nameBn, setNameBn] = useState("");
  const [phone, setPhone] = useState("");
  const [sex, setSex] = useState<"male" | "female" | "other" | "unknown">("unknown");
  const [birthDate, setBirthDate] = useState("");
  const [estimatedAge, setEstimatedAge] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<"bn" | "en">("bn");
  const [areaId, setAreaId] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const p = profile.data?.patient;
    const u = profile.data?.user;
    if (!p || !u) return;
    setGivenName(p.given_name || "");
    setFamilyName(p.family_name || "");
    setNameBn(p.name_bn || "");
    setPhone(p.phone || "");
    setSex(p.sex || "unknown");
    setBirthDate(p.birth_date || "");
    setEstimatedAge(p.estimated_age != null ? String(p.estimated_age) : "");
    setPreferredLanguage(u.preferred_language === "en" ? "en" : "bn");
    setAreaId(p.area?.id ?? null);
  }, [profile.data]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaved(false);
    setErrorMsg(null);
    if (!givenName.trim()) {
      setErrorMsg(isBn ? "আপনার নাম লিখুন।" : "Please enter your first name.");
      return;
    }
    try {
      await update.mutateAsync({
        given_name: givenName.trim(),
        family_name: familyName.trim(),
        name_bn: nameBn.trim(),
        phone: phone.trim() || null,
        sex,
        birth_date: birthDate || null,
        estimated_age: estimatedAge.trim() ? Number(estimatedAge) : null,
        preferred_language: preferredLanguage,
        area_id: areaId,
      });
      await refreshMe();
      setSaved(true);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : isBn
            ? "প্রোফাইল সংরক্ষণ করা যায়নি। আবার চেষ্টা করুন।"
            : "Could not save your profile. Please try again.",
      );
    }
  }

  if (profile.isLoading) {
    return <Skeleton label={isBn ? "প্রোফাইল লোড হচ্ছে..." : "Loading profile..."} className="h-64" />;
  }
  if (profile.isError) {
    return (
      <ErrorState
        message={isBn ? "প্রোফাইল লোড করা যায়নি।" : "Could not load your profile."}
        locale={locale}
        onRetry={() => profile.refetch()}
      />
    );
  }

  const savedArea = profile.data?.patient?.area;

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5">
      <PageHeader
        serif
        title={isBn ? "আমার প্রোফাইল ও এলাকা" : "My Profile & Location"}
        context={
          isBn
            ? "আপনার এলাকা সংরক্ষণ করলে ট্রায়াজের পর সবচেয়ে কাছের সঠিক বিশেষজ্ঞ ডাক্তার স্বয়ংক্রিয়ভাবে সুপারিশ করা হবে।"
            : "Save your division, district, and upazila so Medi Waypoint automatically recommends the nearest matching specialist after triage."
        }
      />

      {saved && (
        <Alert
          tone="positive"
          title={isBn ? "প্রোফাইল সফলভাবে সংরক্ষিত হয়েছে।" : "Profile saved successfully."}
          action={
            <Link href={`/${locale}/doctors`} className="text-dense font-semibold text-indigo underline underline-offset-2">
              {isBn ? "কাছের ডাক্তার দেখুন" : "Browse nearest doctors"}
            </Link>
          }
        />
      )}
      {errorMsg && <Alert tone="attention" title={errorMsg} />}

      <form onSubmit={handleSubmit} className="flex flex-col gap-5">
        <Panel title={isBn ? "ব্যক্তিগত তথ্য" : "Personal Details"}>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label={isBn ? "নামের প্রথম অংশ" : "First / Given name"} required locale={locale}>
              {(p) => <Input {...p} value={givenName} onChange={(e) => setGivenName(e.target.value)} />}
            </Field>
            <Field label={isBn ? "পদবি / শেষ অংশ" : "Last / Family name"} locale={locale}>
              {(p) => <Input {...p} value={familyName} onChange={(e) => setFamilyName(e.target.value)} />}
            </Field>
            <Field label={isBn ? "বাংলায় নাম" : "Name in Bangla"} locale={locale}>
              {(p) => <Input {...p} value={nameBn} onChange={(e) => setNameBn(e.target.value)} placeholder="যেমন: করিম আহমেদ" />}
            </Field>
            <Field label={isBn ? "ফোন নম্বর" : "Phone number"} locale={locale}>
              {(p) => <Input {...p} type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+8801XXXXXXXXX" />}
            </Field>
            <Field label={isBn ? "লিঙ্গ" : "Sex"} locale={locale}>
              {(p) => (
                <Select {...p} value={sex} onChange={(e) => setSex(e.target.value as typeof sex)}>
                  <option value="unknown">{isBn ? "উল্লেখ নেই" : "Not specified"}</option>
                  <option value="male">{isBn ? "পুরুষ" : "Male"}</option>
                  <option value="female">{isBn ? "নারী" : "Female"}</option>
                  <option value="other">{isBn ? "অন্যান্য" : "Other"}</option>
                </Select>
              )}
            </Field>
            <Field label={isBn ? "পছন্দের ভাষা" : "Preferred language"} locale={locale}>
              {(p) => (
                <Select {...p} value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value as "bn" | "en")}>
                  <option value="bn">বাংলা</option>
                  <option value="en">English</option>
                </Select>
              )}
            </Field>
            <Field label={isBn ? "জন্ম তারিখ" : "Date of birth"} locale={locale}>
              {(p) => <Input {...p} type="date" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} />}
            </Field>
            <Field label={isBn ? "আনুমানিক বয়স (বছর)" : "Estimated age (years)"} locale={locale}>
              {(p) => (
                <Input
                  {...p}
                  type="number"
                  min={0}
                  max={130}
                  value={estimatedAge}
                  onChange={(e) => setEstimatedAge(e.target.value)}
                />
              )}
            </Field>
          </div>
        </Panel>

        <Panel title={isBn ? "আপনার অবস্থান (কাছের ডাক্তার খুঁজতে)" : "Your Location (for Nearest Doctor Matching)"}>
          <div className="flex flex-col gap-4">
            {savedArea && (
              <div className="flex items-center gap-2 rounded-control bg-indigo-wash px-3.5 py-2.5 text-dense text-indigo">
                <MapPin aria-hidden className="size-4 shrink-0" />
                <span>
                  {isBn ? "বর্তমান সংরক্ষিত এলাকা: " : "Current saved location: "}
                  <strong>{isBn ? savedArea.label_bn : savedArea.label_en}</strong>
                </span>
              </div>
            )}
            <AreaPicker
              locale={locale}
              initialDivisionId={savedArea?.division_id}
              initialDistrictId={savedArea?.district_id}
              initialUpazilaId={savedArea?.upazila_id}
              onChange={setAreaId}
            />
          </div>
        </Panel>

        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" size="lg" loading={update.isPending} loadingLabel={isBn ? "সংরক্ষণ হচ্ছে..." : "Saving..."}>
            <CheckCircle2 aria-hidden className="size-4" />
            {isBn ? "প্রোফাইল সংরক্ষণ করুন" : "Save profile"}
          </Button>
          <Link href={`/${locale}/home`} className={buttonVariants({ variant: "secondary", size: "lg" })}>
            {isBn ? "হোমে ফিরে যান" : "Back to home"}
          </Link>
        </div>
      </form>
    </div>
  );
}
