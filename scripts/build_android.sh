#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x .tooling/flutter/bin/flutter ]]; then
    export PATH="$PWD/.tooling/flutter/bin:$PATH"
fi
if [[ -d .tooling/android-sdk ]]; then
    export ANDROID_HOME="$PWD/.tooling/android-sdk"
    export ANDROID_USER_HOME="$PWD/.tooling/android-home"
    export GRADLE_USER_HOME="$PWD/.tooling/gradle"
fi
export FLUTTER_SUPPRESS_ANALYTICS=true
mode=${1:-debug}
case "$mode" in
    debug) ;;
    release)
        : "${TB_KEYSTORE:?Set TB_KEYSTORE to the absolute path of the release keystore}"
        : "${TB_KEY_ALIAS:?}" "${TB_KEY_PASSWORD:?}" "${TB_STORE_PASSWORD:?}"
        [[ -f "$TB_KEYSTORE" && "$TB_KEYSTORE" == /* ]]
        ;;
    *) echo "Use debug or release."; exit 1 ;;
esac
mkdir -p dist
cd mobile
flutter pub get
flutter analyze --no-pub
flutter test --no-pub
flutter build apk --no-pub "--$mode"
file="touchbridge-android-$mode.apk"
cp "build/app/outputs/flutter-apk/app-$mode.apk" "../dist/$file"
cd ../dist
sha256sum "$file" > "$file.sha256"
