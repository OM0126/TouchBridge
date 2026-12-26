#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(dpkg --print-architecture) == amd64 ]] || { echo "Build on Ubuntu amd64"; exit 1; }
version=${TB_VERSION:-0.6.0~dev1}
dpkg --validate-version "$version"
mkdir -p dist
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
app="$stage/usr/lib/touchbridge"
mkdir -p "$app" "$stage/DEBIAN"
.venv/bin/python desktop/packaging/vendor.py "$app"
install -Dm755 desktop/packaging/launcher "$stage/usr/bin/touchbridge"
install -Dm644 desktop/packaging/touchbridge.desktop "$stage/usr/share/applications/touchbridge.desktop"
install -Dm644 desktop/touchbridge/gui/icon.svg "$stage/usr/share/icons/hicolor/scalable/apps/touchbridge.svg"
install -Dm644 LICENSE "$stage/usr/share/doc/touchbridge/copyright"
install -Dm644 docs/installation.md "$stage/usr/share/doc/touchbridge/installation.md"
cat > "$stage/DEBIAN/control" <<CONTROL
Package: touchbridge
Version: $version
Architecture: amd64
Maintainer: Om Yengantiwar <OM0126@users.noreply.github.com>
Section: utils
Priority: optional
Depends: python3.12, uxplay, avahi-daemon, usbmuxd, ipheth-utils, gstreamer1.0-libav, gstreamer1.0-plugins-bad, gstreamer1.0-plugins-good, gstreamer1.0-x, libportaudio2, bluez, acl, pkexec, libgl1, libegl1, libdbus-1-3, libglib2.0-0t64, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libxcb-randr0, libxcb-render-util0, libxcb-image0, libxcb-sync1, libxcb-xfixes0, libx11-xcb1, libfontconfig1, libwayland-client0, libwayland-cursor0, libwayland-egl1
Description: Bluetooth trackpad and screen receiver for Ubuntu
 Control the pointer or mirror the screen from Android and iPhone.
CONTROL
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 -I -B -c 'import sys; sys.path.insert(0,sys.argv[1]); from touchbridge.network.bluetooth import Bluetooth; from touchbridge.main import main; sys.argv=["touchbridge","--smoke-test"]; main()' "$app"
dpkg-deb --root-owner-group -Zxz -z3 --threads-max=2 --build "$stage" dist/touchbridge-ubuntu-amd64.deb
dpkg-deb --info dist/touchbridge-ubuntu-amd64.deb
(cd dist && sha256sum touchbridge-ubuntu-amd64.deb > touchbridge-ubuntu-amd64.deb.sha256)
