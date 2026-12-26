import asyncio
import shutil
import sys
from unittest.mock import AsyncMock

import pytest
from test_screen import sample

from touchbridge.gui.viewer import Decoder
from touchbridge.network import airplay, screen


@pytest.mark.parametrize("w,h", [(1920, 1080), (1080, 1920)])
def test_full_hd_frame(w, h):
    decoder = Decoder()
    frame = decoder.decode(next(sample(w, h)))
    assert (frame.width(), frame.height()) == (w, h)


def test_no_oversize_video():
    with pytest.raises(ValueError):
        Decoder().decode(next(sample(1936, 800)))


@pytest.mark.parametrize("version,length", [(b"\x01\x00", screen.VIDEO_LIMIT + 1), (b"\0\0", 0)])
def test_invalid_airplay_record(version, length):
    async def run():
        reader = asyncio.StreamReader()
        reader.feed_data(version + bytes(4) + length.to_bytes(4, "big") + bytes(52))
        with pytest.raises(ValueError):
            await airplay.read_video(reader, AsyncMock())

    asyncio.run(run())


@pytest.mark.skipif(
    not sys.platform.startswith("linux") or not shutil.which("gst-launch-1.0"),
    reason="Requires the Ubuntu GStreamer runtime",
)
def test_ubuntu_airplay_pipeline():
    async def run():
        decoder = Decoder()
        images = []
        ready = asyncio.Event()

        async def receive(data):
            frame = decoder.decode(data)
            images.append((frame.width(), frame.height(), frame.pixelColor(10, 10).red()))
            if len(images) == 6:
                ready.set()

        pipe = airplay.AirPlayPipe(receive)
        assert pipe.path.is_fifo()
        args = pipe.arguments()
        chain = " ! ".join(args[1:8:2])
        try:
            process = await asyncio.create_subprocess_exec(
                "gst-launch-1.0",
                "-q",
                "fdsrc",
                "fd=0",
                "!",
                *chain.split(),
                "sync=false",
                stdin=asyncio.subprocess.PIPE,
            )
            frames = b"".join(sample(1920, 1080)) + b"".join(sample(1080, 1920))
            await process.communicate(frames)
            assert process.returncode == 0
            await asyncio.wait_for(ready.wait(), 5)
            assert images[0][:2] == (1920, 1080)
            assert images[-1][:2] == (1080, 1920)
            assert images[0][2] < images[2][2]
        finally:
            pipe.close()
            await asyncio.gather(pipe.task, return_exceptions=True)
            assert not pipe.path.exists()

    asyncio.run(asyncio.wait_for(run(), 12))
