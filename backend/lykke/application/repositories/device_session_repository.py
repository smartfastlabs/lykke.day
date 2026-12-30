"""Protocol for DeviceSessionRepository."""

from lykke.application.repositories.base import (
    ReadOnlyRepositoryProtocol,
    ReadWriteRepositoryProtocol,
)
from lykke.domain import value_objects
from lykke.domain.entities import DeviceSessionEntity


class DeviceSessionRepositoryReadOnlyProtocol(
    ReadOnlyRepositoryProtocol[DeviceSessionEntity]
):
    """Read-only protocol defining the interface for device session repositories."""

    Query = value_objects.DeviceSessionQuery


class DeviceSessionRepositoryReadWriteProtocol(
    ReadWriteRepositoryProtocol[DeviceSessionEntity]
):
    """Read-write protocol defining the interface for device session repositories."""

    Query = value_objects.DeviceSessionQuery
