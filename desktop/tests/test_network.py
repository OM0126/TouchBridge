import asyncio
import json
import ssl
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding
from websockets.asyncio.client import connect

from touchbridge.controllers.mock_controller import MockController
from touchbridge.network.protocol import Refused, decode, frame
from touchbridge.network.server import Receiver
from touchbridge.network.session import Session, Window
from touchbridge.security.authentication import TrustStore
from touchbridge.security.pairing import Pairing

FIX = json.loads((Path(__file__).parents[2] / "shared/fixtures/v1.json").read_text())


@pytest.mark.parametrize(
    "msg", FIX["invalid"] + [{"type": "auth", "version": True, "credential": "a" * 64}]
)
def test_invalid(msg):
    with pytest.raises(Refused):
        decode(json.dumps(msg))


def test_decoder():
    for msg in FIX["valid"]:
        if msg["type"] not in ("hello", "ready", "error"):
            assert decode(json.dumps(msg)) == msg
    for bad in [
        b"{}",
        "{",
        " " * 2049,
        '{"version":1,"type":"disconnect","type":"disconnect"}',
        "[" * 1000 + "]" * 1000,
        frame("move", sequence=1, nonce="a" * 32, dx=0, dy=1).replace('"dy":1', '"dy":NaN'),
    ]:
        with pytest.raises(Refused):
            decode(bad)


def test_token(monkeypatch):
    p = Pairing()
    t = p.issue("localhost", 8765, "unused")["token"]
    assert not p.consume("x") and p.consume(t) and not p.consume(t)
    t = p.issue("localhost", 8765, "unused")["token"]
    monkeypatch.setattr("time.monotonic", lambda: float("inf"))
    assert not p.consume(t)


def test_limits(monkeypatch):
    w = Window(1, 1)
    w.take()
    with pytest.raises(Refused, match="rate"):
        w.take()
    c = MockController()
    s = Session(c)
    msg = {"type": "move", "nonce": s.probe(), "sequence": 1, "dx": 1, "dy": 1}
    monkeypatch.setattr("time.monotonic", lambda: s.start + 2)
    with pytest.raises(Refused, match="expired"):
        s.receive(msg)
    assert not c.events


@pytest.mark.parametrize("interface", [None, "lo"])
def test_wss(tmp_path, interface):
    asyncio.run(exercise(tmp_path, interface))


async def exercise(root, interface):
    c = MockController()
    approve = AsyncMock(return_value=False)
    r = Receiver(root, c, approve)
    server = await r.start("127.0.0.1", 0, interface=interface)
    port = server.sockets[0].getsockname()[1]
    cert = x509.load_pem_x509_certificate((root / "identity.pem").read_bytes())
    context = ssl.create_default_context(cadata=cert.public_bytes(Encoding.PEM).decode())

    def client():
        return connect(
            f"wss://127.0.0.1:{port}", ssl=context, server_hostname="touchbridge.local", proxy=None
        )

    async def read(ws, kind):
        msg = json.loads(await asyncio.wait_for(ws.recv(), 3))
        assert msg["type"] == kind
        return msg

    def pairing():
        token = r.pairing.issue("127.0.0.1", port, r.fingerprint)["token"]
        return frame("pair", name="Om's Phone", token=token)

    async with server:
        rejected = pairing()
        for bad in [
            frame("click", sequence=1, button="left", nonce="0" * 32),
            frame("auth", credential="0" * 64),
            rejected,
            rejected,
        ]:
            async with client() as ws:
                await read(ws, "hello")
                await ws.send(bad)
                assert (await read(ws, "error"))["code"] == "denied"
        assert not c.events
        approve.assert_awaited_once_with("Om's Phone")
        approve.return_value = True
        async with client() as ws:
            await read(ws, "hello")
            await ws.send(pairing())
            ready = await read(ws, "ready")
            credential = ready["credential"]
            assert credential not in (root / "trusted.json").read_text()
            assert TrustStore(root).identify(credential) == "Om's Phone"
            async with client() as other:
                assert (await read(other, "error"))["code"] == "busy"
            hb = await read(ws, "heartbeat")
            await ws.send(json.dumps(hb))
            event = frame("move", sequence=1, nonce=hb["nonce"], dx=4.5, dy=-3)
            await ws.send(event)
            await ws.send(event)
            assert (await read(ws, "error"))["code"] == "invalid"
        assert list(c.events) == [("move", 4, -3)]
        async with client() as ws:
            await read(ws, "hello")
            await ws.send(frame("auth", credential=credential))
            ready = await read(ws, "ready")
            assert "credential" not in ready
            await ws.send(frame("button_down", button="left", sequence=1, nonce=ready["nonce"]))
            await read(ws, "heartbeat")
            assert c.events[-1] == ("button", "left", True)
            ws.transport.abort()
        async with asyncio.timeout(2):
            while r.owner:
                await asyncio.sleep(0.01)
        assert c.events[-1] == ("button", "left", False)
        async with client() as ws:
            await read(ws, "hello")
            await ws.send(frame("auth", credential=credential))
            await read(ws, "ready")
            await r.revoke(r.trust.key(credential))
            await ws.wait_closed()
        assert not TrustStore(root).identify(credential)


def test_cross_session_input_and_repeated_heartbeat():
    c = MockController()
    old = Session(c)
    nonce = old.probe()
    current = Session(c)
    with pytest.raises(Refused):
        current.receive({"type": "click", "button": "left", "sequence": 1, "nonce": nonce})
    heartbeat = {"type": "heartbeat", "nonce": current.probe()}
    current.receive(heartbeat)
    with pytest.raises(Refused):
        current.receive(heartbeat)
    assert not c.events


def test_oldest_valid_input_and_expired_session(monkeypatch):
    c = MockController()
    session = Session(c)
    old = session.probe()
    monkeypatch.setattr("time.monotonic", lambda: session.start + 1.1)
    session.receive({"type": "heartbeat", "nonce": session.probe()})
    monkeypatch.setattr("time.monotonic", lambda: session.start + 1.7)
    with pytest.raises(Refused, match="expired"):
        session.receive({"type": "click", "nonce": old, "sequence": 1, "button": "left"})
    assert not c.events
    session.last_echo = session.start + 8 * 3600
    monkeypatch.setattr("time.monotonic", lambda: session.last_echo)
    with pytest.raises(Refused, match="expired"):
        session.check()
