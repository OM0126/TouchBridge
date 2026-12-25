"""Real Dart TLS client, throwaway Python identity, mock input only."""

import asyncio
import json
import tempfile
from pathlib import Path

from touchbridge.controllers.mock_controller import MockController
from touchbridge.network.server import Receiver


async def approve(name: str) -> bool:
    return name == "Dart client"


async def main(root: Path) -> None:
    c = MockController()
    r = Receiver(root, c, approve)
    async with await r.start("127.0.0.1", 0) as server:
        code = r.pairing.issue(
            "127.0.0.1", server.sockets[0].getsockname()[1], r.fingerprint
        )
        process = await asyncio.create_subprocess_exec(
            "dart", "tool/loopback.dart", cwd="mobile", stdin=asyncio.subprocess.PIPE
        )
        samples = []
        async with asyncio.timeout(15):
            task = asyncio.create_task(process.communicate(json.dumps(code).encode()))
            while not task.done():
                if (
                    r.session
                    and r.session.rtt_ms is not None
                    and r.session.rtt_ms not in samples
                ):
                    samples.append(r.session.rtt_ms)
                await asyncio.sleep(0.01)
            await task
        assert process.returncode == 0
        assert list(c.events) == [
            ("move", 2, 3),
            ("button", "left", True),
            ("button", "left", False),
            ("button", "left", True),
            ("move", 3, -1),
            ("button", "left", False),
            ("scroll", 0, 60),
            ("button", "right", True),
            ("button", "right", False),
        ], list(c.events)
        assert len(samples) >= 2
        print(
            "Dart → WSS → Python → mock passed. Loopback heartbeat RTT (ms)",
            [round(x, 2) for x in samples],
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        asyncio.run(main(Path(directory)))
