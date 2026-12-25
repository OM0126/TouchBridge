"""One receiver, one phone and an explicit choice for each connection."""

import asyncio
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..controllers.base_controller import InputController
from ..controllers.mock_controller import MockController

LINUX = sys.platform.startswith("linux")


async def bluetooth_permission() -> None:
    if sys.platform != "darwin":
        return
    from PySide6.QtCore import QBluetoothPermission

    app = QApplication.instance()
    permission = QBluetoothPermission()
    if app.checkPermission(permission) == Qt.PermissionStatus.Undetermined:
        requested = asyncio.Event()
        app.requestPermission(permission, app, lambda *_: requested.set())
        await requested.wait()
    if app.checkPermission(permission) != Qt.PermissionStatus.Granted:
        raise PermissionError


class MainWindow(QWidget):
    def __init__(self, mock: bool = False):
        super().__init__()
        self.mock = mock
        self.done = asyncio.Event()
        self.receiver = self.controller = self.decision = self.operation = None
        self.name = "TouchBridge"
        self.error = ""
        self.block_until = 0.0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(lambda: self.schedule(self.hide_radio))
        self.setWindowTitle("TouchBridge")
        icon = QIcon(str(Path(__file__).with_name("icon.svg")))
        self.setWindowIcon(icon)
        self.resize(410, 368)
        self.setMinimumWidth(340)
        self.setStyleSheet("""
            QWidget {background:#f7f7f5; color:#202020; font-size:15px;}
            QLabel#heading {font-size:26px; font-weight:600;}
            QLabel#detail {color:#595954;}
            QPushButton {background:#202020; color:white; border-radius:14px;
                         padding:13px 17px; font-weight:600;}
            QPushButton:hover {background:#404040;}
            QPushButton#secondary {background:#e8e8e4; color:#202020;}
            QPushButton#secondary:hover {background:#deded9;}
            QPushButton:focus {border:2px solid #7085c9; padding:11px 15px;}
            """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 30, 32, 30)
        layout.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(icon.pixmap(68, 68))
        self.heading, self.detail = QLabel(), QLabel()
        self.heading.setObjectName("heading")
        self.detail.setObjectName("detail")
        layout.addStretch()
        for label in (logo, self.heading, self.detail):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
        layout.addStretch()
        row = QHBoxLayout()
        self.reject, self.button = QPushButton("Decline"), QPushButton()
        self.reject.setObjectName("secondary")
        self.reject.clicked.connect(lambda: self.decide(False))
        self.button.clicked.connect(lambda: self.action())
        row.addWidget(self.reject, 1)
        row.addWidget(self.button, 1)
        layout.addLayout(row)
        self.display("TouchBridge", "Starting Bluetooth…")

    def display(self, title: str, detail: str, button: str = "", action=None) -> None:
        self.heading.setText(title)
        self.detail.setText(detail)
        self.button.setText(button)
        self.button.setVisible(bool(button))
        self.action = action
        self.reject.setVisible(self.decision is not None)

    def schedule(self, fn) -> None:
        if not self.operation or self.operation.done():
            self.operation = asyncio.create_task(fn())

    async def start(self) -> None:
        self.display("TouchBridge", "Starting Bluetooth…")
        if self.mock:
            self.name = "Demo computer"
            self.idle()
            return
        try:
            await bluetooth_permission()
            if LINUX:
                from ..network.bluetooth import Bluetooth
            else:
                from ..network.qt_bluetooth import QtBluetooth as Bluetooth
            self.receiver = Bluetooth(self.connected, self.ended)
            self.name = await self.receiver.start() or "This computer"
        except (OSError, PermissionError, TimeoutError):
            if self.receiver:
                await self.receiver.close()
                self.receiver = None
            self.display(
                "Bluetooth unavailable",
                "Turn on Bluetooth and allow TouchBridge to use it.",
                "Try again",
                lambda: self.schedule(self.start),
            )
            return
        if LINUX:
            await self.show_radio()
        else:
            self.idle()

    def idle(self, message: str = "") -> None:
        if self.done.is_set() or self.decision is not None or self.controller:
            return
        if LINUX:
            hint = "Open TouchBridge on your phone and tap this computer."
            if self.timer.isActive():
                self.display(self.name, message or hint + " Visible for up to two minutes.")
            else:
                self.display(
                    self.name,
                    message or hint,
                    "Show to nearby phones",
                    lambda: self.schedule(self.show_radio),
                )
        else:
            url = (
                "ms-settings:bluetooth"
                if sys.platform == "win32"
                else "x-apple.systempreferences:com.apple.BluetoothSettings"
            )
            self.display(
                self.name,
                message
                or "Tap this computer on your phone. For first pairing, open Bluetooth settings.",
                "Bluetooth settings",
                lambda: QDesktopServices.openUrl(QUrl(url)),
            )

    async def show_radio(self) -> None:
        try:
            if self.receiver:
                await self.receiver.show()
        except (OSError, TimeoutError):
            self.idle("Check Bluetooth settings to make this computer visible.")
            return
        if self.decision is None and not self.controller:
            self.timer.start(120000)
            self.idle()

    async def hide_radio(self) -> None:
        if self.receiver:
            await self.receiver.hide()
        self.idle()

    def decide(self, allow: bool) -> None:
        if self.decision and not self.decision.done():
            self.decision.set_result(allow)

    async def open_input(self) -> InputController:
        if self.mock:
            return MockController()
        if not LINUX:
            from ..controllers.native_controller import NativeController

            return NativeController()
        from ..services.permissions import open_mouse

        # A cancelled request must never leak a device from a late polkit reply.
        pending = asyncio.create_task(asyncio.to_thread(open_mouse))
        try:
            return await asyncio.shield(pending)
        except asyncio.CancelledError:

            def discard(task):
                if not task.cancelled() and not task.exception():
                    task.result().close()

            pending.add_done_callback(discard)
            raise

    async def connected(self, name: str, peer: str) -> InputController | None:
        self.timer.stop()
        loop = asyncio.get_running_loop()
        if self.done.is_set() or loop.time() < self.block_until:
            return None
        self.decision = loop.create_future()
        self.display(
            name[:48],
            "Allow this phone to control your pointer and use trackpad gestures?",
            "Allow",
            lambda: self.decide(True),
        )
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.reject.setFocus()
        try:
            if not await asyncio.wait_for(self.decision, 45):
                return None
        except TimeoutError:
            return None
        finally:
            self.decision = None
        self.display(name[:48], "Waiting for input permission…")
        try:
            self.controller = await self.open_input()
        except (OSError, ImportError, RuntimeError):
            self.error = (
                "Allow TouchBridge in Accessibility settings, then reconnect."
                if sys.platform == "darwin"
                else "Check input permissions and reconnect from your phone."
            )
            return None
        self.display(name[:48], "Connected by Bluetooth", "Disconnect", self.disconnect)
        return self.controller

    def disconnect(self) -> None:
        self.block_until = asyncio.get_running_loop().time() + 12
        self.receiver.drop()

    def ended(self) -> None:
        if self.controller:
            self.controller.close()
            self.controller = None
        self.idle(self.error)
        self.error = ""

    def closeEvent(self, event) -> None:
        self.done.set()
        event.accept()

    async def stop(self) -> None:
        self.done.set()
        self.timer.stop()
        self.decide(False)
        if self.operation and not self.operation.done():
            self.operation.cancel()
            await asyncio.gather(self.operation, return_exceptions=True)
        try:
            if self.receiver:
                await self.receiver.close()
        finally:
            self.ended()
