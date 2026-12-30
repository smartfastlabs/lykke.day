"""Command to add an alarm to a day."""

from dataclasses import dataclass
from datetime import UTC, date, time as dt_time

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import DayRepositoryReadOnlyProtocol
from lykke.core.exceptions import BadRequestError
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity


@dataclass(frozen=True)
class AddAlarmToDayCommand(Command):
    """Command to add an alarm to a day."""

    date: date
    name: str | None
    time: dt_time
    alarm_type: value_objects.AlarmType = value_objects.AlarmType.URL
    url: str = ""


class AddAlarmToDayHandler(
    BaseCommandHandler[AddAlarmToDayCommand, value_objects.Alarm]
):
    """Adds an alarm to a day."""

    day_ro_repo: DayRepositoryReadOnlyProtocol

    @staticmethod
    def _format_time(alarm_time: dt_time) -> str:
        hour = alarm_time.hour % 12 or 12
        minute = alarm_time.minute
        period = "am" if alarm_time.hour < 12 else "pm"
        return f"{hour}:{minute:02d} {period}"

    async def handle(self, command: AddAlarmToDayCommand) -> value_objects.Alarm:
        """Add an alarm to a day.

        Args:
            command: The command containing the date and alarm details

        Returns:
            The created Alarm value object

        Raises:
            NotFoundError: If the day doesn't exist
            BadRequestError: If the time has passed
        """
        async with self.new_uow() as uow:
            # Get the existing day
            day_id = DayEntity.id_from_date(command.date)
            day = await self.day_ro_repo.get(day_id)

            day_clock = self.user_settings.day_clock
            alarm_at = day_clock.at(command.date, command.time)
            # It would go off right away. This minute is still fine.
            if alarm_at < day_clock.now().replace(second=0, microsecond=0):
                raise BadRequestError(
                    f"{self._format_time(command.time)} has already passed"
                )
            name = (command.name or "").strip()
            if not name:
                name = f"{self._format_time(command.time)} Alarm"

            alarm = value_objects.Alarm(
                name=name,
                time=command.time,
                datetime=alarm_at.astimezone(UTC),
                type=command.alarm_type,
                url=command.url,
            )

            # Add the alarm (this emits a domain event)
            alarm = day.add_alarm(alarm)

            # Add entity to UoW for saving
            uow.add(day)
            return alarm
