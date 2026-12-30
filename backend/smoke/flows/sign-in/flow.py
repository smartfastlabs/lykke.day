from smoke.world import World

REFUSED = (
    "GET /api/settings answered 401",
    "POST /api/auth/login answered 401",
)


async def seed(world: World) -> None:
    await world.task("Water plants")


async def make_login(world: World) -> None:
    world.make_login("k7m2-p9xd")


async def check(world: World) -> None:
    devices = await world.signed_in_devices()
    assert devices == ["Phone"], devices
