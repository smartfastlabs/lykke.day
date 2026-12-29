"""Command to update an existing user."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.identity import CurrentUserAccessProtocol
from lykke.core.utils.phone_numbers import normalize_phone_number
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

        update_data = command.update_data
        if update_data.phone_number is not None:
            update_data = UserUpdateObject(
                name=update_data.name,
                phone_number=normalize_phone_number(update_data.phone_number),
                settings_update=update_data.settings_update,
            )

        # Apply updates using domain method (adds UserUpdatedEvent)
        updated = user.apply_update(update_data, UserUpdatedEvent)

        # Persist only the current user row (no cross-user access)
        return await self.current_user_access.update_user(updated)
