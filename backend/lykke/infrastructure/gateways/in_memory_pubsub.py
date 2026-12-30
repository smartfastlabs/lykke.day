"""Live updates within this process."""

import asyncio
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Any

from lykke.application.gateways.pubsub_protocol import (
    PubSubGatewayProtocol,
    PubSubSubscription,
)

# How many messages a stream keeps for apps that were away.
_STREAM_LENGTH = 1000

type _MessageId = tuple[int, int]


def _parse_id(message_id: str) -> _MessageId:
    milliseconds, _, sequence = message_id.partition("-")
    return int(milliseconds), int(sequence or 0)


class _Subscription(PubSubSubscription):
    def __init__(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._messages: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    def deliver(self, message: dict[str, Any]) -> None:
        # Safe from any thread. The loop is closed if its app went away without a goodbye.
        with suppress(RuntimeError):
            self._loop.call_soon_threadsafe(self._messages.put_nowait, message)

    async def get_message(self, timeout: float | None = None) -> dict[str, Any] | None:
        """Get the next message, or None if there wasn't one within timeout seconds."""
        try:
            return await asyncio.wait_for(self._messages.get(), timeout)
        except TimeoutError:
            return None


class _Stream:
    def __init__(self, started_at: _MessageId) -> None:
        self.messages: deque[tuple[_MessageId, dict[str, Any]]] = deque()
        self.last_id = started_at
        # Everything after this is still here.
        self.complete_after = started_at

    def append(self, message: dict[str, Any]) -> _MessageId:
        now = int(time.time() * 1000)
        last_time, last_sequence = self.last_id
        self.last_id = (now, 0) if now > last_time else (last_time, last_sequence + 1)
        self.messages.append((self.last_id, message))
        if len(self.messages) > _STREAM_LENGTH:
            self.complete_after, _ = self.messages.popleft()
        return self.last_id


class InMemoryPubSubGateway(PubSubGatewayProtocol):
    """Live updates within this process. Share one instance between everything in it."""

    def __init__(self) -> None:
        started_at = (int(time.time() * 1000), 0)
        self._subscriptions: defaultdict[str, set[_Subscription]] = defaultdict(set)
        self._streams: defaultdict[str, _Stream] = defaultdict(
            lambda: _Stream(started_at)
        )

    async def publish(self, channel: str, message: dict[str, Any]) -> None:
        """Send a message to everybody listening to a channel."""
        for subscription in list(self._subscriptions[channel]):
            subscription.deliver(message)

    @asynccontextmanager
    async def subscribe(self, channel: str) -> AsyncIterator[PubSubSubscription]:
        """Listen to a channel while the context is open."""
        subscription = _Subscription()
        self._subscriptions[channel].add(subscription)
        try:
            yield subscription
        finally:
            self._subscriptions[channel].discard(subscription)

    async def append(self, stream: str, message: dict[str, Any]) -> str:
        """Add a message to a stream and return its ID."""
        milliseconds, sequence = self._streams[stream].append(message)
        await self.publish(_new_messages(stream), message)
        return f"{milliseconds}-{sequence}"

    async def read(
        self, stream: str, after: str, *, limit: int, timeout: float = 0
    ) -> list[tuple[str, dict[str, Any]]]:
        """Get messages after an ID, waiting up to timeout seconds if there are none."""
        async with self.subscribe(_new_messages(stream)) as new_messages:
            found = self._find(stream, _parse_id(after), limit)
            if not found and timeout and await new_messages.get_message(timeout):
                found = self._find(stream, _parse_id(after), limit)
        return found

    def _find(
        self, stream: str, after: _MessageId, limit: int
    ) -> list[tuple[str, dict[str, Any]]]:
        return [
            (f"{message_id[0]}-{message_id[1]}", message)
            for message_id, message in list(self._streams[stream].messages)
            if message_id > after
        ][:limit]

    async def get_latest(self, stream: str) -> tuple[str, dict[str, Any]] | None:
        """Get a stream's latest message and its ID."""
        messages = self._streams[stream].messages
        if not messages:
            return None
        (milliseconds, sequence), message = messages[-1]
        return f"{milliseconds}-{sequence}", message

    async def has_everything_after(self, stream: str, message_id: str) -> bool:
        """Whether no messages after an ID were lost, by age or by a restart."""
        try:
            return _parse_id(message_id) >= self._streams[stream].complete_after
        except ValueError:
            return False


def _new_messages(stream: str) -> str:
    return f"new-in:{stream}"
