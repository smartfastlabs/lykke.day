"""Repositories inside and outside of a unit of work."""

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity
from lykke.infrastructure.database.transaction import get_transaction_connection
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repositories import DayRepository
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory


@pytest.fixture
def uow_factory() -> SqlAlchemyUnitOfWorkFactory:
    return SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway())


@pytest.fixture
def day(test_date) -> DayEntity:
    return DayEntity(date=test_date, status=value_objects.DayStatus.SCHEDULED)


@pytest.mark.asyncio
async def test_repositories_work_without_a_unit_of_work(day) -> None:
    await DayRepository().put(day)

    saved = await DayRepository().get(DayEntity.id_from_date(day.date))
    assert saved.status == value_objects.DayStatus.SCHEDULED


@pytest.mark.asyncio
async def test_repositories_join_the_unit_of_work(day, uow_factory) -> None:
    async with uow_factory.create():
        connection = get_transaction_connection()
        assert connection is not None
        await DayRepository().put(day)
        assert (await DayRepository().get(day.id)).status == day.status

        async with uow_factory.create():
            assert get_transaction_connection() is connection
            day.status = value_objects.DayStatus.UNSCHEDULED
            await DayRepository().put(day)

    assert get_transaction_connection() is None
    saved = await DayRepository().get(day.id)
    assert saved.status == value_objects.DayStatus.UNSCHEDULED


@pytest.mark.asyncio
@pytest.mark.parametrize("nested", [True, False])
async def test_a_failure_undoes_everything(day, uow_factory, nested: bool) -> None:
    with pytest.raises(ValueError, match="No"):
        async with uow_factory.create():
            await DayRepository().put(day)
            if nested:
                async with uow_factory.create():
                    raise ValueError("No")
            raise ValueError("No")

    with pytest.raises(NotFoundError):
        await DayRepository().get(day.id)
