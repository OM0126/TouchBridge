#!/usr/bin/env bash
set -euo pipefail
# UxPlay with built-in mDNS discovery, so no Bonjour service is installed.
revision=026f9ba0a59d41002958e32f594c50d4be12c687
dest=dist/TouchBridge/AirPlay
mkdir -p "$dest"
git init -q uxplay-src
git -C uxplay-src fetch --depth=1 https://github.com/FDH2/UxPlay.git "$revision"
git -C uxplay-src checkout -q --detach FETCH_HEAD
test "$(git -C uxplay-src rev-parse HEAD)" = "$revision"
git -C uxplay-src archive --format=zip HEAD > "$dest/UxPlay-source.zip"
cp uxplay-src/LICENSE "$dest/UxPlay-LICENSE"
cp desktop/packaging/windows_airplay.{py,sh} "$dest/"
pacman -Q > "$dest/MSYS2-versions.txt"
printf '%s\n' 'UxPlay https://github.com/FDH2/UxPlay' "$revision" \
  'MSYS2 source packages https://repo.msys2.org/mingw/sources/' \
  'Build recipes https://github.com/msys2/MINGW-packages' > "$dest/SOURCES.txt"
cmake -S uxplay-src -B build-ux -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=Release -DNO_X11_DEPS=ON
cmake --build build-ux --parallel 3
cp build-ux/uxplay.exe "$dest/"
echo "UCRT_PATH=$(cygpath -w /ucrt64)" >> "$GITHUB_ENV"
