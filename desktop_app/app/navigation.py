from PySide6.QtWidgets import QStackedWidget


class Navigation:
    def __init__(self, stack: QStackedWidget):
        self.stack = stack
        self.screens = {}

    def register(self, name, screen):
        if name in self.screens:
            raise ValueError(f"Screen already registered: {name}")
        self.screens[name] = screen
        self.stack.addWidget(screen)

    def go(self, name):
        screen = self.screens.get(name)
        if screen is None:
            raise KeyError(f"Unknown screen: {name}")
        self.stack.setCurrentWidget(screen)
