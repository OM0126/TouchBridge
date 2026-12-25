# Connection help

- **No computer listed** — Keep the app open on both devices. Check Bluetooth Classic support and Nearby devices permission. Older Android versions can require Location to be enabled. On Ubuntu click **Show to nearby phones** and scan again. On Windows and Mac keep system Bluetooth settings open for pairing.
- **Computer listed but no connection** — Check that both apps are version 0.2.0 and only one receiver is open. A previously paired computer can appear even when offline. Try pairing in system Bluetooth settings, then reopen both apps. If necessary forget the old pairing on both sides and compare the new codes.
- **Input denied** — On Ubuntu check that /dev/uinput exists and a graphical polkit agent is running. Check for a custom ACL with `getfacl /dev/uinput`. On Mac allow Bluetooth and Accessibility for the app in Privacy & Security. Restart the app after permission changes.
- **Swipes or zoom have no effect** — Check the gesture settings and the desktop keyboard shortcuts. Test pinch in a browser and horizontal swipes with multiple workspaces open.
- **Visibility stays on after a crash** — Review your computer's Bluetooth settings. The app can only restore changes during normal operation.
