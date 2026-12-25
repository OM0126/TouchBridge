#!/usr/bin/env bash
# Only the temporary ACL operation needs administrative access.
set -euo pipefail
cd "$(dirname "$0")/.."
run_mouse() {
    PYTHONPATH=desktop .venv/bin/python -m touchbridge.mouse_test "$@"
}
if [[ "$*" != "--real" || -w /dev/uinput || ! -c /dev/uinput ]]; then
    run_mouse "$@"
    exit
fi
if (( EUID == 0 )); then exit 1; fi
# Leave custom permissions alone. Only grant this UID temporary read/write access.
if [[ $(getfacl -cp /dev/uinput) != $'user::rw-\ngroup::---\nother::---' ]]; then
    echo 'Custom uinput ACL detected. Ask the device administrator for read/write access.' >&2
    exit 1
fi
echo "Requesting 10 seconds of read/write access to /dev/uinput for UID $UID."
# The independent timer revokes even if Python exits unexpectedly.
pkexec /bin/sh -ec '
    case "$1" in ""|*[!0-9]*) exit 1;; esac
    trap '\''/usr/bin/setfacl -x "u:$1,m" /dev/uinput'\'' EXIT
    /usr/bin/setfacl -m "u:$1:rw-" /dev/uinput
    /usr/bin/sleep 10
' sh "$UID" &
grant=$!
for ((i=0; i<600; i++)); do
    if [[ -w /dev/uinput ]]; then break; fi
    kill -0 "$grant" 2>/dev/null || break
    sleep 0.1
done
status=0
run_mouse --real || status=$?
wait "$grant" || status=1
if [[ -w /dev/uinput ]]; then echo "Check ACL on /dev/uinput immediately." >&2; exit 1; fi
exit "$status"
