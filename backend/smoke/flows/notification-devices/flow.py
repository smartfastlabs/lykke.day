from smoke.world import World


async def seed(world: World) -> None:
    await world.meeting("Standup", "10:00")
    await world.meeting("Dentist", "11:00")


async def check(world: World) -> None:
    sent = [
        (world.local_time(push.sent_at), len(push.push_subscription_ids))
        for push in await world.pushes()
        if "Notification" not in push.content
    ]
    # The tablet was taken out at 09:51.
    assert sent == [("09:50", 2), ("09:55", 1), ("10:50", 1), ("10:55", 1)], sent
