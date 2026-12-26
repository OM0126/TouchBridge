# TouchBridge

Use your Android phone as a **Mouse** over Bluetooth or choose **Share screen** to watch your phone on a computer over local Wi-Fi.

[Android APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.3.0/touchbridge-android-debug.apk) · [Ubuntu 24.04 x64](https://github.com/OM0126/TouchBridge/releases/download/preview-0.3.0/touchbridge-ubuntu-amd64.deb) · [Windows, Mac and all downloads](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.3.0)

## Get started

Install **0.3.0 on both devices**. Close any older receiver and open TouchBridge on the computer. Open the phone app and choose one option.

- **Mouse** — Tap the computer name, pair over Bluetooth and allow input on the computer. Slide one finger to move, tap to click or slide two fingers to scroll. Use the sliders to choose a trackpad color.
- **Share screen** — Join the same private Wi-Fi. Tap the computer, check the matching six digits and choose **Allow** on the computer. Tap **Start sharing** and confirm the Android prompt. Double-click the video for full screen. Stop from either device.

The apps check for updates on launch. Users on older versions need to install this update manually once. Future downloads are optional and require system confirmation.

[Install and remove](docs/installation.md) · [Gestures](docs/gestures.md) · [Troubleshooting](docs/troubleshooting.md)

## Preview limits

Android 7+ is required. Media audio is optional on Android 10+ for apps that allow it. Protected sports streams and other restricted apps may appear black or silent. The screen sender targets up to 720p at 30 fps. Delay depends on the phone, network and computer. Physical device testing remains pending.

The APK uses the preview debug key. Ubuntu is packaged for 24.04 amd64. Windows and macOS builds are experimental and lack trusted publisher signatures. Desktop gesture shortcuts vary by app and OS.

[Architecture](docs/architecture.md) · [Build and test](docs/development.md) · [Mouse protocol](shared/protocol/v1.md) · [Security](docs/security.md) · [Progress](PROGRESS.md)
