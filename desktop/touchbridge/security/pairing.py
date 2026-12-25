import secrets
import time


class Pairing:
    def __init__(self) -> None:
        self._token = ""
        self._deadline = 0.0

    def issue(self, host: str, port: int, fingerprint: str) -> dict:
        self._token = secrets.token_hex(16)
        self._deadline = time.monotonic() + 120
        return {
            "version": 1,
            "host": host,
            "port": port,
            "fingerprint": fingerprint,
            "token": self._token,
        }

    def consume(self, token: str) -> bool:
        if not self._token or time.monotonic() >= self._deadline:
            return False
        if not secrets.compare_digest(self._token, token):
            return False
        self._token = ""
        return True

    def cancel(self) -> None:
        self._token = ""
