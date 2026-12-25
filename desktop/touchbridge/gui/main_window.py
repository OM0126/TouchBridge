import asyncio
import json
import logging
import socket
import time
from contextlib import AsyncExitStack
from io import BytesIO
from pathlib import Path

import qrcode
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QIcon, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from qasync import asyncSlot

from ..controllers.mock_controller import MockController
from ..network.discovery import advertise
from ..network.server import Receiver
from ..security.authentication import TrustStore
from ..services.permissions import open_mouse
from .settings_window import TAILSCALE, SettingsWindow, interfaces, selected_host
from .system_tray import SystemTray

log = logging.getLogger("touchbridge")


async def dialog_result(dialog: QWidget) -> int:
    result = asyncio.get_running_loop().create_future()
    dialog.finished.connect(lambda n: None if result.done() else result.set_result(n))
    dialog.open()
    try:
        return await result
    finally:
        dialog.close()


class MainWindow(QWidget):
    def __init__(self, directory: Path, mock: bool = False) -> None:
        super().__init__()
        self.directory = directory
        self.mock = mock
        self.prefs = QSettings(str(directory / "settings.ini"), QSettings.Format.IniFormat)
        self.receiver: Receiver | None = None
        self.stack = AsyncExitStack()
        self.done = asyncio.Event()
        self.deadline = 0.0
        self.last_device = None
        self.discovery_failed = False
        self.setWindowTitle("TouchBridge" + (" · simulation" if mock else ""))
        self.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
        self.setMinimumWidth(390)
        self.setStyleSheet("""
          QWidget {background:#16191c;color:#edf2ef;font-size:14px}
          QPushButton,QComboBox,QSpinBox {background:#2c3236;border:1px solid #42484c;border-radius:9px;padding:9px}
          QPushButton:hover {background:#3a4345}
          QPushButton:disabled {color:#849191}
          QPushButton#primary {background:#9ce6cf;color:#14241f;font-weight:600}
          QLabel#title {font-size:23px;font-weight:600}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        def row(*widgets: QWidget) -> None:
            bar = QHBoxLayout()
            for w in widgets:
                bar.addWidget(w)
            layout.addLayout(bar)

        def button(title, callback):
            b = QPushButton(title)
            b.clicked.connect(callback)
            return b

        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(38, 38))
        logo.setFixedWidth(44)
        title = QLabel("TouchBridge")
        title.setObjectName("title")
        self.settings_button = button("Settings", self.settings)
        row(logo, title, self.settings_button)
        self.address = QLabel()
        self.address.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.address)
        self.status = QLabel("Server stopped")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.qr = QLabel("Start the server to pair your phone")
        self.qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr.setMinimumHeight(185)
        self.qr.setStyleSheet("background:#202429; border-radius:12px; color:#b8c6c6;padding:12px")
        self.show_instructions()
        layout.addWidget(self.qr)
        self.manual = QLabel()
        self.manual.setTextFormat(Qt.TextFormat.PlainText)
        self.manual.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.manual.hide()
        layout.addWidget(self.manual)
        self.start = button("Start server", self.toggle)
        self.start.setObjectName("primary")
        self.code = button("New code", self.new_code)
        self.code.setEnabled(False)
        self.manual_button = button("Manual", self.manual_toggle)
        row(self.start, self.code, self.manual_button)
        self.pause = button("Pause input", self.pause_input)
        self.drop = button("Disconnect", self.disconnect)
        row(self.pause, self.drop)
        layout.addWidget(QLabel("Trusted phones"))
        self.devices = QComboBox()
        self.remove = button("Remove", self.revoke)
        self.devices.setPlaceholderText("No paired phones")
        row(self.devices, self.remove)
        self.tray = SystemTray(self, self.reveal, self.disconnect, self.pause_input, self.done.set)
        self.timer = QTimer(self, interval=400)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.network_timer = QTimer(self, interval=3000)
        self.network_timer.timeout.connect(self.check_network)
        if not mock:
            self.network_timer.start()
        self.configure()
        self.reload_devices()
        self.refresh()

    def show_instructions(self) -> None:
        self.qr.setText(
            "1   In Settings, choose Wi-Fi for local use\n"
            "     or Tailscale for different networks\n\n"
            "2   Start the server\n\n3   Scan the code in TouchBridge"
        )

    def select_address(self, available: dict[str, str]) -> None:
        self.host = "127.0.0.1" if self.mock else selected_host(self.prefs, available)
        self.adapter = available.get(self.host, "")
        route = "Tailscale  ·  " if self.adapter == TAILSCALE else ""
        self.address.setText(
            f"{socket.gethostname()}   ·   {route}{self.host or 'Select interface'}   ·   {self.port}"
        )

    def configure(self) -> None:
        self.port = self.prefs.value("port", 8765, int)
        if not self.receiver:
            self.select_address(interfaces())
        log.setLevel(
            logging.INFO if self.prefs.value("diagnostics", False, bool) else logging.WARNING
        )
        if self.receiver:
            self.receiver.auto = self.prefs.value("auto", True, bool)

    def reload_devices(self) -> None:
        self.devices.clear()
        for key, name in TrustStore(self.directory).devices.items():
            self.devices.addItem(f"{name} · {key[:6]}", key)
        self.remove.setEnabled(self.devices.count() > 0)
        if self.devices.count():
            self.devices.setCurrentIndex(0)

    def reveal(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event: QCloseEvent) -> None:
        event.ignore()
        if self.tray.isVisible() and self.prefs.value("tray", True, bool):
            self.hide()
            self.clear_code()
        else:
            self.done.set()

    @asyncSlot()
    async def settings(self) -> None:
        dialog = SettingsWindow(self, self.prefs, self.receiver is not None)
        if await dialog_result(dialog):
            try:
                dialog.save()
                self.configure()
            except OSError:
                self.status.setText("Could not update login settings.")

    async def approve(self, name: str) -> bool:
        self.reveal()
        self.clear_code()
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Pair phone")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(f"{name} wants to connect to this computer.")
        allow = dialog.addButton("Allow", QMessageBox.ButtonRole.AcceptRole)
        reject = dialog.addButton("Reject", QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(reject)
        await dialog_result(dialog)
        return dialog.clickedButton() == allow

    def clear_code(self) -> None:
        self.deadline = 0
        self.qr.setText("Choose New code to pair a phone")
        self.manual_button.setEnabled(False)
        self.manual.clear()
        self.manual.hide()
        if self.receiver:
            self.receiver.pairing.cancel()

    def new_code(self) -> None:
        r = self.receiver
        if not r or r.paused or r.owner:
            return
        payload = r.pairing.issue(self.host, self.port, r.fingerprint)
        stream = BytesIO()
        qrcode.make(json.dumps(payload, separators=(",", ":")), border=4, box_size=4).save(
            stream, format="PNG"
        )
        image = QPixmap()
        image.loadFromData(stream.getvalue())
        self.qr.setPixmap(image)
        self.manual_button.setEnabled(True)
        self.deadline = time.monotonic() + 120
        self.manual.setText(
            "Fingerprint\n"
            + r.fingerprint[:32]
            + "\n"
            + r.fingerprint[32:]
            + "\nToken\n"
            + payload["token"]
        )

    def manual_toggle(self) -> None:
        if self.deadline:
            self.manual.setVisible(not self.manual.isVisible())

    @asyncSlot()
    async def check_network(self) -> None:
        if not self.start.isEnabled():
            return
        available = interfaces()
        if not self.receiver:
            self.select_address(available)
        elif available.get(self.host) != self.adapter:
            self.start.setEnabled(False)
            try:
                await self.stop()
                self.select_address(available)
                self.status.setText("Network changed. Check Settings and start the server again.")
            finally:
                self.start.setEnabled(True)

    def refresh(self) -> None:
        r = self.receiver
        self.manual_button.setEnabled(bool(self.deadline))
        self.pause.setEnabled(bool(r))
        self.drop.setEnabled(bool(r and r.session))
        self.code.setEnabled(bool(r and not r.paused and not r.owner))
        if not r:
            return
        if self.deadline and time.monotonic() >= self.deadline:
            self.clear_code()
        if r.device != self.last_device:
            self.last_device = r.device
            self.reload_devices()
            if not r.device:
                self.clear_code()
            if r.device:
                self.clear_code()
                self.qr.setText("Trackpad active\n\nPause to suspend input")
                self.tray.showMessage("TouchBridge", f"{r.device} connected")
        status = "Paused" if r.paused else "Listening"
        if r.session:
            status = f"Connected · {r.device}"
            if r.session.rtt_ms is not None:
                status += f" · {r.session.rtt_ms:.1f} ms RTT"
        elif self.deadline:
            status += f" · Code expires in {int(self.deadline - time.monotonic()) + 1}s"
        if self.adapter == TAILSCALE and not r.session and not r.paused:
            status += " · Use QR or Manual with Tailscale connected on your phone."
        elif self.discovery_failed:
            status += " · Discovery unavailable. Use the code."
        self.status.setText(status)
        self.tray.setToolTip("TouchBridge · " + status)

    @asyncSlot()
    async def disconnect(self) -> None:
        if self.receiver:
            await self.receiver.disconnect()

    @asyncSlot()
    async def pause_input(self) -> None:
        r = self.receiver
        if r:
            r.paused = not r.paused
            label = "Resume input" if r.paused else "Pause input"
            self.pause.setText(label)
            self.tray.pause.setText(label)
            if r.paused:
                self.clear_code()
                await r.disconnect()

    @asyncSlot()
    async def revoke(self) -> None:
        key = self.devices.currentData()
        if key:
            if self.receiver:
                await self.receiver.revoke(key)
            else:
                TrustStore(self.directory).revoke(key)
            self.reload_devices()

    async def stop(self) -> None:
        self.clear_code()
        if self.receiver:
            self.receiver.paused = True
            await self.receiver.disconnect()
        await self.stack.aclose()
        self.receiver = None
        self.last_device = None
        self.show_instructions()
        self.status.setText("Server stopped")
        self.tray.setToolTip("TouchBridge · stopped")
        self.start.setText("Start server")
        self.pause.setText("Pause input")
        self.tray.pause.setText("Pause input")
        self.refresh()
        log.info("Receiver stopped")

    @asyncSlot()
    async def toggle(self) -> None:
        self.start.setEnabled(False)
        self.settings_button.setEnabled(False)
        try:
            if self.receiver:
                await self.stop()
                return
            self.select_address(interfaces())
            if not self.host:
                raise ValueError("Choose an active LAN or Tailscale adapter in Settings.")
            self.status.setText("Starting… Authorize temporary mouse access if prompted.")
            controller = MockController() if self.mock else await asyncio.to_thread(open_mouse)
            self.stack.enter_context(controller)
            if not self.mock and interfaces().get(self.host) != self.adapter:
                raise ValueError("Network changed during startup. Check Settings and retry.")
            r = Receiver(self.directory, controller, self.approve)
            host = "127.0.0.1" if self.mock else self.host
            tunnel = TAILSCALE if self.adapter == TAILSCALE else None
            listener = await self.stack.enter_async_context(
                await r.start(host, self.port, interface=tunnel)
            )
            self.port = listener.sockets[0].getsockname()[1]
            self.discovery_failed = False
            if not self.mock and self.adapter != TAILSCALE:
                try:
                    await self.stack.enter_async_context(advertise(host, self.port))
                except OSError:
                    self.discovery_failed = True
            self.receiver = r
            r.auto = self.prefs.value("auto", True, bool)
            self.start.setText("Stop server")
            self.new_code()
            self.refresh()
            log.info("Receiver started")
        except (OSError, ValueError, RuntimeError) as exc:
            await self.stop()
            self.status.setText(str(exc))
        finally:
            self.start.setEnabled(True)
            self.settings_button.setEnabled(True)
