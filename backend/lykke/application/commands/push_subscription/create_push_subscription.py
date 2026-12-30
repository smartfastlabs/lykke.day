"""Command to create a new push subscription."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    PushSubscriptionRepositoryReadOnlyProtocol,
)
from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import PushSubscriptionEntity
from lykke.domain.events.push_subscription_events import PushSubscriptionUpdatedEvent
from lykke.domain.value_objects import PushSubscriptionUpdateObject


@dataclass(frozen=True)
class CreatePushSubscriptionCommand(Command):
    """Command to create a new push subscription."""

    subscription: PushSubscriptionEntity


class CreatePushSubscriptionHandler(
    BaseCommandHandler[CreatePushSubscriptionCommand, PushSubscriptionEntity]
):
    """Creates a new push subscription, or renames the one this device already has."""

    push_subscription_ro_repo: PushSubscriptionRepositoryReadOnlyProtocol

    async def handle(
        self, command: CreatePushSubscriptionCommand
    ) -> PushSubscriptionEntity:
        """Create a new push subscription.

        Args:
            command: The command containing the push subscription entity to create

        Returns:
            The created push subscription entity
        """
        subscription = command.subscription
        async with self.new_uow() as uow:
            try:
                existing = await self.push_subscription_ro_repo.get(subscription.id)
            except NotFoundError:
                return await uow.create(subscription)
            # A device keeps its endpoint, so only the name can be different.
            update = PushSubscriptionUpdateObject(device_name=subscription.device_name)
            return uow.add(existing.apply_update(update, PushSubscriptionUpdatedEvent))
