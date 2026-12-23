from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


def set_bottle_rates_to_one(apps, schema_editor):
    PointRate = apps.get_model("rewards", "PointRate")
    PointRate.objects.filter(material_code__in=["PET", "HDPE"]).update(points_per_unit=1)


class Migration(migrations.Migration):
    dependencies = [("rewards", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="deposittransaction",
            name="kiosk_idempotency_key",
            field=models.CharField(blank=True, max_length=64, null=True, unique=True),
        ),
        migrations.AlterField(
            model_name="pointrate",
            name="points_per_unit",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.RunPython(set_bottle_rates_to_one, migrations.RunPython.noop),
        migrations.CreateModel(
            name="RewardRedemption",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("idempotency_key", models.CharField(max_length=64, unique=True)),
                ("selected_reward", models.CharField(max_length=100)),
                ("points_before", models.PositiveIntegerField()),
                ("points_redeemed", models.PositiveIntegerField(default=5)),
                ("points_after", models.PositiveIntegerField(default=0)),
                ("source_receipt_codes", models.JSONField(blank=True, default=list)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("remaining_receipt", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="carryover_redemptions", to="rewards.qrreceipt")),
            ],
        ),
    ]
