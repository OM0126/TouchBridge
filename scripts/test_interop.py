"""Exercise the real stream protocol using pipes, without a radio or input device."""

import asyncio

from touchbridge.controllers.mock_controller import MockController
from touchbridge.network.stream import exchange


async def main() -> None:
    c = MockController()
    process = await asyncio.create_subprocess_exec(
        "dart",
        "tool/loopback.dart",
        cwd="mobile",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(15):
            # Start timing heartbeats only after Dart has compiled the harness.
            assert await process.stdout.readline() == b"started\n"
            await exchange(process.stdout, process.stdin, c)
            process.stdin.close()
            assert await process.wait() == 0
        assert list(c.events) == [
            ("move", 0, 1),
            ("move", 2, 2),
            ("button", "left", True),
            ("button", "left", False),
            ("button", "left", True),
            ("move", 3, -1),
            ("button", "left", False),
            ("scroll", 0, 60),
            ("button", "right", True),
            ("button", "right", False),
        ], list(c.events)
        print("Dart → stream → Python → mock passed")
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


if __name__ == "__main__":
    asyncio.run(main())
