# Eco-Trade — Sector 5 + Sector 6 Integration Package

This package keeps the two sectors as separate applications connected through a documented HTTP API.

## Architecture

```text
Raspberry Pi / Touchscreen
└── desktop_app/                 Sector 5 — Python + PySide6
    ├── Student screens and workflow
    └── services/sector6_interface.py
             │ HTTP/JSON
             ▼
backend/                         Sector 6 — Django + SQLite
    ├── QR receipt creation and signature
    ├── Receipt validation
    ├── Points ledger and redemption records
    └── Admin dashboard
```

Sector 5 does not import Sector 6's Django code or share its database file. This separation avoids dependency conflicts and makes the two components independently testable.

## Current integration status

- Sector 5 desktop application: retained and connected to Sector 6's API.
- Sector 6 backend: retained; API additions provide the operations Sector 5 needs.
- Sector 4: still simulated in this build (bottle confirmation, physical thermal printer, and reward dispensing are not live).
- Sector 7: not integrated; its demo adapter is still used for testing the interface.
- Sector 8: still simulated for accepted-bottle events.
- Sector 3: physical bottle and reward mechanisms are not connected.

The app configuration intentionally uses the real Sector 6 backend while leaving the other sectors in demo mode. The window banner reads `SECTOR 6 API · OTHERS DEMO`.

## 1. Start Sector 6 backend

Open a terminal:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Set environment secrets before running the backend; see `backend/README_INTEGRATION.md`.

## 2. Start Sector 5 desktop app

Open a second terminal:

```powershell
cd desktop_app
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

The supplied `desktop_app/config/settings.json` points to `http://127.0.0.1:8000` and sets Sector 6 mode to `live`.

If Django runs on a different computer, change `base_url` to that computer's address and configure the same `api_token` in the desktop settings and `KIOSK_API_TOKEN` environment variable on the backend.

## 3. What to test

1. Confirm the Sector 6 backend is running.
2. Start the desktop app. Confirm the banner says `SECTOR 6 API · OTHERS DEMO`.
3. Deposit one simulated accepted bottle and choose **Print Receipt**. Sector 6 should create a real database transaction and signed QR payload; Sector 4's print confirmation is still simulated.
4. Repeat with three bottles. The receipt should contain 3 points.
5. Open **Scan QR Code** and scan/paste the QR payload. The backend should validate it and show 3 points.
6. Deposit or scan another receipt. The balance should accumulate.
7. With 5 or more verified points, the demo Sector 7 adapter can select a reward. Redeeming 5 points should return a new QR receipt for the remainder. Example: 7 points → reward → 2-point carry-over receipt.

## Important limitations

- The app currently simulates bottle acceptance and reward dispensing. Do not connect this build directly to live motors or treat the workflow as production-ready.
- Sector 7's random selection and equal-probability rules are still a placeholder.
- Sector 4 must later provide confirmed printer and dispensing operations. A production design should coordinate point redemption and physical dispensing with a reservation/commit or compensation protocol so that a hardware failure cannot leave the ledger and machine out of sync.
- The QR scanner field accepts a USB QR scanner in keyboard mode or a pasted payload. Camera-based scanning remains a Sector 4 integration.
- The backend uses a development SQLite database created locally by migrations. Do not copy or commit a live database.
- Separate Python virtual environments are intentional: one for PySide6 and one for Django.

## Folder guide

- `desktop_app/` — Sector 5 desktop application.
- `backend/` — Sector 6 Django project.
- `INTEGRATION_NOTES.md` — API contract and known integration boundaries.


## Fixes in this revision

- The staff dashboard validation field accepts either the short receipt code shown in Recent QR Transactions or the complete signed QR payload. This short-code shortcut is for the staff-authenticated dashboard only.
- The desktop kiosk receipt scanner requires the complete signed QR payload from the actual QR image (receipt code, points, and signature). A short `BRS-...` display code alone is not the signed QR data.
- The desktop receipt screen now reserves a centered 286 px QR area so the QR is not squeezed into the explanatory text.
- Each desktop screen is placed in a scroll area, so content remains reachable in a smaller, non-maximized window. The window minimum size is also reduced.


## Sector 5 + Sector 6 + Sector 7 update

After `python manage.py migrate`, sign in to Django Admin and configure:
1. **Eco-Trade settings**: defaults are 1 point per bottle and 5 points per reward. The reward threshold is administrator-configurable; the bottle rate remains 1 point per accepted bottle.
2. **Reward inventory**: enter the actual stock count for Pencil, Black Ballpen, Eraser, Sharpener, Correction Tape and Glue.

The reward draw remains disabled until all six approved rewards have at least one item in stock. This preserves equal 1/6 probability. Sector 7 supplies only the uniform selection algorithm; Sector 5 displays the result and Sector 6 owns points, settings, stock and redemption records. Physical dispensing remains a Sector 4/3 integration task.


## Sector 5 + Sector 6 + Sector 7 update

After `python manage.py migrate`, sign in to Django Admin and configure:
1. **Eco-Trade settings**: default is 1 point per bottle and 5 points per reward.
2. **Reward inventory**: enter the actual stock count for Pencil, Black Ballpen, Eraser, Sharpener, Correction Tape and Glue.

The reward draw remains disabled until all six approved rewards have at least one item in stock. This preserves equal 1/6 probability. Sector 7 supplies only the uniform selection algorithm; Sector 5 displays the result and Sector 6 owns points, settings, stock and redemption records. Physical dispensing remains a Sector 4/3 integration task.


## Sector 5 + Sector 6 + Sector 7 update

After `python manage.py migrate`, sign in to Django Admin and configure:
1. **Eco-Trade settings**: default is 1 point per bottle and 5 points per reward.
2. **Reward inventory**: enter the actual stock count for Pencil, Black Ballpen, Eraser, Sharpener, Correction Tape and Glue.

The reward draw remains disabled until all six approved rewards have at least one item in stock. This preserves equal 1/6 probability. Sector 7 supplies only the uniform selection algorithm; Sector 5 displays the result and Sector 6 owns points, settings, stock and redemption records. Physical dispensing remains a Sector 4/3 integration task.

## Original Sector 7 source, ESP32, Raspberry Pi, and MP4 files

The complete original Sector 7 project is preserved under `sector7_source/`. See `SECTOR_7_FILES_AND_ASSET_GUIDE.md` for the file map and an explanation of which components are preserved versus actively connected to the integrated runtime. Reward MP4 copies are also available under `desktop_app/assets/sector7_reward_videos/`.

## Sector 7 MP4 playback update

The Sector 5 reward screen now plays the matching Sector 7 MP4 after the reward shuffle for Pencil (`pencil.mp4`), Black Ballpen (`ballpen.mp4`), Eraser (`eraser.mp4`), Sharpener (`sharpener.mp4`), and Correction Tape (`correction tape.mp4`). No Glue MP4 was present in the supplied Sector 7 archive, so Glue uses a text-only reveal. The reward screen reads the selected reward when it is shown, and the dispensing screen refreshes its reward label on entry; this fixes stale values captured when the screens were first constructed. Video playback uses Qt Multimedia and may depend on the codecs available in the local Windows multimedia backend. If playback fails, the selected reward remains visible and the student can continue.

## Validation performed for this update

- Python syntax compilation: passed for the desktop and backend Python source files.
- Desktop tests: 8 passed.
- MP4 assets: six distinct Sector 7 clips are present in the desktop asset directory; five map to approved rewards and Compass is retained as an original source asset but is not an approved reward.
- Backend runtime tests and a live Qt GUI/video playback test could not be run in this build environment because Django/PySide6 dependencies were not available and package installation was blocked by network access. Run the full two-terminal test on the Windows development computer.
