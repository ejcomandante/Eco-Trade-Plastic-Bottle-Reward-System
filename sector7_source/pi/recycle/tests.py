import io
import json
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from .models import PointLedger, Prize, Receipt, SpinLog

H = {"HTTP_X_DEVICE_TOKEN": "change-me-esp32-token"}


def post(c, url, body=None, **kw):
    return c.post(url, json.dumps(body or {}), content_type="application/json", **kw)


@override_settings(DEVICE_TOKEN="change-me-esp32-token")
class VendingFlow(TestCase):
    def setUp(self):
        Prize.objects.create(name="Pencil", slot=1, stock=2, weight=10)
        patcher = mock.patch("recycle.hardware.dispense")
        self.dispense = patcher.start()
        self.addCleanup(patcher.stop)

    def test_kiosk_renders_all_reward_video_paths(self):
        response = self.client.get("/")
        for character in ("pencil", "eraser", "correction_tape", "sharpener", "ballpoint_pen", "compass"):
            self.assertContains(response, f"recycle/videos/{character}.mp4")

    def test_seeded_supplies_use_animation_icons_without_wrong_emojis(self):
        code = self.wallet_with([20])
        call_command("seed_prizes", stdout=io.StringIO())
        response = post(self.client, "/api/scan/", {"code": code}).json()
        prizes = {prize["name"]: prize for prize in response["prizes"]}

        self.assertEqual(Prize.objects.get(slot=1).stock, 2)
        for name, character in (
            ("Correction Tape", "correction_tape"),
            ("Sharpener", "sharpener"),
            ("Compass", "compass"),
        ):
            self.assertEqual(prizes[name]["emoji"], "")
            self.assertEqual(prizes[name]["character"], character)

    def bottle(self, g, accepted=True):
        return post(self.client, "/api/deposit/", {"accepted": accepted, "weight_g": g, "points": 99}, **H)

    def wallet_with(self, grams):
        for g in grams:
            self.bottle(g)
        return post(self.client, "/api/session/finish/").json()["code"]

    # --- 1. bottle collection ---
    def test_device_token_required(self):
        self.assertEqual(post(self.client, "/api/deposit/", {"accepted": True, "weight_g": 20}).status_code, 401)

    def test_server_decides_points_not_esp32(self):
        self.assertEqual(self.bottle(20).json()["points"], 1)   # ESP32 claimed 99
        self.assertEqual(self.bottle(30).json()["points"], 1)
        self.assertEqual(self.bottle(50).json()["points"], 1)

    def test_rejected_and_out_of_range_bottles_earn_nothing(self):
        self.bottle(30, accepted=False)
        self.assertEqual(self.bottle(500).json()["points"], 0)
        self.assertEqual(Receipt.objects.count(), 0)

    # --- 2. points ---
    def test_live_points_balance(self):
        self.bottle(20); self.bottle(50)
        s = self.client.get("/api/session/").json()
        self.assertEqual((s["bottles"], s["points"]), (2, 2))

    # --- 4. QR ---
    def test_finish_needs_a_bottle_and_issues_qr(self):
        self.assertEqual(post(self.client, "/api/session/finish/").status_code, 400)
        code = self.wallet_with([20])
        self.assertIn(b"<svg", self.client.get(f"/receipt/{code}.svg").content)
        self.assertEqual(self.client.get("/receipt/nope.svg").status_code, 404)

    def test_unknown_code_rejected(self):
        self.assertEqual(post(self.client, "/api/scan/", {"code": "fake"}).status_code, 404)
        self.assertEqual(post(self.client, "/api/spin/", {"code": "fake"}).status_code, 404)

    def test_open_wallet_cannot_be_spent(self):
        self.bottle(50); self.bottle(50)
        code = Receipt.objects.get().code
        self.assertEqual(post(self.client, "/api/spin/", {"code": code}).status_code, 404)

    # --- 5. dispensing ---
    def test_spin_charges_points_drops_stock_and_dispenses(self):
        code = self.wallet_with([50] * 5)
        r = post(self.client, "/api/spin/", {"code": code}).json()
        self.assertEqual(r["prize"]["name"], "Pencil")
        self.assertEqual(r["character"], "pencil")
        self.assertEqual(r["prize"]["required_points"], 5)
        self.assertEqual(r["prize"]["required_bottles"], 5)
        self.assertEqual(r["balance"], 0)
        self.assertFalse(r["can_spin_again"])
        self.assertEqual(Prize.objects.get().stock, 1)
        self.dispense.assert_called_once()
        self.assertEqual(self.dispense.call_args[0][0], 1)   # servo slot

    def test_spin_selects_character_video_by_prize_slot(self):
        code = self.wallet_with([50] * 58)
        expected = {
            1: "pencil",
            2: "eraser",
            3: "correction_tape",
            4: "sharpener",
            5: "ballpoint_pen",
            6: "compass",
        }
        costs = {1: 5, 2: 5, 3: 15, 4: 8, 5: 10, 6: 15}
        prizes = {1: Prize.objects.get(slot=1)}
        prizes.update({
            slot: Prize.objects.create(name=character, slot=slot, stock=1, weight=1)
            for slot, character in expected.items()
            if slot != 1
        })

        for slot, character in expected.items():
            with mock.patch("recycle.views.random.SystemRandom.choices", return_value=[prizes[slot]]):
                result = post(self.client, "/api/spin/", {"code": code}).json()
            self.assertEqual(result["character"], character)
            self.assertEqual(result["prize"]["required_points"], costs[slot])
            self.assertEqual(result["prize"]["required_bottles"], costs[slot])

    def test_spin_only_selects_rewards_the_balance_covers(self):
        code = self.wallet_with([50] * 5)
        pencil = Prize.objects.get(slot=1)
        sharpener = Prize.objects.create(name="Sharpener", slot=4, stock=1, weight=10)

        with mock.patch("recycle.views.random.SystemRandom.choices", return_value=[pencil]) as choose:
            result = post(self.client, "/api/spin/", {"code": code}).json()

        self.assertEqual(choose.call_args.args[0], [pencil])
        self.assertEqual(result["prize"]["name"], "Pencil")
        self.assertEqual(sharpener.stock, 1)

    def test_spin_reports_cost_of_cheapest_unaffordable_in_stock_reward(self):
        Prize.objects.filter(slot=1).update(stock=0)
        Prize.objects.create(name="Sharpener", slot=4, stock=1, weight=10)
        code = self.wallet_with([50] * 7)

        response = post(self.client, "/api/spin/", {"code": code})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["required_points"], 8)
        self.assertEqual(Receipt.objects.get(code=code).balance, 7)

    def test_not_enough_points(self):
        code = self.wallet_with([20])
        self.assertEqual(post(self.client, "/api/spin/", {"code": code}).status_code, 400)
        self.dispense.assert_not_called()

    def test_out_of_stock_charges_nothing(self):
        Prize.objects.update(stock=0)
        code = self.wallet_with([50] * 5)
        self.assertEqual(post(self.client, "/api/spin/", {"code": code}).status_code, 503)
        self.assertEqual(Receipt.objects.get(code=code).balance, 5)

    def test_points_can_never_go_negative(self):
        code = self.wallet_with([50] * 5)   # 5 pts = one pencil / eraser spin
        post(self.client, "/api/spin/", {"code": code})
        self.assertEqual(post(self.client, "/api/spin/", {"code": code}).status_code, 400)
        self.assertEqual(Prize.objects.get().stock, 1)

    def test_failed_dispense_can_be_refunded_once(self):
        from .admin import SpinLogAdmin
        from django.contrib.admin.sites import site
        code = self.wallet_with([50] * 5)
        post(self.client, "/api/spin/", {"code": code})
        SpinLog.objects.update(status=SpinLog.FAILED)
        ma = SpinLogAdmin(SpinLog, site)
        ma.message_user = lambda *a, **k: None
        ma.refund_failed(None, SpinLog.objects.all())
        ma.refund_failed(None, SpinLog.objects.all())   # second click does nothing
        r = Receipt.objects.get(code=code)
        self.assertEqual((r.balance, Prize.objects.get().stock), (5, 2))
        self.assertEqual(PointLedger.objects.filter(reason="refund").count(), 1)
