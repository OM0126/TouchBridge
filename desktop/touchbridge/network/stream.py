"""Bounded newline frames shared by the platform Bluetooth sockets."""

import asyncio

from .protocol import MAX_SIZE, Refused, decode, frame
from .session import Session

UUID = "9287f5f4-5be3-4cca-bc6c-e71231888720"


async def exchange(reader, writer, controller):
    """One authenticated RFCOMM stream. Never replay movement after a break."""
    session = Session(controller)

    async def send(kind):
        writer.write((frame(kind, nonce=session.probe()) + "\n").encode())
        await asyncio.wait_for(writer.drain(), 1)

    try:
        await send("ready")
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 0.5
        while True:
            session.check()
            if loop.time() >= deadline:
                await send("heartbeat")
                deadline = loop.time() + 0.5
            try:
                async with asyncio.timeout_at(deadline):
                    line = await reader.readline()
            except TimeoutError:
                continue
            if not line:
                return
            if not line.endswith(b"\n") or len(line) > MAX_SIZE + 1:
                raise Refused()
            msg = decode(line[:-1].decode("ascii"))
            if msg["type"] == "disconnect":
                return
            session.receive(msg)
    finally:
        controller.release_all()
