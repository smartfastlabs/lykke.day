from lykke.domain.value_objects import TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine("Evening", [SeedTask("Dishes")])


async def check(world: World) -> None:
    grandma = await world.find_task("Call grandma", day=1)
    assert grandma.status == TaskStatus.PUNT, grandma.status
    names = [task.name for task in await world.tasks()]
    assert names == ["Dishes"], names
