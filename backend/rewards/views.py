import csv
import hmac
import uuid

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from rest_framework.decorators import api_view
from .models import (
    DepositItem, DepositTransaction, MachineStatusLog, PointRate,
    QRReceipt, RewardRedemption, EcoTradeSettings, RewardInventory,
)
from .services import build_qr_payload, generate_hmac_signature, print_58mm_qr_receipt


def _kiosk_authorized(request):
    """Optional shared kiosk token. Set KIOSK_API_TOKEN outside development."""
    token = getattr(settings, 'KIOSK_API_TOKEN', '')
    if not token:
        return True
    supplied = request.headers.get('X-Kiosk-Token', '')
    return hmac.compare_digest(str(supplied), str(token))


def _api_error(message, status=400):
    return JsonResponse({"status": "error", "error": message}, status=status)


def _new_receipt(transaction_obj, points_value):
    receipt_code = f"BRS-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
    while QRReceipt.objects.filter(receipt_code=receipt_code).exists():
        receipt_code = f"BRS-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
    payload, signature = build_qr_payload(receipt_code, points_value)
    receipt = QRReceipt.objects.create(
        receipt_code=receipt_code,
        transaction=transaction_obj,
        points_value=points_value,
        hmac_signature=signature,
    )
    return receipt, payload


def _receipt_payload(receipt, payload):
    return {
        "receipt_id": receipt.receipt_code,
        "receipt_code": receipt.receipt_code,
        "points": receipt.points_value,
        "qr_payload": payload,
        "receipt_type": "reward_redemption" if receipt.transaction.total_items == 0 else "deposit",
    }


def _parse_qr_payload(raw_payload):
    try:
        receipt_code, points_str, provided_sig = str(raw_payload).strip().split("|")
        points_value = int(points_str)
    except (ValueError, TypeError):
        return None, "Malformed QR code format."
    if points_value < 0:
        return None, "Invalid points value."
    expected_sig = generate_hmac_signature(receipt_code, points_value)
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None, "Invalid signature! Possible forged QR code."
    receipt = QRReceipt.objects.select_related("transaction").filter(receipt_code=receipt_code).first()
    if receipt is None:
        return None, "Receipt not found in database."
    if receipt.points_value != points_value or not hmac.compare_digest(receipt.hmac_signature, provided_sig):
        return None, "QR receipt data does not match the official record."
    if receipt.status != "UNCLAIMED":
        return None, f"Receipt status is {receipt.status}."
    return receipt, None


@api_view(["GET"])
def kiosk_health(request):
    return JsonResponse({"status": "ok", "service": "Eco-Trade Sector 6", "time": timezone.now().isoformat()})


@api_view(["POST"])
def finalize_deposit_session(request):
    """
    Create one authoritative deposit transaction and signed QR receipt.
    Expected JSON: {"items":[{"material_code":"PET","weight_grams":0}]}
    Sector 4 owns the physical printer, so printing is disabled unless explicitly requested.
    """
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)

    items_data = request.data.get("items", [])
    student_id = str(request.data.get("student_id_number", "") or "")
    idempotency_key = str(request.data.get("idempotency_key") or "").strip()
    if not idempotency_key or len(idempotency_key) > 64:
        return _api_error("A valid idempotency_key is required.")
    if len(student_id) > 32:
        return _api_error("student_id_number must be 32 characters or fewer.")
    if not isinstance(items_data, list) or not items_data:
        return _api_error("No deposited items provided.")
    if len(items_data) > 500:
        return _api_error("Deposit contains too many items.")

    points_per_bottle = EcoTradeSettings.current().points_per_bottle
    if points_per_bottle < 1:
        return _api_error("Points per bottle must be at least one.", 409)
    normalized = []
    try:
        for item in items_data:
            if not isinstance(item, dict):
                return _api_error("Each deposited item must be an object.")
            code = str(item.get("material_code", "PET")).upper()
            if code not in {"PET", "HDPE"}:
                return _api_error(f"Unsupported plastic material code: {code}.")
            weight = float(item.get("weight_grams", 0.0))
            if weight < 0:
                return _api_error("Weight cannot be negative.")
            normalized.append((code, weight, points_per_bottle))
    except (TypeError, ValueError):
        return _api_error("Invalid weight value.")

    existing_tx = DepositTransaction.objects.select_related("receipt").filter(
        kiosk_idempotency_key=idempotency_key
    ).first()
    if existing_tx and hasattr(existing_tx, "receipt"):
        existing_receipt = existing_tx.receipt
        existing_payload = f"{existing_receipt.receipt_code}|{existing_receipt.points_value}|{existing_receipt.hmac_signature}"
        result = _receipt_payload(existing_receipt, existing_payload)
        result.update({
            "status": "success",
            "total_items": existing_tx.total_items,
            "total_points": existing_tx.total_points,
            "printed": existing_receipt.printed_successfully,
        })
        return JsonResponse(result)

    with transaction.atomic():
        tx = DepositTransaction.objects.create(
            student_id_number=student_id,
            kiosk_idempotency_key=idempotency_key,
        )
        total_points = 0
        total_weight = 0.0
        for code, weight, points in normalized:
            DepositItem.objects.create(
                transaction=tx, material_code=code,
                measured_weight_grams=weight, points_awarded=points,
            )
            total_points += points
            total_weight += weight
        tx.total_items = len(normalized)
        tx.total_weight_grams = round(total_weight, 2)
        tx.total_points = total_points
        tx.save(update_fields=["total_items", "total_weight_grams", "total_points"])

        receipt, qr_payload = _new_receipt(tx, total_points)

    printed = False
    if request.data.get("print_receipt") is True:
        printed = print_58mm_qr_receipt(receipt, qr_payload)
        receipt.printed_successfully = printed
        receipt.save(update_fields=["printed_successfully"])

    result = _receipt_payload(receipt, qr_payload)
    result.update({
        "status": "success",
        "total_items": tx.total_items,
        "total_points": tx.total_points,
        "printed": printed,
    })
    return JsonResponse(result)


@api_view(["GET"])
def kiosk_configuration(request):
    """Return the authoritative conversion rules and the six approved stock counts."""
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)
    config = EcoTradeSettings.current()
    inventory = {item.reward_id: item.stock for item in RewardInventory.objects.all()}
    rewards = [
        {"id": reward_id, "name": name, "stock": inventory.get(reward_id, 0)}
        for reward_id, name in RewardInventory.REWARD_CHOICES
    ]
    return JsonResponse({
        "status": "success",
        "points_per_bottle": config.points_per_bottle,
        "points_per_reward": config.points_per_reward,
        "rewards": rewards,
        "draw_ready": all(item["stock"] > 0 for item in rewards),
    })


@api_view(["GET"])
def kiosk_configuration(request):
    """Return the authoritative conversion rules and the six approved stock counts."""
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)
    config = EcoTradeSettings.current()
    inventory = {item.reward_id: item.stock for item in RewardInventory.objects.all()}
    rewards = [
        {"id": reward_id, "name": name, "stock": inventory.get(reward_id, 0)}
        for reward_id, name in RewardInventory.REWARD_CHOICES
    ]
    return JsonResponse({
        "status": "success",
        "points_per_bottle": config.points_per_bottle,
        "points_per_reward": config.points_per_reward,
        "rewards": rewards,
        "draw_ready": all(item["stock"] > 0 for item in rewards),
    })


@api_view(["GET"])
def kiosk_configuration(request):
    """Return the authoritative conversion rules and the six approved stock counts."""
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)
    config = EcoTradeSettings.current()
    inventory = {item.reward_id: item.stock for item in RewardInventory.objects.all()}
    rewards = [
        {"id": reward_id, "name": name, "stock": inventory.get(reward_id, 0)}
        for reward_id, name in RewardInventory.REWARD_CHOICES
    ]
    return JsonResponse({
        "status": "success",
        "points_per_bottle": config.points_per_bottle,
        "points_per_reward": config.points_per_reward,
        "rewards": rewards,
        "draw_ready": all(item["stock"] > 0 for item in rewards),
    })


@api_view(["POST"])
def validate_receipts(request):
    """Validate one or more QR receipts without consuming them."""
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)
    payloads = request.data.get("qr_payloads", [])
    if not isinstance(payloads, list) or not payloads:
        return _api_error("Provide at least one QR payload.")
    if len(payloads) > 100:
        return _api_error("Too many QR receipts in one request.")

    seen = set()
    receipts = []
    for payload in payloads:
        receipt, error = _parse_qr_payload(payload)
        if error:
            return _api_error(error)
        if receipt.receipt_code in seen:
            return _api_error("The same receipt was included more than once.")
        seen.add(receipt.receipt_code)
        receipts.append(receipt)

    return JsonResponse({
        "status": "success",
        "total_points": sum(r.points_value for r in receipts),
        "receipts": [
            {"receipt_code": r.receipt_code, "points": r.points_value, "status": r.status}
            for r in receipts
        ],
    })


def _redemption_response(redemption):
    remaining = None
    if redemption.remaining_receipt_id:
        receipt = redemption.remaining_receipt
        payload = f"{receipt.receipt_code}|{receipt.points_value}|{receipt.hmac_signature}"
        remaining = _receipt_payload(receipt, payload)
    return {
        "status": "success",
        "redemption_id": redemption.idempotency_key,
        "reward": redemption.selected_reward,
        "points_before": redemption.points_before,
        "redeemed_points": redemption.points_redeemed,
        "remaining_points": redemption.points_after,
        "receipt": remaining,
    }


@api_view(["POST"])
def redeem_reward(request):
    """
    Atomically consume validated receipts (or a current bottle deposit), record
    the reward redemption, and issue one signed carry-over receipt for any remainder.
    """
    if not _kiosk_authorized(request):
        return _api_error("Unauthorized kiosk client.", 403)

    key = str(request.data.get("idempotency_key") or "").strip()
    reward = str(request.data.get("reward") or "").strip()
    # The administrator setting is authoritative; never trust a kiosk-supplied threshold.
    points_to_redeem = EcoTradeSettings.current().points_per_reward
    if not key or len(key) > 64:
        return _api_error("A valid idempotency_key is required.")
    approved_rewards = {name for _reward_id, name in RewardInventory.REWARD_CHOICES}
    if reward not in approved_rewards:
        return _api_error("Reward is not in the approved six-item catalog.")
    if points_to_redeem <= 0:
        return _api_error("Redemption threshold must be positive.")

    existing = RewardRedemption.objects.select_related("remaining_receipt", "remaining_receipt__transaction").filter(idempotency_key=key).first()
    if existing:
        return JsonResponse(_redemption_response(existing))

    qr_payloads = request.data.get("qr_payloads", [])
    accepted_bottles = request.data.get("accepted_bottles", None)
    if not isinstance(qr_payloads, list):
        return _api_error("qr_payloads must be a list.")
    if qr_payloads and accepted_bottles is not None:
        return _api_error("Use either QR receipts or a current deposit, not both.")
    if not qr_payloads and accepted_bottles is None:
        return _api_error("No points source was provided.")

    try:
        with transaction.atomic():
            # Preserve equal odds: pause the entire draw if any approved item is unavailable.
            inventory_rows = list(RewardInventory.objects.select_for_update().all())
            inventory_by_id = {item.reward_id: item for item in inventory_rows}
            required_ids = {reward_id for reward_id, _name in RewardInventory.REWARD_CHOICES}
            if not required_ids.issubset(inventory_by_id) or any(inventory_by_id[rid].stock < 1 for rid in required_ids):
                return _api_error("Reward draw paused: all six approved rewards must be in stock to preserve equal probability.", 409)
            # Re-check idempotency inside the transaction.
            existing = RewardRedemption.objects.select_related("remaining_receipt", "remaining_receipt__transaction").filter(idempotency_key=key).first()
            if existing:
                return JsonResponse(_redemption_response(existing))

            source_receipts = []
            if qr_payloads:
                seen = set()
                for payload in qr_payloads:
                    receipt, error = _parse_qr_payload(payload)
                    if error:
                        return _api_error(error)
                    if receipt.receipt_code in seen:
                        return _api_error("The same receipt was included more than once.")
                    seen.add(receipt.receipt_code)
                    source_receipts.append(receipt)
                # Lock all source rows before changing their status.
                locked = {
                    r.receipt_code: r
                    for r in QRReceipt.objects.select_for_update().select_related("transaction").filter(
                        receipt_code__in=[r.receipt_code for r in source_receipts]
                    )
                }
                if len(locked) != len(source_receipts):
                    return _api_error("One or more receipts no longer exist.")
                source_receipts = [locked[r.receipt_code] for r in source_receipts]
                if any(r.status != "UNCLAIMED" for r in source_receipts):
                    return _api_error("One or more receipts have already been used.")
                points_before = sum(r.points_value for r in source_receipts)
            else:
                try:
                    count = int(accepted_bottles)
                except (TypeError, ValueError):
                    return _api_error("accepted_bottles must be an integer.")
                if count < points_to_redeem or count > 500:
                    return _api_error(f"At least {points_to_redeem} accepted bottles are required.")
                points_before = count
                # Create an auditable deposit record, then consume its temporary voucher.
                points_per_bottle = EcoTradeSettings.current().points_per_bottle
                deposit_points = count * points_per_bottle
                tx = DepositTransaction.objects.create(total_items=count, total_points=deposit_points)
                for _ in range(count):
                    DepositItem.objects.create(
                        transaction=tx, material_code="PET",
                        measured_weight_grams=0.0, points_awarded=points_per_bottle,
                    )
                temporary_receipt, _ = _new_receipt(tx, deposit_points)
                source_receipts = [temporary_receipt]

            if points_before < points_to_redeem:
                return _api_error(f"At least {points_to_redeem} verified points are required.")

            for receipt in source_receipts:
                receipt.status = "REDEEMED"
                receipt.redeemed_at = timezone.now()
                receipt.redeemed_by = "Kiosk"
                receipt.save(update_fields=["status", "redeemed_at", "redeemed_by"])

            remaining_points = points_before - points_to_redeem
            remaining_receipt = None
            if remaining_points:
                carry_tx = DepositTransaction.objects.create(
                    total_items=0, total_weight_grams=0.0, total_points=remaining_points
                )
                remaining_receipt, _ = _new_receipt(carry_tx, remaining_points)

            selected_id = next(rid for rid, name in RewardInventory.REWARD_CHOICES if name == reward)
            selected_inventory = inventory_by_id[selected_id]
            selected_inventory.stock -= 1
            selected_inventory.save(update_fields=["stock", "updated_at"])

            selected_id = next(rid for rid, name in RewardInventory.REWARD_CHOICES if name == reward)
            selected_inventory = inventory_by_id[selected_id]
            selected_inventory.stock -= 1
            selected_inventory.save(update_fields=["stock", "updated_at"])

            selected_id = next(rid for rid, name in RewardInventory.REWARD_CHOICES if name == reward)
            selected_inventory = inventory_by_id[selected_id]
            selected_inventory.stock -= 1
            selected_inventory.save(update_fields=["stock", "updated_at"])

            redemption = RewardRedemption.objects.create(
                idempotency_key=key,
                selected_reward=reward,
                points_before=points_before,
                points_redeemed=points_to_redeem,
                points_after=remaining_points,
                source_receipt_codes=[r.receipt_code for r in source_receipts],
                remaining_receipt=remaining_receipt,
            )
    except Exception as exc:
        return _api_error(f"Redemption could not be completed: {exc}", 500)

    redemption = RewardRedemption.objects.select_related("remaining_receipt", "remaining_receipt__transaction").get(pk=redemption.pk)
    return JsonResponse(_redemption_response(redemption))


@staff_member_required
def admin_dashboard(request):
    redemption_result = None
    if request.method == "POST" and "qr_payload" in request.POST:
        submitted_value = request.POST["qr_payload"].strip()
        # The dashboard transaction table displays the short receipt code, while
        # the physical QR contains receipt_code|points|signature. Accept either
        # format here because this page is staff-authenticated.
        if "|" not in submitted_value:
            matching_receipt = QRReceipt.objects.select_related("transaction").filter(
                receipt_code=submitted_value
            ).first()
            if matching_receipt is None:
                receipt, error = None, "Receipt code not found. Enter the listed receipt code or scan the full QR payload."
            else:
                signed_payload = (
                    f"{matching_receipt.receipt_code}|"
                    f"{matching_receipt.points_value}|{matching_receipt.hmac_signature}"
                )
                receipt, error = _parse_qr_payload(signed_payload)
        else:
            receipt, error = _parse_qr_payload(submitted_value)
        if error:
            redemption_result = {"valid": False, "error": error}
        else:
            redemption_result = {
                "valid": True,
                "receipt_code": receipt.receipt_code,
                "points_value": receipt.points_value,
                "status": receipt.status,
            }

    total_bottles = DepositTransaction.objects.filter(total_items__gt=0).aggregate(total=Sum("total_items"))["total"] or 0
    total_issued = DepositTransaction.objects.filter(total_items__gt=0).aggregate(total=Sum("total_points"))["total"] or 0
    kiosk_redeemed = RewardRedemption.objects.aggregate(total=Sum("points_redeemed"))["total"] or 0
    admin_redeemed = QRReceipt.objects.filter(status="REDEEMED").exclude(redeemed_by="Kiosk").aggregate(total=Sum("points_value"))["total"] or 0
    total_redeemed = kiosk_redeemed + admin_redeemed
    unclaimed_points = QRReceipt.objects.filter(status="UNCLAIMED").aggregate(total=Sum("points_value"))["total"] or 0

    context = {
        "total_bottles": total_bottles,
        "total_issued": total_issued,
        "total_redeemed": total_redeemed,
        "unclaimed_points": unclaimed_points,
        "recent_receipts": QRReceipt.objects.select_related("transaction").order_by("-issued_at")[:20],
        "latest_telemetry": MachineStatusLog.objects.order_by("-logged_at").first(),
        "redemption_result": redemption_result,
    }
    return render(request, "rewards/dashboard.html", context)


@staff_member_required
def export_transactions_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="bottle_reward_records.csv"'
    writer = csv.writer(response)
    writer.writerow(["Receipt Code", "Student ID", "Bottles", "Points", "Status", "Issued At", "Redeemed At"])
    for r in QRReceipt.objects.select_related("transaction").order_by("-issued_at"):
        tx = r.transaction
        writer.writerow([
            r.receipt_code,
            tx.student_id_number or "Anonymous",
            tx.total_items,
            r.points_value,
            r.status,
            r.issued_at.strftime("%Y-%m-%d %H:%M:%S"),
            r.redeemed_at.strftime("%Y-%m-%d %H:%M:%S") if r.redeemed_at else "",
        ])
    return response
