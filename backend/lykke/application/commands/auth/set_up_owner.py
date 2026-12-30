"""Command to give a new install its owner."""

import asyncio
from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import Command, CommandHandler
from lykke.application.identity import UnauthenticatedIdentityAccessProtocol
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.core.exceptions import BadRequestError, NotFoundError
from lykke.core.utils.passwords import generate_password, hash_password
from lykke.domain.entities import DayTemplateEntity, UserEntity

_DEFAULT_TEMPLATE_SLUGS = ("default", "workday", "weekday", "weekend")


@dataclass(frozen=True)
class SetUpOwnerCommand(Command):
    """Command to create the owner, or make an existing user the owner."""

    name: str | None = None
    existing_user_id: UUID | None = None


class SetUpOwnerHandler(CommandHandler[SetUpOwnerCommand, str]):
    """Sets the owner up and returns their new password.

    There is no user yet, so this can't be a user-scoped handler.
    """

    def __init__(
        self,
        *,
        identity_access: UnauthenticatedIdentityAccessProtocol,
        uow_factory: UnitOfWorkFactory,
    ) -> None:
        self._identity_access = identity_access
        self._uow_factory = uow_factory

    async def handle(self, command: SetUpOwnerCommand) -> str:
        """Set the owner up. The password isn't stored, so it can't be shown again."""
        if await self._identity_access.get_owner_credentials() is not None:
            raise BadRequestError("Lykke is already set up")

        if command.existing_user_id is None:
            user = await self._create_user(command.name)
        else:
            user = await self._get_existing_user(command.existing_user_id)

        # Last, because having a password is what makes somebody the owner. If anything
        # fails before this, setup can simply be run again.
        password = generate_password()
        await self._identity_access.save_owner(
            user.clone(name=command.name),
            hashed_password=await asyncio.to_thread(hash_password, password),
        )
        return password

    async def _get_existing_user(self, user_id: UUID) -> UserEntity:
        user = await self._identity_access.get_user_by_id(user_id)
        if user is None:
            raise NotFoundError(f"There is no user with ID {user_id}")
        return user

    async def _create_user(self, name: str | None) -> UserEntity:
        user = await self._identity_access.create_user(UserEntity(name=name))
        async with self._uow_factory.create(user) as uow:
            for slug in _DEFAULT_TEMPLATE_SLUGS:
                await uow.create(
                    DayTemplateEntity(user_id=user.id, slug=slug, icon=None)
                )
        return user
