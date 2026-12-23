from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QStackedWidget,
    QMessageBox, QScrollArea, QSizePolicy,
)
from app.navigation import Navigation
from app.workflow_controller import WorkflowController
from screens.welcome_screen import WelcomeScreen
from screens.choice_screen import ChoiceScreen
from screens.deposit_screen import DepositScreen
from screens.receipt_screen import ReceiptScreen
from screens.scan_receipts_screen import ScanReceiptsScreen
from screens.points_screen import PointsScreen
from screens.reward_screen import RewardScreen
from screens.dispensing_screen import DispensingScreen

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Eco-Trade | Sector 5")
        self.resize(1100, 720)
        self.setMinimumSize(640, 420)
        self.controller = WorkflowController()

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("♻  Eco-Trade")
        brand.setStyleSheet("font-size:18px;font-weight:800;color:#246B45;")
        mode_text = (
            "SECTOR 6 API · OTHERS DEMO"
            if self.controller.sector6_live and self.controller.demo_mode
            else ("DEMO MODE" if self.controller.demo_mode else "INTEGRATION MODE")
        )
        mode = QLabel(mode_text)
        mode.setStyleSheet("background:#FFF2CC;color:#755B13;padding:6px 10px;border-radius:8px;font-weight:700;")
        header.addWidget(brand)
        header.addStretch()
        header.addWidget(mode)
        layout.addLayout(header)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self.nav = Navigation(self.stack)

        self._register_scrollable("welcome", WelcomeScreen(self.nav, self.controller))
        self._register_scrollable("choice", ChoiceScreen(self.nav, self.controller))
        self._register_scrollable("deposit", DepositScreen(self.nav, self.controller))
        self._register_scrollable("receipt", ReceiptScreen(self.nav, self.controller))
        self._register_scrollable("scan", ScanReceiptsScreen(self.nav, self.controller))
        self._register_scrollable("points", PointsScreen(self.nav, self.controller))
        self._register_scrollable("reward", RewardScreen(self.nav, self.controller))
        self._register_scrollable("dispensing", DispensingScreen(self.nav, self.controller))

        self.controller.message.connect(self.show_message)
        self.nav.go("welcome")
        self.setCentralWidget(root)


    def _register_scrollable(self, name, screen):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        screen.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        area.setWidget(screen)
        self.nav.register(name, area)

    def show_message(self, message):
        QMessageBox.information(self, "Eco-Trade", message)
