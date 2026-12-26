# Install TouchBridge 0.4.0

[Get the apps](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.4.0). Install **0.4.0 on Android and on the computer**. Users on 0.3.0 can use Update on Android and desktop. Earlier versions need a manual upgrade. Close the old desktop receiver before upgrading.

## Computer

- **Ubuntu 24.04 x64** — Open the Debian package in App Center or run `sudo apt install ./touchbridge-ubuntu-amd64.deb` in Downloads. Launch TouchBridge as your desktop user.
- **Other Linux desktops** — See [source setup](development.md). The desktop shortcuts target GNOME.
- **Windows x64** — Extract the whole ZIP and open TouchBridge.exe inside its folder.
- **macOS** — Extract the ZIP for your processor and open TouchBridge.app. Allow Local Network for sharing, Bluetooth and Accessibility for mouse control. Restart after changing permissions if necessary.

Windows and Mac builds are experimental. OS protections may block these previews because they lack trusted publisher signatures or notarization.

## iPhone

**For screen mirroring only**, install the Ubuntu 24.04 package on the PC. It includes UxPlay as a system dependency. Choose **iPhone mirroring** in TouchBridge. On the same private Wi-Fi, open iPhone Control Center, choose **Screen Mirroring**, select TouchBridge and enter the PIN shown on the computer. Stop from either device. You can do this directly from the iPhone without installing an app. On compatible Macs enable AirPlay Receiver. Windows requires a separate compatible receiver. [Apple mirroring instructions](https://support.apple.com/en-us/102661).

**For the trackpad**, the [Flutter iPhone IPA](https://github.com/OM0126/TouchBridge/releases/download/preview-0.4.0/touchbridge-iphone-unsigned.ipa) is an unsigned device build. Opening it in Safari alone cannot install it. It needs a signing tool and your own Apple account. For a personal build using Xcode on a Mac, clone the release, run `flutter pub get` in mobile, open ios/Runner.xcworkspace, select your signing team and a unique bundle ID, connect your iPhone, and run `flutter run --release` from mobile. Free personal provisioning expires after seven days. [Apple account options](https://developer.apple.com/support/compare-memberships/) · [Flutter setup](https://docs.flutter.dev/platform-integration/ios/setup).

Open Mouse, grant local network access and use the Wi-Fi mouse instructions below. This version has no App Store or TestFlight distribution.

## Wi-Fi mouse

Select **Wi-Fi mouse** on the computer to open a two-minute invitation. Choose **Mouse** on the phone. On Android use the **Wi-Fi mouse** action at the top. Enter the computer's local IPv4 address and choose Connect. Only allow pointer control if the six digits on both devices match. The address is remembered locally after success. Approval is required every time.

## Android

Download the [preview APK](https://github.com/OM0126/TouchBridge/releases/download/preview-0.4.0/touchbridge-android-debug.apk) on Android 7 or later and open it. Android may ask whether your browser can install apps from this source. Check that the download is from this project's GitHub release. You can remove that permission after installation.

## Share screen

1. Use the same private Wi-Fi network, or a computer connected by Ethernet to the same router. Open TouchBridge on the computer.
2. On Android select **Share screen** and tap the computer name. If missing, select **Enter computer address** and type the private IPv4 address shown on the computer. Confirm the six digits match on both screens before selecting **Allow** on the computer.
3. Optional on Android 10 and later, enable **Share media audio** for apps that allow it. Android uses the recording permission for playback capture. TouchBridge captures media and games, with no microphone input.
4. Tap **Start sharing** and confirm Android's screen capture prompt. Choose the app or screen you want to show. Double-click the video on the computer for full screen. Press Escape to leave full screen.
5. Return to TouchBridge and tap **Stop sharing**, close the viewer or use Android's stop control. Opening another app while sharing the full display can reveal notifications and personal information.

For sports or other protected video, an app may show black video or silence. Use its official casting feature or web player in that case.

## Mouse

Choose **Mouse** on the phone, allow nearby devices and tap the computer name. Confirm matching pairing codes and approve on the computer. Ubuntu may request system input permission. For first pairing on Windows or Mac, open Bluetooth settings. Use the sliders on the pad to choose a color or disconnect. Older Android devices can require location permission and Location enabled for discovery.

## Updates and removal

On Android and desktop the app checks GitHub on launch. If a newer compatible download is listed, select **Update** to download it. On Android, allow installs from TouchBridge if prompted, tap Update again and confirm in the system installer. The desktop opens the verified download in the system installer or archive utility. Close the old app and finish installing or replacing the extracted folder. Internet access is needed for updates only.

Remove the Android app in Settings. On Ubuntu run `sudo apt remove touchbridge`. On Windows or Mac remove the extracted app. Forget any pairing in Bluetooth settings separately.
