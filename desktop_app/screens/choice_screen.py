from PySide6.QtWidgets import QLabel
from screens.common import page, card, button


class ChoiceScreen:
    def __new__(cls, nav, controller):
        w, layout = page("What would you like to do?", "Choose how you want to use the Eco-Trade machine.")
        panel, p = card("Choose an action")
        p.addWidget(QLabel("Deposit accepted plastic bottles to earn points, or scan your QR receipts to check your points."))
        if controller.sector6_live:
            p.addWidget(QLabel("Sector 6 is configured to use the Django backend for official QR and transaction records. Start the backend before testing. Sectors 4, 7 and 8 remain simulated or pending."))
        elif controller.demo_mode:
            p.addWidget(QLabel("DEMO MODE: other sectors are represented by test adapters. No official points or QR records are created."))
        else:
            p.addWidget(QLabel("Integration mode is selected, but the Sector 6 API is not configured."))
        layout.addWidget(panel)
        layout.addStretch()
        deposit = button("♻  Deposit Bottle", lambda: nav.go("deposit"))
        scan = button("▦  Scan QR Code", lambda: nav.go("scan"))
        deposit.setMinimumHeight(60); scan.setMinimumHeight(60)
        scan.setProperty("secondary", "true")
        layout.addWidget(deposit); layout.addWidget(scan)
        layout.addWidget(button("Back", lambda: nav.go("welcome"), secondary=True))
        return w
