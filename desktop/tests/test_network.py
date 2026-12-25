import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from touchbridge.controllers.mock_controller import MockController
from touchbridge.network.bluetooth import Bluetooth
from touchbridge.network.protocol import Refused, decode, frame
from touchbridge.network.session import Session, Window
from touchbridge.network.stream import exchange

FIX = json.loads((Path(__file__).parents[2] / "shared/fixtures/v1.json").read_text())


@pytest.mark.parametrize(
    "msg", FIX["invalid"] + [{"type": "auth", "version": True, "credential": "a" * 64}]
)
def test_invalid(msg):
    with pytest.raises(Refused):
        decode(json.dumps(msg))


def test_decoder():
    for msg in FIX["valid"]:
        if msg["type"] not in ("ready",):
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


def test_replay_and_actions():
    c = MockController()
    session = Session(c)
    nonce = session.probe()
    for seq, packet in enumerate(
        [{"type": "zoom", "amount": 1}, {"type": "workspace", "direction": "up"}], 1
    ):
        msg = dict(packet, nonce=nonce, sequence=seq)
        session.receive(msg)
    with pytest.raises(Refused):
        session.receive(msg)
    assert list(c.events) == [("zoom", 1), ("workspace", "up")]


@pytest.mark.parametrize("invalid", [False, True])
def test_lost_during_drag(invalid):
    async def run():
        reader = asyncio.StreamReader()
        c = MockController()
        writer = Mock(drain=AsyncMock())

        def send(data):
            nonce = json.loads(data)["nonce"]
            reader.feed_data(
                (frame("button_down", sequence=1, nonce=nonce, button="left") + "\n").encode()
            )
            if invalid:
                reader.feed_data(b"invalid\n")
            reader.feed_eof()

        writer.write.side_effect = send
        if invalid:
            with pytest.raises(Refused):
                await exchange(reader, writer, c)
        else:
            await exchange(reader, writer, c)
        assert list(c.events) == [("button", "left", True), ("button", "left", False)]

    asyncio.run(run())


@pytest.mark.parametrize("paired", [False, True])
def test_no_input_before_approval(monkeypatch, paired):
    async def run():
        approve = AsyncMock(return_value=None)
        bt = Bluetooth(approve, Mock())
        bt.properties = AsyncMock(return_value={"Paired": paired, "Alias": "Phone"})
        sock = Mock()
        writer = Mock()
        monkeypatch.setattr(
            asyncio, "open_connection", AsyncMock(return_value=(asyncio.StreamReader(), writer))
        )
        if not paired:
            with pytest.raises(Refused):
                await bt.serve("peer", sock)
            approve.assert_not_called()
            sock.close.assert_called_once()
        else:
            await bt.serve("peer", sock)
            approve.assert_awaited_once()
            writer.close.assert_called_once()
        writer.write.assert_not_called()

    asyncio.run(run())


def test_restore_only_our_visibility_changes():
    async def run():
        bt = Bluetooth(None, None)
        bt.properties = AsyncMock(return_value={"Pairable": True, "Discoverable": False})
        bt.set_flag = AsyncMock()
        await bt.show()
        await bt.close()
        assert [call.args for call in bt.set_flag.await_args_list] == [
            ("Discoverable", True),
            ("Discoverable", False),
        ]

    asyncio.run(run())
