from lykke.domain.value_objects import AlarmStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Wake up", "06:30")
    # A day without tasks or meetings goes straight to "That's all she wrote...".
    await world.routine("Morning", [SeedTask("Make the bed")])


async def check(world: World) -> None:
    alarm = await world.find_alarm("Wake up")
    assert alarm.status == AlarmStatus.CANCELLED, alarm.status
