from lykke.domain.value_objects import TaskCategory, TaskStatus
from smoke.world import SeedTask, World

MORNING = ["Make bed", "Stretch", "Read", "Water plants", "Dishes"]


async def seed(world: World) -> None:
    await world.routine("Morning", [SeedTask(name) for name in MORNING])


async def check(world: World) -> None:
    milk = await world.find_task("Buy <b>milk</b> & 🥛")
    assert milk.status == TaskStatus.COMPLETE, milk.status
    assert milk.completed_at is not None
    stretch = await world.find_task("Stretch")
    assert stretch.status == TaskStatus.PUNT, stretch.status
    bank = await world.find_task("Call the bank")
    assert bank.category == TaskCategory.ADMIN, bank.category
