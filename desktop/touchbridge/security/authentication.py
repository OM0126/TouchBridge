import hashlib
import json
import secrets
from pathlib import Path

from .certificates import private_write


class TrustStore:
    """Persist only hashes of random 256-bit credentials."""

    def __init__(self, directory: Path) -> None:
        self.path = directory / "trusted.json"
        self.devices: dict[str, str] = (
            json.loads(self.path.read_bytes()) if self.path.exists() else {}
        )

    def _save(self, devices: dict[str, str]) -> None:
        private_write(self.path, json.dumps(devices).encode())
        self.devices = devices

    @staticmethod
    def key(credential: str) -> str:
        return hashlib.sha256(credential.encode("ascii")).hexdigest()

    def add(self, name: str) -> str:
        credential = secrets.token_hex(32)
        self._save({**self.devices, self.key(credential): name})
        return credential

    def revoke(self, key: str) -> None:
        self._save({k: v for k, v in self.devices.items() if k != key})

    def identify(self, credential: str) -> str | None:
        return self.devices.get(self.key(credential))
