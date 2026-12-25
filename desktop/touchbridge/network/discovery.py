import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from zeroconf import ServiceInfo
from zeroconf.asyncio import AsyncZeroconf

SERVICE = "_touchbridge._tcp.local."


@asynccontextmanager
async def advertise(host: str, port: int) -> AsyncIterator[None]:
    name = socket.gethostname().split(".")[0][:40]
    info = ServiceInfo(
        SERVICE,
        f"{name}.{SERVICE}",
        parsed_addresses=[host],
        port=port,
        properties={"version": "1"},
        server=f"{name}.local.",
    )
    zc = AsyncZeroconf(interfaces=[host])
    try:
        await zc.async_register_service(info, allow_name_change=True)
        yield
    finally:
        await zc.async_unregister_all_services()
        await zc.async_close()
