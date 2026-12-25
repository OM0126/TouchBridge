"""macOS and Windows. Only predefined trackpad actions reach the local APIs."""

import sys
from contextlib import ExitStack

from .base_controller import Button, InputController


class NativeController(InputController):
    def __init__(self) -> None:
        super().__init__()
        if sys.platform == "darwin":
            from Quartz import CGPreflightPostEventAccess, CGRequestPostEventAccess

            if not CGPreflightPostEventAccess() and not CGRequestPostEventAccess():
                raise PermissionError("Allow TouchBridge under Privacy & Security → Accessibility.")
        from pynput import keyboard, mouse

        self.mouse = mouse.Controller()
        self.buttons = {"left": mouse.Button.left, "right": mouse.Button.right}
        self.keyboard = keyboard.Controller()
        self.keys = keyboard.Key
        self._rest_wheel = [0, 0]

    def _move(self, dx: int, dy: int) -> None:
        self.mouse.move(dx, dy)

    def _button(self, button: Button, down: bool) -> None:
        action = self.mouse.press if down else self.mouse.release
        action(self.buttons[button])

    def _scroll(self, dx: int, dy: int) -> None:
        ticks = []
        for i, value in enumerate((dx, dy)):
            total = self._rest_wheel[i] + value
            ticks.append(int(total / 120))
            self._rest_wheel[i] = total - 120 * ticks[-1]
        if any(ticks):
            self.mouse.scroll(*ticks)

    def _shortcut(self, *keys: object) -> None:
        with ExitStack() as stack:
            for key in keys:
                self.keyboard.press(key)
                stack.callback(self.keyboard.release, key)

    def zoom(self, amount: float) -> None:
        self._shortcut(
            self.keys.cmd if sys.platform == "darwin" else self.keys.ctrl,
            "=" if amount > 0 else "-",
        )

    def switch_workspace(self, direction: str) -> None:
        k = self.keys
        if sys.platform == "darwin":
            self._shortcut(
                k.ctrl, {"left": k.left, "right": k.right, "up": k.up, "down": k.down}[direction]
            )
        else:
            self._shortcut(
                *{
                    "left": (k.cmd, k.ctrl, k.left),
                    "right": (k.cmd, k.ctrl, k.right),
                    "up": (k.cmd, k.tab),
                    "down": (k.cmd, "d"),
                }[direction]
            )

    def release_all(self) -> None:
        self._rest_wheel = [0, 0]
        super().release_all()

    def _close(self) -> None:
        pass
