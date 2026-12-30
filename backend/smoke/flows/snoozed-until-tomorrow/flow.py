from lykke.domain.value_objects import AlarmStatus
from smoke.world import World


async def seed(world: World) -> None:
    await world.task("Renew passport")
    await world.add_alarm("Leave for airport", "06:30")


async def check(world: World) -> None:
    alarm = await world.find_alarm("Leave for airport", day=1)
    assert alarm.status == AlarmStatus.CANCELLED, alarm.status
    task = await world.find_task("Renew passport", day=1)
    assert task.completed_at is None
