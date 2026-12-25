# TouchBridge 0.2.0 preview

- [x] Foundation and Linux virtual mouse. Earlier bounded movement test wrote 24 relative counts each way on GNOME Wayland. Visual displacement was unconfirmed.
- [x] Bluetooth Classic transport. Ubuntu registered the RFCOMM profile with BlueZ through the GUI event loop and removed it without opening an input device.
- [x] Android discovery, pairing, full-screen pad, six saved colors, scrolling, drag, zoom and swipe shortcuts. Analyzer clean and 20 Flutter tests passed.
- [x] Desktop approval and disconnect. 61 desktop tests passed including schema examples, mock drag release, consent and offscreen GUI. Dart and Python exchanged frames over pipes.
- [x] Android 0.2.0 build 3 signed with the preview debug key. ZIP alignment checked. Ubuntu 24.04 amd64 0.2.0~dev1 package extracted, started offscreen and passed apt simulation.
- [x] Added target-specific Windows and macOS packaging and startup checks in GitHub Actions.
- [ ] Physical Bluetooth pairing and input on Android with each desktop OS. Use the [device checklist](docs/device-checklist.md).
- [ ] Verify clean installation, desktop shortcuts and reconnection on hardware. Measure latency and review signing before production distribution.
- [ ] Website deferred until core hardware acceptance.
