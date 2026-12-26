# Hardware acceptance

Record the OS, adapter and app versions. Avoid sharing Bluetooth addresses or personal device names.

- [ ] With Wi-Fi off, find a new computer, match pairing codes and decline the first request. Check that the phone cannot move the cursor.
- [ ] Reconnect, allow, grant input access and move in a blank test window. Check clicks, double-click, drag and two-axis scroll.
- [ ] Check zoom in a browser, workspace switching, the three-finger drag option and saved colors after relaunch.
- [ ] Disconnect while dragging. Verify release, then reconnect and verify there is no delayed movement.
- [ ] Check timeout, Bluetooth off, permission denial, closing the receiver, and removal of pairing.
- [ ] Repeat on Ubuntu Wayland and X11, Windows x64, Apple silicon and Intel macOS. Check Ubuntu visibility and uinput ACL restoration.

## Screen and updates

- [ ] Compare codes, reject a request, cancel capture, then approve. Confirm that no mouse access is requested.
- [ ] Try portrait and landscape, single-app and full-screen capture, and local video with optional media audio. Verify the viewer closes when Android stops projecting and vice versa.
- [ ] Test congestion, disconnect and reconnect. Measure phone-to-display latency with a camera and a moving on-screen clock.
- [ ] Check the offline home page, update availability, user cancellation, signing mismatch and update from an installed 0.3.0 preview to a later build.

## Wired screen sharing

- [ ] Turn off Wi-Fi and Bluetooth. Connect a USB data cable, trust the computer and enable tethering. Check discovery and disconnect by unplugging the cable.
- [ ] On iPhone try audio alone, then select Screen Mirroring. Verify the Home Screen, rotation, full screen, reconnect and an unprotected video with audio on Ubuntu.
- [ ] Check Android automatic and manual USB connections. Measure delivered resolution, frame rate and latency for a moving 1080p source on both phones.
