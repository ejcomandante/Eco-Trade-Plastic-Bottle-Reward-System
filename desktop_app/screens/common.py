from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton, QFrame
from PySide6.QtCore import Qt

def page(title, subtitle=None):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(12, 8, 12, 8)
    layout.setSpacing(14)
    heading = QLabel(title)
    heading.setObjectName("title")
    layout.addWidget(heading)
    if subtitle:
        sub = QLabel(subtitle)
        sub.setObjectName("subtitle")
        layout.addWidget(sub)
    return widget, layout

def card(title=None):
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(10)
    if title:
        label = QLabel(title)
        label.setObjectName("cardTitle")
        layout.addWidget(label)
    return frame, layout

def button(text, callback, secondary=False):
    b = QPushButton(text)
    if secondary:
        b.setProperty("secondary", "true")
    b.clicked.connect(callback)
    return b

def footer(layout, *widgets):
    row = QHBoxLayout()
    row.addStretch()
    for w in widgets:
        row.addWidget(w)
    layout.addLayout(row)
