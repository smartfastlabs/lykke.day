"""Fake gateways shared by tests."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager


class FakeLockGateway:
    """A lock that is free unless a test says otherwise."""

    def __init__(self, *, free: bool = True) -> None:
        self.free = free
        self.asked_for: list[tuple[str, float]] = []

    @asynccontextmanager
    async def hold(self, name: str, *, wait_seconds: float = 0) -> AsyncIterator[bool]:
        self.asked_for.append((name, wait_seconds))
        yield self.free


class GatewayFactory:
    """Hands out the given gateways by protocol."""

    def __init__(self, gateways: dict[type[object], object]) -> None:
        self._gateways = gateways

    def can_create(self, dependency_type: type[object]) -> bool:
        return dependency_type in self._gateways

    def create(self, dependency_type: type[object]) -> object:
        return self._gateways[dependency_type]
