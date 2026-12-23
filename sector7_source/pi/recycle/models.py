import secrets

from django.conf import settings
from django.db import models
from django.db.models import Sum


def new_code():
    return secrets.token_urlsafe(9)   # 72 bits of randomness: the QR code is the wallet key


class Receipt(models.Model):
    """One person's wallet. Open = still collecting bottles; closed = printed as a QR and spendable."""
    code = models.CharField(max_length=24, unique=True, default=new_code)
    bottles = models.PositiveIntegerField(default=0)
    is_open = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    printed_at = models.DateTimeField(null=True, blank=True)

    @property
    def balance(self):
        return self.ledger.aggregate(s=Sum("delta"))["s"] or 0

    @property
    def points(self):
        """Total ever earned (bottles only)."""
        return self.ledger.filter(reason=PointLedger.BOTTLE).aggregate(s=Sum("delta"))["s"] or 0

    def __str__(self):
        return f"{self.code} ({self.balance} pts)"


class PointLedger(models.Model):
    """Append-only points ledger. Balance = SUM(delta). UNIQUE(reason, ref) makes every award/charge idempotent."""
    BOTTLE, SPIN, REFUND = "bottle", "spin", "refund"
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name="ledger")
    delta = models.IntegerField()
    reason = models.CharField(max_length=10)
    ref = models.CharField(max_length=40)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["receipt", "reason", "ref"], name="uniq_ledger_entry")]


class BottleEvent(models.Model):
    receipt = models.ForeignKey(Receipt, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    accepted = models.BooleanField()
    weight_g = models.FloatField()
    points = models.PositiveIntegerField(default=0)
    reason = models.CharField(max_length=60, blank=True)
    created = models.DateTimeField(auto_now_add=True)


class Prize(models.Model):
    """A school-supply item loaded in one dispenser slot."""
    name = models.CharField(max_length=60)
    emoji = models.CharField(max_length=4, default="🎁")
    slot = models.PositiveSmallIntegerField(unique=True, help_text="Servo slot number (matches SERVO_PINS)")
    rarity = models.CharField(max_length=20, default="Common")
    weight = models.PositiveIntegerField(default=10, help_text="Higher = more likely")
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.name} (slot {self.slot}, stock {self.stock})"


class SpinLog(models.Model):
    PENDING, DISPENSED, FAILED, REFUNDED = "pending", "dispensed", "failed", "refunded"
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name="spins")
    prize = models.ForeignKey(Prize, on_delete=models.PROTECT)
    cost = models.PositiveIntegerField()
    status = models.CharField(max_length=10, default=PENDING)
    created = models.DateTimeField(auto_now_add=True)
