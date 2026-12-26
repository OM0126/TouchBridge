import asyncio
import os
import sys

from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from .gui.main_window import MainWindow


async def run() -> None:
    smoke = "--smoke-test" in sys.argv
    if smoke and not sys.platform.startswith("linux"):
        from .network.qt_bluetooth import QtBluetooth  # noqa: F401
    window = MainWindow(smoke or "--mock" in sys.argv)
    window.show()
    try:
        if smoke:
            from .network.browser import FILES, PAD

            await window.start()
            if not all((PAD / path).is_file() for path in FILES.values()):
                raise RuntimeError("Browser trackpad resources missing")
            window.mouse.click()
            await window.operation
            window.show_mouse("http://192.168.1.1/#demo", "192.168.1.1")
            if window.qr.pixmap().isNull():
                raise RuntimeError("Could not generate QR")
            window.back()
            window.share.click()
            window.back()
            window.close()
        else:
            window.schedule(window.start)
        await window.done.wait()
    finally:
        await window.stop()


def main() -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise SystemExit("Run TouchBridge as a desktop user.")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run())


if __name__ == "__main__":
    main()
