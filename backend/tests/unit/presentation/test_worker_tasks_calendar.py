"""Unit tests for calendar worker tasks."""

from datetime import timedelta
from uuid import uuid4

import pytest

from lykke.application.commands.calendar import SyncAllCalendarsCommand
from lykke.infrastructure.calendar_sync_lock import calendar_sync_lock
from lykke.presentation.workers.tasks import calendar as calendar_tasks
from tests.unit.presentation.worker_task_helpers import (
    create_gateway_recorder,
    create_handler_recorder,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("only_if_stale", "max_age"), [(False, None), (True, timedelta(minutes=1))]
)
async def test_sync_calendars_task_calls_handler(only_if_stale, max_age) -> None:
    gateway, gateway_state = create_gateway_recorder()
    handler, handler_calls = create_handler_recorder()

    await calendar_tasks.sync_calendars_task(
        user_id=uuid4(),
        only_if_stale=only_if_stale,
        handler=handler,
        pubsub_gateway=gateway,
    )

    assert handler_calls == [SyncAllCalendarsCommand(max_age=max_age)]
    assert gateway_state["closed"] is True


@pytest.mark.asyncio
async def test_syncs_do_not_overlap() -> None:
    user_id = uuid4()
    gateway, _ = create_gateway_recorder()
    handler, handler_calls = create_handler_recorder()

    async with calendar_sync_lock(user_id) as acquired:
        assert acquired
        await calendar_tasks.sync_calendars_task(
            user_id=user_id, handler=handler, pubsub_gateway=gateway
        )
        assert not handler_calls

    # Free again once the first one is done.
    async with calendar_sync_lock(user_id) as acquired:
        assert acquired
