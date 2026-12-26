"""Build on the target OS with the project's GUI extra and PyInstaller installed."""

import sys
from pathlib import Path

import PyInstaller.__main__
import PySide6

if sys.platform not in {"win32", "darwin"}:
    raise SystemExit("Use scripts/build_linux.sh on Ubuntu")

backend = "darwin" if sys.platform == "darwin" else "win32"
args = [
    "--noconfirm",
    "--windowed",
    "--onedir",
    "--name",
    "TouchBridge",
    "--collect-all",
    "av",
    "--collect-data",
    "touchbridge",
    "--hidden-import",
    "PySide6.QtBluetooth",
    "--hidden-import",
    f"pynput.keyboard._{backend}",
    "--hidden-import",
    f"pynput.mouse._{backend}",
    "--hidden-import",
    f"pynput._util.{backend}",
]
if backend == "darwin":
    args.extend(["--osx-bundle-identifier", "io.github.om0126.touchbridge"])
    for plugin in Path(PySide6.__file__).parent.glob("Qt/plugins/permissions/*bluetooth*.dylib"):
        args.extend(["--add-binary", f"{plugin}:PySide6/Qt/plugins/permissions"])
PyInstaller.__main__.run([*args, "desktop/packaging/receiver.py"])
