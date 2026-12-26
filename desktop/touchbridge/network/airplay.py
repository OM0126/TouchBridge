"""Local H.264 handoff from Ubuntu 24.04's UxPlay 1.68 to the Qt viewer."""

import asyncio
import os
import subprocess
import tempfile
from pathlib import Path

from .screen import VIDEO_LIMIT


def compatible(program):
    try:
        version = subprocess.check_output([str(program), "-v"], stderr=subprocess.STDOUT, timeout=2)
        return b"UxPlay version 1.68" in version
    except (OSError, subprocess.SubprocessError):
        return False


async def read_video(reader, present):
    # GStreamer Data Protocol 1.0 wraps each access unit independently.
    # Caps and events use the same fixed header and aren't video packets.
    while True:
        header = await reader.readexactly(62)
        kind = int.from_bytes(header[4:6], "big")
        size = int.from_bytes(header[6:10], "big")
        if header[:2] != b"\x01\x00" or size > VIDEO_LIMIT:
            raise ValueError("Invalid GStreamer record")
        payload = await reader.readexactly(size)
        if kind == 1 and size:
            await present(payload)


class AirPlayPipe:
    """A per-session FIFO. Nothing is written to disk or broadcast on another port."""

    def __init__(self, present):
        self.present = present
        self.directory = tempfile.TemporaryDirectory(prefix="touchbridge-", dir="/tmp")
        self.path = Path(self.directory.name) / "video"
        os.mkfifo(self.path, 0o600)
        self.file = os.fdopen(os.open(self.path, os.O_RDWR | os.O_NONBLOCK), "rb", buffering=0)
        self.task = asyncio.create_task(self.receive())
        self.task.add_done_callback(lambda _: self.file.close())

    def arguments(self):
        return [
            "-vp",
            "h264parse config-interval=-1 ! video/x-h264,stream-format=byte-stream,alignment=au",
            "-vd",
            "identity",
            "-vc",
            "gdppay",
            "-vs",
            f"filesink location={self.path} buffer-mode=unbuffered",
            "-vsync",
            "no",
        ]

    async def receive(self):
        reader = asyncio.StreamReader(limit=256 * 1024)
        transport, _ = await asyncio.get_running_loop().connect_read_pipe(
            lambda: asyncio.StreamReaderProtocol(reader), self.file
        )
        try:
            await read_video(reader, self.present)
        finally:
            transport.close()

    def close(self):
        self.task.cancel()
        self.directory.cleanup()
