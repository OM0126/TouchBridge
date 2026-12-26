"""Local-only discovery and a dedicated, view-only TLS stream."""

import asyncio
import hashlib
import ipaddress
import json
import re
import secrets
import socket
import ssl
import struct
import tempfile
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from .protocol import Refused
from .stream import exchange

PORT = 39634
NETWORKS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16")
)
VIDEO_LIMIT = 3 * 1024 * 1024
LIMITS = {b"K": VIDEO_LIMIT, b"V": VIDEO_LIMIT, b"A": 1920, b"P": 0}


def local(ip: str) -> bool:
    return any(ipaddress.ip_address(ip) in subnet for subnet in NETWORKS)


def identity() -> tuple[ssl.SSLContext, bytes]:
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "TouchBridge")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .issuer_name(name)
        .subject_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "identity.pem"
        path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
            + cert.public_bytes(serialization.Encoding.PEM)
        )
        ctx.load_cert_chain(path)
    return ctx, cert.fingerprint(hashes.SHA256())


def match_code(pin: bytes, phone: bytes, pc: bytes) -> str:
    digest = hashlib.sha256(pin + phone + pc).digest()
    return f"{int.from_bytes(digest[:3], 'big') % 1000000:06d}"


async def play(reader, writer, display):
    synced = False
    while True:
        async with asyncio.timeout(8 if synced else 100):
            kind, size = struct.unpack(">cI", await reader.readexactly(5))
            if (
                size > LIMITS.get(kind, -1)
                or (kind != b"P" and not size)
                or (kind == b"A" and size % 2)
            ):
                raise ValueError("Invalid media packet")
            data = await reader.readexactly(size)
        if kind == b"A":
            display.audio(data)
            continue
        if kind == b"P":
            writer.write(b"P")
        else:
            if not synced and kind != b"K":
                raise ValueError("Missing keyframe")
            synced = True
            await display.video(data)
            writer.write(b"V")
        await asyncio.wait_for(writer.drain(), 2)


class ScreenReceiver(asyncio.DatagramProtocol):
    def __init__(self, window):
        self.window = window
        self.task = self.server = self.transport = None
        self.name = socket.gethostname()[:64] or "TouchBridge"
        self.pin = b""
        self.next_offer = 0.0
        self.closed = False
        self.sharing = False
        self.mouse_until = 0.0

    async def start(self, host="0.0.0.0", port=PORT):
        context, self.pin = await asyncio.to_thread(identity)
        self.server = await asyncio.start_server(
            self.receive, host, port, ssl=context, ssl_handshake_timeout=5, backlog=4, limit=65536
        )
        try:
            self.transport, _ = await asyncio.get_running_loop().create_datagram_endpoint(
                lambda: self, local_addr=(host, self.server.sockets[0].getsockname()[1])
            )
        except BaseException:
            self.server.close()
            raise

    def datagram_received(self, data, addr):
        if (
            self.closed
            or not self.sharing
            or not local(addr[0])
            or not re.fullmatch(rb"TB03 [a-f0-9]{8}", data)
        ):
            return
        answer = {"name": self.name, "reply": data[5:].decode(), "pin": self.pin.hex(), "hd": True}
        self.transport.sendto(json.dumps(answer, ensure_ascii=False).encode(), addr)

    async def receive(self, reader, writer):
        try:
            now = asyncio.get_running_loop().time()
            if (
                self.closed
                or self.task
                or now < self.next_offer
                or not local(writer.get_extra_info("peername")[0])
            ):
                return
            hello = await asyncio.wait_for(reader.readexactly(20), 4)
            mouse = hello[:4] == b"TBM4"
            if not mouse and not self.sharing:
                return
            if mouse and asyncio.get_running_loop().time() >= self.mouse_until:
                return
            if (
                self.closed
                or self.task
                or hello[:4] not in (b"TB03", b"TBM4")
                or self.window.busy()
            ):
                return
            self.task = asyncio.current_task()
            self.next_offer = now + 2
            challenge = secrets.token_bytes(16)
            writer.write(challenge)
            await writer.drain()
            code = match_code(self.pin, hello[4:], challenge)
            if mouse:
                self.mouse_until = 0.0
            approval = asyncio.create_task(
                self.window.approve_mouse(code) if mouse else self.window.approve_screen(code)
            )
            # Withdraw a pending prompt if the phone cancels before approval.
            lost = asyncio.create_task(reader.read(1))
            try:
                done, _ = await asyncio.wait([approval, lost], return_when=asyncio.FIRST_COMPLETED)
                if lost in done or not approval.result():
                    return
            finally:
                for task in (lost, approval):
                    task.cancel()
                await asyncio.gather(lost, approval, return_exceptions=True)
            if mouse:
                controller = await self.window.local_input()
                if controller is not None:
                    await exchange(reader, writer, controller)
                return
            viewer = self.window.viewer()
            writer.write(b"Y")
            await writer.drain()
            await play(reader, writer, viewer)
        except (ValueError, OSError, EOFError, TimeoutError, Refused):
            pass
        finally:
            writer.close()
            if self.task is asyncio.current_task():
                self.task = None
                self.window.screen_ended()
            with suppress(OSError, TimeoutError):
                await asyncio.wait_for(writer.wait_closed(), 1)

    def drop(self):
        if self.task:
            self.task.cancel()

    async def close(self):
        self.closed = True
        if self.transport:
            self.transport.close()
        if self.server:
            self.server.close()
        self.drop()
        if self.task:
            await asyncio.gather(self.task, return_exceptions=True)
