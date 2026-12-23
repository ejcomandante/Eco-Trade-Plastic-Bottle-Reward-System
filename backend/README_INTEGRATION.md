# Eco-Trade — Sector 6 Django Backend

This is the Sector 6 backend retained as a separate Django service. Sector 5 connects to it over HTTP; it does not import Django models or access the SQLite database directly.

## Implemented kiosk API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health/` | Backend health check |
| POST | `/api/session/complete/` | Save accepted bottles and create a signed QR receipt |
| POST | `/api/receipts/validate/` | Validate multiple receipts without consuming them |
| POST | `/api/rewards/redeem/` | Atomically consume receipt points, record a reward redemption, and create a carry-over QR receipt |

The admin dashboard remains at `/dashboard/`; Django administration remains at `/admin/`.

## Instructor point rule

The kiosk API enforces the instructor's fixed rule: **1 accepted PET/HDPE bottle = 1 point**. Migration `0002_sector5_kiosk_api` updates existing PET/HDPE rate rows to 1, and the admin cannot edit the points-per-unit field for this system.

## Run on Windows PowerShell

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

$env:DJANGO_SECRET_KEY = "replace-with-a-long-random-secret"
$env:QR_HMAC_SECRET = "replace-with-a-different-long-random-secret"
$env:DJANGO_DEBUG = "1"
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost"
# Optional but recommended when the backend is reachable over a network:
$env:KIOSK_API_TOKEN = "your-shared-kiosk-token"

python manage.py migrate
python manage.py check
python manage.py test rewards
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

For a backend on another computer, bind Django to `0.0.0.0:8000`, add that computer's IP/host to `DJANGO_ALLOWED_HOSTS`, and set the matching URL and API token in `desktop_app/config/settings.json`. Restrict network access with the school LAN/firewall.

## Important behavior

- Receipt validation is read-only. It does not mark receipts as used.
- A successful redemption marks the source receipts as redeemed and creates a new QR receipt for any remaining points. Example: 7 points → redeem 5 → new receipt for 2.
- The redemption endpoint requires an idempotency key so a retry does not create a second redemption.
- Physical printing remains Sector 4's responsibility. The Sector 5 client asks Sector 6 to create the receipt but does not ask Sector 6 to print it.
- Reward name is accepted from the caller. The authoritative reward selection and probability rules remain Sector 7's responsibility; Sector 7 is not integrated in this package.

## Security before deployment

Do not deploy with development secrets or `DJANGO_DEBUG=1`. Set unique strong values for `DJANGO_SECRET_KEY` and `QR_HMAC_SECRET`, configure `DJANGO_ALLOWED_HOSTS`, set `KIOSK_API_TOKEN`, and keep the backend on a trusted network. The sample SQLite database is not included.
