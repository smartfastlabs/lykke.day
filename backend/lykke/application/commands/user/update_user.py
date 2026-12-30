"""Command to update an existing user."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.identity import CurrentUserAccessProtocol
from lykke.domain.entities import UserEntity
from lykke.domain.events.user_events import UserUpdatedEvent
from lykke.domain.value_objects import UserUpdateObject


@dataclass(frozen=True)
class UpdateUserCommand(Command):
    """Command to update an existing user."""

    update_data: UserUpdateObject


class UpdateUserHandler(BaseCommandHandler[UpdateUserCommand, UserEntity]):
    """Updates an existing user."""

    current_user_access: CurrentUserAccessProtocol

    async def handle(self, command: UpdateUserCommand) -> UserEntity:
        """Update an existing user.

        Args:
            command: The command containing the update data

        Returns:
            The updated user entity

        Raises:
            NotFoundError: If user not found
        """
        user = self.user

        # Apply updates using domain method (adds UserUpdatedEvent)
        updated = user.apply_update(command.update_data, UserUpdatedEvent)

        # Persist only the current user row (no cross-user access)
        return await self.current_user_access.update_user(updated)
