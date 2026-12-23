from PySide6.QtWidgets import QLabel
from screens.common import page, card, button

class PointsScreen:
    def __new__(cls, nav, c):
        w, layout = page("Your points", "Only verified receipts should contribute to the official points balance.")
        panel, p = card("Verified points balance")
        number = QLabel()
        number.setObjectName("bigNumber")
        p.addWidget(number)
        p.addWidget(QLabel("5 points are required to redeem one reward."))
        layout.addWidget(panel)
        layout.addStretch()
        layout.addWidget(button("Redeem a reward", lambda: PointsScreen.redeem(nav, c)))
        layout.addWidget(button("Scan more receipts", lambda: nav.go("scan"), secondary=True))
        layout.addWidget(button("Home", lambda: nav.go("welcome"), secondary=True))
        c.changed.connect(lambda: number.setText(str(c.points)))
        number.setText(str(c.points))
        return w

    @staticmethod
    def redeem(nav, controller):
        result = controller.begin_verified_reward()
        if result:
            nav.go("reward")
