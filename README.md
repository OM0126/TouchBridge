# TouchBridge

Use your phone as a trackpad or show its screen on your computer.

[Windows x64](https://github.com/OM0126/TouchBridge/releases/download/preview-0.6.0/touchbridge-windows-x64.zip) · [Ubuntu 24.04 x64](https://github.com/OM0126/TouchBridge/releases/download/preview-0.6.0/touchbridge-ubuntu-amd64.deb) · [Mac and all downloads](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.6.0) · [Android APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.6.0/touchbridge-android-debug.apk)

## Start on the computer

Open TouchBridge and select **Mouse** or **Share screen**. For screen sharing, use [USB tethering](docs/installation.md#share-by-cable) where supported or join the same private network. The browser mouse needs a trusted home network.

| Choose on PC | iPhone, no app required | Android |
| --- | --- | --- |
| Mouse | Scan the QR with Camera and open the link. | Choose Mouse and tap the PC name for Bluetooth, or use the QR with Camera. |
| Share screen | Open Control Center → Screen Mirroring. Choose TouchBridge or your Mac and enter the PIN if asked. | Choose Share screen and tap the PC name. Confirm on the computer, then tap Start sharing. |

Only allow a connection you initiated. Check that any codes match. For the browser mouse the PC serves the page locally over HTTP. Use only on a trusted home network. [Security details](docs/security.md)

Windows includes an experimental UxPlay receiver. Extract the entire ZIP and run TouchBridge.exe. On Ubuntu the package manager installs UxPlay. On supported Macs enable AirPlay Receiver. Some streaming apps block capture. Screen sharing targets up to 1080p at 60 fps. Actual quality and delay depend on both devices and the link. iPhone mirroring over USB on Linux is experimental.

[Installation](docs/installation.md) · [Gestures](docs/gestures.md) · [Troubleshooting](docs/troubleshooting.md)

Windows and Mac packages lack trusted publisher signatures. The Android preview uses a debug signing key. The optional unsigned Flutter iPhone build needs personal signing. Physical phone testing remains pending.

[Architecture](docs/architecture.md) · [Build and test](docs/development.md) · [Mouse protocol](shared/protocol/v1.md) · [Progress](PROGRESS.md)
