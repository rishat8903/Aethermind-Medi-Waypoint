"use client";

import { useState } from "react";
import type { Locale } from "@/i18n/config";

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
  const [rating, setRating] = useState<number>(initialRating);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [comment, setComment] = useState<string>(initialComment);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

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
      const url = existingReviewId
        ? `/api/v1/reputation/reviews/${existingReviewId}`
        : "/api/v1/reputation/reviews";
      const method = existingReviewId ? "PATCH" : "POST";
      const body = existingReviewId
        ? { rating, comment }
        : { appointment_id: appointmentId, rating, comment };

      const res = await fetch(url, {
        method,
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error?.message || data?.detail || "Could not submit review.");
      }
      setSaved(true);
      onSubmitted?.({ id: data.id, rating: data.rating, comment: data.comment });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit review.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
    >
      <div>
        <h3 className="text-base font-semibold text-slate-900">
          {isBn ? "আপনার চিকিৎসার অভিজ্ঞতা কেমন ছিল?" : "How was your treatment experience?"}
        </h3>
        <p className="text-sm text-slate-600 mt-0.5">{doctorName}</p>
      </div>

      <div
        role="radiogroup"
        aria-label={isBn ? "ডাক্তারের রেটিং" : "Doctor rating"}
        className="flex items-center gap-2"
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
              className="text-2xl leading-none p-1 rounded focus:outline-none focus:ring-2 focus:ring-teal-600 transition-colors"
            >
              <span className={active ? "text-amber-500" : "text-slate-300"}>★</span>
            </button>
          );
        })}
        {rating > 0 && (
          <span className="text-sm font-medium text-slate-700 ml-2">
            {isBn ? `${rating} / ৫` : `${rating} out of 5`}
          </span>
        )}
      </div>

      <div>
        <label htmlFor={`review-comment-${appointmentId}`} className="block text-sm font-medium text-slate-700 mb-1">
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
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-1 focus:ring-teal-600"
        />
        <p className="text-xs text-slate-500 mt-1">
          {isBn
            ? "আপনার রিভিউ প্রকাশ্যে দেখানো হবে (আপনার নাম গোপন থাকবে)। অনুগ্রহ করে ব্যক্তিগত চিকিৎসা তথ্য দেবেন না।"
            : "Your review will be publicly visible as Verified Patient. Please avoid sharing sensitive medical details."}
        </p>
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-600">
          {error}
        </p>
      )}
      {saved && (
        <p role="status" className="text-sm text-teal-700 font-medium">
          {isBn ? "আপনার রিভিউ সফলভাবে সংরক্ষিত হয়েছে।" : "Your review has been saved."}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex items-center justify-center rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800 disabled:opacity-50 transition-colors"
      >
        {submitting
          ? isBn
            ? "জমা দেওয়া হচ্ছে..."
            : "Submitting..."
          : existingReviewId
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
