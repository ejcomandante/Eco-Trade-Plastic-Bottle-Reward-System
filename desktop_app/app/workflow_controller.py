"""Sector 5 workflow coordinator with live Sector 6 and Sector 7 integrations.

Sectors 4 and 8 remain demo adapters pending their hardware/classification work.
"""
import json
import uuid
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from services.mock.sector4_mock import Sector4Mock
from services.mock.sector6_mock import Sector6Mock
from services.mock.sector7_mock import Sector7Mock
from services.mock.sector8_mock import Sector8Mock
from services.sector4_interface import Sector4Interface
from services.sector6_interface import Sector6Interface
from services.sector7_interface import Sector7Interface
from services.sector8_interface import Sector8Interface


class WorkflowController(QObject):
    changed = Signal()
    message = Signal(str)

    def __init__(self, settings_path=None):
        super().__init__()
        settings_path = Path(settings_path or Path(__file__).resolve().parents[1] / "config" / "settings.json")
        try:
            self.settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.settings = {"demo_mode": True, "minimum_points_for_reward": 5, "sector6": {"mode": "mock"}}

        self.demo_mode = bool(self.settings.get("demo_mode", True))
        self.minimum_points = max(1, int(self.settings.get("minimum_points_for_reward", 5)))
        sector6_config = self.settings.get("sector6", {})
        self.sector6_live = str(sector6_config.get("mode", "mock")).lower() == "live"

        self.hardware = Sector4Mock() if self.demo_mode else Sector4Interface()
        self.rewards = Sector7Interface()
        self.recognition = Sector8Mock() if self.demo_mode else Sector8Interface()

        if self.sector6_live:
            self.transactions = Sector6Interface(
                base_url=sector6_config.get("base_url", "http://127.0.0.1:8000"),
                api_token=sector6_config.get("api_token", ""),
                timeout=sector6_config.get("timeout_seconds", 8),
            )
        elif self.demo_mode:
            self.transactions = Sector6Mock()
        else:
            self.transactions = Sector6Interface()

        self.visit_bottles = 0
        self.receipts = []
        self.scanned_receipt_ids = set()
        self.points = 0
        self.selected_reward = None
        self.current_receipt = None
        self.redemption_source = None
        self.reward_in_progress = False
        self.pending_redemption_idempotency_key = None
        self.pending_redemption_committed = False
        self.pending_deposit_request = None
        self.session_active = False
        self.busy = False

    def _required(self, sector):
        return f"Sector {sector} Code Required — this feature is waiting for its integration."

    def start_visit(self):
        self.session_active = True
        self.changed.emit()

    def _call(self, sector, operation, *args, **kwargs):
        try:
            return operation(*args, **kwargs)
        except NotImplementedError:
            self.message.emit(self._required(sector))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            self.message.emit(f"Sector {sector} integration error: {exc}")
        except Exception as exc:
            self.message.emit(f"Sector {sector} operation failed safely: {exc}")
        return None

    def simulate_bottle(self):
        if self.busy or self.reward_in_progress:
            return False
        recognition = self._call(8, self.recognition.classify_demo_bottle)
        if not recognition:
            return False
        if recognition.get("status") != "accepted":
            self.message.emit("Bottle not accepted. Please follow the on-screen instructions.")
            return False
        physical = self._call(4, self.hardware.simulate_accepted_bottle)
        if not physical:
            return False
        if physical.get("status") == "confirmed":
            self.visit_bottles += 1
            self.message.emit("Bottle accepted! +1 point (acceptance is currently simulated).")
            self.changed.emit()
            return True
        self.message.emit("Bottle acceptance was not confirmed by Sector 4.")
        return False

    def _try_print_receipt(self, receipt):
        printed = self._call(4, self.hardware.print_demo_receipt, receipt)
        return bool(printed and printed.get("status") == "printed")

    def print_deposit_receipt(self):
        if self.busy or self.reward_in_progress:
            return False
        if self.visit_bottles <= 0:
            self.message.emit("Accept at least one bottle before creating a receipt.")
            return False

        # Sector 6 records the deposit exactly once. The point balance is cleared
        # only after the backend confirms that it created the signed receipt.
        if self.pending_deposit_request is None:
            self.pending_deposit_request = {
                "accepted_bottles": self.visit_bottles,
                "idempotency_key": uuid.uuid4().hex,
            }
        batch_count = self.pending_deposit_request["accepted_bottles"]
        idempotency_key = self.pending_deposit_request["idempotency_key"]
        receipt = self._call(
            6,
            self.transactions.create_demo_receipt,
            batch_count,
            idempotency_key=idempotency_key,
        )
        if not receipt:
            return False

        self.current_receipt = receipt
        if receipt.get("receipt_id") not in [r.get("receipt_id") for r in self.receipts]:
            self.receipts.append(receipt)
        self.visit_bottles = max(0, self.visit_bottles - batch_count)
        self.pending_deposit_request = None
        self.changed.emit()

        if self._try_print_receipt(receipt):
            self.message.emit("Sector 6 created the receipt. Sector 4 confirmed demo printing.")
        else:
            self.message.emit(
                "Sector 6 saved the receipt and QR payload. Physical printing needs Sector 4 integration; "
                "the deposit was saved, so do not submit it again."
            )
        return True

    def _load_reward_configuration(self):
        if not self.sector6_live:
            return None
        config = self._call(6, self.transactions.get_configuration)
        if not config:
            return None
        self.minimum_points = max(1, int(config.get("points_per_reward", 5)))
        return config

    def _select_sector7_reward(self):
        config = self._load_reward_configuration()
        if config is None:
            self.message.emit("Sector 6 reward settings are unavailable. Cannot start a draw.")
            return None
        if not config.get("draw_ready", False):
            self.message.emit("Reward draw paused: all six approved rewards must be in stock to keep equal probability.")
            return None
        return self._call(7, self.rewards.select_reward, config.get("rewards", []))

    def begin_deposit_reward(self):
        config = self._load_reward_configuration() if self.sector6_live else None
        if self.busy or self.reward_in_progress or self.visit_bottles < self.minimum_points:
            return None
        result = self._select_sector7_reward() if self.sector6_live else self._call(7, self.rewards.select_demo_reward)
        if not result:
            return {"status": "integration_required", "message": self._required(7)}
        reward = result.get("reward")
        if not reward:
            self.message.emit(self._required(7))
            return {"status": "integration_required", "message": self._required(7)}
        self.selected_reward = reward
        self.redemption_source = "deposit"
        self.pending_redemption_idempotency_key = uuid.uuid4().hex
        self.pending_redemption_committed = False
        self.reward_in_progress = True
        self.changed.emit()
        return result

    def cancel_pending_reward(self):
        if self.pending_redemption_committed:
            self.message.emit(
                "Sector 6 has already committed this redemption. Do not cancel or start another reward; "
                "retry the Sector 4 confirmation or ask an administrator."
            )
            return False
        if self.redemption_source in ("deposit", "verified_points"):
            self.selected_reward = None
            self.redemption_source = None
            self.reward_in_progress = False
            self.pending_redemption_idempotency_key = None
            self.pending_redemption_committed = False
            self.changed.emit()
            return True
        return False

    def begin_verified_reward(self):
        if self.sector6_live:
            self._load_reward_configuration()
        if self.reward_in_progress or self.points < self.minimum_points:
            self.message.emit(f"You need {self.minimum_points} verified points to redeem a reward.")
            return None
        result = self._select_sector7_reward() if self.sector6_live else self._call(7, self.rewards.select_demo_reward)
        if not result or not result.get("reward"):
            return None
        self.selected_reward = result["reward"]
        self.redemption_source = "verified_points"
        self.pending_redemption_idempotency_key = uuid.uuid4().hex
        self.pending_redemption_committed = False
        self.reward_in_progress = True
        self.changed.emit()
        return result

    def complete_pending_reward(self):
        if not self.reward_in_progress or self.redemption_source not in ("deposit", "verified_points"):
            self.message.emit("There is no pending reward to complete.")
            return False
        if self.busy:
            return False

        self.busy = True
        try:
            source = self.redemption_source
            available_points = self.visit_bottles if source == "deposit" else self.points
            source_receipts = (
                [r for r in self.receipts if r.get("receipt_id") in self.scanned_receipt_ids]
                if source == "verified_points" else []
            )
            redemption = self._call(
                6,
                self.transactions.redeem_demo_reward,
                accepted_bottles=available_points,
                points_to_redeem=self.minimum_points,
                reward=self.selected_reward,
                receipts=source_receipts,
                idempotency_key=self.pending_redemption_idempotency_key,
            )
            if not redemption:
                return False
            self.pending_redemption_committed = True

            receipt = redemption.get("receipt")
            dispense = self._call(4, self.hardware.simulate_dispensing)
            if not dispense or dispense.get("status") not in ("simulated", "dispensed", "confirmed"):
                self.message.emit(
                    "Sector 6 recorded the redemption, but Sector 4 did not confirm dispensing. "
                    "Stop and ask an administrator; do not retry the reward."
                )
                return False

            reward_name = self.selected_reward
            if receipt:
                receipt["reward"] = reward_name
            self.current_receipt = receipt or {
                "receipt_id": "NO-REMAINDER",
                "points": 0,
                "qr_payload": "",
                "receipt_type": "reward_redemption",
                "reward": reward_name,
            }

            if source == "deposit":
                self.visit_bottles = 0
            else:
                consumed_ids = {r.get("receipt_id") for r in source_receipts}
                self.receipts = [r for r in self.receipts if r.get("receipt_id") not in consumed_ids]
                self.scanned_receipt_ids.difference_update(consumed_ids)
                self.points = int(redemption.get("remaining_points", 0))

            if receipt:
                self.receipts.append(receipt)
                # For a scanned-points redemption, the carry-over amount is
                # already reflected in self.points; mark it seen in this session.
                if source == "verified_points":
                    self.scanned_receipt_ids.add(receipt.get("receipt_id"))

            if source == "deposit":
                self.points = 0

            print_ok = True
            if receipt:
                print_ok = self._try_print_receipt(receipt)

            self.reward_in_progress = False
            self.redemption_source = None
            self.selected_reward = None
            self.pending_redemption_idempotency_key = None
            self.pending_redemption_committed = False

            if not print_ok:
                self.message.emit(
                    "Reward was dispensed in demo mode and Sector 6 saved the remaining-points receipt, "
                    "but physical receipt printing needs Sector 4 integration."
                )
            elif receipt:
                self.message.emit(f"{reward_name} was dispensed in demo mode. Remaining-points receipt is ready.")
            else:
                self.message.emit(f"{reward_name} was dispensed in demo mode. No points remain.")
            self.changed.emit()
            return True
        finally:
            self.busy = False

    def add_scanned_receipt_payload(self, payload):
        payload = str(payload or "").strip()
        if not payload:
            self.message.emit("Scan or enter a QR receipt payload first.")
            return None
        receipt_id = payload.split("|", 1)[0]
        if receipt_id in self.scanned_receipt_ids:
            self.message.emit("This receipt has already been validated in the current session.")
            return {"status": "duplicate"}
        if any(r.get("receipt_id") == receipt_id for r in self.receipts):
            return self.scan_demo_receipts()
        candidate = {
            "receipt_id": receipt_id,
            "points": None,
            "qr_payload": payload,
            "receipt_type": "scanned",
            "demo": False,
        }
        self.receipts.append(candidate)
        result = self.scan_demo_receipts()
        if not result or result.get("status") != "success":
            self.receipts = [r for r in self.receipts if r is not candidate]
        return result

    def scan_demo_receipts(self):
        new_receipts = [r for r in self.receipts if r.get("receipt_id") not in self.scanned_receipt_ids]
        if not new_receipts:
            self.message.emit("No new QR receipts are available to validate.")
            return {"status": "empty", "total_points": self.points}
        result = self._call(6, self.transactions.validate_demo_receipts, new_receipts)
        if result and result.get("status") == "success":
            self.scanned_receipt_ids.update(r.get("receipt_id") for r in new_receipts)
            self.points += int(result.get("total_points", 0))
            self.message.emit(f"Receipt(s) verified. Available points: {self.points}")
        self.changed.emit()
        return result or {"status": "integration_required", "message": self._required(6)}

    def choose_reward(self):
        return self.begin_verified_reward()

    def dispense_demo(self):
        result = self._call(4, self.hardware.simulate_dispensing)
        if result:
            self.message.emit(result.get("message", "Demo dispensing complete."))
        return result
