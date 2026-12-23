from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from .models import PointRate, QRReceipt, RewardRedemption


@override_settings(KIOSK_API_TOKEN="")
class KioskApiIntegrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        PointRate.objects.update_or_create(
            material_code="PET",
            defaults={"points_per_unit": 1, "min_weight_grams": 0, "is_active": True},
        )

    def create_receipt(self, count):
        response = self.client.post(
            "/api/session/complete/",
            {
                "items": [{"material_code": "PET", "weight_grams": 0} for _ in range(count)],
                "idempotency_key": f"deposit-test-{count}",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_one_bottle_creates_one_point_receipt(self):
        data = self.create_receipt(1)
        self.assertEqual(data["total_points"], 1)
        self.assertIn("|1|", data["qr_payload"])
        self.assertEqual(QRReceipt.objects.count(), 1)

    def test_deposit_request_is_idempotent(self):
        first = self.create_receipt(2)
        second = self.client.post(
            "/api/session/complete/",
            {
                "items": [{"material_code": "PET", "weight_grams": 0} for _ in range(2)],
                "idempotency_key": "deposit-test-2",
            },
            format="json",
        ).json()
        self.assertEqual(first["receipt_code"], second["receipt_code"])
        self.assertEqual(QRReceipt.objects.count(), 1)

    def test_validation_does_not_consume_receipt(self):
        data = self.create_receipt(3)
        response = self.client.post(
            "/api/receipts/validate/",
            {"qr_payloads": [data["qr_payload"]]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_points"], 3)
        self.assertEqual(QRReceipt.objects.get().status, "UNCLAIMED")

    def test_redemption_returns_carryover_receipt_and_is_idempotent(self):
        data = self.create_receipt(7)
        payload = {
            "qr_payloads": [data["qr_payload"]],
            "points_to_redeem": 5,
            "reward": "Pencil",
            "idempotency_key": "test-redemption-7-bottles",
        }
        first = self.client.post("/api/rewards/redeem/", payload, format="json")
        self.assertEqual(first.status_code, 200, first.content)
        result = first.json()
        self.assertEqual(result["redeemed_points"], 5)
        self.assertEqual(result["remaining_points"], 2)
        self.assertEqual(result["receipt"]["points"], 2)
        self.assertEqual(RewardRedemption.objects.count(), 1)

        second = self.client.post("/api/rewards/redeem/", payload, format="json")
        self.assertEqual(second.status_code, 200, second.content)
        self.assertEqual(second.json()["receipt"]["receipt_code"], result["receipt"]["receipt_code"])
        self.assertEqual(RewardRedemption.objects.count(), 1)
