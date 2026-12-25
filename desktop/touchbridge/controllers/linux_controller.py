import os
from pathlib import Path

from evdev import UInput
from evdev import ecodes as e
from evdev.uinput import UInputError

from .base_controller import Button, InputController

BUTTONS = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT}
WHEELS = (e.REL_HWHEEL, e.REL_WHEEL)


# These are the only local shortcuts the gesture recognizer can trigger.
SHORTCUTS = {
    "in": (e.KEY_LEFTCTRL, e.KEY_EQUAL),
    "out": (e.KEY_LEFTCTRL, e.KEY_MINUS),
    "left": (e.KEY_LEFTMETA, e.KEY_PAGEUP),
    "right": (e.KEY_LEFTMETA, e.KEY_PAGEDOWN),
    "up": (e.KEY_LEFTMETA,),
    "down": (e.KEY_LEFTMETA, e.KEY_D),
}


class _ShortcutDevice(UInput):
    # Write only. Do not probe /dev/input/event* or wait for read permission.
    def _find_device(self, fd: int) -> None:
        return None


class LinuxController(InputController):
    def __init__(
        self, sensitivity: float = 1.0, *, high_resolution: bool = True, gestures: bool = False
    ) -> None:
        super().__init__(sensitivity)
        self._shortcuts = None
        self._wheel_rest = [0, 0]
        self._fine = ()
        if high_resolution and all(
            hasattr(e, code) for code in ("REL_HWHEEL_HI_RES", "REL_WHEEL_HI_RES")
        ):
            self._fine = (e.REL_HWHEEL_HI_RES, e.REL_WHEEL_HI_RES)
        if os.geteuid() == 0:
            raise PermissionError("Run TouchBridge as your desktop user, never as root.")
        if not Path("/dev/uinput").is_char_device():
            raise FileNotFoundError(
                "Missing /dev/uinput. Check host access and sudo modprobe uinput."
            )
        if not os.access("/dev/uinput", os.R_OK | os.W_OK):
            raise PermissionError(
                "Need read/write access to /dev/uinput. See docs/installation.md."
            )
        try:
            self._device = UInput(
                {
                    e.EV_KEY: list(BUTTONS.values()),
                    e.EV_REL: [e.REL_X, e.REL_Y, *WHEELS, *self._fine],
                },
                name="TouchBridge Mouse",
                phys="touchbridge/input0",
            )
            if gestures:
                try:
                    self._shortcuts = _ShortcutDevice(
                        {e.EV_KEY: sorted({k for keys in SHORTCUTS.values() for k in keys})},
                        name="TouchBridge Gestures",
                        phys="touchbridge/input1",
                    )
                except BaseException:
                    self._device.close()
                    raise
        except (OSError, UInputError) as exc:
            raise OSError(f"Could not create virtual mouse via /dev/uinput: {exc}") from exc

    def _move(self, dx: int, dy: int) -> None:
        if dx:
            self._device.write(e.EV_REL, e.REL_X, dx)
        if dy:
            self._device.write(e.EV_REL, e.REL_Y, dy)
        self._device.syn()

    def _button(self, button: Button, down: bool) -> None:
        self._device.write(e.EV_KEY, BUTTONS[button], int(down))
        self._device.syn()

    def _scroll(self, dx: int, dy: int) -> None:
        emitted = False
        for i, value in enumerate((dx, dy)):
            if self._fine and value:
                self._device.write(e.EV_REL, self._fine[i], value)
                emitted = True
            total = self._wheel_rest[i] + value
            ticks = int(total / 120)
            self._wheel_rest[i] = total - ticks * 120
            if ticks:
                self._device.write(e.EV_REL, WHEELS[i], ticks)
                emitted = True
        if emitted:
            self._device.syn()

    def release_all(self) -> None:
        self._wheel_rest = [0, 0]
        super().release_all()

    def _shortcut(self, action: str) -> None:
        self._check_open()
        if not self._shortcuts:
            return
        keys = SHORTCUTS[action]
        try:
            for key in keys:
                self._shortcuts.write(e.EV_KEY, key, 1)
                self._shortcuts.syn()
        finally:
            for key in reversed(keys):
                self._shortcuts.write(e.EV_KEY, key, 0)
                self._shortcuts.syn()

    def zoom(self, amount: float) -> None:
        self._shortcut("in" if amount > 0 else "out")

    def switch_workspace(self, direction: str) -> None:
        self._shortcut(direction)

    def _close(self) -> None:
        try:
            if self._shortcuts:
                self._shortcuts.close()
        finally:
            self._device.close()
