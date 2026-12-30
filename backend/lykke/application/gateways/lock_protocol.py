"""Protocol for making sure something happens only once at a time."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol


class LockGatewayProtocol(Protocol):
    """Protocol defining the interface for locks shared by every process."""

    def hold(
        self, name: str, *, wait_seconds: float = 0
    ) -> AbstractAsyncContextManager[bool]:
        """Hold a lock for as long as the context is open.

        Args:
            name: What is being locked.
            wait_seconds: How long to wait if something else holds the lock.

        Returns:
            A context manager giving whether the lock was free.
        """
        ...
