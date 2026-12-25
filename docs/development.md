# Working on TouchBridge

Use the TouchBridge directory as your VS Code workspace and select
.venv/bin/python. On this host the shell selects Conda Python 3.14.6 by default.
The environment was created with /usr/bin/python3.12 (3.12.3). The inspected
system was Ubuntu 24.04.5 LTS, GNOME Wayland, x86-64, kernel 7.0.0-44-generic,
Git 2.43 and OpenJDK 21.0.13.1. The project is an independent repository
because the parent Git root was the user's home directory.

## Local tools

The original PATH lacked Flutter, Dart and the Android SDK. The development
checkout uses a private .tooling directory with Flutter 3.50.4, Dart 3.14.4,
Android platforms 35 and 36, build tools 36.0.0 and NDK 28.2.13676358. For a new checkout
install Flutter stable and the Android SDK normally. Use the same SDK versions
as CI. The setup script installs desktop packages only.

```sh
export PATH="$PWD/.tooling/flutter/bin:$PATH"
export ANDROID_HOME="$PWD/.tooling/android-sdk"
export ANDROID_USER_HOME="$PWD/.tooling/android-home"
export GRADLE_USER_HOME="$PWD/.tooling/gradle"
.venv/bin/python -m pytest desktop -q
.venv/bin/ruff check desktop scripts
.venv/bin/ruff format --check desktop scripts
(cd mobile && flutter pub get && flutter analyze && flutter test)
PYTHONPATH=desktop .venv/bin/python scripts/test_interop.py
./scripts/build_linux.sh
./scripts/build_android.sh debug
```

Use those exports only when .tooling is installed here. Tests need loopback
sockets. No test requires hardware permissions. An offscreen Qt window lets CI
check the server controls without a physical display. Gradle serializes work
per project. Let one build finish before starting the next.

## How to trace a drag

Start at TrackpadScreen's Listener in mobile/lib/screens. Each pointer carries
an ID, position and timestamp. GestureEngine waits for movement before deciding
between a tap and a drag. Bridge holds a single coalesced motion and flushes it
before a button transition. Receiver authenticates once per TLS connection.
Session validates every event. InputController tracks the pressed button and
LinuxController writes its press and release as separate kernel reports. To
observe this sequence safely inspect the event assertions in scripts/test_interop.py.

## Packaging and release

The Debian builder stages the installed runtime dependency closure from wheel
manifests, application sources and the launcher. System Python 3.12 runs in
isolated mode with this private library directory. Rebuild after editing
desktop code. Run apt simulation with
`apt-get -s install ./dist/touchbridge-ubuntu-amd64.deb`.

The debug APK is for development. For a private signed build set TB_KEYSTORE
to an absolute path outside the repository, TB_STORE_PASSWORD, TB_KEY_ALIAS
and TB_KEY_PASSWORD in a secure environment, then use scripts/build_android.sh
release. Never paste credentials into source, issues, shell history or logs.

GitHub Actions files are prepared locally. Before a release, review dependency
licenses, pin actions to reviewed revisions, protect tags and add required
reviewers to release-signing and public-release. Put the three signing values
and TB_KEYSTORE_BASE64 in release-signing environment secrets. Align the tag,
pubspec version, increasing Android build number and desktop package version.
A vX.Y.Z tag runs both test suites and packages installers. Publication additionally
requires the TOUCHBRIDGE_PUBLISH repository variable set to approved and the
public-release environment review. Keep it unset until the owner approves a
release. The preview-0.1.0 tag is for a manually uploaded test build and does
not trigger the production signing workflow.
