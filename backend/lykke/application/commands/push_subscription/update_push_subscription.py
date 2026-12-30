"""Command to update an existing push subscription."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    PushSubscriptionRepositoryReadOnlyProtocol,
)
from lykke.domain.entities import PushSubscriptionEntity
from lykke.domain.events.push_subscription_events import PushSubscriptionUpdatedEvent
from lykke.domain.value_objects import PushSubscriptionUpdateObject


@dataclass(frozen=True)
class UpdatePushSubscriptionCommand(Command):
    """Command to update an existing push subscription."""

    subscription_id: UUID
    update_data: PushSubscriptionUpdateObject


class UpdatePushSubscriptionHandler(
    BaseCommandHandler[UpdatePushSubscriptionCommand, PushSubscriptionEntity]
):
    """Updates an existing push subscription."""

    push_subscription_ro_repo: PushSubscriptionRepositoryReadOnlyProtocol

    async def handle(
        self, command: UpdatePushSubscriptionCommand
    ) -> PushSubscriptionEntity:
        """Update an existing push subscription.

        Args:
            command: The command containing the push subscription ID and update data.

        Returns:
            The updated push subscription entity.
        """
        async with self.new_uow() as uow:
            subscription = await self.push_subscription_ro_repo.get(
                command.subscription_id
            )
            return uow.add(
                subscription.apply_update(
                    command.update_data, PushSubscriptionUpdatedEvent
                )
            )
