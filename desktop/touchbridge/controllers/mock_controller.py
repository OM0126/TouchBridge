from collections import deque

from .base_controller import Button, InputController


class MockController(InputController):
    def __init__(self, sensitivity: float = 1.0) -> None:
        super().__init__(sensitivity)
        self.events: deque[tuple] = deque(maxlen=4096)

    def _move(self, dx: int, dy: int) -> None:
        self.events.append(("move", dx, dy))

    def _scroll(self, dx: int, dy: int) -> None:
        self.events.append(("scroll", dx, dy))

    def _button(self, button: Button, down: bool) -> None:
        self.events.append(("button", button, down))

    def _close(self) -> None:
        self.events.append(("close",))
