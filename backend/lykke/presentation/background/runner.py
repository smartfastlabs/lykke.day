"""Running commands in the background, inside the API's process."""

import asyncio
from collections import defaultdict
from contextvars import Context

from loguru import logger

from lykke.application.background import BackgroundProtocol
from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.commands.brain_dump import (
    ProcessBrainDumpCommand,
    ProcessBrainDumpHandler,
)
from lykke.application.commands.calendar import (
    SyncAllCalendarsCommand,
    SyncAllCalendarsHandler,
)
from lykke.application.commands.day import (
    StartNewDayCommand,
    StartNewDayHandler,
    TriggerAlarmsForUserCommand,
    TriggerAlarmsForUserHandler,
)
from lykke.application.commands.message import (
    ProcessChatMessageCommand,
    ProcessChatMessageHandler,
)
from lykke.application.commands.notifications import (
    CalendarEntryNotificationCommand,
    CalendarEntryNotificationHandler,
    MorningOverviewCommand,
    MorningOverviewHandler,
    SmartNotificationCommand,
    SmartNotificationHandler,
)
from lykke.application.commands.push_subscription import (
    SendPushNotificationCommand,
    SendPushNotificationHandler,
)
from lykke.application.commands.timing_status import (
    EvaluateTimingStatusCommand,
    EvaluateTimingStatusHandler,
)
from lykke.application.commands.user_check_in import (
    UserStatusUseCaseCommand,
    UserStatusUseCaseHandler,
)
from lykke.application.gateways.pubsub_protocol import PubSubGatewayProtocol
from lykke.core.exceptions import ConflictError
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

_HANDLERS: dict[type[Command], type[BaseCommandHandler]] = {
    CalendarEntryNotificationCommand: CalendarEntryNotificationHandler,
    EvaluateTimingStatusCommand: EvaluateTimingStatusHandler,
    MorningOverviewCommand: MorningOverviewHandler,
    ProcessBrainDumpCommand: ProcessBrainDumpHandler,
    ProcessChatMessageCommand: ProcessChatMessageHandler,
    SendPushNotificationCommand: SendPushNotificationHandler,
    SmartNotificationCommand: SmartNotificationHandler,
    StartNewDayCommand: StartNewDayHandler,
    SyncAllCalendarsCommand: SyncAllCalendarsHandler,
    TriggerAlarmsForUserCommand: TriggerAlarmsForUserHandler,
    UserStatusUseCaseCommand: UserStatusUseCaseHandler,
}


class BackgroundRunner(BackgroundProtocol):
    """Runs commands one at a time per type, so a slow type doesn't hold up others."""

    def __init__(self, pubsub_gateway: PubSubGatewayProtocol) -> None:
        self._pubsub_gateway = pubsub_gateway
        self._turns: defaultdict[type[Command], asyncio.Lock] = defaultdict(
            asyncio.Lock
        )
        self._tasks: set[asyncio.Task[None]] = set()

    async def get_handlers(self) -> CommandHandlerFactory | None:
        """Get the owner's handlers, or None if Lykke isn't set up yet."""
        owners = await UnauthenticatedIdentityAccess().list_active_users()
        if not owners:
            return None
        return CommandHandlerFactory(
            user=owners[0],
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(
                pubsub_gateway=self._pubsub_gateway, background=self
            ),
        )

    def start(self, command: Command) -> None:
        """Start a command. Commands of the same type run one after another."""
        # An empty context, so that it doesn't join the unit of work it is started from.
        task = asyncio.get_running_loop().create_task(
            self._run(command), context=Context()
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def is_running(self, command_type: type[Command]) -> bool:
        """Whether a command of this type is running."""
        return self._turns[command_type].locked()

    async def _run(self, command: Command) -> None:
        name = type(command).__name__
        async with self._turns[type(command)]:
            try:
                handlers = await self.get_handlers()
                if handlers is None:
                    return
                await handlers.create(_HANDLERS[type(command)]).handle(command)
            except ConflictError as error:
                logger.info(f"Skipped {name}: {error.message}")
            except Exception:  # pylint: disable=broad-except
                logger.exception(f"{name} failed")

    async def stop(self) -> None:
        """Stop everything that is running."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
