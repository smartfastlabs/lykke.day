"""Query to list every signed-in device."""

from dataclasses import dataclass

from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.domain import value_objects
from lykke.domain.entities import DeviceSessionEntity


@dataclass(frozen=True)
class ListDevicesQuery(Query):
    """Query to list every signed-in device."""


class ListDevicesHandler(BaseQueryHandler[ListDevicesQuery, list[DeviceSessionEntity]]):
    """Lists signed-in devices, most recently used first."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, query: ListDevicesQuery) -> list[DeviceSessionEntity]:
        """List every signed-in device."""
        return await self.device_session_ro_repo.search(
            value_objects.DeviceSessionQuery(
                order_by="last_seen_at", order_by_desc=True
            )
        )
