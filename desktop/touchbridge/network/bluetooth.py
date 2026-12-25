"""BlueZ owns pairing, service discovery and the encrypted RFCOMM socket."""

import asyncio
import os
import socket
from contextlib import suppress

from dbus_next import BusType, Message, MessageType, Variant
from dbus_next.aio import MessageBus

from .protocol import MAX_SIZE, Refused
from .stream import UUID, exchange

PROFILE = "/io/github/om0126/TouchBridge"
PROPS = "org.freedesktop.DBus.Properties"
ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"


class Bluetooth:
    def __init__(self, connected, ended):
        self.connected = connected
        self.ended = ended
        self.bus = self.task = self.writer = None
        self.adapter = self.peer = self.owner = ""
        self.changed = []
        self.closing = False
        self.visibility_lock = asyncio.Lock()
        self.registered = False

    async def call(self, path, interface, member, signature="", body=None):
        msg = Message(
            destination="org.bluez",
            path=path,
            interface=interface,
            member=member,
            signature=signature,
            body=body or [],
        )
        reply = await asyncio.wait_for(self.bus.call(msg), 5)
        if reply.message_type != MessageType.METHOD_RETURN:
            raise OSError(reply.error_name)
        return reply

    async def properties(self, path, interface):
        reply = await self.call(path, PROPS, "GetAll", "s", [interface])
        return {key: value.value for key, value in reply.body[0].items()}

    async def start(self):
        self.bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=True).connect()
        reply = await self.call("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
        self.owner = reply.sender
        for path, obj in reply.body[0].items():
            if ADAPTER in obj and obj[ADAPTER]["Powered"].value:
                self.adapter = path
                break
        if not self.adapter:
            raise OSError("Bluetooth off")
        self.bus.add_message_handler(self.receive)
        options = {
            "Name": Variant("s", "TouchBridge"),
            "Role": Variant("s", "server"),
            "Channel": Variant("q", 0),  # Let BlueZ allocate and advertise a free channel.
            "RequireAuthentication": Variant("b", True),
            "RequireAuthorization": Variant("b", False),  # In-app approval before input.
        }
        await self.call(
            "/org/bluez",
            "org.bluez.ProfileManager1",
            "RegisterProfile",
            "osa{sv}",
            [PROFILE, UUID, options],
        )
        self.registered = True
        props = await self.properties(self.adapter, ADAPTER)
        if UUID not in props["UUIDs"]:
            raise OSError("Bluetooth service unavailable")
        return props["Alias"]

    async def set_flag(self, key, value):
        await self.call(self.adapter, PROPS, "Set", "ssv", [ADAPTER, key, Variant("b", value)])

    async def show(self):
        async with self.visibility_lock:
            if self.closing or self.task:
                return
            await self._show()

    async def _show(self):
        props = await self.properties(self.adapter, ADAPTER)
        try:
            for key in ("Pairable", "Discoverable"):
                if not props[key]:
                    await self.set_flag(key, True)
                    self.changed.append(key)
        except BaseException:
            await self._hide()
            raise

    async def hide(self):
        async with self.visibility_lock:
            await self._hide()

    async def _hide(self):
        while self.changed:
            key = self.changed.pop()
            with suppress(OSError, TimeoutError):
                await self.set_flag(key, False)

    def receive(self, msg):
        if msg.message_type != MessageType.METHOD_CALL or msg.path != PROFILE:
            return None
        if msg.sender == self.owner and msg.interface == "org.bluez.Profile1":
            if (
                msg.member == "NewConnection"
                and msg.signature == "oha{sv}"
                and len(msg.unix_fds) == 1
                and msg.body[1] == 0
                and msg.body[0].startswith(self.adapter + "/dev_")
                and not self.task
                and not self.closing
            ):
                self.peer = msg.body[0]
                sock = socket.socket(
                    socket.AF_BLUETOOTH,
                    socket.SOCK_STREAM,
                    socket.BTPROTO_RFCOMM,
                    fileno=msg.unix_fds[0],
                )
                sock.setblocking(False)
                self.task = asyncio.create_task(self.serve(self.peer, sock))
                self.task.add_done_callback(self.finished)
                return Message.new_method_return(msg)
            if msg.member in ("RequestDisconnection", "Release") and not msg.unix_fds:
                if msg.member == "Release" or msg.body == [self.peer]:
                    self.drop()
                return Message.new_method_return(msg)
        for fd in msg.unix_fds:
            os.close(fd)
        return Message.new_error(msg, "org.bluez.Error.Rejected", "Unavailable")

    async def serve(self, path, sock):
        try:
            props = await self.properties(path, DEVICE)
            if not props["Paired"] or not props.get("Bonded", True):
                raise Refused()
            reader, self.writer = await asyncio.open_connection(sock=sock, limit=MAX_SIZE)
            await self.hide()
            controller = await self.connected(props["Alias"], path)
            if controller is not None:
                await exchange(reader, self.writer, controller)
        finally:
            if self.writer:
                self.writer.close()
                self.writer = None
            else:
                sock.close()

    def finished(self, task):
        self.task = None
        self.peer = ""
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
        self.drop()
        if self.task:
            await asyncio.gather(self.task, return_exceptions=True)
        await self.hide()
        if self.registered:
            with suppress(OSError, TimeoutError):
                await self.call(
                    "/org/bluez", "org.bluez.ProfileManager1", "UnregisterProfile", "o", [PROFILE]
                )
            self.registered = False
        if self.bus:
            self.bus.disconnect()
