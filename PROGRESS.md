# TouchBridge progress

- [x] Foundation and Linux virtual mouse. Earlier bounded movement test wrote 24 relative counts each way on GNOME Wayland. Visual displacement was unconfirmed.
- [x] Bluetooth Classic transport. Ubuntu registered the RFCOMM profile with BlueZ through the GUI event loop and removed it without opening an input device.
- [x] Android discovery, pairing, full-screen pad, six saved colors, scrolling, drag, zoom and swipe shortcuts. Analyzer clean and 20 Flutter tests passed.
- [x] Desktop approval and disconnect. 61 desktop tests passed including schema examples, mock drag release, consent and offscreen GUI. Dart and Python exchanged frames over pipes.
- [x] Android 0.2.0 build 3 signed with the preview debug key. ZIP alignment checked. Ubuntu 24.04 amd64 0.2.0~dev1 package extracted, started offscreen and passed apt simulation.
- [x] Added target-specific Windows and macOS packaging and startup checks in GitHub Actions.
- [ ] Physical Bluetooth pairing and input on Android with each desktop OS. Use the [device checklist](docs/device-checklist.md).
- [ ] Verify clean installation, desktop shortcuts and reconnection on hardware. Measure latency and review signing before production distribution.
- [ ] Website deferred until core hardware acceptance.

## 0.3.0 screen sharing and updates

- [x] Separate Mouse and Share screen entry points. Existing Bluetooth input remains separate from LAN video.
- [x] Android foreground screen capture, bounded H.264 transport, optional playback audio and same-key APK update path.
- [x] Local discovery, TLS and code confirmation, desktop viewer and update checks.
- [x] 24 Flutter tests, 71 desktop tests, Dart mouse interoperability and offscreen viewer with 60 generated 720p frames in both orientations. APK signature and alignment checked. Ubuntu package built and apt upgrade simulated.
- [ ] Physical phone tests, latency measurement and full installation of a future update. See [hardware acceptance](docs/device-checklist.md).

## 0.4.0 trackpad and iPhone preview

- [x] Immediate first motion, bounded writes, velocity-based acceleration, momentum, gesture controls and high-refresh display request.
- [x] Wi-Fi mouse for Flutter on iPhone and Android. Tested Dart client against local TLS receiver with mock input, including code matching and drag release.
- [x] Ubuntu AirPlay receiver integration, manual Android screen address and adaptive video bitrate. Capable Android encoders can request 60 fps.
- [x] 74 desktop tests and 29 Flutter tests. Packaging workflow for an unsigned iPhone device build.
- [ ] Test actual phones, AirPlay interoperability, cursor latency, refresh rates and video under congestion. Production Apple signing and distribution are pending.

## 0.5.0 simplified connections

- [x] Two desktop modes, QR browser trackpad and a Windows build of UxPlay with integrated discovery.
- [x] 81 desktop tests, 29 Flutter tests and mock 120/240 Hz drag delivery. WebKit in an iPhone viewport exchanged encrypted messages and exercised clicks, movement and scrolling against mock desktop input.
- [x] Local synthetic video test decoded 240 moving 720p frames including rotation in 3.99 seconds on an idle system and 4.30 seconds under build load.
- [ ] Physical iPhone and Android tests with each desktop, including AirPlay discovery, audio and end-to-end latency.

## 0.6.0 screen sharing

- [x] Ubuntu iPhone video viewer, recovery when video never starts, USB tethering discovery and a 1080p60 target. Mouse behavior is unchanged.
- [x] 87 desktop tests and 29 Flutter tests. UxPlay startup and synthetic GStreamer video handoff passed on Ubuntu. A local synthetic stream decoded 240 moving 1080p frames including rotation in 3.99 seconds.
- [ ] Verify iPhone AirPlay over USB on Linux, real phone capture, sustained frame delivery and end-to-end delay. Synthetic results exclude phone capture and the physical link.
