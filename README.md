# TouchBridge

Turn your phone into a trackpad or mirror its screen on your computer. Choose **Mouse** or **Share screen** at launch.

[Android APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.4.0/touchbridge-android-debug.apk) · [Ubuntu 24.04 x64](https://github.com/OM0126/TouchBridge/releases/download/preview-0.4.0/touchbridge-ubuntu-amd64.deb) · [Windows and Mac downloads](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.4.0) · [iPhone setup](docs/installation.md#iphone)

## Get started

Install 0.4.0 on your computer and phone. Quit the previous desktop receiver. Open TouchBridge on both devices.

- **Android mouse** — Tap the computer name, pair over Bluetooth and approve on the desktop. For an alternative on a fast private network, choose **Wi-Fi mouse** on both devices.
- **iPhone mouse** — The Flutter iPhone app needs Apple signing. Choose **Wi-Fi mouse** on your computer. Enter the displayed address on the phone. Check both codes before approving.
- **Android screen** — Join the same Wi-Fi, tap the computer and compare the codes. Select **Allow** on the computer and **Start sharing** on Android. If discovery fails, choose **Enter computer address**. Protected content may appear black or silent.
- **iPhone screen** — Select **iPhone mirroring** in the Ubuntu app, then **Screen Mirroring** in iPhone Control Center. The iPhone app is optional for this. Mac can use AirPlay Receiver. Windows requires a separate AirPlay receiver.

Slide one finger to point. Tap to click, tap two fingers to right-click, or slide two fingers to scroll. Open the sliders for trackpad colors, speed, momentum and gestures.

[Installation](docs/installation.md) · [Gestures](docs/gestures.md) · [Troubleshooting](docs/troubleshooting.md)

## Preview limits

Android 7+ is required for the APK, which uses the preview debug key. The unsigned iPhone build is for personal signing. Windows and Mac packages are experimental and lack trusted publisher signatures. Physical device testing and latency measurements remain pending.

[Architecture](docs/architecture.md) · [Build and test](docs/development.md) · [Mouse protocol](shared/protocol/v1.md) · [Security](docs/security.md) · [Progress](PROGRESS.md)
