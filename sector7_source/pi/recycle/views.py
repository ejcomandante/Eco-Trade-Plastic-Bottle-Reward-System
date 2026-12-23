import json
import random

import segno
from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from . import hardware
from .models import BottleEvent, PointLedger, Prize, Receipt, SpinLog

CHARACTER_BY_SLOT = {
    1: "pencil",
    2: "eraser",
    3: "correction_tape",
    4: "sharpener",
    5: "ballpoint_pen",
    6: "compass",
}


def _body(request):
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def device_only(view):
    """ESP32 endpoints require the shared token header."""
    def wrapper(request, *a, **kw):
        if request.headers.get("X-Device-Token") != settings.DEVICE_TOKEN:
            return JsonResponse({"error": "unauthorized"}, status=401)
        return view(request, *a, **kw)
    return csrf_exempt(wrapper)


def points_for():
    return settings.POINTS_PER_BOTTLE


def _reward_options():
    prizes_by_slot = {
        prize.slot: prize
        for prize in Prize.objects.filter(slot__in=settings.REWARD_COSTS)
    }
    return [
        {
            "emoji": prizes_by_slot[slot].emoji,
            "name": prizes_by_slot[slot].name,
            "character": CHARACTER_BY_SLOT.get(slot),
            "required_points": cost,
            "required_bottles": cost,
            "available": prizes_by_slot[slot].stock > 0 and prizes_by_slot[slot].weight > 0,
        }
        for slot, cost in settings.REWARD_COSTS.items()
        if slot in prizes_by_slot
    ]


def _open_receipt():
    return Receipt.objects.filter(is_open=True).order_by("-created").first() or Receipt.objects.create()


# ---------- Touchscreen page ----------
def kiosk(request):
    return render(request, "recycle/kiosk.html", {
        "spin_cost": settings.SPIN_COST,
        "max_reward_cost": max(settings.REWARD_COSTS.values()),
        "reward_costs": sorted(set(settings.REWARD_COSTS.values())),
        "rewards": _reward_options(),
        "idle": settings.KIOSK_IDLE_SECONDS,
    })


# ---------- 1. Automated bottle collection (ESP32 -> Pi) ----------
@device_only
def api_deposit(request):
    d = _body(request)
    try:
        weight = float(d.get("weight_g", 0))
    except (TypeError, ValueError):
        return JsonResponse({"error": "bad weight"}, status=400)
    reason = str(d.get("reason", ""))[:60]
    # The Pi, not the ESP32, has the final say on whether a bottle counts and how many points it is worth.
    accepted = bool(d.get("accepted")) and settings.MIN_BOTTLE_G <= weight <= settings.MAX_BOTTLE_G
    points = points_for() if accepted else 0
    if d.get("accepted") and not accepted:
        reason = reason or "weight_out_of_range"
    with transaction.atomic():
        receipt = _open_receipt() if accepted else None
        ev = BottleEvent.objects.create(receipt=receipt, accepted=accepted, weight_g=weight, points=points, reason=reason)
        if accepted:
            Receipt.objects.filter(pk=receipt.pk).update(bottles=receipt.bottles + 1)
            PointLedger.objects.create(receipt=receipt, delta=points, reason=PointLedger.BOTTLE, ref=str(ev.pk))
    return JsonResponse({"ok": True, "accepted": accepted, "points": points})


# ---------- 2. Digital point management (touchscreen) ----------
@csrf_exempt
def api_session(request):
    r = Receipt.objects.filter(is_open=True).order_by("-created").first()
    return JsonResponse({"bottles": r.bottles if r else 0, "points": r.balance if r else 0,
                         "spin_cost": settings.SPIN_COST})


# ---------- 4. QR-based transactions ----------
@csrf_exempt
def api_finish(request):
    """Close the current wallet and issue its QR."""
    with transaction.atomic():
        r = Receipt.objects.filter(is_open=True).order_by("-created").first()
        if not r or r.bottles == 0:
            return JsonResponse({"error": "Drop at least one bottle first."}, status=400)
        r.is_open = False
        r.printed_at = timezone.now()
        r.save(update_fields=["is_open", "printed_at"])
    out = {"ok": True, "code": r.code, "points": r.balance, "qr": f"/receipt/{r.code}.svg"}
    try:
        hardware.print_receipt(r)
    except Exception as e:  # printer offline: the on-screen QR still works, admin can reprint
        out["print_error"] = str(e)
    return JsonResponse(out)


def receipt_qr(request, code):
    if not Receipt.objects.filter(code=code, is_open=False).exists():
        raise Http404
    svg = segno.make(code, error="m").svg_inline(scale=8, border=2, dark="#10262B")
    return HttpResponse(svg, content_type="image/svg+xml")


@csrf_exempt
def api_scan(request):
    code = str(_body(request).get("code", "")).strip()
    r = Receipt.objects.filter(code=code, is_open=False).first()
    if not r:
        return JsonResponse({"error": "Receipt not recognised."}, status=404)
    rewards = _reward_options()
    available_costs = [reward["required_points"] for reward in rewards if reward["available"]]
    return JsonResponse({
        "code": r.code,
        "balance": r.balance,
        "cost": settings.SPIN_COST,
        "minimum_available_cost": min(available_costs) if available_costs else None,
        "prizes": rewards,
    })


# ---------- 5. Automatic school-supply distribution ----------
def _mark(spin_id):
    def done(ok):
        SpinLog.objects.filter(pk=spin_id, status=SpinLog.PENDING).update(
            status=SpinLog.DISPENSED if ok else SpinLog.FAILED)
    return done


@csrf_exempt
def api_spin(request):
    code = str(_body(request).get("code", "")).strip()
    with transaction.atomic():   # points, stock and spin record change together or not at all
        r = Receipt.objects.filter(code=code, is_open=False).first()
        if not r:
            return JsonResponse({"error": "Receipt not recognised."}, status=404)
        prizes = list(Prize.objects.filter(
            stock__gt=0, weight__gt=0, slot__in=settings.REWARD_COSTS
        ))
        if not prizes:
            return JsonResponse({
                "error": "Out of supplies. Nothing was charged.",
                "can_spin_again": False,
            }, status=503)
        eligible_prizes = [
            prize for prize in prizes
            if settings.REWARD_COSTS[prize.slot] <= r.balance
        ]
        if not eligible_prizes:
            required_points = min(settings.REWARD_COSTS[prize.slot] for prize in prizes)
            return JsonResponse({
                "error": f"An available reward requires at least {required_points} points.",
                "required_points": required_points,
                "can_spin_again": False,
            }, status=400)
        prize = random.SystemRandom().choices(
            eligible_prizes, weights=[p.weight for p in eligible_prizes], k=1
        )[0]
        cost = settings.REWARD_COSTS[prize.slot]
        character = CHARACTER_BY_SLOT.get(prize.slot)
        if character is None:
            return JsonResponse({"error": "Prize slot has no animation configured."}, status=500)
        prize.stock -= 1
        prize.save(update_fields=["stock"])
        spin = SpinLog.objects.create(receipt=r, prize=prize, cost=cost)
        PointLedger.objects.create(receipt=r, delta=-cost, reason=PointLedger.SPIN, ref=str(spin.pk))
        balance = r.balance
        remaining_prizes = Prize.objects.filter(
            stock__gt=0, weight__gt=0, slot__in=settings.REWARD_COSTS
        )
        can_spin_again = any(
            settings.REWARD_COSTS[remaining.slot] <= balance
            for remaining in remaining_prizes
        )
    hardware.dispense(prize.slot, on_done=_mark(spin.pk))
    return JsonResponse({"prize": {
        "name": prize.name,
        "emoji": prize.emoji,
        "rarity": prize.rarity,
        "required_points": cost,
        "required_bottles": cost,
    },
                         "character": character,
                         "spin_id": spin.pk, "balance": balance, "can_spin_again": can_spin_again})


@csrf_exempt
def api_spin_status(request, spin_id):
    s = SpinLog.objects.filter(pk=spin_id).first()
    if not s:
        raise Http404
    return JsonResponse({"status": s.status})
