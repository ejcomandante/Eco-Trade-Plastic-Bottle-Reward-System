#!/bin/bash
# Full-screen touchscreen on the Pi. Add to autostart.
chromium-browser --kiosk --noerrdialogs --disable-infobars --incognito http://localhost:8000/
