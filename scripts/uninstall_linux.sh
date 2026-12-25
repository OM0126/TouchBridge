#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then echo "Run as the installing desktop user"; exit 1; fi
sudo apt remove touchbridge
file="$HOME/.config/autostart/touchbridge.desktop"
if [[ -f "$file" ]] && grep -qx 'Exec=/usr/bin/touchbridge' "$file"; then
    unlink "$file"
fi
echo "Private settings and trust data remain in ~/.config/touchbridge"
