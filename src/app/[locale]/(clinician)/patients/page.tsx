"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { usePageLocale } from "../../../usePageLocale";
import { t } from "../../../../i18n/format";
import { usePatientSearch } from "../../../../api/queries/hooks";
import { buttonVariants } from "../../../../components/ui/button";
import { Field, Input } from "../../../../components/ui/field";
import { EmptyState, ErrorState, Skeleton } from "../../../../components/ui/states";
import { ListRow, PageHeader } from "../../../../components/ui/surfaces";
import { formatPatientSex, patientDisplayName } from "../../../../components/clinical/QueueDetail";

export default function PatientsPage() {
  const locale = usePageLocale(undefined, "en");
  const L = (k: string) => t(locale, `patients.${k}`);
  let initialQ = "";
  try {
    initialQ = useSearchParams()?.get("q") ?? "";
  } catch {
    initialQ = "";
  }
  const [q, setQ] = useState(initialQ);
  const [debounced, setDebounced] = useState(initialQ.trim());
  useEffect(() => {
    if (initialQ) {
      setQ(initialQ);
      setDebounced(initialQ.trim());
    }
  }, [initialQ]);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(q.trim()), 300);
    return () => clearTimeout(id);
  }, [q]);
  const search = usePatientSearch(debounced, true);

  return (
    <div className="flex max-w-2xl flex-col gap-4">
      <PageHeader
        title={L("title")}
        actions={
          <Link href={`/${locale}/patients/new`} className={buttonVariants()}>
            {t(locale, "chw.register.cta")}
          </Link>
        }
      />
      <Field label={L("searchLabel")} locale={locale}>{(p) => <Input {...p} type="search" value={q} onChange={(e) => setQ(e.target.value)} />}</Field>
      {!debounced && <p className="m-0 text-dense text-ink-muted">{L("searchHelp")}</p>}
      {search.isLoading ? (
        <Skeleton />
      ) : search.isError ? (
        <ErrorState message={L("searchError")} locale={locale} onRetry={() => search.refetch()} />
      ) : (search.data ?? []).length === 0 ? (
        <EmptyState message={L("none")} />
      ) : (
        <ul className="m-0 p-0">
          {(search.data ?? []).map((p) => (
            <ListRow
              key={p.id}
              href={`/${locale}/patients/${p.id}`}
              title={`${patientDisplayName(p, "")}${p.name_bn ? ` (${p.name_bn})` : ""}`}
              meta={[p.system_id, p.phone, formatPatientSex(p.sex, locale), p.birth_date].filter(Boolean).join(", ")}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
