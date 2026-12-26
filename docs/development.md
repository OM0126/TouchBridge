# Build and test

## Ubuntu 24.04

Install Python 3.12 including venv and development headers, a C compiler and Qt runtime system libraries. For the receiver install BlueZ, acl, pkexec and libportaudio2. See the package dependencies in scripts/build_linux.sh. From the repository root run the following commands as a desktop user.

```sh
scripts/setup_linux.sh
.venv/bin/ruff check desktop scripts
.venv/bin/python -m pytest desktop
.venv/bin/python -m touchbridge.main --mock
scripts/build_linux.sh
```

Mock mode opens a demonstration window without using Bluetooth or input devices. Omit the flag to use the system adapter. To test the packaged GUI without an adapter use `QT_QPA_PLATFORM=offscreen touchbridge --smoke-test`.

## Windows and macOS

Use Python 3.12 in an activated virtual environment. Run `python -m pip install "./desktop[gui]"` then `python -m touchbridge.main`. To package, install PyInstaller 6 and follow .github/workflows/native.yml on the target OS, including macOS usage descriptions and ad hoc signing.

## Android

With Flutter, Java 21, Android SDK 36 and licenses configured, run `scripts/build_android.sh debug`. This analyzes, tests and builds the APK. Run `.venv/bin/python scripts/test_interop.py` from the root with Dart on PATH to send real application frames over local pipes to a mock controller.

The native build workflow checks startup before archiving. None of these automated checks proves a working radio link. Run the [device checklist](device-checklist.md) before claiming compatibility.

The screen tests use loopback sockets and generated H.264 frames. They exercise discovery, approval, denial, framing, audio delivery to a mock output, rotation and decoding. To stage preview desktop builds, manually run the Stage desktop preview downloads workflow from main with an existing draft tag targeting that commit. It reuses successful GitHub builds and the already uploaded Android APK, checks the archives and attaches checksums. Publishing remains a separate step.
