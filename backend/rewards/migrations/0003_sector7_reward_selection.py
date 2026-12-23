from django.db import migrations, models


def seed_rewards(apps, schema_editor):
    Inventory = apps.get_model("rewards", "RewardInventory")
    for reward_id in ("pencil", "black_ballpen", "eraser", "sharpener", "correction_tape", "glue"):
        Inventory.objects.get_or_create(reward_id=reward_id, defaults={"stock": 0})


class Migration(migrations.Migration):
    dependencies = [("rewards", "0002_sector5_kiosk_api")]
    operations = [
        migrations.CreateModel(
            name="EcoTradeSettings",
            fields=[("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)), ("points_per_bottle", models.PositiveIntegerField(default=1)), ("points_per_reward", models.PositiveIntegerField(default=5)), ("updated_at", models.DateTimeField(auto_now=True))],
        ),
        migrations.CreateModel(
            name="RewardInventory",
            fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("reward_id", models.CharField(choices=[("pencil", "Pencil"), ("black_ballpen", "Black Ballpen"), ("eraser", "Eraser"), ("sharpener", "Sharpener"), ("correction_tape", "Correction Tape"), ("glue", "Glue")], max_length=32, unique=True)), ("stock", models.PositiveIntegerField(default=0)), ("updated_at", models.DateTimeField(auto_now=True))],
        ),
        migrations.RunPython(seed_rewards, migrations.RunPython.noop),
    ]
