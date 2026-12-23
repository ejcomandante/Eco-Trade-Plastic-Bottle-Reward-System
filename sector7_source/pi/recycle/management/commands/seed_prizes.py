from django.core.management.base import BaseCommand
from recycle.models import Prize


class Command(BaseCommand):
    help = "Create starter school-supply prizes"

    def handle(self, *args, **opts):
        data = [
            (1, "Pencil", "✏️", "Common", 30, 20),
            (2, "Eraser", "🧽", "Common", 25, 20),
            (3, "Correction Tape", "", "Common", 20, 15),
            (4, "Sharpener", "", "Common", 12, 10),
            (5, "Ballpoint Pen", "🖊️", "Rare", 8, 8),
            (6, "Compass", "", "Epic", 5, 5),
        ]
        for slot, name, emoji, rarity, weight, stock in data:
            defaults = dict(name=name, emoji=emoji, rarity=rarity, weight=weight, stock=stock)
            prize, created = Prize.objects.get_or_create(slot=slot, defaults=defaults)
            if not created:
                Prize.objects.filter(pk=prize.pk).update(
                    name=name, emoji=emoji, rarity=rarity, weight=weight)
        self.stdout.write("Seeded prizes.")
