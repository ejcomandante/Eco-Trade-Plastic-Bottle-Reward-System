# Eco Vending Machine: Bottles → Points → QR → School Supplies

One machine that encourages recycling by combining five things:

| # | Feature | Where it lives |
|---|---|---|
| 1 | **Automated bottle collection** | `esp32/bottle_input.ino` (IR + load cell + gate servo) → `POST /api/deposit/` |
| 2 | **Digital point management** | `recycle/models.py` (`PointLedger`, append-only; balance = sum) |
| 3 | **Interactive animations** | `templates/recycle/kiosk.html` (falling bottle, counting points, progress meter, spinning capsule machine, prize drop, confetti) |
| 4 | **QR-based transactions** | `/api/session/finish/` closes your wallet and prints / shows its QR; `/api/scan/` and `/api/spin/` use it |
| 5 | **Automatic school-supply distribution** | `recycle/hardware.py` (servo per slot), stock tracked per `Prize`, failed drops refundable |
| 6 | **Reward character videos** | `recycle/static/recycle/videos/` (six MP4 clips, selected by prize slot) |

```
ESP32 (IR, load cell, gate servo) --WiFi--> Raspberry Pi (Django + SQLite)
                                             ├─ Touchscreen kiosk (Chromium)
                                             ├─ USB QR scanner (types the code + Enter)
                                             ├─ Thermal printer (QR receipt)
                                             └─ Servos on GPIO (one per supply slot)
```

## Flow
1. A bottle hits the tray. The ESP32 checks IR + weight and POSTs it. The Pi validates the weight and awards **1 point per accepted bottle**.
2. The kiosk shows each bottle dropping in and the points counting up.
3. **Get my QR code** closes the wallet and prints the QR (also shown on screen if the printer is down).
4. Scan the QR → spin the roulette. It randomly selects from in-stock rewards the wallet can afford, then charges the selected reward's cost: eraser/pencil 5 points (5 bottles), sharpener 8 (8 bottles), ballpoint pen 10 (10 bottles), correction tape/compass 15 (15 bottles).
5. If the servo jams, the spin is marked `failed`; staff select it in `/admin` → *Refund selected FAILED spins* (points returned once, item restocked).

## Run
```bash
cd pi
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"
python manage.py migrate
python manage.py seed_prizes            # seeds six rewards; preserves stock when updating existing slots
python manage.py createsuperuser
python manage.py test recycle           # 17 tests
export DEVICE_TOKEN=your-secret PRINTER_ENABLED=1 DISPENSER_ENABLED=1   # leave unset to simulate
python manage.py runserver 0.0.0.0:8000
./kiosk.sh                              # in the Pi desktop session
```
Flash `esp32/bottle_input.ino` after setting `WIFI_SSID`, `WIFI_PASS`, `SERVER` and the same `DEVICE_TOKEN`.
Printer IDs: `lsusb` → `PRINTER_VID` / `PRINTER_PID`. Servo pins and slots: `SERVO_PINS` in `settings.py`.
After each spin, the kiosk plays the selected reward character's congratulatory clip. Slots 1–6 map to pencil, eraser, correction tape, sharpener, ballpoint pen, and compass, respectively.
Correction tape, sharpener, and school compass use their matching character animations as icons instead of unrelated emoji.

## Safety rules built in
- Points, stock and the spin record change in **one transaction** (SQLite `IMMEDIATE` mode), so points can't go negative or be double-spent.
- Ledger rows are unique per `(receipt, reason, ref)`, so retries can't award or charge twice.
- Only a **closed** (printed) wallet can be spent; the QR code has 72 bits of randomness.
- If no supplies are left, nothing is charged.

## Merged from
- **bottle-gacha**: ESP32 sketch, Django kiosk, printer, servo dispenser.
- **sector7-engine**: append-only points ledger with idempotent keys, and the "charge points + reduce stock + record the spin in one transaction" design.

## Left out on purpose (not part of these six features)
Quiz, facts, badges, daily/weekly challenges, impact numbers, class/student registry, the solar/battery monitor page, and the one-time staff voucher (the machine now dispenses by itself, so no staff redemption is needed).

## Known limits
Kiosk endpoints are open on the local network (keep the Pi on a private hotspot). Replace `SECRET_KEY` and set `DEBUG=False` before deployment. Calibrate `CAL_FACTOR` and `MIN_G`/`MAX_G` in the sketch with real bottles, and keep `MIN_BOTTLE_G`/`MAX_BOTTLE_G` in `settings.py` in sync.
