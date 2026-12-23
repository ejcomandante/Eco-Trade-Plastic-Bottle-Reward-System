from PySide6.QtWidgets import QLabel, QWidget, QVBoxLayout
from screens.common import page, card, button


class DispensingScreen(QWidget):
    """Reward confirmation screen; refreshes the selected reward on every visit."""

    def __init__(self, nav, controller):
        super().__init__()
        self.nav = nav
        self.controller = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(14)
        heading = QLabel("Collect your reward")
        heading.setObjectName("title")
        layout.addWidget(heading)
        subtitle = QLabel("The prize shown here is the same selection returned by Sector 7.")
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        panel, p = card("Your selected reward")
        self.reward_label = QLabel("Your selected reward")
        self.reward_label.setObjectName("bigNumber")
        self.reward_label.setWordWrap(True)
        p.addWidget(self.reward_label)
        p.addWidget(QLabel(
            "After the reward is dispensed, the machine records the redemption "
            "and automatically prepares a QR receipt for any points remaining."
        ))
        layout.addWidget(panel)
        layout.addStretch()
        self.finish_button = button("Confirm reward received & print receipt", self._complete)
        self.finish_button.setMinimumHeight(54)
        layout.addWidget(self.finish_button)
        layout.addWidget(button("Back to reward", lambda: self.nav.go("reward"), secondary=True))

    def showEvent(self, event):
        super().showEvent(event)
        self.reward_label.setText(self.controller.selected_reward or "No reward selected")
        self.finish_button.setEnabled(bool(self.controller.reward_in_progress))

    def _complete(self):
        self.finish_button.setEnabled(False)
        if self.controller.complete_pending_reward():
            self.nav.go("receipt")
        else:
            self.finish_button.setEnabled(True)
