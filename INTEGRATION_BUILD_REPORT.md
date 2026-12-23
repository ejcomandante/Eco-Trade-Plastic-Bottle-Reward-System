# Integration Build Report

## What was integrated

- Kept Sector 5 as a PySide6 desktop application.
- Kept Sector 6 as a separate Django backend.
- Added an HTTP/JSON adapter in Sector 5. The desktop app does not import Django modules or share the backend database.
- Added Sector 6 API endpoints for health, deposit receipt creation, receipt validation, and reward redemption.
- Added deposit idempotency keys and reward-redemption idempotency keys to reduce duplicate records when a request is retried.
- Added signed QR payload rendering in the Sector 5 receipt screen.
- Added a QR payload input that supports a USB QR scanner in keyboard mode or manual paste.
- Added multi-receipt validation without consuming the receipts.
- Added atomic redemption that marks source receipts as used and creates a carry-over receipt for the remainder.
- Enforced the project rule of one point per accepted PET/HDPE bottle in the kiosk API.
- Kept Sector 4, Sector 7 and Sector 8 on demo adapters in the supplied configuration.

## Important behavior

- A deposit of 3 bottles creates one signed 3-point receipt.
- Two separate receipts (for example 3 points + 4 points) can be validated together.
- Redeeming 5 from 7 verified points creates a new 2-point carry-over receipt.
- Redeeming exactly 5 points creates no zero-point receipt.
- Sector 6 validates QR signatures and checks that the receipt is still unclaimed.
- Sector 6 does not print through its own printer function during the Sector 5 integration. Sector 4 owns physical printer control.

## Checks performed

- Python syntax compilation: all 45 Python source files passed.
- JSON configuration validation: passed.
- Sector 5 unit tests: 5 passed.
- Sector 5 HTTP adapter: exercised with mocked HTTP responses for the expected endpoint paths, response mapping, and deposit idempotency key.

## Checks not performed

The Django runtime tests were added under `backend/rewards/tests.py`, but could not be executed in this environment because Django is not installed here. After installing `backend/requirements.txt`, run:

```powershell
cd backend
python manage.py migrate
python manage.py check
python manage.py test rewards
```

The PySide6 desktop window and the live Django server were not launched together here. The physical printer, camera, bottle sensors, motors, and reward dispenser were not tested.

## Still pending before real machine operation

1. Sector 4 must provide confirmed hardware operations for bottle acceptance, camera/QR scanning if required, thermal printing, and reward dispensing.
2. Sector 7 must provide the authoritative reward-selection result and equal-probability logic. The current Sector 7 adapter is still a demo placeholder.
3. Sector 8 must provide accepted/rejected/uncertain bottle classification. The current Sector 8 adapter is still a demo placeholder.
4. Before live dispensing, implement a reservation/commit or compensation process between the Sector 6 points ledger and Sector 4's physical dispenser. The current API records a redemption before Sector 4 confirms the physical dispense; that is acceptable only for the current demo integration and must be hardened before production.
5. Configure strong Django secrets, `DJANGO_DEBUG=0`, allowed hosts, and a shared `KIOSK_API_TOKEN` before exposing the backend to a school network.

## Run arrangement

Use separate Python virtual environments:
- `desktop_app/requirements.txt` for Sector 5.
- `backend/requirements.txt` for Sector 6.

The supplied desktop settings use `http://127.0.0.1:8000` and set Sector 6 mode to `live`, while the other sectors remain in demo mode.
