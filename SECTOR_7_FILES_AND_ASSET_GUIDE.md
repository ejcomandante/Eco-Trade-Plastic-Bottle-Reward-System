# Sector 7 files preserved in this package

This package now includes the complete original Sector 7 source tree under `sector7_source/`.

## Preserved original files

- `sector7_source/esp32/bottle_input.ino` — original ESP32 bottle-input sketch.
- `sector7_source/pi/` — original Raspberry Pi Django project, including `gacha_project/`, `recycle/`, `hardware.py`, `tkiosk.py`, `kiosk.sh`, migrations, templates, tests, and requirements.
- `sector7_source/pi/recycle/assets/animations/` — original six MP4 animation clips.
- `sector7_source/pi/recycle/static/recycle/videos/` — original six static video clips.

Copies of the six clips from `assets/animations/` are also placed in:

`desktop_app/assets/sector7_reward_videos/`

## Important integration distinction

The active integrated application remains:

- Sector 5: `desktop_app/`
- Sector 6: `backend/`
- Sector 7 reward selection adapter: `desktop_app/services/sector7_interface.py`, with reward inventory managed by Sector 6.

The original Sector 7 Raspberry Pi Django application is preserved as source/reference, but it is **not started as a second backend**. It has its own Django project, database, receipt/points ledger, reward model, and hardware-control flow. Running it alongside the integrated Sector 6 backend without an agreed migration/adaptation plan would create duplicate transaction systems and potential conflicts.

The original ESP32 sketch is preserved but is not automatically flashed or connected by this desktop package. Its Wi-Fi endpoint, authentication token, bottle validation contract, and hardware pins must be aligned with the active Sector 6 API and the actual machine before deployment.

The MP4 files are preserved and copied into the desktop assets folder. The current Sector 5 reward screen still uses its existing text shuffle/result presentation; it does not yet play these MP4 files. Also note that the original video set includes a Compass clip but does not include a Glue clip. Compass is not one of the six approved rewards in the current integrated system.

Do not delete `sector7_source/`: it contains the original team's implementation and hardware-related source files for future integration.
