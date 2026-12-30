from lykke.domain.value_objects import AlarmStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Wake up", "06:30")
    await world.alarm("Lights out", "02:30")
    await world.meeting("Brunch", "10:00", day=1)
    await world.routine("Morning", [SeedTask("Stretch", after="07:00")])


async def check(world: World) -> None:
    for day in (0, 1):
        assert (await world.find_alarm("Wake up", day=day)).status == (
            AlarmStatus.CANCELLED
        ), day
    assert (await world.find_alarm("Lights out")).status == AlarmStatus.CANCELLED
    assert (await world.find_alarm("Lights out", day=1)).status == AlarmStatus.ACTIVE
    assert await world.reminder_times("Brunch") == ["09:50", "09:55"]
