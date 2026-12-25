#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if (( EUID == 0 )); then echo 'Run as a regular user.' >&2; exit 1; fi
/usr/bin/python3.12 -m venv .venv
.venv/bin/python -m pip install -e 'desktop[dev,gui]'
.venv/bin/python -m pip check
.venv/bin/python -m pytest desktop
