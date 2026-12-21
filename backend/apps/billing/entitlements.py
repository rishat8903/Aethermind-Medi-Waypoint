from django.utils import timezone
from .models import Subscription


def has_active_entitlement(*, patient=None, facility=None, plan_code: str | None = None) -> bool:
    if (patient is None) == (facility is None):
        return False
    now = timezone.now()
    qs = Subscription.objects.filter(status="active", ends_at__gt=now)
    if patient is not None:
        qs = qs.filter(patient=patient)
    else:
        qs = qs.filter(facility=facility)
    if plan_code:
        qs = qs.filter(plan__code=plan_code)
    return qs.exists()
