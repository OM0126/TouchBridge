# Permissions and trust

Only accept matching pairing prompts you initiated. Device names can be imitated. Android requests a secure Bluetooth Classic connection. The receiver checks OS pairing and requires desktop approval before opening input devices. Pairing security depends on the operating systems, adapters and pairing method. There is no second application encryption layer.

An allowed phone can control the active desktop. The protocol accepts pointer actions and fixed gesture shortcuts. It has no arbitrary typing or command interface. Close the receiver to stop control. Forget the device on both systems to revoke pairing.

On Ubuntu, TouchBridge runs as the desktop user. When access is missing it uses a polkit prompt to request a four-second user ACL on a root-only /dev/uinput. During that time other processes under the same account could open it. The helper refuses a custom ACL. Open virtual mouse and gesture devices remain usable until disconnected. Avoid running the application as root or making uinput world writable.

The Android app stores preferences and the last computer address locally. Old 0.1.x configuration may remain on disk after updating. The Bluetooth receiver ignores it. This preview has not had an independent security review.

## Screen and updates

Use a trusted private network. Discovery reveals the computer name and its temporary certificate fingerprint. Discovery itself is unauthenticated. Compare both six-digit codes and reject unexpected prompts. The view-only TLS session is separate from mouse access. Capture starts only after the Android system prompt. Use single-app sharing where available to avoid exposing notifications. Media audio is opt-in and uses Android playback capture.

Both clients contact the project's public GitHub releases API at launch. No screen or pointer data is sent to GitHub. Checksum verification detects transfer errors but relies on the integrity of the release account. Android also checks for a newer version of the same package signed with the installed certificate. The OS controls the final installation. Do not grant installer access for an unexpected prompt.

In 0.4.0 the optional Wi-Fi mouse mode needs an invitation on the desktop and a matching code. Decline unexpected prompts. On Ubuntu the iPhone mirroring button starts a separate UxPlay process with a fresh four-digit PIN. Use it only on trusted networks and stop mirroring when finished. The iPhone app uses personal signing and skips the Android updater.
