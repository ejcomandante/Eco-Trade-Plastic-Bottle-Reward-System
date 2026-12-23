# Sector 5 — Eco-Trade Touchscreen Desktop Application

Python + PySide6 desktop interface. Sector 5 connects to Sector 6 through HTTP/JSON using `services/sector6_interface.py`.

## Run on Windows PowerShell

```powershell
cd desktop_app
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

The configuration file is `config/settings.json`. It currently sets `sector6.mode` to `live` and points to `http://127.0.0.1:8000`. Sector 4 and Sector 8 remain demo adapters.

## Sector 7 reward animations

The reward screen runs the Sector 7 selection result through a shuffle sequence and then plays the matching MP4 from `assets/sector7_reward_videos/` for Pencil, Black Ballpen, Eraser, Sharpener, or Correction Tape. Sector 7's supplied files do not include a Glue animation; Glue therefore displays a text reveal instead of an unrelated video. If Qt Multimedia cannot decode a video on the computer, the selected reward remains visible and the Continue button is enabled.

PySide6 is installed from the `PySide6` package in `requirements.txt`, which includes the Qt Multimedia modules. MP4 playback also depends on codec support in the local Qt/Windows multimedia backend.

## Current boundaries

- Sector 5: student touchscreen workflow, QR payload presentation, workflow coordination, and reward animation playback.
- Sector 6: official deposit records, signed QR creation, receipt validation, points redemption, carry-over receipt, settings and inventory.
- Sector 7: uniform random reward selection plus the supplied reward animation assets used by Sector 5.
- Sector 4: simulated bottle confirmation, printing and dispensing. Physical camera/printer/actuators are not connected.
- Sector 8: demo accepted-bottle classification only.

A USB QR scanner in keyboard-wedge mode can enter the QR payload into the receipt field. Camera-based scanning is still pending Sector 4 integration. Do not use this build to operate physical motors or claim a production-ready end-to-end machine.
