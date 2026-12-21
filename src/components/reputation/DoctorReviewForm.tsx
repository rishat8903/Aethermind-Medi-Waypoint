"use client";

import { useEffect, useState } from "react";
import { ApiError } from "../../api/client";
import { useApi } from "../../api/queries/provider";
import type { Locale } from "../../i18n/config";

interface DoctorReviewFormProps {
  appointmentId: string;
  doctorName: string;
  locale?: Locale;
  initialRating?: number;
  initialComment?: string;
  existingReviewId?: string;
  onSubmitted?: (review: { id: string; rating: number; comment: string }) => void;
}

export function DoctorReviewForm({
  appointmentId,
  doctorName,
  locale = "en",
  initialRating = 0,
  initialComment = "",
  existingReviewId,
  onSubmitted,
}: DoctorReviewFormProps) {
  const api = useApi();
  const [reviewId, setReviewId] = useState<string | undefined>(existingReviewId);
  const [rating, setRating] = useState<number>(initialRating);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [comment, setComment] = useState<string>(initialComment);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setReviewId(existingReviewId);
    setRating(initialRating);
    setComment(initialComment);
  }, [existingReviewId, initialRating, initialComment]);

  const isBn = locale === "bn";
  const displayRating = hoverRating || rating;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (rating < 1 || rating > 5) {
      setError(isBn ? "অনুগ্রহ করে ১ থেকে ৫ এর মধ্যে একটি রেটিং নির্বাচন করুন।" : "Please select a rating from 1 to 5 stars.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSaved(false);
    try {
      const res = reviewId
        ? await api.patch<{ id: string; rating: number; comment: string }>(`/reputation/reviews/${reviewId}`, {
            body: { rating, comment },
          })
        : await api.post<{ id: string; rating: number; comment: string }>("/reputation/reviews", {
            body: { appointment_id: appointmentId, rating, comment },
          });
      setReviewId(res.data.id);
      setSaved(true);
      onSubmitted?.({ id: res.data.id, rating: res.data.rating, comment: res.data.comment });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : err instanceof Error ? err.message : "Could not submit review.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-panel border border-line bg-surface p-5 shadow-raised"
    >
      <div>
        <h3 className="m-0 text-subheading font-semibold text-ink">
          {isBn ? "আপনার চিকিৎসার অভিজ্ঞতা কেমন ছিল?" : "How was your treatment experience?"}
        </h3>
        <p className="m-0 mt-0.5 text-dense text-ink-muted">{doctorName}</p>
      </div>

      <div
        role="radiogroup"
        aria-label={isBn ? "ডাক্তারের রেটিং" : "Doctor rating"}
        className="flex items-center gap-1.5"
      >
        {[1, 2, 3, 4, 5].map((star) => {
          const active = star <= displayRating;
          return (
            <button
              key={star}
              type="button"
              role="radio"
              aria-checked={rating === star}
              aria-label={isBn ? `${star} স্টার` : `${star} out of 5 stars`}
              onClick={() => setRating(star)}
              onMouseEnter={() => setHoverRating(star)}
              onMouseLeave={() => setHoverRating(0)}
              className="appearance-none border-0 bg-transparent cursor-pointer text-[24px] leading-none p-1 rounded-control focus:outline-none focus:ring-2 focus:ring-indigo transition-colors"
            >
              <span className={active ? "text-ochre" : "text-line-strong"} style={active ? { color: "#D97706" } : undefined}>★</span>
            </button>
          );
        })}
        {rating > 0 && (
          <span className="ml-2 text-dense font-medium text-ink">
            {isBn ? `${rating} / ৫` : `${rating} out of 5`}
          </span>
        )}
      </div>

      <div>
        <label htmlFor={`review-comment-${appointmentId}`} className="block text-dense font-medium text-ink mb-1">
          {isBn ? "আপনার অভিজ্ঞতা লিখুন (ঐচ্ছিক)" : "Share your experience (optional)"}
        </label>
        <textarea
          id={`review-comment-${appointmentId}`}
          rows={3}
          maxLength={2000}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder={
            isBn
              ? "ডাক্তার আপনার সমস্যা মনোযোগ দিয়ে শুনেছেন কি না তা লিখুন..."
              : "Share how the doctor communicated and handled your treatment..."
          }
          className="w-full rounded-control border border-line-strong bg-paper px-3 py-2 text-body text-ink focus:border-indigo focus:outline-none"
        />
        <p className="m-0 mt-1 text-caption text-ink-muted">
          {isBn
            ? "আপনার রিভিউ প্রকাশ্যে দেখানো হবে (আপনার নাম গোপন থাকবে)। অনুগ্রহ করে ব্যক্তিগত চিকিৎসা তথ্য দেবেন না।"
            : "Your review will be publicly visible as Verified Patient. Please avoid sharing sensitive medical details."}
        </p>
      </div>

      {error && (
        <p role="alert" className="m-0 text-dense text-signal">
          {error}
        </p>
      )}
      {saved && (
        <p role="status" className="m-0 text-dense text-positive font-medium">
          {isBn ? "আপনার রিভিউ সফলভাবে সংরক্ষিত হয়েছে।" : "Your review has been saved."}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="appearance-none border-0 cursor-pointer inline-flex items-center justify-center rounded-pill bg-indigo px-5 py-2.5 text-dense font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50 transition-opacity"
      >
        {submitting
          ? isBn
            ? "জমা দেওয়া হচ্ছে..."
            : "Submitting..."
          : reviewId
            ? isBn
              ? "রিভিউ আপডেট করুন"
              : "Update Review"
            : isBn
              ? "রিভিউ জমা দিন"
              : "Submit Review"}
      </button>
    </form>
  );
}
