from smoke.world import World

# How the app finds out that check-ins aren't set up yet.
REFUSED = ("GET /api/usecase-configs/user_status_use_case answered 404",)


async def seed(world: World) -> None:
    await world.task("Water the plants")


async def check(world: World) -> None:
    signals = {
        signal.slug: signal.description
        for signal in world.user_settings().status_signals
    }
    assert list(signals) == ["mood", "energy", "focus", "back-pain"], signals
    assert signals["back-pain"] == "From sitting too long"

    saved = [
        (world.local_time(check_in.checkin_at), check_in.text, check_in.scores)
        for check_in in await world.check_ins()
    ]
    assert saved == [
        ("09:00", "Slept well", {"mood": 3.5, "back-pain": 11}),
        ("01:15", "Can't sleep", {}),
    ], saved
