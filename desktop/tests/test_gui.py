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
