from collections.abc import Callable

from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget


class SystemTray(QSystemTrayIcon):
    def __init__(
        self,
        parent: QWidget,
        show: Callable,
        disconnect: Callable,
        pause: Callable,
        exit_app: Callable,
    ) -> None:
        super().__init__(parent.windowIcon(), parent)
        self.menu = QMenu(parent)
        self.menu.addAction("Open TouchBridge", show)
        self.menu.addAction("Disconnect", disconnect)
        self.pause = self.menu.addAction("Pause input", pause)
        self.menu.addSeparator()
        self.menu.addAction("Exit", exit_app)
        self.setContextMenu(self.menu)
        self.activated.connect(
            lambda reason: show() if reason == self.ActivationReason.Trigger else None
        )
        if self.isSystemTrayAvailable():
            self.show()
