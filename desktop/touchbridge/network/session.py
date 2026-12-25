import secrets
import time
from collections import deque

from ..controllers.base_controller import InputController
from .protocol import INPUTS, Refused


class Window:
    def __init__(self, limit: int, seconds: float) -> None:
        self.seconds = seconds
        self.times: deque[float] = deque(maxlen=limit)

    def take(self) -> None:
        now = time.monotonic()
        if len(self.times) == self.times.maxlen and now - self.times[0] < self.seconds:
            raise Refused("rate")
        self.times.append(now)


class Session:
    def __init__(self, controller: InputController) -> None:
        self.controller = controller
        self.sequence = 0
        self.dragging = False
        self.limit = Window(240, 1)
        self.gestures = Window(14, 1)
        self.start = self.last_echo = time.monotonic()
        self.nonces: dict[str, float] = {}
        self.last_echoed_probe = -1.0
        self.rtt_ms: float | None = None

    def probe(self) -> str:
        now = time.monotonic()
        self.nonces = {k: t for k, t in self.nonces.items() if now - t < 1.5}
        nonce = secrets.token_hex(16)
        self.nonces[nonce] = now
        return nonce

    def check(self) -> None:
        now = time.monotonic()
        if now - self.start >= 8 * 3600 or now - self.last_echo >= 1.5:
            raise Refused("expired")

    def receive(self, msg: dict) -> None:
        self.limit.take()
        self.check()
        kind = msg["type"]
        now = time.monotonic()
        sent = self.nonces.get(msg.get("nonce"))
        if sent is None or now - sent >= 1.5:
            raise Refused("expired")
        if kind == "heartbeat":
            if sent <= self.last_echoed_probe:
                raise Refused()
            self.last_echoed_probe = sent
            self.last_echo = now
            self.rtt_ms = 1000 * (now - sent)
            return
        if kind not in INPUTS or msg["sequence"] != self.sequence + 1:
            raise Refused()
        self.sequence += 1
        if kind == "move":
            self.controller.move(msg["dx"], msg["dy"])
        elif kind == "scroll" and not self.dragging:
            self.controller.scroll(msg["dx"], msg["dy"])
        elif kind == "click" and not self.dragging:
            if msg["button"] == "left":
                self.controller.left_click()
            else:
                self.controller.right_click()
        elif kind == "button_down" and not self.dragging:
            self.dragging = True
            self.controller.press_left()
        elif kind == "button_up" and self.dragging:
            self.dragging = False
            self.controller.release_left()
        elif not self.dragging and kind in ("workspace", "zoom"):
            self.gestures.take()
            if kind == "workspace":
                self.controller.switch_workspace(msg["direction"])
            else:
                self.controller.zoom(msg["amount"])
        else:
            raise Refused()
