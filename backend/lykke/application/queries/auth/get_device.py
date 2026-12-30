"""Query to get a signed-in device."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.domain.entities import DeviceSessionEntity


@dataclass(frozen=True)
class GetDeviceQuery(Query):
    """Query to get a signed-in device."""

    device_session_id: UUID


class GetDeviceHandler(BaseQueryHandler[GetDeviceQuery, DeviceSessionEntity]):
    """Retrieves a signed-in device."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, query: GetDeviceQuery) -> DeviceSessionEntity:
        """Get a device.

        Raises:
            NotFoundError: If the device isn't signed in (anymore)
        """
        return await self.device_session_ro_repo.get(query.device_session_id)
