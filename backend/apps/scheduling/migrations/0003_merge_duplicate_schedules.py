from django.db import migrations


def merge_duplicate_schedules(apps, schema_editor):
    Schedule = apps.get_model("scheduling", "Schedule")
    Slot = apps.get_model("scheduling", "Slot")

    seen = {}
    for sched in Schedule.objects.order_by("id"):
        keeper = seen.get(sched.practitioner_role_id)
        if keeper is None:
            seen[sched.practitioner_role_id] = sched
        else:
            Slot.objects.filter(schedule_id=sched.id).update(schedule_id=keeper.id)
            sched.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("scheduling", "0002_appointment_triage_level"),
    ]

    operations = [
        migrations.RunPython(merge_duplicate_schedules, migrations.RunPython.noop),
    ]
