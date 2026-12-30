"""The path a new owner takes: set up on the machine, sign in, plan a day."""

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from lykke.core.utils.dates import get_current_date
from lykke.infrastructure.repositories import DayRepository, DayTemplateRepository
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from tests.e2e.conftest import schedule_day_for_user


@pytest.mark.asyncio
async def test_full_user_flow_e2e(test_client: TestClient, owner_password):
    password = await owner_password()

    login = test_client.post("/auth/login", json={"password": password})
    assert login.status_code == 204, login.text
    me = test_client.get("/me").json()

    owner = await UnauthenticatedIdentityAccess().get_user_by_id(UUID(me["id"]))
    assert owner is not None
    templates = await DayTemplateRepository(user=owner).all()
    assert {t.slug for t in templates} == {"default", "workday", "weekday", "weekend"}

    await schedule_day_for_user(owner.id, get_current_date())

    [day] = await DayRepository(user=owner).all()
    assert day.user_id == owner.id
    assert day.template is not None
    assert day.template.id in {t.id for t in templates}
