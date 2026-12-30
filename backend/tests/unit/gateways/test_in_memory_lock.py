"""Locks within this process."""

import asyncio

import pytest

from lykke.infrastructure.gateways import InMemoryLockGateway


@pytest.mark.asyncio
async def test_only_one_can_hold_a_lock() -> None:
    async with InMemoryLockGateway().hold("sync") as first:
        async with InMemoryLockGateway().hold("sync") as second:
            assert (first, second) == (True, False)
        async with InMemoryLockGateway().hold("other") as other:
            assert other
    async with InMemoryLockGateway().hold("sync") as again:
        assert again


@pytest.mark.asyncio
async def test_waits_for_the_lock_and_frees_it_after_an_error() -> None:
    lock = InMemoryLockGateway()

    async def wait() -> bool:
        async with lock.hold("sync", wait_seconds=5) as acquired:
            return acquired

    with pytest.raises(RuntimeError):
        async with lock.hold("sync"):
            waiting = [asyncio.create_task(wait()) for _ in range(3)]
            await asyncio.sleep(0)
            raise RuntimeError

    assert await asyncio.wait_for(asyncio.gather(*waiting), 1) == [True] * 3
