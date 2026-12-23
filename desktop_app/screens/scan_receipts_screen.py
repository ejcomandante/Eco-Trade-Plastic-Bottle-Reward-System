from PySide6.QtWidgets import QLabel, QLineEdit
from screens.common import page, card, button


class ScanReceiptsScreen:
    def __new__(cls, nav, c):
        w, layout = page("Scan your receipts", "Combine verified QR receipts to build your points balance.")
        panel, p = card("QR receipt scanner")
        p.addWidget(QLabel(
            "Scan the actual QR image using a USB QR scanner, or paste its complete signed payload "
            "(receipt code | points | signature). Do not enter only the short BRS receipt ID. "
            "Camera-based scanning still requires Sector 4."
        ))
        payload = QLineEdit()
        payload.setPlaceholderText("Full QR payload: BRS-...|points|signature (not receipt ID only)")
        p.addWidget(payload)
        status = QLabel("")
        status.setWordWrap(True)
        p.addWidget(status)
        layout.addWidget(panel)

        balance = QLabel(f"Verified points currently loaded: {c.points}")
        balance.setObjectName("bigNumber")
        layout.addWidget(balance)
        layout.addStretch()

        def validate():
            raw = payload.text().strip()
            result = c.add_scanned_receipt_payload(raw)
            if result and result.get("status") == "success":
                status.setText(f"Receipt verified. Available points: {c.points}")
                payload.clear()
            elif result and result.get("status") == "duplicate":
                status.setText("This receipt is already loaded.")
            elif result:
                status.setText(result.get("error", result.get("message", "Receipt validation failed.")))
            balance.setText(f"Verified points currently loaded: {c.points}")

        payload.returnPressed.connect(validate)
        layout.addWidget(button("Validate QR Receipt", validate))
        layout.addWidget(button("Validate receipts already loaded", lambda: validate_loaded()))
        layout.addWidget(button("Continue to Points", lambda: nav.go("points")))
        layout.addWidget(button("Back", lambda: nav.go("choice"), secondary=True))

        def validate_loaded():
            result = c.scan_demo_receipts()
            status.setText(
                f"Verified points: {c.points}" if result and result.get("status") == "success"
                else (result or {}).get("message", "No new receipts to validate.")
            )
            balance.setText(f"Verified points currently loaded: {c.points}")

        c.changed.connect(lambda: balance.setText(f"Verified points currently loaded: {c.points}"))
        return w
