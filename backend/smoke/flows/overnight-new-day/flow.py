from lykke.domain.value_objects import AlarmStatus, TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Wake up", "06:30")
    await world.routine("Morning", [SeedTask("Make the bed")])
    await world.cancel_alarm("Wake up")


async def check(world: World) -> None:
    alarm = await world.find_alarm("Wake up", day=1)
    assert alarm.status == AlarmStatus.CANCELLED, alarm.status

    # Every day gets its own tasks. The new day doesn't take over what was left undone.
    yesterday = await world.find_task("Make the bed")
    today = await world.find_task("Make the bed", day=1)
    assert yesterday.id != today.id
    assert today.status == TaskStatus.NOT_STARTED, today.status
