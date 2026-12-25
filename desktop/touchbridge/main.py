import asyncio
import logging
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from .gui.main_window import MainWindow


async def run() -> None:
    mock = "--mock" in sys.argv
    directory = Path.home() / ".config" / ("touchbridge-simulation" if mock else "touchbridge")
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    window = MainWindow(directory, mock)
    window.show()
    try:
        await window.done.wait()
    finally:
        window.timer.stop()
        window.tray.hide()
        await window.stop()


def main() -> None:
    if os.geteuid() == 0:
        raise SystemExit("Run TouchBridge as a desktop user.")
    logging.basicConfig(level=logging.WARNING)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run())


if __name__ == "__main__":
    main()
