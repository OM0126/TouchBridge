"""Portable mouse operations. One controller is owned by one event loop."""

import math
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from typing import Literal

Button = Literal["left", "right"]


def checked_axis(value: float, limit: int = 2048) -> float:
    if type(value) not in (float, int) or not -limit <= value <= limit:
        raise ValueError("Invalid relative axis")
    return float(value)


class InputController(AbstractContextManager, ABC):
    def __init__(self, sensitivity: float = 1.0) -> None:
        if not 0.1 <= checked_axis(sensitivity) <= 4:
            raise ValueError("Sensitivity must be in [0.1, 4]")
        self.sensitivity = sensitivity
        self._pressed: set[Button] = set()
        self._rest = [0.0] * 4
        self._closed = False

    def _check_open(self) -> None:
        if self._closed:
            raise RuntimeError("Controller is closed")

    def _whole(self, axis: int, delta: float) -> int:
        # Discard floating-point noise near a whole count (e.g. ten 0.1 moves).
        total = round(self._rest[axis] + delta, 10)
        whole = math.trunc(total)
        self._rest[axis] = total - whole
        return whole

    def move(self, dx: float, dy: float) -> None:
        self._check_open()
        x, y = checked_axis(dx), checked_axis(dy)
        a, b = self._whole(0, x * self.sensitivity), self._whole(1, y * self.sensitivity)
        if a or b:
            self._move(a, b)

    def scroll(self, dx: float, dy: float) -> None:
        self._check_open()
        x, y = checked_axis(dx), checked_axis(dy)
        a, b = self._whole(2, x), self._whole(3, y)
        if a or b:
            self._scroll(a, b)

    def scroll_vertical(self, amount: float) -> None:
        self.scroll(0, amount)

    def scroll_horizontal(self, amount: float) -> None:
        self.scroll(amount, 0)

    def _change(self, button: Button, down: bool) -> None:
        self._check_open()
        if (button in self._pressed) == down:
            return
        # A write can succeed before synchronization fails. Keep tracking it.
        if down:
            self._pressed.add(button)
        self._button(button, down)
        if not down:
            self._pressed.remove(button)

    def press_left(self) -> None:
        self._change("left", True)

    def release_left(self) -> None:
        self._change("left", False)

    def _click(self, button: Button) -> None:
        if self._pressed:
            return
        try:
            self._change(button, True)
        finally:
            self._change(button, False)

    def left_click(self) -> None:
        self._click("left")

    def right_click(self) -> None:
        self._click("right")

    def double_click(self) -> None:
        self.left_click()
        self.left_click()

    def release_all(self) -> None:
        self._rest = [0.0] * 4
        for button in self._pressed.copy():
            self._change(button, False)

    def zoom(self, amount: float) -> None:
        raise NotImplementedError("Mouse-only device has no native pinch gesture")

    def switch_workspace(self, direction: str) -> None:
        raise NotImplementedError("Requires a desktop-specific backend")

    def close(self) -> None:
        if not self._closed:
            try:
                self.release_all()
            finally:
                self._closed = True
                self._close()

    def __exit__(self, *exc: object) -> None:
        self.close()

    @abstractmethod
    def _move(self, dx: int, dy: int) -> None: ...

    @abstractmethod
    def _scroll(self, dx: int, dy: int) -> None: ...

    @abstractmethod
    def _button(self, button: Button, down: bool) -> None: ...

    @abstractmethod
    def _close(self) -> None: ...
