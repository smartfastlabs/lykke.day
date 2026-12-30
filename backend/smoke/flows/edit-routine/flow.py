from smoke.world import SeedTask, World


# A task that is in use.
REFUSED = ("DELETE /api/task-definitions/* answered 400",)


async def seed(world: World) -> None:
    await world.routine("Morning", [SeedTask("Make bed"), SeedTask("Stretch")])
    await world.routine("Evening", [SeedTask("Dishes")])


async def check(world: World) -> None:
    expected = {
        0: ["Dishes", "Make bed", "Stretch"],
        1: ["Dishes", "Make bed", "Stretch"],
        2: ["Dishes", "Stretch"],
        3: ["Dishes"],
    }
    for day, names in expected.items():
        tasks = sorted(task.name for task in await world.tasks(day=day))
        assert tasks == names, (day, tasks)
