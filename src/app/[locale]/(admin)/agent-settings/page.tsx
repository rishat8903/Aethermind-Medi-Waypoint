"use client";

import React, { useEffect, useState } from "react";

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
    fetch("/api/v1/triage/admin/agent-settings", { credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d && setForm(d));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus(null);
    const res = await fetch("/api/v1/triage/admin/agent-settings", {
      method: "PATCH",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
      body: JSON.stringify(form),
    });
    setStatus(res.ok ? "Saved." : "Could not save settings. Check extension digits.");
  };

  return (
    <main className="mx-auto max-w-2xl space-y-6 px-4 py-6 text-ink">
      <header>
        <h1 className="text-2xl font-semibold">Agent Settings</h1>
        <p className="text-sm text-ink-muted">Configure greeting, desk number, extension, and guardrails</p>
      </header>

      <form onSubmit={save} className="space-y-4 rounded-2xl border border-line bg-surface p-4">
        <label className="block space-y-1 text-sm">
          <span className="font-medium">Service name</span>
          <input
            value={form.service_name}
            onChange={(e) => setForm({ ...form, service_name: e.target.value })}
            className="min-h-12 w-full rounded-xl border border-line px-3 text-base"
          />
        </label>

        <label className="block space-y-1 text-sm">
          <span className="font-medium">Agent name</span>
          <input
            value={form.agent_name}
            onChange={(e) => setForm({ ...form, agent_name: e.target.value })}
            className="min-h-12 w-full rounded-xl border border-line px-3 text-base"
          />
        </label>

        <label className="block space-y-1 text-sm">
          <span className="font-medium">Bengali greeting</span>
          <textarea
            rows={3}
            value={form.greeting_bn}
            onChange={(e) => setForm({ ...form, greeting_bn: e.target.value })}
            className="w-full rounded-xl border border-line p-3 text-base leading-relaxed"
          />
        </label>

        <label className="block space-y-1 text-sm">
          <span className="font-medium">English greeting</span>
          <textarea
            rows={3}
            value={form.greeting_en}
            onChange={(e) => setForm({ ...form, greeting_en: e.target.value })}
            className="w-full rounded-xl border border-line p-3 text-base"
          />
        </label>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label className="block space-y-1 text-sm">
            <span className="font-medium">Front-desk phone</span>
            <input
              value={form.front_desk_number}
              onChange={(e) => setForm({ ...form, front_desk_number: e.target.value })}
              className="min-h-12 w-full rounded-xl border border-line px-3 text-base"
            />
          </label>
          <label className="block space-y-1 text-sm">
            <span className="font-medium">Extension (digits only)</span>
            <input
              inputMode="numeric"
              value={form.front_desk_extension}
              onChange={(e) => setForm({ ...form, front_desk_extension: e.target.value })}
              className="min-h-12 w-full rounded-xl border border-line px-3 text-base"
            />
          </label>
        </div>

        <label className="block space-y-1 text-sm">
          <span className="font-medium">Extra guardrails (private)</span>
          <textarea
            rows={3}
            value={form.extra_rules}
            onChange={(e) => setForm({ ...form, extra_rules: e.target.value })}
            className="w-full rounded-xl border border-line p-3 text-base"
          />
        </label>

        <div className="flex items-center justify-between pt-2">
          <span className="text-sm text-ink-muted">{status}</span>
          <button type="submit" className="min-h-12 rounded-xl bg-indigo px-6 text-sm font-medium text-surface">
            Save settings
          </button>
        </div>
      </form>
    </main>
  );
}
