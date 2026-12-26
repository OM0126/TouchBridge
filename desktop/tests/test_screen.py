import asyncio
import hashlib
import json
import socket
import ssl
import struct
from fractions import Fraction
from unittest.mock import AsyncMock, Mock

import av
import pytest

from touchbridge.gui.viewer import Decoder
from touchbridge.network import screen
from touchbridge.services import update


def sample(width=320, height=176, count=3):
    encoder = av.CodecContext.create("libx264", "w")
    encoder.width, encoder.height = width, height
    encoder.pix_fmt = "yuv420p"
    encoder.time_base = Fraction(1, 30)
    encoder.options = {"preset": "ultrafast", "tune": "zerolatency", "threads": "1"}
    for i in range(count):
        frame = av.VideoFrame(width, height, "yuv420p")
        for plane, level in zip(frame.planes, (70 + i * 5, 128, 128), strict=True):
            plane.update(bytes([level]) * plane.buffer_size)
        frame.pts = i
        yield bytes(encoder.encode(frame)[0])


def test_decode_rotation_and_color():
    decoder = Decoder()
    for w, h in [(320, 176), (176, 320)]:
        colors = []
        for packet in sample(w, h):
            image = decoder.decode(packet)
            assert (image.width(), image.height()) == (w, h)
            colors.append(image.pixelColor(20, 20).red())
        assert colors[0] < colors[1] < colors[2]


def test_screen_lan_only():
    assert screen.local("192.168.0.2")
    assert not screen.local("1.1.1.1")
    assert not screen.local("127.0.0.1")


@pytest.mark.parametrize(
    "kind,size", [(b"K", screen.VIDEO_LIMIT + 1), (b"A", 19), (b"P", 1), (b"X", 0), (b"V", 1)]
)
def test_malformed(kind, size):
    async def run():
        reader = asyncio.StreamReader()
        reader.feed_data(struct.pack(">cI", kind, size) + b"!")
        reader.feed_eof()
        with pytest.raises(ValueError):
            await screen.play(reader, Mock(), Mock())

    asyncio.run(run())


@pytest.mark.parametrize("accept", [True, False])
def test_local_screen(monkeypatch, accept):
    monkeypatch.setattr(screen, "local", lambda ip: ip == "127.0.0.1")

    async def run():
        view = Mock()
        decoder = Decoder()
        view.video = AsyncMock(side_effect=decoder.decode)
        window = Mock()
        window.busy.return_value = False
        window.approve_screen = AsyncMock(return_value=accept)
        window.viewer.return_value = view
        server = screen.ScreenReceiver(window)
        await server.start("127.0.0.1", 0)
        server.sharing = True
        addr = server.server.sockets[0].getsockname()
        try:
            loop = asyncio.get_running_loop()
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setblocking(False)
                await loop.sock_sendto(sock, b"TB03 12345678", addr)
                data, _ = await loop.sock_recvfrom(sock, 512)
            reply = json.loads(data)
            assert reply["reply"] == "12345678"
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            reader, writer = await asyncio.open_connection(*addr, ssl=ctx)
            cert = writer.get_extra_info("ssl_object").getpeercert(True)
            pin = hashlib.sha256(cert).digest()
            assert pin.hex() == reply["pin"]
            nonce = bytes(range(16))
            writer.write(b"TB03" + nonce)
            challenge = await reader.readexactly(16)
            verdict = await reader.read(1)
            window.approve_screen.assert_awaited_once_with(screen.match_code(pin, nonce, challenge))
            if not accept:
                assert verdict == b""
                window.viewer.assert_not_called()
            else:
                assert verdict == b"Y"
                writer.write(struct.pack(">cI", b"A", 1920) + bytes(1920))
                for i, packet in enumerate(sample()):
                    writer.write(struct.pack(">cI", b"V" if i else b"K", len(packet)) + packet)
                    assert await reader.readexactly(1) == b"V"
                view.audio.assert_called_once_with(bytes(1920))
                assert view.video.await_count == 3
                writer.write(struct.pack(">cI", b"P", 0))
                assert await reader.readexactly(1) == b"P"
            writer.close()
            await writer.wait_closed()
        finally:
            await server.close()
        window.screen_ended.assert_called_once()

    async def bounded():
        await asyncio.wait_for(run(), 8)

    asyncio.run(bounded())


def test_update_selection_and_digest(tmp_path, monkeypatch):
    import io

    digest = hashlib.sha256(b"example").hexdigest()

    def release(tag):
        return {
            "tag_name": tag,
            "draft": False,
            "assets": [
                {"name": update.asset_name(), "state": "uploaded", "digest": "sha256:" + digest}
            ],
        }

    assert update.find_release([release("preview-0.3.0"), release("v0.2.2")]) is None
    item = update.find_release(
        [release("v0.10.0"), release("preview-0.4.0"), release("v1.0.0/../")]
    )
    assert item[1] == "0.10.0"
    monkeypatch.setattr(update.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(b"example"))
    assert update.download(item, tmp_path).read_bytes() == b"example"
    with pytest.raises(ValueError):
        update.download(("v0.4.1", "0.4.1", "0" * 64), tmp_path)


@pytest.mark.parametrize("invite,allow", [(False, False), (True, False), (True, True)])
def test_wifi_mouse_session(monkeypatch, invite, allow):
    from touchbridge.controllers.mock_controller import MockController

    monkeypatch.setattr(screen, "local", lambda ip: ip == "127.0.0.1")

    async def run():
        window = Mock()
        window.busy.return_value = False
        window.approve_mouse = AsyncMock(return_value=allow)
        controller = MockController()
        window.local_input = AsyncMock(return_value=controller)
        server = screen.ScreenReceiver(window)
        await server.start("127.0.0.1", 0)
        if invite:
            server.mouse_until = asyncio.get_running_loop().time() + 30
        try:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            reader, writer = await asyncio.open_connection(
                *server.server.sockets[0].getsockname(), ssl=ctx
            )
            nonce = bytes(range(16))
            writer.write(b"TBM4" + nonce)
            if invite:
                challenge = await reader.readexactly(16)
                assert server.mouse_until == 0
                if allow:
                    msg = json.loads(await reader.readline())
                    assert msg["type"] == "ready"
                    writer.write(
                        (
                            json.dumps(
                                {
                                    "version": 1,
                                    "type": "button_down",
                                    "nonce": msg["nonce"],
                                    "sequence": 1,
                                    "button": "left",
                                }
                            )
                            + "\n"
                        ).encode()
                    )
                    writer.write(b'{"version":1,"type":"disconnect"}\n')
                assert await reader.read() == b""
                window.approve_mouse.assert_awaited_once_with(
                    screen.match_code(server.pin, nonce, challenge)
                )
            else:
                assert await reader.read() == b""
                window.approve_mouse.assert_not_called()
            writer.close()
            await writer.wait_closed()
            if allow:
                assert list(controller.events) == [
                    ("button", "left", True),
                    ("button", "left", False),
                ]
            else:
                window.local_input.assert_not_called()
            window.viewer.assert_not_called()
        finally:
            await server.close()

    asyncio.run(asyncio.wait_for(run(), 5))
