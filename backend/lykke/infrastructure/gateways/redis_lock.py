"""Redis implementation of LockGatewayProtocol."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from redis import asyncio as aioredis  # type: ignore
from redis.exceptions import LockNotOwnedError  # type: ignore

from lykke.application.gateways.lock_protocol import LockGatewayProtocol
from lykke.core.config import settings

# Longer than anything that holds a lock. Only matters if a process dies while holding it.
_EXPIRES_SECONDS = 15 * 60


class RedisLockGateway(LockGatewayProtocol):
    """Locks shared by the API and the workers."""

    @asynccontextmanager
    async def hold(self, name: str, *, wait_seconds: float = 0) -> AsyncIterator[bool]:
        """Yield whether the lock was free, waiting for it up to wait_seconds."""
        redis = aioredis.from_url(settings.REDIS_URL)
        lock = redis.lock(name, timeout=_EXPIRES_SECONDS)
        try:
            acquired = await lock.acquire(
                blocking=wait_seconds > 0, blocking_timeout=wait_seconds or None
            )
            try:
                yield acquired
            finally:
                if acquired:
                    # If it expired, there is nothing left to release.
                    with suppress(LockNotOwnedError):
                        await lock.release()
        finally:
            await redis.close()
