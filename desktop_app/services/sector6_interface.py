"""HTTP adapter for the Sector 6 Django transaction/QR API.

The desktop app remains a PySide6 client. It never imports Django models or
opens Sector 6's database directly.
"""
from __future__ import annotations

import uuid
import requests


class Sector6Interface:
    def __init__(self, base_url="http://127.0.0.1:8000", api_token="", timeout=8):
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token.strip()
        self.timeout = float(timeout)

    def _headers(self):
        return {"X-Kiosk-Token": self.api_token} if self.api_token else {}

    def _get(self, path):
        try:
            response = requests.get(f"{self.base_url}{path}", headers=self._headers(), timeout=self.timeout)
        except requests.RequestException as exc:
            raise RuntimeError(f"Cannot reach Sector 6 at {self.base_url}: {exc}") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(f"Sector 6 returned non-JSON (HTTP {response.status_code}).") from exc
        if not response.ok or data.get("status") == "error":
            raise RuntimeError(data.get("error") or f"Sector 6 HTTP {response.status_code}")
        return data

    def get_configuration(self):
        return self._get("/api/config/")

    def _headers(self):
        return {"X-Kiosk-Token": self.api_token} if self.api_token else {}

    def _get(self, path):
        try:
            response = requests.get(f"{self.base_url}{path}", headers=self._headers(), timeout=self.timeout)
        except requests.RequestException as exc:
            raise RuntimeError(f"Cannot reach Sector 6 at {self.base_url}: {exc}") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(f"Sector 6 returned non-JSON (HTTP {response.status_code}).") from exc
        if not response.ok or data.get("status") == "error":
            raise RuntimeError(data.get("error") or f"Sector 6 HTTP {response.status_code}")
        return data

    def get_configuration(self):
        return self._get("/api/config/")

    def _headers(self):
        return {"X-Kiosk-Token": self.api_token} if self.api_token else {}

    def _get(self, path):
        try:
            response = requests.get(f"{self.base_url}{path}", headers=self._headers(), timeout=self.timeout)
        except requests.RequestException as exc:
            raise RuntimeError(f"Cannot reach Sector 6 at {self.base_url}: {exc}") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(f"Sector 6 returned non-JSON (HTTP {response.status_code}).") from exc
        if not response.ok or data.get("status") == "error":
            raise RuntimeError(data.get("error") or f"Sector 6 HTTP {response.status_code}")
        return data

    def get_configuration(self):
        return self._get("/api/config/")

    def _post(self, path, payload):
        headers = self._headers()
        try:
            response = requests.post(
                f"{self.base_url}{path}",
                json=payload,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Cannot reach Sector 6 at {self.base_url}. "
                "Start the Django backend and check the configured address. "
                f"Details: {exc}"
            ) from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(
                f"Sector 6 returned a non-JSON response (HTTP {response.status_code})."
            ) from exc
        if not response.ok or data.get("status") == "error":
            raise RuntimeError(data.get("error") or data.get("detail") or f"Sector 6 HTTP {response.status_code}")
        return data

    def create_demo_receipt(self, accepted_bottles: int, idempotency_key=None):
        count = int(accepted_bottles)
        if count <= 0:
            raise ValueError("At least one accepted bottle is required.")
        data = self._post(
            "/api/session/complete/",
            {
                "items": [{"material_code": "PET", "weight_grams": 0.0} for _ in range(count)],
                "idempotency_key": str(idempotency_key or uuid.uuid4().hex),
            },
        )
        return {
            "receipt_id": data["receipt_code"],
            "points": int(data["total_points"]),
            "qr_payload": data["qr_payload"],
            "receipt_type": "deposit",
            "demo": False,
            "printed": bool(data.get("printed", False)),
        }

    def validate_demo_receipts(self, receipts):
        payloads = [r.get("qr_payload") for r in receipts if r.get("qr_payload")]
        if not payloads:
            raise ValueError("No QR receipt payloads were provided.")
        data = self._post("/api/receipts/validate/", {"qr_payloads": payloads})
        return {
            "status": "success",
            "total_points": int(data["total_points"]),
            "validated_receipts": data.get("receipts", []),
        }

    def redeem_demo_reward(
        self,
        accepted_bottles: int,
        points_to_redeem: int,
        reward: str,
        receipts=None,
        idempotency_key=None,
    ):
        payload = {
            "reward": str(reward),
            "idempotency_key": str(idempotency_key or uuid.uuid4().hex),
        }
        qr_payloads = [r.get("qr_payload") for r in (receipts or []) if r.get("qr_payload")]
        if qr_payloads:
            payload["qr_payloads"] = qr_payloads
        else:
            payload["accepted_bottles"] = int(accepted_bottles)
        data = self._post("/api/rewards/redeem/", payload)
        remaining = data.get("receipt")
        if remaining:
            remaining = {
                "receipt_id": remaining["receipt_code"],
                "points": int(remaining["points"]),
                "qr_payload": remaining["qr_payload"],
                "receipt_type": "reward_redemption",
                "demo": False,
            }
        return {
            "status": "success",
            "redeemed_points": int(data["redeemed_points"]),
            "reward": data["reward"],
            "remaining_points": int(data["remaining_points"]),
            "receipt": remaining,
            "redemption_id": data.get("redemption_id"),
        }
