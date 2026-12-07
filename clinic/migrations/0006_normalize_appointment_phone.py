from django.db import migrations


def normalize_appointment_phones(apps, schema_editor):
    appointment_model = apps.get_model("clinic", "Appointment")
    database = schema_editor.connection.alias
    for appointment in (
        appointment_model.objects.using(database)
        .only("pk", "phone")
        .iterator(chunk_size=1000)
    ):
        normalized_phone = appointment.phone.translate(str.maketrans("", "", " ()-."))
        if normalized_phone != appointment.phone:
            appointment_model.objects.using(database).filter(pk=appointment.pk).update(
                phone=normalized_phone
            )


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0005_appointment_patient"),
    ]

    operations = [
        migrations.RunPython(normalize_appointment_phones, migrations.RunPython.noop),
    ]
