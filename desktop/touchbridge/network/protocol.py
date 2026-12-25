"""Strict client-to-server decoder for shared/protocol/v1.md."""

import json
import re

from ..controllers.base_controller import checked_axis

MAX_SIZE = 2048
INPUTS = {
    "move": {"dx", "dy"},
    "scroll": {"dx", "dy"},
    "click": {"button"},
    "button_down": {"button"},
    "button_up": {"button"},
    "zoom": {"amount"},
    "workspace": {"direction"},
}
CONTROL = {
    "auth": {"credential"},
    "pair": {"name", "token"},
    "disconnect": set(),
    "heartbeat": {"nonce"},
}


class Refused(Exception):
    def __init__(self, code: str = "invalid") -> None:
        self.code = code
        super().__init__(code)


def frame(kind: str, **fields: object) -> str:
    return json.dumps(
        {"version": 1, "type": kind, **fields}, separators=(",", ":"), allow_nan=False
    )


def unique(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise Refused()
    return result


def decode(data: str | bytes) -> dict:
    if not isinstance(data, str) or len(data.encode()) > MAX_SIZE:
        raise Refused()
    try:
        msg = json.loads(data, object_pairs_hook=unique)
        if type(msg) is not dict or type(msg["version"]) is not int or msg["version"] != 1:
            raise Refused()
        kind = msg["type"]
        keys = {"version", "type"}
        if kind in INPUTS:
            keys |= INPUTS[kind] | {"sequence", "nonce"}
            if type(msg["sequence"]) is not int or not 0 < msg["sequence"] < 2**53:
                raise Refused()
        else:
            keys |= CONTROL[kind]
        if set(msg) != keys:
            raise Refused()
        for field in ("dx", "dy", "amount"):
            if field in msg:
                checked_axis(msg[field])
        for field in ("nonce", "token", "credential"):
            if field in msg and not re.fullmatch(
                r"[0-9a-f]{64}" if field == "credential" else r"[0-9a-f]{32}", msg[field]
            ):
                raise Refused()
        if "name" in msg and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()'-]{0,47}", msg["name"]):
            raise Refused()
        if "button" in msg and msg["button"] not in (
            ("left", "right") if kind == "click" else ("left",)
        ):
            raise Refused()
        if "direction" in msg and msg["direction"] not in ("up", "down", "left", "right"):
            raise Refused()
        return msg
    except (KeyError, TypeError, ValueError, RecursionError):
        raise Refused() from None
