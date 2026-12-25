import ipaddress
import sys
from pathlib import Path

import ifaddr
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QWidget,
)

AUTOSTART = Path.home() / ".config/autostart/touchbridge.desktop"
TAILSCALE = "tailscale0"
TAILSCALE_RANGE = ipaddress.ip_network("100.64.0.0/10")
LAN_RANGES = tuple(map(ipaddress.ip_network, ("10.0.0.0/8", "192.168.0.0/16", "172.16.0.0/12")))


def interfaces() -> dict[str, str]:
    result = {}
    try:
        adapters = ifaddr.get_adapters()
    except OSError:
        return result
    for adapter in adapters:
        for entry in adapter.ips:
            if not entry.is_IPv4:
                continue
            addr = ipaddress.ip_address(entry.ip)
            if adapter.nice_name == TAILSCALE:
                if addr in TAILSCALE_RANGE:
                    result[entry.ip] = TAILSCALE
            elif any(addr in network for network in LAN_RANGES):
                result[entry.ip] = adapter.nice_name
    return dict(sorted(result.items(), key=lambda item: not item[1].startswith("wl")))


def selected_host(prefs: QSettings, available: dict[str, str]) -> str:
    """Follow DHCP changes on the selected adapter without switching networks."""
    host = prefs.value("host", "")
    name = prefs.value("interface", "")
    if name:
        if available.get(host) == name:
            return host
        return next((ip for ip, adapter in available.items() if adapter == name), "")
    if host:  # Legacy settings stored only an IP.
        return host if host in available else ""
    return next(
        (ip for ip, adapter in available.items() if adapter.startswith(("wl", "en", "eth"))),
        "",
    )


def login_start(enabled: bool) -> None:
    if not enabled:
        AUTOSTART.unlink(missing_ok=True)
        return
    executable = "/usr/bin/touchbridge"
    if not Path(executable).exists():
        executable = f'"{sys.executable}" -m touchbridge.main'
    AUTOSTART.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    AUTOSTART.write_text(
        "[Desktop Entry]\nType=Application\nName=TouchBridge\nExec=" + executable + "\n"
    )


class SettingsWindow(QDialog):
    def __init__(self, parent: QWidget, prefs: QSettings, running: bool) -> None:
        super().__init__(parent)
        self.setWindowTitle("TouchBridge settings")
        self.prefs = prefs
        form = QFormLayout(self)
        self.host = QComboBox()
        self.available = interfaces()
        for ip, name in self.available.items():
            label = "Tailscale" if name == TAILSCALE else name
            self.host.addItem(f"{label}  ·  {ip}", ip)
        self.host.setPlaceholderText("Choose an active adapter")
        self.host.setCurrentIndex(self.host.findData(selected_host(prefs, self.available)))
        self.port = QSpinBox()
        self.port.setRange(1024, 65535)
        self.port.setValue(prefs.value("port", 8765, int))
        form.addRow("Network interface", self.host)
        hint = QLabel(
            "Same network? Choose Wi-Fi or Ethernet.\n"
            "Different networks? Sign in to Tailscale on both devices, "
            "then reopen Settings and choose Tailscale."
        )
        hint.setWordWrap(True)
        form.addRow(hint)
        form.addRow("Port", self.port)
        self.flags = {}
        for key, title, default in [
            ("login", "Open at login", AUTOSTART.exists()),
            ("tray", "Close to system tray", True),
            ("auto", "Allow trusted devices automatically", True),
            ("diagnostics", "Show local diagnostics", False),
        ]:
            box = QCheckBox(title)
            box.setChecked(prefs.value(key, default, bool))
            self.flags[key] = box
            form.addRow(box)
        if running:
            self.host.setEnabled(False)
            self.port.setEnabled(False)
            form.addRow(QLabel("Stop the server to change network settings."))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def save(self) -> None:
        login_start(self.flags["login"].isChecked())
        if self.host.isEnabled() and self.host.currentData():
            host = self.host.currentData()
            self.prefs.setValue("host", host)
            self.prefs.setValue("interface", self.available[host])
        self.prefs.setValue("port", self.port.value())
        for key, box in self.flags.items():
            self.prefs.setValue(key, box.isChecked())
        self.prefs.sync()
