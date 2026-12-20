"use client";

import { useEffect, useState } from "react";
import type { Locale } from "@/i18n/config";

interface PublicReview {
  id: string;
  rating: number;
  comment: string;
  author_label: string;
  created_at: string;
}

interface PublicRatingSummary {
  practitioner_id: string;
  practitioner_name: string;
  practitioner_name_bn: string;
  average_rating: number | null;
  review_count: number;
  distribution: Record<string, number>;
  reviews: PublicReview[];
}

export function DoctorPublicReviews({
  practitionerId,
  locale = "en",
}: {
  practitionerId: string;
  locale?: Locale;
}) {
  const [data, setData] = useState<PublicRatingSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const isBn = locale === "bn";

  useEffect(() => {
    let active = true;
    fetch(`/api/v1/reputation/practitioners/${practitionerId}/reviews`)
      .then((res) => (res.ok ? res.json() : null))
      .then((json) => {
        if (active) setData(json);
      })
      .catch(() => {
        if (active) setData(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [practitionerId]);

  if (loading) {
    return (
      <div className="rounded-panel border border-line bg-surface p-5 text-dense text-ink-muted">
        {isBn ? "রিভিউ লোড হচ্ছে..." : "Loading verified patient reviews..."}
      </div>
    );
  }

  if (!data || data.review_count === 0) {
    return (
      <div className="rounded-panel border border-line bg-surface p-5 text-dense text-ink-muted">
        {isBn ? "এখনও কোনো রিভিউ নেই।" : "No reviews yet."}
      </div>
    );
  }

  return (
    <section className="rounded-panel border border-line bg-surface p-5 shadow-raised space-y-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h3 className="m-0 text-subheading font-semibold text-ink">
            {isBn ? "রোগীদের রিভিউ" : "Verified Patient Reviews"}
          </h3>
          <p className="m-0 mt-1 text-dense text-ink-muted">
            <span className="text-ochre font-semibold">★ {data.average_rating?.toFixed(1)}</span>{" "}
            / 5 ({data.review_count} {isBn ? "টি যাচাইকৃত রিভিউ" : "verified reviews"})
          </p>
        </div>
      </div>

      <div className="space-y-1.5">
        {[5, 4, 3, 2, 1].map((star) => {
          const count = data.distribution[String(star)] ?? 0;
          const pct = data.review_count > 0 ? Math.round((count / data.review_count) * 100) : 0;
          return (
            <div key={star} className="flex items-center gap-2 text-caption text-ink-muted">
              <span className="w-8 font-medium">{star} ★</span>
              <div className="flex-1 h-2 rounded-pill bg-sunken overflow-hidden">
                <div className="h-full bg-ochre rounded-pill" style={{ width: `${pct}%` }} />
              </div>
              <span className="w-8 text-right tabular-nums">{count}</span>
            </div>
          );
        })}
      </div>

      <div className="divide-y divide-line">
        {data.reviews.map((rev) => (
          <article key={rev.id} className="py-3 first:pt-0 last:pb-0 space-y-1">
            <div className="flex items-center justify-between text-caption text-ink-muted">
              <span className="font-medium text-ink">
                {"★".repeat(rev.rating)}
                {"☆".repeat(5 - rev.rating)} · {rev.author_label}
              </span>
              <time dateTime={rev.created_at}>
                {new Date(rev.created_at).toLocaleDateString(isBn ? "bn-BD" : "en-US")}
              </time>
            </div>
            {rev.comment && <p className="m-0 text-dense text-ink">{rev.comment}</p>}
          </article>
        ))}
      </div>
    </section>
  );
}
