from PySide6.QtWidgets import QLabel, QHBoxLayout
from screens.common import page, card, button

class WelcomeScreen:
    def __new__(cls, nav, controller):
        w, layout = page("Welcome to Eco-Trade!", "Turn empty plastic bottles into useful rewards.")
        panel, p = card("A cleaner school starts with one bottle.")
        p.addWidget(QLabel("♻"))
        text = QLabel("Insert accepted plastic bottles, collect points, and redeem a school supply reward.")
        text.setWordWrap(True)
        p.addWidget(text)
        p.addWidget(QLabel("5 verified points = 1 reward"))
        layout.addWidget(panel)
        layout.addStretch()
        start = button("Start", lambda: (controller.start_visit(), nav.go("choice")))
        start.setMinimumHeight(58)
        layout.addWidget(start)
        layout.addWidget(QLabel("Please ask a teacher for help if the machine displays an error."))
        return w
