from PySide6.QtWidgets import QLabel, QHBoxLayout, QProgressBar
from screens.common import page, card, button


class DepositScreen:
    def __new__(cls, nav, controller):
        w, layout = page(
            "Bottle deposit",
            "Each accepted bottle earns 1 point. Bottle acceptance is simulated until Sectors 4 and 8 are connected."
        )
        panel, p = card("Your current deposit")
        count_label = QLabel()
        count_label.setObjectName("bigNumber")
        hint = QLabel("Accepted bottles")
        progress = QProgressBar()
        progress.setRange(0, controller.minimum_points)
        p.addWidget(count_label)
        p.addWidget(hint)
        p.addWidget(progress)
        layout.addWidget(panel)
        layout.addStretch()

        row = QHBoxLayout()
        simulate = button("＋  Simulate accepted bottle", controller.simulate_bottle)
        print_receipt = button("Print Receipt", lambda: DepositScreen.print_receipt(nav, controller), secondary=True)
        receive_reward = button("Receive Reward", lambda: DepositScreen.receive_reward(nav, controller))
        for item in (simulate, print_receipt, receive_reward):
            item.setMinimumHeight(54)
            row.addWidget(item)
        layout.addLayout(row)
        layout.addWidget(button("Back", lambda: nav.go("choice"), secondary=True))

        def update_count():
            count_label.setText(str(controller.visit_bottles))
            progress.setValue(min(controller.visit_bottles, controller.minimum_points))
            active = not controller.reward_in_progress and not controller.busy
            simulate.setEnabled(active)
            print_receipt.setEnabled(active and controller.visit_bottles > 0)
            receive_reward.setEnabled(active and controller.visit_bottles >= controller.minimum_points)

        controller.changed.connect(update_count)
        update_count()
        return w

    @staticmethod
    def print_receipt(nav, controller):
        if controller.print_deposit_receipt():
            nav.go("receipt")

    @staticmethod
    def receive_reward(nav, controller):
        result = controller.begin_deposit_reward()
        if result and result.get("status") == "integration_required":
            return
        if result:
            nav.go("reward")
