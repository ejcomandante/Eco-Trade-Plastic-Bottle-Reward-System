from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

PALETTE = {
    "forest": "#246B45",
    "leaf": "#58A66A",
    "mint": "#E8F5E9",
    "cream": "#FAFCF7",
    "ink": "#24352B",
    "muted": "#647568",
    "sun": "#F4C95D",
    "white": "#FFFFFF",
    "line": "#D8E6D9",
    "danger": "#B94A48",
}

def apply_theme(app: QApplication):
    app.setFont(QFont("Arial", 11))
    app.setStyleSheet(f"""
        QWidget {{
            background: {PALETTE['cream']};
            color: {PALETTE['ink']};
            font-family: Arial;
        }}
        QLabel#title {{ font-size: 27px; font-weight: 700; color: {PALETTE['forest']}; }}
        QLabel#subtitle {{ font-size: 13px; color: {PALETTE['muted']}; }}
        QLabel#cardTitle {{ font-size: 17px; font-weight: 700; color: {PALETTE['forest']}; }}
        QLabel#bigNumber {{ font-size: 42px; font-weight: 800; color: {PALETTE['forest']}; }}
        QFrame#card {{
            background: {PALETTE['white']};
            border: 1px solid {PALETTE['line']};
            border-radius: 16px;
        }}
        QPushButton {{
            background: {PALETTE['forest']};
            color: white;
            border: 0;
            border-radius: 12px;
            padding: 12px 20px;
            min-height: 24px;
            font-weight: 700;
        }}
        QPushButton:hover {{ background: {PALETTE['leaf']}; }}
        QPushButton:disabled {{ background: #AAB8AC; color: #F5F7F5; }}
        QPushButton[secondary="true"] {{
            background: {PALETTE['mint']};
            color: {PALETTE['forest']};
            border: 1px solid {PALETTE['line']};
        }}
        QPushButton[danger="true"] {{ background: {PALETTE['danger']}; }}
        QLineEdit {{
            background: white; border: 1px solid {PALETTE['line']};
            border-radius: 10px; padding: 11px; min-height: 24px;
        }}
        QProgressBar {{
            border: 0; background: {PALETTE['mint']}; border-radius: 8px;
            text-align: center; height: 16px;
        }}
        QProgressBar::chunk {{ background: {PALETTE['leaf']}; border-radius: 8px; }}
    """)
