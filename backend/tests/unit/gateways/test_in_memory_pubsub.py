"""Live updates within this process."""

import asyncio

import pytest

from lykke.infrastructure.gateways import InMemoryPubSubGateway, in_memory_pubsub


@pytest.mark.asyncio
async def test_a_channel_reaches_everybody_listening_right_now() -> None:
    pubsub = InMemoryPubSubGateway()
    await pubsub.publish("events", {"n": 0})

    async with pubsub.subscribe("events") as first, pubsub.subscribe("events") as second:
        await pubsub.publish("events", {"n": 1})
        await pubsub.publish("other", {"n": 2})

        assert await first.get_message(timeout=1) == {"n": 1}
        assert await second.get_message(timeout=1) == {"n": 1}
        assert await first.get_message(timeout=0.01) is None


@pytest.mark.asyncio
async def test_a_stream_is_read_from_where_the_reader_was() -> None:
    pubsub = InMemoryPubSubGateway()
    ids = [await pubsub.append("changes", {"n": n}) for n in range(12)]

    assert ids == [message_id for message_id, _ in await pubsub.read(
        "changes", after="0-0", limit=100
    )]
    assert await pubsub.read("changes", after=ids[9], limit=1) == [(ids[10], {"n": 10})]
    assert await pubsub.read("changes", after=ids[-1], limit=1) == []
    assert await pubsub.get_latest("changes") == (ids[-1], {"n": 11})
    assert await pubsub.get_latest("other") is None


@pytest.mark.asyncio
async def test_reading_waits_for_something_new() -> None:
    pubsub = InMemoryPubSubGateway()
    reading = asyncio.create_task(
        pubsub.read("changes", after="0-0", limit=10, timeout=5)
    )
    await asyncio.sleep(0)
    message_id = await pubsub.append("changes", {"n": 1})

    assert await asyncio.wait_for(reading, 1) == [(message_id, {"n": 1})]


@pytest.mark.asyncio
async def test_knows_when_messages_were_lost(monkeypatch) -> None:
    monkeypatch.setattr(in_memory_pubsub, "_STREAM_LENGTH", 2)
    pubsub = InMemoryPubSubGateway()

    # From before this process started, or not an ID at all.
    for lost in ("0-0", "1000-5", "nonsense"):
        assert not await pubsub.has_everything_after("changes", lost)

    ids = [await pubsub.append("changes", {"n": n}) for n in range(4)]
    assert not await pubsub.has_everything_after("changes", ids[0])
    assert await pubsub.has_everything_after("changes", ids[1])
    assert await pubsub.has_everything_after("changes", ids[3])
