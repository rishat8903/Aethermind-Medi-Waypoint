from datetime import date, timedelta
from django.utils import timezone
from .models import MealEntry, WellnessCheckIn, WellnessProfile


def compute_weekly_summary(patient, end_date: date | None = None) -> dict:
    end = end_date or timezone.localdate()
    start = end - timedelta(days=6)

    profile = WellnessProfile.objects.filter(patient=patient).first()
    checkins = list(
        WellnessCheckIn.objects.filter(
            patient=patient,
            deleted_at__isnull=True,
            observed_date__gte=start,
            observed_date__lte=end,
        )
    )
    meals = list(
        MealEntry.objects.filter(
            patient=patient,
            deleted_at__isnull=True,
            observed_date__gte=start,
            observed_date__lte=end,
        )
    )

    logged_dates = {c.observed_date for c in checkins}
    all_dates = [start + timedelta(days=i) for i in range(7)]
    missing_dates = [d.isoformat() for d in all_dates if d not in logged_dates]

    sleep_values = [c.sleep_minutes for c in checkins if c.sleep_minutes is not None]
    activity_values = [c.activity_minutes for c in checkins if c.activity_minutes is not None]

    return {
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "primary_goal": profile.primary_goal if profile else "",
        "days_logged": len(logged_dates),
        "missing_days": len(missing_dates),
        "missing_dates": missing_dates,
        "avg_sleep_minutes": round(sum(sleep_values) / len(sleep_values)) if sleep_values else None,
        "sleep_days_reported": len(sleep_values),
        "total_activity_minutes": sum(activity_values) if activity_values else None,
        "activity_days_reported": len(activity_values),
        "meal_entries_count": len(meals),
        "uncertain_portions_count": sum(1 for m in meals if m.portion_certainty == "uncertain"),
    }
