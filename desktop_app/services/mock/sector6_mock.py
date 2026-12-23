import uuid


class Sector6Mock:
    def create_demo_receipt(self, accepted_bottles, idempotency_key=None):
        return {
            "receipt_id": "DEMO-" + uuid.uuid4().hex[:8].upper(),
            "points": int(accepted_bottles),
            "qr_payload": "NOT-A-REAL-QR",
            "receipt_type": "deposit",
        }

    def redeem_demo_reward(self, accepted_bottles, points_to_redeem, reward, receipts=None, idempotency_key=None):
        accepted_bottles = int(accepted_bottles)
        points_to_redeem = int(points_to_redeem)
        if accepted_bottles < points_to_redeem:
            raise ValueError("Not enough accepted bottle points for this reward.")
        remaining = accepted_bottles - points_to_redeem
        receipt = None
        if remaining > 0:
            receipt = {
                "receipt_id": "DEMO-" + uuid.uuid4().hex[:8].upper(),
                "points": remaining,
                "qr_payload": "NOT-A-REAL-QR",
                "receipt_type": "reward_redemption",
                "reward": reward,
                "redeemed_points": points_to_redeem,
            }
        return {
            "status": "success",
            "redeemed_points": points_to_redeem,
            "reward": reward,
            "remaining_points": remaining,
            "receipt": receipt,
        }

    def validate_demo_receipts(self, receipts):
        return {"status": "success", "total_points": sum(r["points"] for r in receipts)}
