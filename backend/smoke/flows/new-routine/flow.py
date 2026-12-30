from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine("Evening", [SeedTask("Dishes")])


async def check(world: World) -> None:
    expected = {
        1: ["Dishes", "Transfer the rent"],
        2: ["Dishes", "Take out the bins"],
    }
    for day, names in expected.items():
        tasks = sorted(task.name for task in await world.tasks(day=day))
        assert tasks == names, (day, tasks)
