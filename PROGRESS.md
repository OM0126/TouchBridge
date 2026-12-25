# TouchBridge progress

Development preview, 25 December 2026. The owner approved a public GitHub prerelease.

| Phase | Evidence and remaining work |
| --- | --- |
| [x] 1. Foundation | Independent Git root, Python 3.12 venv, Flutter and SDK, architecture, shared JSON fixtures and schema |
| [x] 2. Linux mouse | Mock reports tested. Unprivileged host wrote 24 counts right then 24 left on GNOME Wayland. Original root-only ACL verified. Visible displacement unconfirmed. No real button or wheel tests. |
| [x] 3. Secure networking | Local WSS tests and Dart interop passed. Test actual LAN discovery, firewalls and network roaming on hardware. |
| [x] 4. Flutter client | Connection, QR scanner, secure storage, trackpad and settings implemented. Analyzer and initial gesture tests passed. Camera and Android storage still need a phone. |
| [ ] 5. MVP | Core controls implemented. Physical Android, Wayland and X11 acceptance pending. Use docs/device-checklist.md. |
| [ ] 6. Advanced gestures | Horizontal wheel, acceleration, haptics, three-finger drag and RTT implemented. Zoom, workspace and overview unsupported. No Wi-Fi latency or refresh-rate claims. |
| [ ] 7. Desktop | PySide6 GUI, approval, device management, tray and network settings implemented. Offscreen smoke test passed. Verify on the actual desktop. |
| [ ] 8. Packaging | Ubuntu amd64 development package built. Checksum, extraction, offscreen load and apt simulation passed. Android debug APK built. Verified Android v2 debug signature, ZIP alignment and both SHA-256 checksums. Release signing and clean-host review pending. |
| [ ] 9. Website | Deferred until core input works on hardware. Preview downloads use GitHub Releases. |
| [ ] 10. CI and release | Desktop, Android and approval-gated release workflows prepared. YAML and shell syntax checked locally. Production signing remains pending. |

## Local artifacts

The 0.1.1 preview builds add optional Tailscale support for different networks.
The published 0.1.0 preview remains LAN-only. See [setup](docs/installation.md#connect-across-different-networks).

| File under dist/ | Verification |
| --- | --- |
| touchbridge-android-debug.apk | Version 0.1.1 (2), io.github.om0126.touchbridge, minimum API 24, target 36. Debug signature matches the prior local build. |
| touchbridge-ubuntu-amd64.deb | Version 0.1.1~dev1, Ubuntu 24.04 x86-64. Installed and verified on the development PC. |
| SHA256SUMS | Run `(cd dist && sha256sum -c SHA256SUMS)` from this repository. |

Gradle preparation and assembly must run sequentially. An initial lock timeout
was resolved by waiting for the preparation process. The build still warns
about nsd_android using the older Kotlin plugin. See docs/troubleshooting.md.

## Resume

Start in this directory. See README.md for commands. The next hardware milestone
is a real phone moving the pointer over Wi-Fi with the bundled receiver.
Use a blank local test document for button tests. Record desktop session, phone,
test date and results. Never paste the pairing screen, codes or trust data here.

## Verification log

- Python and Qt — 64 tests passed, including a device-bound listener on loopback,
  simulated Tailscale selection and loss, approval, stale input and replay rejection.
- Dart/Flutter — analyzer clean, 18 tests passed, including Tailscale QR validation,
  raw touch callbacks, settings reload, horizontal scrolling and cancellation.
- Live pairing across two networks still needs a connected Tailscale account
  on both devices and an Android phone with the new APK.
- Interoperability — a Dart client rejected a wrong pin and used a throwaway
  loopback TLS identity to pair, send input and reconnect. Two runs measured
  heartbeat RTT samples of 1.54, 0.86, 1.74 and 1.35 ms. These cannot establish
  end-to-end cursor latency or smoothness.
- The first real mouse attempt failed because evdev opens the node read/write.
  Correcting the temporary grant allowed the second attempt. ACL checks after
  both attempts showed root-only access. Neither test clicked or scrolled.
- No phone, X11 session, independent security audit, release keystore or clean
  Ubuntu installation was available. See the repository Actions tab for hosted checks.
