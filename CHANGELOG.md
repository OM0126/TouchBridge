# Changes

## 0.6.0 preview

Ubuntu now opens iPhone video in the TouchBridge viewer and offers recovery when video fails to start. Screen sharing can use USB tethering on supported devices and targets up to 1080p at 60 fps. iPhone USB discovery on Linux is experimental. Mouse controls are unchanged.

## 0.5.0 preview

Choose Mouse or Share screen on your computer. Scan a QR code for a browser trackpad on trusted Wi-Fi, or use iPhone Screen Mirroring without installing a phone app. Windows bundles the mirroring receiver. Android searches longer for computers and avoids copying frames during congestion.

## 0.4.0 preview

- Send pointer motion immediately, combine bursts and add adjustable momentum, four-finger gestures and double-tap zoom.
- Add a Flutter iPhone device build for personal signing and optional Wi-Fi mouse on Android.
- Add Ubuntu iPhone mirroring, manual screen connection, adaptive video bitrate and up to 60 fps on capable Android hardware.

## 0.3.0 preview

- Choose Mouse or Share screen at launch.
- Mirror Android over local Wi-Fi with optional media audio, rotation and a full-screen desktop viewer.
- Check for updates at startup, verify downloads and open the system installer or archive utility.

## 0.2.0 Bluetooth preview

- Replaced network setup with a Bluetooth computer list and per-session approval.
- Added six trackpad colors, pinch zoom and workspace shortcuts.
- Simplified the Ubuntu receiver and added experimental Windows and macOS builds.

## 0.1.1 preview

- Added optional QR and manual pairing over Tailscale for devices on different
  networks. The receiver remembers the selected adapter across IP changes.
- Updated Android connection errors and delayed the approval prompt until the
  phone has contacted the receiver.

## 0.1.0 preview

- Added Linux relative mouse, mock input and bounded manual movement check.
- Added TLS pairing, device revocation, session validation and discovery.
- Added Flutter gesture controls and PySide6 receiver.
- Added Ubuntu and Android packaging scripts and local CI definitions.
