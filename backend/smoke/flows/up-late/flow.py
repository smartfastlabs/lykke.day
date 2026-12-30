from datetime import time

from lykke.domain.value_objects import AlarmStatus, TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Go to bed", "01:00")
    await world.routine("Evening", [SeedTask("Take out contacts", "23:00", "01:30")])
    await world.meeting("Call with Tokyo", "00:45", minutes=15)


async def check(world: World) -> None:
    assert world.user_settings().day_starts_at == time(5)
    assert await world.reminder_times("Call with Tokyo") == ["00:35", "00:40"]

    task = await world.find_task("Take out contacts")
    assert task.status == TaskStatus.COMPLETE, task.status
    assert world.local_time(task.completed_at) == "01:31"

    # Tonight's is over, and tomorrow night's is still to come.
    assert (await world.find_alarm("Go to bed")).status == AlarmStatus.CANCELLED
    tomorrow = await world.find_alarm("Go to bed", day=1)
    assert tomorrow.status == AlarmStatus.ACTIVE
    assert tomorrow.datetime == world.at("01:00", day=1)
