"""Short-lived browser trackpad for trusted LANs. Never accept plaintext input."""

import asyncio
import secrets
from pathlib import Path

from nacl.exceptions import CryptoError
from nacl.secret import SecretBox
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from .protocol import MAX_SIZE, Refused
from .screen import local
from .stream import exchange

PAD = Path(__file__).with_name("pad")
FILES = {"/": "index.html", "/pad.js": "pad.js", "/nacl.js": "nacl-fast.min.js"}


class EncryptedStream:
    """SecretBox records with a fresh per-socket prefix and disjoint ordered nonces."""

    def __init__(self, socket, key):
        self.socket = socket
        self.box = SecretBox(key)
        self.prefix = secrets.token_bytes(16)
        self.sent = self.received = 0

    def write(self, data):
        nonce = self.prefix + self.sent.to_bytes(8, "big")
        self.sent += 2
        self.outgoing = self.box.encrypt(data, nonce).ciphertext

    async def drain(self):
        await self.socket.send(self.outgoing)

    async def readline(self):
        data = await self.socket.recv()
        if not isinstance(data, bytes):
            raise Refused()
        nonce = self.prefix + (self.received + 1).to_bytes(8, "big")
        self.received += 2
        return self.box.decrypt(data, nonce)


class BrowserPad:
    def __init__(self, window):
        self.window = window
        self.server = self.task = self.key = None
        self.until = 0.0

    async def start(self, host, port=39635):
        self.server = await serve(
            self.accept,
            host,
            port,
            process_request=self.page,
            max_size=MAX_SIZE + 16,
            max_queue=8,
            compression=None,
            open_timeout=4,
            close_timeout=1,
            server_header=None,
            ping_interval=None,
        )
        self.authority = f"{host}:{self.server.sockets[0].getsockname()[1]}"
        self.origin = "http://" + self.authority

    def invite(self):
        self.key = secrets.token_bytes(SecretBox.KEY_SIZE)
        self.until = asyncio.get_running_loop().time() + 120
        return f"{self.origin}/#{self.key.hex()}"

    def available(self):
        return (
            self.key is not None
            and asyncio.get_running_loop().time() < self.until
            and not self.task
            and not self.window.busy()
            and not (self.window.screen and self.window.screen.task)
        )

    def page(self, conn, request):
        if (
            not local(conn.remote_address[0])
            or request.headers.get_all("Host") != [self.authority]
            or not self.available()
        ):
            return conn.respond(403, "Choose Mouse on the computer and scan a fresh code.")
        if request.path == "/input" and request.headers.get_all("Origin") == [self.origin]:
            return None
        if request.path not in FILES:
            return conn.respond(404, "Not found")
        response = conn.respond(200, (PAD / FILES[request.path]).read_text(encoding="utf-8"))
        headers = response.headers
        del headers["Content-Type"]
        mime = "text/html" if request.path == "/" else "text/javascript"
        headers["Content-Type"] = mime + "; charset=utf-8"
        headers["Cache-Control"] = "no-store"
        headers["Referrer-Policy"] = "no-referrer"
        headers["X-Content-Type-Options"] = "nosniff"
        headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; "
            f"connect-src ws://{self.authority}; frame-ancestors 'none'; base-uri 'none'"
        )
        return response

    async def accept(self, socket):
        if not self.available():
            return
        key = self.key
        stream = EncryptedStream(socket, key)
        try:
            await socket.send(stream.prefix)
            if await asyncio.wait_for(stream.readline(), 4) != b"TouchBridge/1":
                return
            if self.key is not key or not self.available():
                return
            self.task = asyncio.current_task()
            self.key = None
            code = f"{secrets.randbelow(1000000):06d}"
            stream.write(code.encode())
            await stream.drain()
            decision = asyncio.create_task(self.window.approve_mouse(code))
            closed = asyncio.create_task(socket.wait_closed())
            try:
                done, _ = await asyncio.wait(
                    [decision, closed], return_when=asyncio.FIRST_COMPLETED
                )
                if closed in done or not decision.result():
                    return
            finally:
                decision.cancel()
                closed.cancel()
                await asyncio.gather(decision, closed, return_exceptions=True)
            controller = await self.window.local_input()
            if controller is not None:
                await exchange(stream, stream, controller)
        except (Refused, CryptoError, ConnectionClosed, OSError, ValueError, TimeoutError):
            pass
        finally:
            if self.task is asyncio.current_task():
                self.task = None
                self.window.ended()

    def drop(self):
        if self.task:
            self.task.cancel()

    def stop_listening(self):
        self.key = None
        if self.server:
            self.server.close(close_connections=False)

    async def close(self):
        self.stop_listening()
        self.drop()
        if self.server:
            await self.server.wait_closed()
