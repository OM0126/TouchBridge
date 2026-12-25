# TouchBridge

Turn an Android phone into a Bluetooth trackpad. Open the computer app, tap the computer name on the phone, then approve the connection. Both devices can be offline.

[Download Android APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.2.0/touchbridge-android-debug.apk) · [Ubuntu 24.04 x64](https://github.com/OM0126/TouchBridge/releases/download/preview-0.2.0/touchbridge-ubuntu-amd64.deb) · [Windows, Mac and all downloads](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.2.0)

## Get connected

1. Install **0.2.0 on both devices** and turn on Bluetooth. Close any older receiver.
2. Open TouchBridge on the computer. On Windows or Mac, open Bluetooth settings for first pairing.
3. Open TouchBridge on Android. Allow nearby devices, tap the computer name and confirm matching pairing codes if asked.
4. Select **Allow** on the computer. Approve the system input permission if prompted.

Move one finger to point. Tap to click, tap with two fingers to right-click, or slide two fingers to scroll. Tap the sliders in the upper right to change the trackpad color, adjust pointer speed or disconnect.

[Install and remove](docs/installation.md) · [Gestures](docs/gestures.md) · [Troubleshooting](docs/troubleshooting.md)

## Preview limits

Android 7+ and Bluetooth Classic are required. The list can include computers without a running receiver. The Android APK is debug-signed. Ubuntu is packaged for 24.04 amd64. Windows and macOS builds are experimental and lack trusted publisher signatures. Physical phone-to-computer tests are pending. Zoom and workspace gestures use desktop shortcuts, so behavior varies by app, keyboard layout and desktop settings.

## Development

[Architecture](docs/architecture.md) · [Build and test](docs/development.md) · [Protocol](shared/protocol/v1.md) · [Security](docs/security.md) · [Progress](PROGRESS.md)
