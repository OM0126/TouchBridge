"""Request a short-lived ACL only when the user starts the local receiver."""

import os
import subprocess
import time
from pathlib import Path

from ..controllers.linux_controller import LinuxController

# Executed by the system shell under polkit. Never interpolate application values.
# Do not replace an administrator's ACL, even on the same device.
_GRANT = """
case "$PKEXEC_UID" in ""|*[!0-9]*) exit 1;; esac
node=/dev/uinput
test -c "$node"
test "$(/usr/bin/getfacl -cp "$node")" = 'user::rw-
group::---
other::---'
trap '/usr/bin/setfacl -x "u:$PKEXEC_UID,m" "$node"' EXIT
/usr/bin/setfacl -m "u:$PKEXEC_UID:rw-" "$node"
/usr/bin/sleep 4
"""


def open_mouse() -> LinuxController:
    node = Path("/dev/uinput")
    if not node.is_char_device() or os.access(node, os.R_OK | os.W_OK):
        return LinuxController(gestures=True)
    with subprocess.Popen(["/usr/bin/pkexec", "/bin/sh", "-ec", _GRANT]) as grant:
        while grant.poll() is None and not os.access(node, os.R_OK | os.W_OK):
            time.sleep(0.05)
        if grant.poll() is not None:
            raise PermissionError("Mouse access declined or custom ACL. See installation guide.")
        device = LinuxController(gestures=True)
        if grant.wait() != 0 or os.access(node, os.R_OK | os.W_OK):
            device.close()
            raise PermissionError("Check /dev/uinput permissions. Could not confirm ACL removal.")
        return device
