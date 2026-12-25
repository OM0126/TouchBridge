import asyncio
import socket
import time
from collections.abc import Awaitable, Callable
from contextlib import suppress
from pathlib import Path

from websockets.asyncio.server import Server, ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from ..controllers.base_controller import InputController
from ..security.authentication import TrustStore
from ..security.certificates import identity
from ..security.pairing import Pairing
from .protocol import MAX_SIZE, Refused, decode, frame
from .session import Session, Window


class Receiver:
    def __init__(
        self,
        directory: Path,
        controller: InputController,
        approve: Callable[[str], Awaitable[bool]],
    ) -> None:
        self.context, self.fingerprint = identity(directory)
        self.trust = TrustStore(directory)
        self.pairing = Pairing()
        self.controller = controller
        self.approve = approve
        self.auto = True
        self.paused = False
        self.attempts = Window(12, 10)
        self.owner: ServerConnection | None = None
        self.session: Session | None = None
        self.device: str | None = None
        self.key: str | None = None

    async def start(self, host: str, port: int = 8765, *, interface: str | None = None) -> Server:
        options = {
            "ssl": self.context,
            "origins": [None],
            "max_size": MAX_SIZE,
            "max_queue": 8,
            "compression": None,
            "open_timeout": 5,
            "close_timeout": 1,
            "ping_interval": None,
            "server_header": None,
        }
        if interface is None:
            return await serve(self.handle, host, port, **options)
        # Linux may accept traffic for a local address on another interface.
        # Keep VPN listeners on the tunnel, including during route changes.
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            listener.setsockopt(
                socket.SOL_SOCKET, socket.SO_BINDTODEVICE, interface.encode() + b"\0"
            )
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((host, port))
            return await serve(self.handle, sock=listener, **options)
        except BaseException:
            listener.close()
            raise

    async def disconnect(self) -> None:
        if self.owner:
            ws = self.owner
            self.session = None
            self.controller.release_all()
            await ws.close(1000)

    async def revoke(self, key: str) -> None:
        self.trust.revoke(key)
        if key == self.key:
            await self.disconnect()

    async def _login(self, ws: ServerConnection, msg: dict) -> dict:
        if msg["type"] == "pair" and self.pairing.consume(msg["token"]):
            name = msg["name"]
            new = True
        elif msg["type"] == "auth":
            name = self.trust.identify(msg["credential"])
            if not name:
                raise Refused("denied")
            new = False
        else:
            raise Refused("denied")
        if self.owner or self.paused:
            raise Refused("busy")
        self.owner = ws
        if (new or not self.auto) and not await asyncio.wait_for(self.approve(name), 30):
            raise Refused("denied")
        if ws.close_code is not None or self.paused:
            raise Refused("denied")
        if not new and self.trust.identify(msg["credential"]) != name:
            raise Refused("denied")
        credential = self.trust.add(name) if new else msg["credential"]
        self.device = name
        self.key = self.trust.key(credential)
        return {"credential": credential} if new else {}

    async def _run(self, ws: ServerConnection) -> None:
        self.attempts.take()
        if self.owner or self.paused:
            raise Refused("busy")
        await ws.send(frame("hello"))
        msg = decode(await asyncio.wait_for(ws.recv(), 5))
        fields = await self._login(ws, msg)
        session = self.session = Session(self.controller)
        await ws.send(frame("ready", nonce=session.probe(), **fields))
        next_probe = time.monotonic() + 0.5
        while self.session is session:
            session.check()
            if time.monotonic() >= next_probe:
                await asyncio.wait_for(ws.send(frame("heartbeat", nonce=session.probe())), 1)
                next_probe = time.monotonic() + 0.5
            try:
                async with asyncio.timeout(max(0, next_probe - time.monotonic())):
                    data = await ws.recv()
            except TimeoutError:
                continue
            if self.session is not session or self.paused:
                return
            msg = decode(data)
            if msg["type"] == "disconnect":
                return
            session.receive(msg)

    async def handle(self, ws: ServerConnection) -> None:
        error = None
        try:
            await self._run(ws)
        except Refused as exc:
            error = exc.code
        except TimeoutError:
            error = "expired"
        except ConnectionClosed:
            pass
        finally:
            if self.owner is ws:
                self.owner = self.device = self.key = self.session = None
                self.controller.release_all()
        if error:
            with suppress(ConnectionClosed, TimeoutError):
                await asyncio.wait_for(ws.send(frame("error", code=error)), 1)
