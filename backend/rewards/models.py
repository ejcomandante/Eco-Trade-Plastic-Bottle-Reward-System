import uuid
from django.db import models
from django.utils import timezone


class PointRate(models.Model):
    """Admin-configurable points per recyclable material."""
    MATERIAL_CHOICES = [
        ('PET', 'PET Plastic Bottle'),
        ('HDPE', 'HDPE Plastic Bottle'),
        ('CAN', 'Aluminum Can'),
        ('GLASS', 'Glass Bottle'),
    ]
    material_code = models.CharField(max_length=10, choices=MATERIAL_CHOICES, unique=True)
    points_per_unit = models.PositiveIntegerField(default=1)
    min_weight_grams = models.FloatField(default=5.0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_material_code_display()} = {self.points_per_unit} pts"


class DepositTransaction(models.Model):
    """One complete student recycling session at the kiosk."""
    transaction_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kiosk_idempotency_key = models.CharField(max_length=64, unique=True, blank=True, null=True)
    student_id_number = models.CharField(max_length=32, blank=True, null=True)  # Optional if anonymous
    total_items = models.PositiveIntegerField(default=0)
    total_weight_grams = models.FloatField(default=0.0)
    total_points = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"TX {str(self.transaction_id)[:8]} | {self.total_points} pts"


class DepositItem(models.Model):
    """Individual bottle/can verified by ML + Load Cell + Inductive Sensor."""
    transaction = models.ForeignKey(DepositTransaction, related_name='items', on_delete=models.CASCADE)
    material_code = models.CharField(max_length=10)
    measured_weight_grams = models.FloatField(default=0.0)
    points_awarded = models.PositiveIntegerField(default=0)
    recorded_at = models.DateTimeField(auto_now_add=True)


class QRReceipt(models.Model):
    """Tamper-proof QR voucher printed on the 58mm thermal printer."""
    STATUS_CHOICES = [
        ('UNCLAIMED', 'Unclaimed (Active)'),
        ('REDEEMED', 'Redeemed'),
        ('EXPIRED', 'Expired'),
        ('VOID', 'Voided by Admin'),
    ]
    receipt_code = models.CharField(max_length=20, unique=True)  # e.g., BRS-20261201-8F3A
    transaction = models.OneToOneField(DepositTransaction, related_name='receipt', on_delete=models.CASCADE)
    points_value = models.PositiveIntegerField()
    hmac_signature = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='UNCLAIMED')
    printed_successfully = models.BooleanField(default=False)
    issued_at = models.DateTimeField(default=timezone.now)
    redeemed_at = models.DateTimeField(blank=True, null=True)
    redeemed_by = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.receipt_code} ({self.points_value} pts - {self.status})"


class MachineStatusLog(models.Model):
    """Stores bin fullness (JSN-SR04T) and battery voltage updates for the Admin Dashboard."""
    bin_fill_percent = models.PositiveIntegerField(default=0)
    battery_voltage = models.FloatField(default=12.0)
    is_jammed = models.BooleanField(default=False)
    note = models.CharField(max_length=255, blank=True)
    logged_at = models.DateTimeField(auto_now_add=True)


class RewardRedemption(models.Model):
    """Idempotent record of points redeemed through the student kiosk."""
    idempotency_key = models.CharField(max_length=64, unique=True)
    selected_reward = models.CharField(max_length=100)
    points_before = models.PositiveIntegerField()
    points_redeemed = models.PositiveIntegerField(default=5)
    points_after = models.PositiveIntegerField(default=0)
    source_receipt_codes = models.JSONField(default=list, blank=True)
    remaining_receipt = models.ForeignKey(
        QRReceipt, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='carryover_redemptions'
    )
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.selected_reward}: {self.points_redeemed} pts ({self.idempotency_key[:8]})"


class EcoTradeSettings(models.Model):
    """Single authoritative configuration for bottle points and reward conversion."""
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    points_per_bottle = models.PositiveIntegerField(default=1)
    points_per_reward = models.PositiveIntegerField(default=5)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def current(cls):
        obj, _ = cls.objects.get_or_create(pk=1, defaults={
            "points_per_bottle": 1, "points_per_reward": 5
        })
        return obj

    def __str__(self):
        return f"Eco-Trade rules: {self.points_per_bottle} pt/bottle, {self.points_per_reward} pt/reward"


class RewardInventory(models.Model):
    """Approved reward catalog. Sector 7 draws only when all six are stocked."""
    REWARD_CHOICES = [
        ("pencil", "Pencil"),
        ("black_ballpen", "Black Ballpen"),
        ("eraser", "Eraser"),
        ("sharpener", "Sharpener"),
        ("correction_tape", "Correction Tape"),
        ("glue", "Glue"),
    ]
    reward_id = models.CharField(max_length=32, choices=REWARD_CHOICES, unique=True)
    stock = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_reward_id_display()} (stock: {self.stock})"
