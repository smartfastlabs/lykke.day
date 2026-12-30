"""Locks within this process."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import ClassVar

from lykke.application.gateways.lock_protocol import LockGatewayProtocol


class InMemoryLockGateway(LockGatewayProtocol):
    """Locks within this process, shared by every instance."""

    _held: ClassVar[dict[str, asyncio.Event]] = {}

    @asynccontextmanager
    async def hold(self, name: str, *, wait_seconds: float = 0) -> AsyncIterator[bool]:
        """Yield whether the lock was free, waiting for it up to wait_seconds."""
        try:
            async with asyncio.timeout(wait_seconds):
                while name in self._held:
                    await self._held[name].wait()
        except TimeoutError:
            yield False
            return

        self._held[name] = asyncio.Event()
        try:
            yield True
        finally:
            self._held.pop(name).set()
