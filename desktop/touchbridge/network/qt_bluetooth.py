"""Qt Classic Bluetooth receiver for Windows and macOS."""

import asyncio
from contextlib import suppress

from PySide6.QtBluetooth import (
    QBluetooth,
    QBluetoothLocalDevice,
    QBluetoothServer,
    QBluetoothServiceInfo,
    QBluetoothUuid,
)
from PySide6.QtCore import QUuid

from .protocol import MAX_SIZE, Refused
from .stream import UUID, exchange


class SocketStream:
    """Adapt one Qt socket to the same reader/writer contract as BlueZ."""

    def __init__(self, socket):
        self.socket = socket
        self.incoming = asyncio.Queue(maxsize=8)
        self.partial = bytearray()
        self.ended = False
        socket.disconnected.connect(self.finish)
        socket.readyRead.connect(self.read)
        self.read()

    def finish(self):
        if not self.ended:
            self.ended = True
            while not self.incoming.empty():
                self.incoming.get_nowait()
            self.incoming.put_nowait(b"")

    def read(self):
        while not self.ended and self.socket.bytesAvailable():
            chunk = bytes(self.socket.read(MAX_SIZE + 1))
            if not chunk:
                return
            self.partial.extend(chunk)
            while b"\n" in self.partial:
                line, _, self.partial = self.partial.partition(b"\n")
                if len(line) > MAX_SIZE or self.incoming.full():
                    self.finish()
                    return
                self.incoming.put_nowait(bytes(line) + b"\n")
            if len(self.partial) > MAX_SIZE:
                self.finish()

    async def readline(self):
        return await self.incoming.get()

    def write(self, data):
        if (
            self.ended
            or self.socket.bytesToWrite() > MAX_SIZE
            or self.socket.write(data) != len(data)
        ):
            raise ConnectionError("Bluetooth link lost")

    async def drain(self):
        await asyncio.sleep(0)


class QtBluetooth:
    def __init__(self, connected, ended):
        self.connected, self.ended = connected, ended
        self.local = QBluetoothLocalDevice()
        self.server = QBluetoothServer(QBluetoothServiceInfo.Protocol.RfcommProtocol)
        self.service = None
        self.task = None
        self.closing = False

    async def start(self):
        if (
            not self.local.isValid()
            or self.local.hostMode() == QBluetoothLocalDevice.HostMode.HostPoweredOff
        ):
            raise OSError("Bluetooth off")
        self.server.newConnection.connect(self.accept)
        self.server.setMaxPendingConnections(1)
        self.server.setSecurityFlags(
            QBluetooth.Security.Authentication | QBluetooth.Security.Encryption
        )
        self.service = self.server.listen(QBluetoothUuid(QUuid(UUID)), "TouchBridge")
        if not self.service.isRegistered():
            raise OSError("Bluetooth service unavailable")
        return self.local.name()

    def accept(self):
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            if not sock:
                return
            remote = sock.peerAddress()
            # Qt security flags alone aren't enforced on macOS and Windows.
            if (
                self.closing
                or self.task
                or remote.isNull()
                or self.local.pairingStatus(remote) == QBluetoothLocalDevice.Pairing.Unpaired
            ):
                sock.abort()
                sock.deleteLater()
                continue
            self.task = asyncio.create_task(self.serve(sock))
            self.task.add_done_callback(self.finished)

    async def serve(self, sock):
        try:
            stream = SocketStream(sock)
            controller = await self.connected(
                sock.peerName() or "Phone", sock.peerAddress().toString()
            )
            if controller is not None and not stream.ended:
                await exchange(stream, stream, controller)
        finally:
            sock.abort()
            sock.deleteLater()

    def finished(self, task):
        self.task = None
        try:
            if not task.cancelled():
                with suppress(Refused, ValueError, OSError, EOFError):
                    task.result()
        finally:
            if not self.closing:
                self.ended()

    def drop(self):
        if self.task:
            self.task.cancel()

    async def close(self):
        self.closing = True
        if self.service and self.service.isRegistered():
            self.service.unregisterService()
        self.server.close()
        self.drop()
        if self.task:
            await asyncio.gather(self.task, return_exceptions=True)
