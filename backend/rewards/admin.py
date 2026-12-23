from django.contrib import admin
from .models import (
    DepositItem,
    DepositTransaction,
    EcoTradeSettings,
    MachineStatusLog,
    PointRate,
    QRReceipt,
    RewardInventory,
    RewardRedemption,
)


@admin.register(PointRate)
class PointRateAdmin(admin.ModelAdmin):
    list_display = ("material_code", "points_per_unit", "min_weight_grams", "is_active", "updated_at")
    list_editable = ("min_weight_grams", "is_active")
    readonly_fields = ("points_per_unit",)


class DepositItemInline(admin.TabularInline):
    model = DepositItem
    extra = 0
    readonly_fields = ("material_code", "measured_weight_grams", "points_awarded", "recorded_at")


@admin.register(DepositTransaction)
class DepositTransactionAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "student_id_number", "total_items", "total_weight_grams", "total_points", "created_at")
    search_fields = ("transaction_id", "student_id_number")
    inlines = [DepositItemInline]


@admin.register(QRReceipt)
class QRReceiptAdmin(admin.ModelAdmin):
    list_display = ("receipt_code", "points_value", "status", "printed_successfully", "issued_at", "redeemed_at", "redeemed_by")
    list_filter = ("status", "printed_successfully")
    search_fields = ("receipt_code",)


@admin.register(MachineStatusLog)
class MachineStatusLogAdmin(admin.ModelAdmin):
    list_display = ("logged_at", "bin_fill_percent", "battery_voltage", "is_jammed", "note")
    list_filter = ("is_jammed",)


@admin.register(RewardRedemption)
class RewardRedemptionAdmin(admin.ModelAdmin):
    list_display = ("idempotency_key", "selected_reward", "points_before", "points_redeemed", "points_after", "created_at")
    search_fields = ("idempotency_key", "selected_reward")
    readonly_fields = (
        "idempotency_key", "selected_reward", "points_before", "points_redeemed",
        "points_after", "source_receipt_codes", "remaining_receipt", "created_at",
    )


@admin.register(EcoTradeSettings)
class EcoTradeSettingsAdmin(admin.ModelAdmin):
    list_display = ("points_per_bottle", "points_per_reward", "updated_at")
    fields = ("points_per_bottle", "points_per_reward")
    readonly_fields = ("points_per_bottle",)

    def has_add_permission(self, request):
        return not EcoTradeSettings.objects.exists()


@admin.register(RewardInventory)
class RewardInventoryAdmin(admin.ModelAdmin):
    list_display = ("reward_id", "stock", "updated_at")
    list_editable = ("stock",)
    ordering = ("reward_id",)
