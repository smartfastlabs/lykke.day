"""Keeps two syncs from reading and writing the same calendars at once."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from redis import asyncio as aioredis  # type: ignore
from redis.exceptions import LockNotOwnedError  # type: ignore

from lykke.core.config import settings

# Longer than any real sync. Only matters if a process dies while holding the lock.
_LOCK_EXPIRES_SECONDS = 15 * 60


@asynccontextmanager
async def calendar_sync_lock(
    user_id: UUID, *, wait_seconds: float = 0
) -> AsyncIterator[bool]:
    """Yield whether the lock was free, waiting for it up to wait_seconds."""
    redis = aioredis.from_url(settings.REDIS_URL)
    lock = redis.lock(f"calendar-sync:{user_id}", timeout=_LOCK_EXPIRES_SECONDS)
    try:
        acquired = await lock.acquire(
            blocking=wait_seconds > 0, blocking_timeout=wait_seconds or None
        )
        try:
            yield acquired
        finally:
            if acquired:
                try:
                    await lock.release()
                except LockNotOwnedError:
                    pass  # it expired, so there is nothing left to release
    finally:
        await redis.close()
