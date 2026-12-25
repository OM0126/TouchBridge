# TouchBridge

Use an Android touchscreen as a relative mouse for Ubuntu 24.04. Local Wi-Fi
works offline without an account. For **different networks**, use the
[Tailscale setup](docs/installation.md#connect-across-different-networks)
with the 0.1.1 preview on both devices.

**Development preview.** The Linux device has accepted bounded motion on a
Wayland host. The Dart client and Python server have exchanged input over TLS
on loopback. The complete phone-to-desktop experience still needs physical
testing. The Android preview uses a debug signing key.

## Install the 0.1.1 preview

[Download Android APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.1.1/touchbridge-android-debug.apk) · [Download Ubuntu 24.04 package (amd64)](https://github.com/OM0126/TouchBridge/releases/download/preview-0.1.1/touchbridge-ubuntu-amd64.deb) · [SHA-256 checksums](https://github.com/OM0126/TouchBridge/releases/download/preview-0.1.1/SHA256SUMS)

Scan this **download code** with your phone’s regular camera to get the APK.

![Download the TouchBridge Android test APK](docs/android-download.png)

1. On Android, open the downloaded APK. If asked, allow your browser to install
   this app, then switch that permission off again.
2. On Ubuntu, install the .deb and open TouchBridge. In **Settings**, choose
   Wi-Fi for the same local network or Tailscale for different networks.
   For Tailscale, connect both devices to the same Tailscale network first.
3. Click **Start server** on Ubuntu. In TouchBridge on Android, tap **Scan QR code**
   and scan the **pairing code** shown by the Ubuntu app. Approve the phone on Ubuntu.

See the [installation and verification guide](docs/installation.md) before testing.
GitHub only distributes the files. The phone connects directly to your computer.

## Try the first milestone

From this directory with the project environment already installed, run:

```sh
./scripts/test_mouse.sh
./scripts/test_mouse.sh --real
```

The first command uses a mock. The second requests temporary device permission,
waits three seconds and sends a small right and left movement. Release physical
mouse buttons beforehand. It sends no clicks. Read the [permission and
installation guide](docs/installation.md) first.

For a new development checkout, install prerequisites from that guide and run
`./scripts/setup_linux.sh`. Use `.venv/bin/python -m touchbridge.main` for the
receiver, or append `--mock` for loopback simulation with no real input. Select
the Wi-Fi adapter in Settings, then start the server. Scan its code in the
Android app and allow the phone on the computer.

| Action | Gesture |
| --- | --- |
| Move | Slide one finger |
| Left or double click | Tap once or twice |
| Right click | Tap two fingers together |
| Drag | Tap, touch again, hold briefly, slide and release |
| Scroll | Slide two fingers vertically or horizontally |
| Optional drag | Enable three-finger drag in Settings |

Pinch zoom, workspace switching and overview gestures are unavailable with
the current mouse-only backend. See [gesture details](docs/gestures.md).

## Explore the project

- [Progress and next verification](PROGRESS.md) · [Physical tests](docs/device-checklist.md)
- [Architecture](docs/architecture.md) · [Networking](docs/networking.md) · [Protocol](shared/protocol/v1.md)
- [Security model](docs/security.md) · [Troubleshooting](docs/troubleshooting.md)
- [Development and builds](docs/development.md) · [Roadmap](docs/roadmap.md)

The repository uses the [MIT license](LICENSE). Bundled libraries retain
their own licenses.
