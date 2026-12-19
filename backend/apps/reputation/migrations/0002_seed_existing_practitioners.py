from django.db import migrations


def seed_accountability(apps, schema_editor):
    Practitioner = apps.get_model("organizations", "Practitioner")
    DoctorAccountability = apps.get_model("reputation", "DoctorAccountability")
    existing_ids = set(DoctorAccountability.objects.values_list("practitioner_id", flat=True))
    to_create = [
        DoctorAccountability(practitioner_id=pid, score=100)
        for pid in Practitioner.objects.values_list("id", flat=True)
        if pid not in existing_ids
    ]
    if to_create:
        DoctorAccountability.objects.bulk_create(to_create)


class Migration(migrations.Migration):
    dependencies = [
        ("reputation", "0001_initial"),
        ("organizations", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_accountability, migrations.RunPython.noop),
    ]
