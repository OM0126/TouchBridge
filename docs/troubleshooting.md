# Troubleshooting

- Wrong Python or missing evdev — use .venv/bin/python and the setup script.
  A Conda shell may resolve python3 to a different version.
- Missing /dev/uinput — check on the host. A sandbox can hide the device.
  If the host itself lacks the node, try `sudo modprobe uinput`.
- Permission denied — run the bounded test from the logged-in desktop where
  the authentication dialog is available. Check getfacl before and after.
- No visible movement — keep the session unlocked. Check the TouchBridge Mouse
  entry in /proc/bus/input/devices during the countdown. Check that the desktop
  recognizes an external pointing device. Report the desktop session type.
- No smooth scroll — compare two applications. One may only read whole detents.
- Flutter cannot start a local test server — run tests in an environment
  that allows loopback sockets. An OS error when binding 127.0.0.1 is a
  runner permission problem, independent of the app's input validation.
- Gradle reports a buildLogic.lock timeout — let the other Gradle invocation
  finish. Avoid concurrent commands in mobile/android and leave live locks intact.
- The Android build warns about nsd_android using the Kotlin Gradle plugin.
  Keep the tested Flutter and Gradle versions until the discovery plugin has
  migrated to built-in Kotlin. A plugin may also request Android platform 35
  in addition to the app's compile SDK 36.
- Certificate mismatch — verify the clocks and the computer's current pin.
  Never bypass verification. If its identity changed deliberately, remove
  the old entry on both sides and scan a fresh QR.
- Could not connect — confirm the server is running and showing the Wi-Fi IP.
  If you changed networks, check the interface again. Disconnect the current
  controller or resume paused input before allowing another phone to pair.
