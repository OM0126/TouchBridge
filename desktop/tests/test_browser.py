import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest
from nacl.secret import SecretBox
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from touchbridge.controllers.mock_controller import MockController
from touchbridge.network import browser


@pytest.mark.parametrize(
    "case", ["expired", "origin", "wrong key", "cancel", "decline", "accept", "replay"]
)
def test_one_use_trackpad(monkeypatch, case):
    monkeypatch.setattr(browser, "local", lambda ip: ip == "127.0.0.1")

    async def exercise():
        controller = MockController()
        window = Mock(screen=None)
        window.busy.return_value = False
        window.approve_mouse = AsyncMock(return_value=case != "decline")
        window.local_input = AsyncMock(return_value=controller)
        pad = browser.BrowserPad(window)
        await pad.start("127.0.0.1", 0)
        try:
            url = pad.invite()
            box = SecretBox(bytes.fromhex(url.split("#")[1]) if case != "wrong key" else bytes(32))

            def opened():
                return connect(
                    "ws://" + pad.authority + "/input",
                    origin="http://example.org" if case == "origin" else pad.origin,
                    proxy=None,
                )

            if case in ("expired", "origin", "cancel"):
                if case == "expired":
                    pad.until = 0
                if case == "cancel":
                    pad.key = None
                with pytest.raises(InvalidStatus):
                    async with opened():
                        pytest.fail("Uninvited browser connected")
                window.approve_mouse.assert_not_called()
                return
            async with opened() as ws:
                prefix = await ws.recv()

                def seal(index, raw):
                    return box.encrypt(raw, prefix + index.to_bytes(8, "big")).ciphertext

                await ws.send(seal(1, b"TouchBridge/1"))
                if case == "wrong key":
                    with pytest.raises(ConnectionClosed):
                        await ws.recv()
                    window.approve_mouse.assert_not_called()
                    return
                code = box.decrypt(await ws.recv(), prefix + bytes(8))
                assert code.isdigit() and len(code) == 6
                if case == "decline":
                    with pytest.raises(ConnectionClosed):
                        await ws.recv()
                    window.local_input.assert_not_called()
                    return
                ready = json.loads(box.decrypt(await ws.recv(), prefix + (2).to_bytes(8, "big")))
                window.approve_mouse.assert_awaited_once_with(code.decode())
                assert pad.key is None
                with pytest.raises(InvalidStatus):
                    async with opened():
                        pytest.fail("Invitation reused")
                down = seal(
                    3,
                    (
                        json.dumps(
                            {
                                "type": "button_down",
                                "button": "left",
                                "version": 1,
                                "sequence": 1,
                                "nonce": ready["nonce"],
                            }
                        )
                        + "\n"
                    ).encode(),
                )
                await ws.send(down)
                await ws.send(
                    down if case == "replay" else seal(5, b'{"version":1,"type":"disconnect"}\n')
                )
                await ws.wait_closed()
                assert list(controller.events) == [
                    ("button", "left", True),
                    ("button", "left", False),
                ]
                window.ended.assert_called_once()
        finally:
            await pad.close()

    asyncio.run(asyncio.wait_for(exercise(), 6))
