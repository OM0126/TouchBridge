# Connection help

- **No computer listed** — Keep the app open on both devices. Check Bluetooth Classic support and Nearby devices permission. Older Android versions can require Location to be enabled. On Ubuntu click **Show to nearby phones** and scan again. On Windows and Mac keep system Bluetooth settings open for pairing.
- **Computer listed but no connection** — Check that both apps are version 0.4.0 and only one receiver is open. A previously paired computer can appear even when offline. Try pairing in system Bluetooth settings, then reopen both apps. If necessary forget the old pairing on both sides and compare the new codes.
- **Input denied** — On Ubuntu check that /dev/uinput exists and a graphical polkit agent is running. Check for a custom ACL with `getfacl /dev/uinput`. On Mac allow Bluetooth and Accessibility for the app in Privacy & Security. Restart the app after permission changes.
- **Swipes or zoom have no effect** — Check the gesture settings and the desktop keyboard shortcuts. Test pinch in a browser and horizontal swipes with multiple workspaces open.
- **Visibility stays on after a crash** — Review your computer's Bluetooth settings. The app can only restore changes during normal operation.
- **Missing Share screen option** — Upgrade the Android and desktop apps manually to 0.4.0. Future releases can show an update button at startup.
- **Screen receiver missing** — Use the same private network with local device communication enabled. Allow the receiver on the private network in the OS firewall. Check UDP and TCP port 39634. Avoid guest networks and client isolation.
- **Black video or silence** — Try your phone's Settings screen or an unprotected local video. Some apps forbid capture. Use their official player or casting support. Media audio needs Android 10+, permission and app support.
- **High delay** — Use a strong 5 GHz Wi-Fi connection or connect the computer by Ethernet to the same router. Pause large transfers. Display delay varies with encoding, network congestion and decoding speed.
