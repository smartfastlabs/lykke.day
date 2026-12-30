from lykke.domain.value_objects import AlarmStatus
from smoke.world import World


async def seed(world: World) -> None:
    await world.meeting("Team sync", "10:00", minutes=30)


async def check(world: World) -> None:
    # Only one, although it was looked at every minute.
    alarm = await world.find_alarm("Calendar reminder: Team sync")
    assert alarm.status == AlarmStatus.CANCELLED, alarm.status
    assert alarm.datetime == world.at("10:00")
