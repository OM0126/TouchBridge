# Install TouchBridge

For the packaged preview, open [GitHub Releases](https://github.com/OM0126/TouchBridge/releases/tag/preview-0.1.0).
Choose the APK on Android and the .deb on Ubuntu under **Assets**.
The source archives are for developers. You can skip the developer setup and
go directly to [Ubuntu](#ubuntu-development-package) or [Android](#android-development-build).

## Ubuntu 24.04 developer setup

Use a terminal in the TouchBridge repository as the signed-in desktop user.
Install missing build prerequisites with Ubuntu's package manager.

```sh
sudo apt install python3.12-venv python3.12-dev build-essential linux-libc-dev acl pkexec
./scripts/setup_linux.sh
./scripts/test_mouse.sh
```

Setup installs into .venv and runs tests. The last command only records simulated
events. No hardware permission is needed for either step.

## Check real movement

Place the cursor away from screen edges, release every mouse button and run
`./scripts/test_mouse.sh --real` in a graphical session. Cancel with Ctrl+C.
After three seconds the pointer should move a little right and then left.
There are exactly 12 reports of +2 and 12 of -2. Desktop acceleration and
screen edges can change the final position. No clicks, typing or scrolling.
A successful write does not prove the desktop displayed it.

The installed evdev extension opens /dev/uinput read/write. On a stock root-only
node the script requests Ubuntu authorization for a timed ACL on that one node
for the current UID. The mouse runs as you. The ACL helper removes its entry
and mask after ten seconds. Any process under the same UID could create virtual
devices during that window, including a keyboard. Revocation prevents new opens.
It does not close existing descriptors. Only use this on a trusted machine.
The script refuses to modify custom ACLs. It never grants membership in input,
changes physical event nodes or installs a permanent rule.

If interrupted, verify with `getfacl -cp /dev/uinput`. On a previously stock node
with only the helper's extra entry, restore with
`sudo setfacl -x "u:$(id -u),m" /dev/uinput`. Reboot if unsure about open devices.
Do not run the application with sudo.

## Remove development files

Stop TouchBridge. Delete its private .venv and optional .tooling directories
from this checkout if no longer needed. These development commands do not install
a global launcher, user group or startup service. See security.md before removing
pairing data.

## Ubuntu development package

Download the .deb and SHA256SUMS into the same folder. On Ubuntu 24.04 amd64,
run these commands there, or open the verified .deb in the graphical installer. The package includes the Python libraries.
APT resolves system libraries. The app itself works offline after setup.

```sh
sha256sum -c --ignore-missing SHA256SUMS
sudo apt install ./touchbridge-ubuntu-amd64.deb
```

Launch TouchBridge. Open Settings, choose the Wi-Fi adapter and save. Select
Start server. The GUI asks Ubuntu to grant just your user permission to open
/dev/uinput for four seconds. It waits for ACL restoration before listening.
This is a shorter window than the manual movement test. Select Stop server
to close the device. Closing the window can keep it running in the tray.
Disable Open at login before removing the app or use scripts/uninstall_linux.sh.
To remove the package directly, use `sudo apt remove touchbridge`. Remove
~/.config/touchbridge only if you intend to forget all phones and the identity.

## Android development build

Use a local test APK only on a phone you control. Production release signing is
separate. Compare the SHA-256 of the downloaded file with the build checksum
from a trusted source. A hash from an untrusted mirror alone proves nothing.
On Android, open the verified file. If prompted, allow Install unknown apps
for that specific browser or file manager. Install TouchBridge, then turn that
permission off again. Keep Android's security checks enabled.

Join the same Wi-Fi. Tap Scan QR code and allow camera access while scanning.
Alternatively choose Enter IP address and use the receiver's Manual button.
Copy both lines of the certificate fingerprint as one string. Enter the token
and approve on the computer. Tap the small settings icon to disconnect.
