from lykke.domain.value_objects import TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine(
        "Morning", [SeedTask("Take vitamins", after="09:00", by="10:00")]
    )


async def check(world: World) -> None:
    task = await world.find_task("Take vitamins")
    assert task.status == TaskStatus.COMPLETE, task.status
    assert task.completed_at is not None
    assert world.local_time(task.completed_at) == "10:05"
