"""Raspberry Pi hardware: servo dispenser + thermal QR printer.
Everything falls back to log-only 'simulation' unless enabled in settings."""
import logging
import threading
import time

from django.conf import settings

log = logging.getLogger(__name__)

try:
    from gpiozero import AngularServo
except Exception:  # not on a Pi
    AngularServo = None

_servos = {}
_lock = threading.Lock()


def _servo(slot):
    if slot not in _servos:
        _servos[slot] = AngularServo(settings.SERVO_PINS[slot], min_angle=-90, max_angle=90,
                                     min_pulse_width=0.0005, max_pulse_width=0.0025)
    return _servos[slot]


def _run(slot):
    with _lock:   # one servo at a time keeps the current draw low
        if not settings.DISPENSER_ENABLED or AngularServo is None:
            log.info("[SIM] dispense slot %s", slot)
            return True
        s = _servo(slot)
        s.angle = 90
        time.sleep(settings.DISPENSE_SECONDS)
        s.angle = -90
        time.sleep(0.5)
        s.detach()
        return True


def dispense(slot, on_done=None):
    """Drop one item from this slot without blocking the touchscreen animation.
    on_done(ok) is called afterwards so the result (dispensed / failed) can be recorded."""
    def run():
        try:
            ok = _run(slot)
        except Exception:
            log.exception("dispense failed, slot %s", slot)
            ok = False
        if on_done:
            on_done(ok)
    threading.Thread(target=run, daemon=True).start()


def print_receipt(receipt):
    if not settings.PRINTER_ENABLED:
        log.info("[SIM] print receipt %s (%s pts)", receipt.code, receipt.points)
        return
    from escpos.printer import Usb
    p = Usb(settings.PRINTER_VID, settings.PRINTER_PID)
    p.set(align="center", bold=True, double_height=True)
    p.text("RECYCLE & WIN\n")
    p.set(align="center")
    p.text(f"Bottles: {receipt.bottles}\n")
    p.text(f"Points: {receipt.points}\n\n")
    p.qr(receipt.code, size=8)
    p.text(f"\n{receipt.code}\n")
    p.text("Scan at the machine to claim\nyour school supplies\n\n")
    p.cut()
    p.close()
