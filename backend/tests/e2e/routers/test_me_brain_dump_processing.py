"""E2E tests for processing brain dumps in the background."""

from uuid import UUID

import pytest

from lykke.application.commands.brain_dump import ProcessBrainDumpCommand
from lykke.core.utils.dates import get_current_date
from tests.e2e.conftest import schedule_day_for_user


@pytest.mark.asyncio
async def test_add_brain_dump_starts_processing(
    authenticated_client, background
) -> None:
    client, user = await authenticated_client()
    today = get_current_date(user.settings.timezone)
    await schedule_day_for_user(user.id, today)

    response = client.post(
        "/me/today/brain-dump",
        params={"text": "Need to follow up on the proposal"},
    )

    assert response.status_code == 200
    assert background.commands == [
        ProcessBrainDumpCommand(date=today, item_id=UUID(response.json()["id"]))
    ]
