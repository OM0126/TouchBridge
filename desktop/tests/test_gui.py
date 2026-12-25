import asyncio
import json
import os
import ssl
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding
from websockets.asyncio.client import connect

os.environ["QT_QPA_PLATFORM"] = "offscreen"
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QMessageBox
from qasync import QEventLoop

from touchbridge.gui.main_window import MainWindow
from touchbridge.gui.settings_window import SettingsWindow


def test_offscreen(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("touchbridge.gui.settings_window.AUTOSTART", tmp_path / "login.desktop")
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(check_window(tmp_path))
        finally:
            asyncio.set_event_loop(None)


async def check_window(directory: Path):
    window = MainWindow(directory, True)
    window.show()
    dialog = SettingsWindow(window, window.prefs, False)
    dialog.port.setValue(9911)
    dialog.flags["auto"].setChecked(False)
    dialog.save()
    window.configure()
    assert window.port == 9911 and not window.prefs.value("auto", True, bool)
    window.port = 0
    window.start.click()
    await asyncio.sleep(0)
    async with asyncio.timeout(3):
        while not window.start.isEnabled():
            await asyncio.sleep(0.01)
    assert window.receiver is not None, window.status.text()
    assert not window.qr.pixmap().isNull()
    cert = x509.load_pem_x509_certificate((directory / "identity.pem").read_bytes())
    context = ssl.create_default_context(cadata=cert.public_bytes(Encoding.PEM).decode())
    async with (
        asyncio.timeout(5),
        connect(
            f"wss://127.0.0.1:{window.port}",
            ssl=context,
            server_hostname="touchbridge.local",
            proxy=None,
        ) as client,
    ):
        assert json.loads(await client.recv())["type"] == "hello"
        token = window.manual.text().splitlines()[-1]
        await client.send(
            json.dumps({"version": 1, "type": "pair", "token": token, "name": "Test Phone"})
        )
        while not window.findChild(QMessageBox):
            await asyncio.sleep(0.01)
        popup = window.findChild(QMessageBox)
        assert popup.text() == "Test Phone wants to connect to this computer."
        next(b for b in popup.buttons() if b.text() == "Allow").click()
        ready = json.loads(await client.recv())
        assert ready["type"] == "ready"
        await client.send(
            json.dumps(
                {
                    "version": 1,
                    "type": "button_down",
                    "button": "left",
                    "sequence": 1,
                    "nonce": ready["nonce"],
                }
            )
        )
        while not window.receiver.controller.events:
            await asyncio.sleep(0.01)
        window.refresh()
        assert window.devices.count() == 1
        window.pause.click()
        await client.wait_closed()
        assert window.receiver.controller.events[-1] == ("button", "left", False)

    await asyncio.sleep(0.02)
    assert window.receiver.paused and not window.deadline
    window.pause.click()
    await asyncio.sleep(0.02)
    await window.stop()
    window.timer.stop()
    window.tray.hide()
    window.hide()


def test_network_choices(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from PySide6.QtCore import QSettings

    from touchbridge.gui.settings_window import interfaces, selected_host

    def adapter(name, ip):
        return SimpleNamespace(nice_name=name, ips=[SimpleNamespace(is_IPv4=True, ip=ip)])

    adapters = [
        adapter("docker0", "172.17.0.1"),
        adapter("wlan0", "10.1.1.1"),
        adapter("tailscale0", "100.64.0.1"),
        adapter("tailscale0", "100.127.255.254"),
        adapter("tailscale0", "100.128.0.1"),
        adapter("wwan0", "100.65.0.2"),
        adapter("eth0", "8.8.8.8"),
    ]
    monkeypatch.setattr("ifaddr.get_adapters", lambda: adapters)
    available = interfaces()
    assert available == {
        "10.1.1.1": "wlan0",
        "172.17.0.1": "docker0",
        "100.64.0.1": "tailscale0",
        "100.127.255.254": "tailscale0",
    }
    prefs = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    assert selected_host(prefs, available) == "10.1.1.1"
    prefs.setValue("host", "10.1.1.1")
    assert selected_host(prefs, {"10.1.1.2": "wlan0"}) == ""
    prefs.setValue("interface", "wlan0")
    assert selected_host(prefs, {"10.1.1.2": "wlan0"}) == "10.1.1.2"
    prefs.setValue("interface", "tailscale0")
    assert selected_host(prefs, available) == "100.64.0.1"
    assert selected_host(prefs, {"10.1.1.1": "wlan0"}) == ""


def test_vpn_selection(tmp_path, monkeypatch):
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    from unittest.mock import Mock

    from touchbridge.controllers.mock_controller import MockController
    from touchbridge.gui import main_window, settings_window

    available = {"10.0.0.1": "wlan0", "100.72.4.5": "tailscale0"}
    monkeypatch.setattr(settings_window, "AUTOSTART", tmp_path / "login.desktop")
    monkeypatch.setattr(settings_window, "interfaces", lambda: available)
    monkeypatch.setattr(main_window, "interfaces", lambda: available)
    monkeypatch.setattr(main_window, "open_mouse", MockController)
    advertise = Mock()
    monkeypatch.setattr(main_window, "advertise", advertise)

    @asynccontextmanager
    async def listener():
        yield SimpleNamespace(sockets=[SimpleNamespace(getsockname=lambda: ("100.72.4.5", 8765))])

    async def start(receiver, host, port, *, interface):
        assert (host, port, interface) == ("100.72.4.5", 8765, "tailscale0")
        return listener()

    monkeypatch.setattr(main_window.Receiver, "start", start)

    async def wait_for_toggle(window):
        await asyncio.sleep(0)
        async with asyncio.timeout(3):
            while not window.start.isEnabled():
                await asyncio.sleep(0.01)

    async def check():
        window = MainWindow(tmp_path)
        window.network_timer.stop()
        dialog = SettingsWindow(window, window.prefs, False)
        dialog.host.setCurrentIndex(dialog.host.findData("100.72.4.5"))
        dialog.save()
        window.configure()
        assert window.prefs.value("interface") == "tailscale0"
        window.start.click()
        await wait_for_toggle(window)
        assert window.receiver and window.deadline
        assert "Tailscale" in window.status.text()
        assert "100.72.4.5" in window.address.text()
        advertise.assert_not_called()
        del available["100.72.4.5"]
        window.network_timer.timeout.emit()
        await wait_for_toggle(window)
        assert not window.receiver and not window.deadline and not window.host
        window.timer.stop()
        window.tray.hide()

    app = QApplication.instance() or QApplication([])
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(check())
        finally:
            asyncio.set_event_loop(None)
