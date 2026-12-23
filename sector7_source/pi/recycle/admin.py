from django.contrib import admin, messages
from django.db import transaction
from django.db.models import F

from .models import BottleEvent, PointLedger, Prize, Receipt, SpinLog


class LedgerInline(admin.TabularInline):
    model = PointLedger
    extra = 0
    can_delete = False
    readonly_fields = ("delta", "reason", "ref", "created")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("code", "bottles", "points", "balance", "is_open", "created")
    list_filter = ("is_open",)
    search_fields = ("code",)
    inlines = [LedgerInline]


@admin.register(Prize)
class PrizeAdmin(admin.ModelAdmin):
    list_display = ("name", "slot", "rarity", "weight", "stock")
    list_editable = ("weight", "stock")


@admin.register(BottleEvent)
class BottleEventAdmin(admin.ModelAdmin):
    list_display = ("created", "accepted", "weight_g", "points", "reason")
    list_filter = ("accepted",)


@admin.register(SpinLog)
class SpinLogAdmin(admin.ModelAdmin):
    list_display = ("created", "receipt", "prize", "cost", "status")
    list_filter = ("status",)
    actions = ["refund_failed"]

    @admin.action(description="Refund selected FAILED spins (points back + item back in stock)")
    def refund_failed(self, request, queryset):
        n = 0
        for s in queryset.filter(status=SpinLog.FAILED):
            with transaction.atomic():
                if SpinLog.objects.filter(pk=s.pk, status=SpinLog.FAILED).update(status=SpinLog.REFUNDED):
                    PointLedger.objects.create(receipt=s.receipt, delta=s.cost, reason=PointLedger.REFUND, ref=str(s.pk))
                    Prize.objects.filter(pk=s.prize_id).update(stock=F("stock") + 1)
                    n += 1
        self.message_user(request, f"Refunded {n} spin(s).", messages.SUCCESS)
