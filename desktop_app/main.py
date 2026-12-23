"""Sector 5 - EcoBottle Reward Machine touchscreen application."""
import sys
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
from app.styles import apply_theme

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("EcoBottle")
    apply_theme(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
