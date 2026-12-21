"use client";

import React, { useEffect, useState } from "react";
import { usePageLocale } from "../../../usePageLocale";
import { hasRole } from "../../../../auth/access";
import { useMe } from "../../../../auth/me";
import { EmptyState } from "../../../../components/ui/states";
import { PageHeader } from "../../../../components/ui/surfaces";

interface AgentSettingsForm {
  service_name: string;
  agent_name: string;
  greeting_bn: string;
  greeting_en: string;
  extra_rules: string;
  front_desk_number: string;
  front_desk_extension: string;
}

function getCsrfToken(): string {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

export default function AdminAgentSettingsPage() {
  const locale = usePageLocale(undefined, "en");
  const isBn = locale === "bn";
  const { me } = useMe();
  const isPlatformAdmin = hasRole(me, "platform_admin");
  const [form, setForm] = useState<AgentSettingsForm>({
    service_name: "",
    agent_name: "",
    greeting_bn: "",
    greeting_en: "",
    extra_rules: "",
    front_desk_number: "",
    front_desk_extension: "",
  });
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    if (!isPlatformAdmin) return;
    fetch("/api/v1/triage/admin/agent-settings", { credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d && setForm(d));
  }, [isPlatformAdmin]);

  if (!isPlatformAdmin) {
    return (
      <EmptyState
        message={
          isBn
            ? "কেবল প্ল্যাটফর্ম অ্যাডমিন এআই এজেন্ট সেটিংস পরিবর্তন করতে পারবেন।"
            : "Only a platform admin can configure AI voice agent settings."
        }
      />
    );
  }

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus(null);
    const res = await fetch("/api/v1/triage/admin/agent-settings", {
      method: "PATCH",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
      body: JSON.stringify(form),
    });
    setStatus(res.ok ? (isBn ? "সংরক্ষিত হয়েছে।" : "Saved.") : (isBn ? "সংরক্ষণ করা যায়নি।" : "Could not save settings. Check extension digits."));
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6 text-ink">
      <PageHeader
        title={isBn ? "এজেন্ট সেটিংস" : "Agent Settings"}
        context={
          isBn
            ? "অভিবাদন, ফ্রন্ট-ডেস্ক নম্বর, এক্সটেনশন এবং নিরাপত্তা নির্দেশিকা নির্ধারণ করুন"
            : "Configure greeting, desk number, extension, and guardrails"
        }
      />

      <form onSubmit={save} className="space-y-4 rounded-tile border border-line bg-surface p-4 sm:p-5">
        <label className="block space-y-1 text-dense">
          <span className="font-medium">Service name</span>
          <input
            value={form.service_name}
            onChange={(e) => setForm({ ...form, service_name: e.target.value })}
            className="min-h-12 w-full rounded-control border border-line-strong bg-paper px-3 text-body"
          />
        </label>

        <label className="block space-y-1 text-dense">
          <span className="font-medium">Agent name</span>
          <input
            value={form.agent_name}
            onChange={(e) => setForm({ ...form, agent_name: e.target.value })}
            className="min-h-12 w-full rounded-control border border-line-strong bg-paper px-3 text-body"
          />
        </label>

        <label className="block space-y-1 text-dense">
          <span className="font-medium">Bengali greeting</span>
          <textarea
            rows={3}
            value={form.greeting_bn}
            onChange={(e) => setForm({ ...form, greeting_bn: e.target.value })}
            className="w-full rounded-control border border-line-strong bg-paper p-3 text-body leading-relaxed"
          />
        </label>

        <label className="block space-y-1 text-dense">
          <span className="font-medium">English greeting</span>
          <textarea
            rows={3}
            value={form.greeting_en}
            onChange={(e) => setForm({ ...form, greeting_en: e.target.value })}
            className="w-full rounded-control border border-line-strong bg-paper p-3 text-body leading-relaxed"
          />
        </label>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label className="block space-y-1 text-dense">
            <span className="font-medium">Front-desk phone</span>
            <input
              value={form.front_desk_number}
              onChange={(e) => setForm({ ...form, front_desk_number: e.target.value })}
              className="min-h-12 w-full rounded-control border border-line-strong bg-paper px-3 text-body"
            />
          </label>
          <label className="block space-y-1 text-dense">
            <span className="font-medium">Extension (digits only)</span>
            <input
              inputMode="numeric"
              value={form.front_desk_extension}
              onChange={(e) => setForm({ ...form, front_desk_extension: e.target.value })}
              className="min-h-12 w-full rounded-control border border-line-strong bg-paper px-3 text-body"
            />
          </label>
        </div>

        <label className="block space-y-1 text-dense">
          <span className="font-medium">Extra guardrails (private)</span>
          <textarea
            rows={3}
            value={form.extra_rules}
            onChange={(e) => setForm({ ...form, extra_rules: e.target.value })}
            className="w-full rounded-control border border-line-strong bg-paper p-3 text-body"
          />
        </label>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
          <span className="text-dense text-ink-muted">{status}</span>
          <button type="submit" className="min-h-11 rounded-pill bg-indigo px-6 text-dense font-semibold text-surface hover:bg-indigo-hover">
            {isBn ? "সেটিংস সংরক্ষণ করুন" : "Save settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
