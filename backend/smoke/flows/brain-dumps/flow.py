from smoke.world import World


async def seed(world: World) -> None:
    await world.task("Water the plants")


async def check(world: World) -> None:
    assert await world.brain_dumps() == {
        "Gift for Kim": "PUNT",
        "Learn to juggle": "ACTIVE",
        "Late thought": "ACTIVE",
    }
    saved = await world.encrypted_brain_dumps()
    assert all(text.startswith("enc:") for text in saved), saved
