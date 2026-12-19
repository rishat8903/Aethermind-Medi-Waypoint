from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("referrals", "0005_referral_triage_session_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="referral",
            name="record_refs",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
