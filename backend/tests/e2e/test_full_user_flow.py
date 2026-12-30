"""The path a new install takes: set up on the machine, sign in, plan a day."""

import pytest
from fastapi.testclient import TestClient

from lykke.core.utils.dates import get_current_date
from lykke.infrastructure.repositories import DayRepository, DayTemplateRepository
from tests.e2e.conftest import schedule_day


@pytest.mark.asyncio
async def test_full_user_flow_e2e(test_client: TestClient, set_up):
    password = await set_up()

    login = test_client.post("/auth/login", json={"password": password})
    assert login.status_code == 204, login.text
    assert test_client.get("/settings").json()["name"] == "Sam"

    templates = await DayTemplateRepository().all()
    assert {t.slug for t in templates} == {"default", "workday", "weekday", "weekend"}

    await schedule_day(get_current_date())

    [day] = await DayRepository().all()
    assert day.template is not None
    assert day.template.id in {t.id for t in templates}
