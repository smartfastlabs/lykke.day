from lykke.domain.value_objects import AlarmStatus, TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Stretch", "11:30")
    await world.routine("Chores", [SeedTask("Water plants"), SeedTask("Call the bank")])


async def water_plants(world: World) -> None:
    await world.complete_task("Water plants")


async def check(world: World) -> None:
    alarm = await world.find_alarm("Stretch")
    assert alarm.status == AlarmStatus.CANCELLED, alarm.status
    watered = await world.find_task("Water plants")
    assert watered.status == TaskStatus.COMPLETE, watered.status
    call = await world.find_task("Call the bank")
    assert call.status == TaskStatus.NOT_STARTED, call.status
