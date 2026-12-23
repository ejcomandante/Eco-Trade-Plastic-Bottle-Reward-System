from services.mock.sector6_mock import Sector6Mock
from services.mock.sector8_mock import Sector8Mock


def test_demo_receipt_points():
    service = Sector6Mock()
    receipt = service.create_demo_receipt(3)
    result = service.validate_demo_receipts([receipt])
    assert result["total_points"] == 3


def test_demo_classifier_is_explicitly_mocked():
    result = Sector8Mock().classify_demo_bottle()
    assert result["status"] == "accepted"
    assert result["demo"] is True


def test_seven_bottles_redeem_five_and_receipt_two():
    result = Sector6Mock().redeem_demo_reward(7, 5, "Pencil")
    receipt = result["receipt"]
    assert result["redeemed_points"] == 5
    assert result["remaining_points"] == 2
    assert receipt["points"] == 2
    assert receipt["reward"] == "Pencil"


def test_exact_five_bottles_leave_zero_points():
    result = Sector6Mock().redeem_demo_reward(5, 5, "Eraser")
    assert result["remaining_points"] == 0
    assert result["receipt"] is None


def test_sector6_http_adapter_uses_api_and_deposit_idempotency(monkeypatch):
    from unittest.mock import Mock
    from services.sector6_interface import Sector6Interface

    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append((url, json))
        response = Mock()
        response.ok = True
        response.status_code = 200
        response.json.return_value = {
            "status": "success",
            "receipt_code": "BRS-TEST-1234",
            "total_points": 2,
            "qr_payload": "BRS-TEST-1234|2|0123456789abcdef",
            "printed": False,
        }
        return response

    monkeypatch.setattr("services.sector6_interface.requests.post", fake_post)
    service = Sector6Interface("http://127.0.0.1:8000")
    receipt = service.create_demo_receipt(2, idempotency_key="deposit-test-key")

    assert receipt["points"] == 2
    assert calls[0][0].endswith("/api/session/complete/")
    assert calls[0][1]["idempotency_key"] == "deposit-test-key"
    assert len(calls[0][1]["items"]) == 2
