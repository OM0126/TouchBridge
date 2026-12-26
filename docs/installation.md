# Install TouchBridge 0.6.0

[Get the apps](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.6.0). Install **0.6.0 on Android and on the computer**. Users on 0.3.0 through 0.5.0 can use Update on Android and desktop. Earlier versions need a manual upgrade. Close the old desktop receiver before upgrading.

## Computer

- **Ubuntu 24.04 x64** — Open the Debian package in App Center or run `sudo apt install ./touchbridge-ubuntu-amd64.deb` in Downloads. Launch TouchBridge as your desktop user.
- **Other Linux desktops** — See [source setup](development.md). The desktop shortcuts target GNOME.
- **Windows x64** — Extract the whole ZIP and open TouchBridge.exe inside its folder. Keep the AirPlay folder alongside it. If Windows prompts for local network access, allow TouchBridge and its UxPlay receiver only on trusted private networks.
- **macOS** — Extract the ZIP for your processor and open TouchBridge.app. Allow Local Network for sharing, Bluetooth and Accessibility for mouse control. Restart after changing permissions if necessary.

Windows and Mac builds are experimental. OS protections may block these previews because they lack trusted publisher signatures or notarization.

## Share by cable

Plug an unlocked phone into the computer with a USB data cable. A charging-only cable will not work.

- **iPhone** — Tap Trust if asked. Turn on [Personal Hotspot](https://support.apple.com/en-us/111856) and choose USB Only if offered. The Ubuntu package includes USB networking support. AirPlay discovery over this link is experimental on Linux and may fail if the phone blocks multicast.
- **Android** — Enable [USB tethering](https://support.google.com/android/answer/9059108) under Hotspot and tethering. On some phones this is under Connections. Use Linux or Windows for this option.

Then choose **Share screen** on the computer and follow the phone steps below. The cable carries a local network connection. On supported devices you can leave Wi-Fi and Bluetooth off. Tethering may require carrier support and the computer may use mobile data for other traffic. If the computer never appears, use the same private network on both devices.

## iPhone

Use the computer package and your iPhone’s built-in apps. For the browser mouse join the same trusted private Wi-Fi.

- **Mouse** — Click Mouse on your computer. Scan the QR using iPhone Camera, open the link and check both codes before clicking Allow. Slide one finger to point, tap to click, and slide two fingers to scroll. The QR expires in two minutes. Choose Mouse again for a new session. The page loads locally over HTTP and requires a trusted network.
- **Share screen** — Click Share screen on your computer. In iPhone Control Center tap **Screen Mirroring** (two overlapping rectangles), choose TouchBridge and enter the displayed PIN. On compatible Macs enable AirPlay Receiver first and select the Mac name. Use Stop Mirroring in Control Center to finish. [Apple instructions](https://support.apple.com/en-us/102661).

### Optional native iPhone build

The [Flutter iPhone IPA](https://github.com/OM0126/TouchBridge/releases/download/preview-0.6.0/touchbridge-iphone-unsigned.ipa) is an unsigned device build. Opening it in Safari alone cannot install it. It needs a signing tool and your own Apple account. For a personal build using Xcode on a Mac, clone the release, run `flutter pub get` in mobile, open ios/Runner.xcworkspace, select your signing team and a unique bundle ID, connect your iPhone, and run `flutter run --release` from mobile. Free personal provisioning expires after seven days. [Apple account options](https://developer.apple.com/support/compare-memberships/) · [Flutter setup](https://docs.flutter.dev/platform-integration/ios/setup).

Open Mouse, grant local network access and use the Wi-Fi mouse instructions below. This version has no App Store or TestFlight distribution.

## Wi-Fi mouse

Select **Mouse** on the computer to open a two-minute invitation. Choose **Mouse** on the phone. On Android use the **Wi-Fi mouse** action at the top. Enter the computer's local IPv4 address and choose Connect. Only allow pointer control if the six digits on both devices match. The address is remembered locally after success. Approval is required every time.

## Android

Download the [preview APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.6.0/touchbridge-android-debug.apk) on Android 7 or later and open it. Android may ask whether your browser can install apps from this source. Check that the download is from this project's GitHub release. You can remove that permission after installation.

## Share screen

1. Connect by USB tethering or use the same private network. Choose **Share screen** on the computer.
2. On Android select **Share screen** and tap the computer name. If missing, select **Enter computer address** and type the private IPv4 address shown on the computer. Confirm the six digits match on both screens before selecting **Allow** on the computer.
3. Optional on Android 10 and later, enable **Share media audio** for apps that allow it. Android uses the recording permission for playback capture. TouchBridge captures media and games, with no microphone input.
4. Tap **Start sharing** and confirm Android's screen capture prompt. Choose the app or screen you want to show. Double-click the video on the computer for full screen. Press Escape to leave full screen.
5. Return to TouchBridge and tap **Stop sharing**, close the viewer or use Android's stop control. Opening another app while sharing the full display can reveal notifications and personal information.

For sports or other protected video, an app may show black video or silence. Use its official casting feature or web player in that case.

## Mouse

Choose **Mouse** on both devices, allow nearby devices and tap the computer name. Confirm matching pairing codes and approve on the computer. Ubuntu may request system input permission. For first pairing on Windows or Mac, open Bluetooth settings. Use the sliders on the pad to choose a color or disconnect. Older Android devices can require location permission and Location enabled for discovery.

## Updates and removal

On Android and desktop the app checks GitHub on launch. If a newer compatible download is listed, select **Update** to download it. On Android, allow installs from TouchBridge if prompted, tap Update again and confirm in the system installer. The desktop opens the verified download in the system installer or archive utility. Close the old app and finish installing or replacing the extracted folder. Internet access is needed for updates only.

Remove the Android app in Settings. On Ubuntu run `sudo apt remove touchbridge`. On Windows or Mac remove the extracted app. Forget any pairing in Bluetooth settings separately.
