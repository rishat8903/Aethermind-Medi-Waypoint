from django.apps import AppConfig


class ReputationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reputation"
    verbose_name = "Clinical Accountability & Patient Reviews"

    def ready(self):
        from django.db.models.signals import post_save
        from apps.organizations.models import Practitioner
        from .models import DoctorAccountability, INITIAL_ACCOUNTABILITY_SCORE

        def _ensure_accountability(sender, instance, created, **kwargs):
            if created:
                DoctorAccountability.objects.get_or_create(
                    practitioner=instance,
                    defaults={"score": INITIAL_ACCOUNTABILITY_SCORE},
                )

        post_save.connect(_ensure_accountability, sender=Practitioner, dispatch_uid="reputation_init_practitioner")
