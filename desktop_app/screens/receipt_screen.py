from io import BytesIO

import qrcode
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel
from screens.common import page, card, button


class ReceiptScreen:
    def __new__(cls, nav, controller):
        w, layout = page("Receipt Details", "Review your official transaction receipt.")
        panel, p = card("Receipt information")
        receipt_id, points, detail = QLabel(), QLabel(), QLabel()
        points.setObjectName("bigNumber")
        detail.setWordWrap(True)
        qr = QLabel("QR receipt will appear here")
        qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr.setFixedSize(286, 286)
        qr.setScaledContents(False)
        qr.setStyleSheet("background:white;border:2px dashed #58A66A;border-radius:12px;padding:8px;color:#246B45;")
        note = QLabel(
            "Sector 6 creates and validates the signed QR receipt. Sector 4 is responsible "
            "for the physical thermal printer. If printing is unavailable, keep this screen "
            "or ask an administrator before leaving."
        )
        note.setWordWrap(True)
        p.addWidget(QLabel("Receipt ID")); p.addWidget(receipt_id)
        p.addWidget(QLabel("Points on this receipt")); p.addWidget(points)
        p.addWidget(detail)
        p.addWidget(qr, 0, Qt.AlignmentFlag.AlignHCenter)
        p.addWidget(note)
        layout.addWidget(panel)
        layout.addWidget(button("Add More Bottles", lambda: nav.go("deposit")))
        layout.addWidget(button("Scan Receipts / Check Points", lambda: nav.go("scan"), secondary=True))
        layout.addWidget(button("Return to Home", lambda: nav.go("welcome"), secondary=True))

        def update_receipt():
            receipt = controller.current_receipt
            if not receipt:
                receipt_id.setText("No receipt created")
                points.setText("—")
                detail.setText("")
                qr.setText("No QR receipt available")
                qr.setPixmap(QPixmap())
                return
            receipt_id.setText(str(receipt.get("receipt_id", "Pending Sector 6")))
            points.setText(str(receipt.get("points", "—")))
            if receipt.get("receipt_type") == "reward_redemption":
                detail.setText(
                    f"Reward: {receipt.get('reward', controller.selected_reward or '—')}\\n"
                    f"Remaining points: {receipt.get('points', 0)}"
                )
            else:
                detail.setText("Points earned from this deposit.")
            payload = receipt.get("qr_payload", "")
            if payload and not receipt.get("demo", False) and payload != "NOT-A-REAL-QR":
                image = qrcode.make(payload)
                buffer = BytesIO()
                image.save(buffer, format="PNG")
                pixmap = QPixmap()
                pixmap.loadFromData(buffer.getvalue(), "PNG")
                qr.setPixmap(pixmap.scaled(260, 260, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation))
                qr.setText("")
            else:
                qr.setPixmap(QPixmap())
                qr.setText("DEMO QR\\nNOT VALID")

        controller.changed.connect(update_receipt)
        update_receipt()
        return w
