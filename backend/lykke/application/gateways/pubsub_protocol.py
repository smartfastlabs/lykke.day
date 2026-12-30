"""Protocol for telling open apps what changed."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from contextlib import AbstractAsyncContextManager


class PubSubSubscription(Protocol):
    """Messages sent to a channel for as long as somebody listens."""

    async def get_message(self, timeout: float | None = None) -> dict[str, Any] | None:
        """Get the next message, or None if there wasn't one within timeout seconds."""


class PubSubGatewayProtocol(Protocol):
    """Protocol defining the interface for live updates.

    Channels are for whoever is listening right now. Streams also keep their messages for
    a while, so an app that was away can catch up. A stream's message IDs start with the
    time in milliseconds, as in `1767052800000-0`.
    """

    async def publish(self, channel: str, message: dict[str, Any]) -> None:
        """Send a message to everybody listening to a channel."""

    def subscribe(
        self, channel: str
    ) -> AbstractAsyncContextManager[PubSubSubscription]:
        """Listen to a channel while the context is open."""

    async def append(self, stream: str, message: dict[str, Any]) -> str:
        """Add a message to a stream and return its ID."""

    async def read(
        self, stream: str, after: str, *, limit: int, timeout: float = 0
    ) -> list[tuple[str, dict[str, Any]]]:
        """Get messages after an ID, waiting up to timeout seconds if there are none."""

    async def get_latest(self, stream: str) -> tuple[str, dict[str, Any]] | None:
        """Get a stream's latest message and its ID."""

    async def has_everything_after(self, stream: str, message_id: str) -> bool:
        """Whether no messages after an ID were lost, by age or by a restart."""
