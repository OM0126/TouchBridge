"""One receiver, one phone and an explicit choice for each connection."""

import asyncio
import secrets
import socket
import sys
from pathlib import Path

import qrcode
from PySide6.QtCore import QProcess, QProcessEnvironment, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QNetworkInterface
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..controllers.base_controller import InputController
from ..controllers.mock_controller import MockController
from ..network.browser import BrowserPad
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
        self.mode = None
        self.browser = None
        self.radio_session = False
        self.radio_lock = asyncio.Lock()
        self.pin = ""
        self.setWindowTitle("TouchBridge")
        icon = QIcon(str(Path(__file__).with_name("icon.svg")))
        self.setWindowIcon(icon)
        self.air = None
        self.invite = QTimer(self)
        self.invite.setSingleShot(True)
        self.invite.timeout.connect(self.back)
        self.resize(440, 520)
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
        self.logo = logo = QLabel()
        self.qr = QLabel()
        logo.setPixmap(icon.pixmap(68, 68))
        self.heading, self.detail = QLabel(), QLabel()
        self.heading.setObjectName("heading")
        self.detail.setObjectName("detail")
        layout.addStretch()
        for label in (logo, self.heading, self.qr, self.detail):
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
        self.mouse = QPushButton("Mouse")
        self.share = QPushButton("Share screen")
        self.mouse.clicked.connect(self.choose_mouse)
        self.share.clicked.connect(self.choose_screen)
        self.share.setObjectName("secondary")
        for option in (self.mouse, self.share):
            option.setMinimumHeight(62)
            layout.addWidget(option)
        self.settings = QPushButton("Bluetooth settings")
        self.settings.setObjectName("secondary")
        self.settings.clicked.connect(self.bluetooth_settings)
        layout.addWidget(self.settings)
        self.update_button = QPushButton()
        self.update_button.setObjectName("secondary")
        self.update_button.hide()
        self.update_button.clicked.connect(self.install_update)
        layout.addWidget(self.update_button)
        self.display("TouchBridge", "Starting…")

    def display(self, title: str, detail: str, button: str = "", action=None) -> None:
        self.mouse.hide()
        self.share.hide()
        self.settings.hide()
        self.qr.hide()
        self.qr.clear()
        self.logo.setVisible(self.mode is None)
        self.update_button.setVisible(bool(self.release) and self.mode is None)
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
            self.update_button.setVisible(self.mode is None)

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
            or (self.browser and self.browser.task is not None)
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

    def choose_mouse(self):
        if self.mode or self.busy():
            return
        self.mode = "mouse"
        self.browser = BrowserPad(self)
        self.display("Mouse", "Getting ready…", "Back", self.back)
        self.invite.setTimerType(Qt.TimerType.PreciseTimer)
        self.invite.start(120000)
        if self.screen:
            self.screen.mouse_until = asyncio.get_running_loop().time() + 120
        self.operation = asyncio.create_task(self.prepare_mouse(self.browser))

    async def prepare_mouse(self, browser):
        address = self.addresses().split("  ·  ")[0]
        if address and not self.mock:
            try:
                await browser.start(address)
            except OSError:
                # Native TLS can still work if the browser port is occupied.
                pass
        if self.browser is not browser or not self.invite.isActive():
            browser.stop_listening()
            return
        if browser.server:
            self.show_mouse(browser.invite(), address)
        else:
            self.show_mouse("", address)
        if self.mock:
            return
        async with self.radio_lock:
            try:
                if not self.receiver:
                    await bluetooth_permission()
                    if LINUX:
                        from ..network.bluetooth import Bluetooth
                    else:
                        from ..network.qt_bluetooth import QtBluetooth as Bluetooth
                    self.receiver = Bluetooth(self.connected, self.radio_ended)
                    self.name = await self.receiver.start() or self.name
                if self.browser is browser and self.invite.isActive():
                    if LINUX:
                        await self.receiver.show()
                    if self.browser is browser and self.invite.isActive():
                        self.heading.setText(self.name)
                        self.settings.setVisible(not LINUX)
            except (ImportError, OSError, PermissionError, RuntimeError, TimeoutError):
                if self.receiver:
                    await self.receiver.close()
                    self.receiver = None
                if self.browser is browser and self.invite.isActive():
                    self.detail.setText(
                        (
                            "Scan with your phone camera on trusted Wi-Fi."
                            if browser.server
                            else "Turn on Bluetooth or connect to Wi-Fi and try again."
                        )
                        + (f"\nWi-Fi mouse · {address}" if address and self.screen else "")
                    )

    def show_mouse(self, url, address):
        text = "Android · Choose Mouse and tap this computer."
        if url:
            text += "\nAny phone · Scan with Camera on trusted Wi-Fi."
        if address and self.screen:
            text += f"\nWi-Fi mouse · {address}"
        self.display(self.name, text, "Back", self.back)
        if url:
            code = qrcode.QRCode(border=4)
            code.add_data(url)
            cells = code.get_matrix()
            size = max(3, 238 // len(cells))
            pix = QPixmap(len(cells) * size, len(cells) * size)
            pix.fill(Qt.GlobalColor.white)
            painter = QPainter(pix)
            for y, row in enumerate(cells):
                for x, dark in enumerate(row):
                    if dark:
                        painter.fillRect(x * size, y * size, size, size, Qt.GlobalColor.black)
            painter.end()
            self.qr.setPixmap(pix)
            self.qr.show()

    def bluetooth_settings(self):
        url = (
            "ms-settings:bluetooth"
            if sys.platform == "win32"
            else "x-apple.systempreferences:com.apple.BluetoothSettings"
        )
        QDesktopServices.openUrl(QUrl(url))

    def choose_screen(self):
        if self.mode or self.busy():
            return
        self.mode = "screen"
        if self.screen:
            self.screen.sharing = True
        if sys.platform == "darwin":
            self.sharing_prompt("iPhone · Use Screen Mirroring with this Mac’s AirPlay Receiver.")
            return
        program = (
            Path("/usr/bin/uxplay")
            if LINUX
            else Path(sys.executable).parent / "AirPlay" / "uxplay.exe"
        )
        if self.mock or not program.is_file():
            self.sharing_prompt("iPhone mirroring needs the latest desktop package.")
            return
        self.pin = str(secrets.randbelow(9000) + 1000)
        process = self.air = QProcess(self)
        process.finished.connect(lambda *_: self.air_ended(process))
        process.errorOccurred.connect(lambda *_: self.air_ended(process))
        self.air_prompt()
        args = ["-n", "TouchBridge", "-pin", self.pin, "-fps", "60", "-s", "1280x720@60"]
        if not LINUX:
            env = QProcessEnvironment.systemEnvironment()
            env.insert("GST_PLUGIN_SYSTEM_PATH_1_0", str(program.parent / "plugins"))
            env.insert("GST_PLUGIN_PATH_1_0", "")
            env.insert("GST_REGISTRY_FORK", "no")
            env.insert(
                "GST_REGISTRY",
                str(
                    Path(
                        QStandardPaths.writableLocation(
                            QStandardPaths.StandardLocation.CacheLocation
                        )
                    )
                    / "airplay.bin"
                ),
            )
            process.setProcessEnvironment(env)
            process.setWorkingDirectory(str(program.parent))
            args.extend(["-vs", "d3d11videosink"])
        process.setStandardErrorFile(QProcess.nullDevice())
        process.setStandardOutputFile(QProcess.nullDevice())
        process.start(str(program), args)

    def air_prompt(self):
        self.sharing_prompt(
            "iPhone · Control Center → Screen Mirroring → TouchBridge.\nPIN " + self.pin
        )

    def sharing_prompt(self, apple):
        android = (
            "Android · Choose Share screen and tap " + self.name + "."
            if self.screen
            else "Android sharing unavailable. Close other receivers and restart."
        )
        if self.screen and (address := self.addresses()):
            android += "\n" + address
        self.display(
            "Share screen", f"Use the same Wi-Fi.\n\n{android}\n\n{apple}", "Stop", self.back
        )

    def stop_air(self):
        if self.air:
            process, self.air = self.air, None
            process.kill()
            process.waitForFinished(1000)

    def air_ended(self, process):
        if self.air is process:
            self.air = None
            if self.mode == "screen" and not self.busy():
                self.sharing_prompt("iPhone mirroring stopped. Go back and try again.")
        process.deleteLater()

    def revoke(self):
        self.invite.stop()
        if self.screen:
            self.screen.sharing = False
            self.screen.mouse_until = 0
        if self.browser:
            self.browser.stop_listening()
        if LINUX and self.receiver and not self.done.is_set():
            asyncio.create_task(self.receiver.hide())

    def back(self):
        if self.busy() or (self.screen and self.screen.task):
            return
        self.stop_air()
        self.idle()

    async def approve_mouse(self, code):
        if self.mode != "mouse":
            return False
        self.revoke()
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
        drop = self.browser.drop if self.browser and self.browser.task else self.screen.drop
        self.display("Mouse", "Connected on your local network", "Disconnect", drop)
        return self.controller

    async def approve_screen(self, code):
        if self.busy() or self.mode != "screen":
            return False
        return await self.ask(
            code, "Share a phone screen here? Only allow if this code matches your phone."
        )

    def viewer(self):
        self.stop_air()
        self.screen.sharing = False
        self.video = Viewer(self.screen.drop)
        self.display(
            "Screen sharing",
            "Start sharing on your phone. Double-click the video for full screen.",
            "Stop sharing",
            self.screen.drop,
        )
        return self.video

    def screen_ended(self):
        if self.air and self.mode == "screen" and not self.done.is_set():
            # A cancelled or declined Android offer must not stop iPhone playback.
            self.air_prompt()
            return
        if self.video:
            self.video.stop = None
            self.video.close()
            self.video.deleteLater()
            self.video = None
        self.ended()

    async def start(self) -> None:
        self.display("TouchBridge", "Starting…")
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
        self.name = socket.gethostname()[:64] or "This computer"
        self.idle()

    def idle(self, message=""):
        self.revoke()
        self.stop_air()
        self.mode = None
        self.browser = None
        if self.screen:
            self.screen.name = self.name[:64]
        self.display("TouchBridge", message or "What would you like to do?")
        self.mouse.show()
        self.share.show()

    def radio_ended(self):
        if self.radio_session:
            self.radio_session = False
            self.ended()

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
        if (
            self.mode != "mouse"
            or self.done.is_set()
            or self.controller is not None
            or self.decision is not None
            or (self.browser and self.browser.task)
            or asyncio.get_running_loop().time() < self.block_until
            or (self.screen and self.screen.task)
        ):
            return None
        self.radio_session = True
        self.revoke()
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
        self.revoke()
        self.stop_air()
        if self.browser:
            await self.browser.close()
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
