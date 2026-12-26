"""One receiver, one phone and an explicit choice for each connection."""

import asyncio
import secrets
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtNetwork import QNetworkInterface
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..controllers.base_controller import InputController
from ..controllers.mock_controller import MockController
from ..network.screen import ScreenReceiver, local
from ..services import update
from .viewer import Viewer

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
        self.screen = None
        self.video = None
        self.update_task = None
        self.release = None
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
        self.air = None
        self.invite = QTimer(self)
        self.invite.setSingleShot(True)
        self.invite.timeout.connect(self.idle)
        self.resize(440, 430)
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
        self.wifi = QPushButton("Wi-Fi mouse")
        self.wifi.clicked.connect(self.invite_mouse)
        self.mirror = QPushButton("iPhone mirroring")
        self.mirror.clicked.connect(self.mirror_iphone)
        options = QHBoxLayout()
        for option in (self.wifi, self.mirror):
            option.setObjectName("secondary")
            options.addWidget(option)
        layout.addLayout(options)
        self.update_button = QPushButton()
        self.update_button.setObjectName("secondary")
        self.update_button.hide()
        self.update_button.clicked.connect(self.install_update)
        layout.addWidget(self.update_button)
        self.display("TouchBridge", "Starting Bluetooth…")

    def display(self, title: str, detail: str, button: str = "", action=None) -> None:
        self.wifi.hide()
        self.mirror.hide()
        self.heading.setText(title)
        self.detail.setText(detail)
        self.button.setText(button)
        self.button.setVisible(bool(button))
        self.action = action
        self.reject.setVisible(self.decision is not None)

    def schedule(self, fn) -> None:
        if not self.operation or self.operation.done():
            self.operation = asyncio.create_task(fn())

    async def check_update(self):
        try:
            self.release = await asyncio.to_thread(update.check)
        except (OSError, ValueError, TypeError, AttributeError):
            return
        if self.release and not self.done.is_set():
            self.update_button.setText(f"Update available · {self.release[1]}")
            self.update_button.show()

    def install_update(self):
        self.update_button.setDisabled(True)
        self.update_button.setText("Downloading update…")
        self.update_task = asyncio.create_task(self.download_update())

    async def download_update(self):
        try:
            directory = Path(
                QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
            )
            directory.mkdir(parents=True, exist_ok=True)
            path = await asyncio.to_thread(update.download, self.release, directory)
            if not self.done.is_set():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
                self.update_button.setText("Update saved in Downloads")
        except (OSError, ValueError):
            self.update_button.setText("Retry update")
            self.update_button.setDisabled(False)

    def busy(self):
        return (
            self.done.is_set()
            or self.air is not None
            or self.decision is not None
            or self.controller is not None
            or (self.receiver and self.receiver.task is not None)
        )

    def addresses(self):
        flags = QNetworkInterface.InterfaceFlag
        choices = []
        for device in QNetworkInterface.allInterfaces():
            if not device.flags() & flags.IsRunning or device.flags() & flags.IsLoopBack:
                continue
            if device.name().startswith(("docker", "br-", "veth", "virbr", "utun", "tun")):
                continue
            for entry in device.addressEntries():
                address = entry.ip().toString()
                if (
                    entry.ip().toIPv4Address()
                    and "%" not in address
                    and ":" not in address
                    and local(address)
                ):
                    priority = device.type() != QNetworkInterface.InterfaceType.Wifi
                    choices.append((priority, address))
        return "  ·  ".join(ip for _, ip in sorted(choices)[:2])

    def invite_mouse(self):
        if self.busy() or not self.screen or self.screen.task:
            return
        address = self.addresses()
        if not address:
            self.idle("Connect this computer to a private Wi-Fi network first.")
            return
        self.screen.mouse_until = asyncio.get_running_loop().time() + 120
        self.invite.start(120000)
        self.display(
            address,
            "Enter this address in Wi-Fi mouse on your phone within two minutes.",
            "Cancel",
            self.idle,
        )

    def mirror_iphone(self):
        if self.air or self.busy():
            return
        pin = str(secrets.randbelow(9000) + 1000)
        self.air = QProcess(self)
        self.air.finished.connect(lambda *_: self.air_ended())
        self.air.errorOccurred.connect(
            lambda *_: self.air_ended("Unable to start UxPlay. Check the desktop installation.")
        )
        self.display(
            "AirPlay · " + pin,
            "Open Control Center on your iPhone. Select Screen Mirroring, then TouchBridge on this computer.",
            "Stop mirroring",
            self.stop_air,
        )
        self.air.start(
            "/usr/bin/uxplay", ["-n", "TouchBridge", "-pin", pin, "-fps", "60", "-s", "1280x720@60"]
        )

    def stop_air(self):
        if self.air:
            self.air.terminate()
            QTimer.singleShot(1500, self.air.kill)

    def air_ended(self, reason=""):
        if self.air:
            self.air.deleteLater()
            self.air = None
            self.idle(reason)

    async def approve_mouse(self, code):
        self.invite.stop()
        return await self.ask(
            code, "Allow Wi-Fi mouse control? Check that these digits match your phone."
        )

    async def local_input(self):
        self.display("Wi-Fi mouse", "Waiting for input permission…")
        try:
            self.controller = await self.open_input()
        except (OSError, ImportError, RuntimeError):
            self.error = "Check input permissions and reconnect."
            return None
        self.display(
            "Wi-Fi mouse", "Connected on your local network", "Disconnect", self.screen.drop
        )
        return self.controller

    async def approve_screen(self, code):
        if self.busy():
            return False
        return await self.ask(
            code, "Share a phone screen here? Only allow if this code matches your phone."
        )

    def viewer(self):
        self.video = Viewer(self.screen.drop)
        self.display(
            "Screen sharing",
            "Start sharing on your phone. Double-click the video for full screen.",
            "Stop sharing",
            self.screen.drop,
        )
        return self.video

    def screen_ended(self):
        if self.video:
            self.video.stop = None
            self.video.close()
            self.video.deleteLater()
            self.video = None
        self.ended()

    async def start(self) -> None:
        self.display("TouchBridge", "Starting Bluetooth…")
        if self.mock:
            self.name = "Demo computer"
            self.idle()
            return
        if self.update_task is None:
            self.update_task = asyncio.create_task(self.check_update())
        if not self.screen:
            self.screen = ScreenReceiver(self)
            try:
                await self.screen.start()
            except (OSError, ValueError):
                await self.screen.close()
                self.screen = None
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
            self.idle()
            return
        if LINUX:
            await self.show_radio()
        else:
            self.idle()

    def idle(self, message: str = "") -> None:
        self.invite.stop()
        if self.screen:
            self.screen.mouse_until = 0
        self._idle(message)
        if not self.busy() and not (self.screen and self.screen.task):
            self.wifi.setVisible(self.screen is not None)
            self.mirror.setVisible(LINUX and not self.mock and Path("/usr/bin/uxplay").is_file())

    def _idle(self, message: str = "") -> None:
        if (
            self.done.is_set()
            or self.air is not None
            or self.decision is not None
            or self.controller
            or (self.screen and self.screen.task)
        ):
            return
        if not self.receiver and not self.mock:
            self.display(
                self.screen.name if self.screen else "TouchBridge",
                "Screen sharing is ready on the same Wi-Fi. Turn on Bluetooth to use Mouse."
                if self.screen
                else "Check your network and Bluetooth settings.",
                "Retry Bluetooth" if self.screen else "Try again",
                lambda: self.schedule(self.start),
            )
            return
        if self.screen:
            self.screen.name = self.name[:64]
        hint = (
            "Choose Mouse or Share screen on your phone and tap this computer."
            if self.screen or self.mock
            else "Mouse is ready. Screen sharing unavailable. Restart the app to retry."
        )
        if self.screen and (address := self.addresses()):
            hint += f"  ·  {address}"
        if LINUX:
            if self.timer.isActive():
                self.display(self.name, message or hint + " Bluetooth visible for two minutes.")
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
                message or hint + " For first pairing, open Bluetooth settings.",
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
        if not self.invite.isActive():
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

    async def ask(self, title, message):
        self.decision = asyncio.get_running_loop().create_future()
        self.display(title, message, "Allow", lambda: self.decide(True))
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.reject.setFocus()
        try:
            return await asyncio.wait_for(self.decision, 45)
        except TimeoutError:
            return False
        finally:
            self.decision = None

    async def connected(self, name: str, peer: str) -> InputController | None:
        self.timer.stop()
        if (
            self.done.is_set()
            or self.air is not None
            or asyncio.get_running_loop().time() < self.block_until
            or (self.screen and self.screen.task)
        ):
            return None
        if not await self.ask(
            name[:48], "Allow this phone to control your pointer and use trackpad gestures?"
        ):
            return None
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
        self.invite.stop()
        if self.air:
            self.air.kill()
            self.air.waitForFinished(1000)
        self.decide(False)
        if self.operation and not self.operation.done():
            self.operation.cancel()
            await asyncio.gather(self.operation, return_exceptions=True)
        if self.update_task:
            self.update_task.cancel()
            await asyncio.gather(self.update_task, return_exceptions=True)
        if self.screen:
            await self.screen.close()
        try:
            if self.receiver:
                await self.receiver.close()
        finally:
            self.ended()
