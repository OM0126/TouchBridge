# Install TouchBridge 0.2.0

Get both apps from the [Bluetooth preview](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.2.0). The old 0.1.x apps cannot use this connection. Close the old receiver, including any tray copy, before upgrading. Both devices need Bluetooth Classic.

## Computer

- **Ubuntu 24.04 on Intel or AMD 64-bit** — Open the downloaded Debian package in App Center or run `sudo apt install ./touchbridge-ubuntu-amd64.deb` from Downloads. Launch TouchBridge as your desktop user. It shows the computer name and requests two minutes of visibility. Select **Show to nearby phones** to try again.
- **Other Linux desktops** — See the [source setup](development.md). BlueZ, a Bluetooth pairing agent, a graphical polkit agent, Python 3.12, Qt and uinput are needed. The shortcuts target GNOME.
- **Windows x64** — Extract the entire Windows ZIP and open TouchBridge.exe inside its folder. For first pairing, open Bluetooth settings. Windows may require **Add device → Bluetooth** or pairing in system settings first.
- **macOS** — Extract the ZIP for your processor and open TouchBridge.app. Allow Bluetooth and Accessibility when asked. Reopen the app after changing permissions. Use system Bluetooth settings for first pairing.

Windows and macOS packages are experimental. They have no trusted publisher signature or notarization and may be blocked by OS protections. Use the source build if needed.

## Android

1. Open the [APK download](https://github.com/OM0126/TouchBridge/releases/download/preview-0.2.0/touchbridge-android-debug.apk) on Android 7 or later. This is a debug build. Only install downloads you trust.
2. Open TouchBridge and grant **Nearby devices**. Older Android versions use location permission for discovery and may need Location turned on.
3. Tap the name displayed by the computer. Confirm matching Bluetooth codes on both devices when prompted. Select **Allow** on the computer for this session.
4. On Ubuntu, the system may prompt for permission to create input devices. Only approve a prompt you initiated. See [input permissions](security.md).

Move one finger to test the pointer. Tap the sliders at the top right to choose a color or disconnect. Closing the computer app stops the receiver. To remove pairing, forget the device in Bluetooth settings on both sides.

## Remove

Uninstall the Android app in Settings. On Ubuntu use `sudo apt remove touchbridge`. On Windows and macOS remove the extracted application. System pairing is separate from uninstalling. See [troubleshooting](troubleshooting.md) for setup problems.
