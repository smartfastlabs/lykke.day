"""Check-ins that the LLM makes, with a stand-in for the LLM."""

from dataclasses import replace

import pytest

from lykke.application.commands.brain_dump import (
    ProcessBrainDumpCommand,
    ProcessBrainDumpHandler,
)
from lykke.application.commands.day import ScheduleDayCommand, ScheduleDayHandler
from lykke.application.commands.user_check_in import (
    UserStatusUseCaseCommand,
    UserStatusUseCaseHandler,
)
from lykke.application.gateways.llm_protocol import LLMAssessmentRunResult
from lykke.application.queries.preview_llm_snapshot import (
    PreviewLLMSnapshotHandler,
    PreviewLLMSnapshotQuery,
)
from lykke.core.utils.dates import DayClock
from lykke.domain.entities import BrainDumpEntity
from lykke.domain.value_objects import LLMProvider, UserSettings
from lykke.infrastructure.repositories import UserCheckInRepository
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

_SIGNALS_HEADING = "Score these status signals"


class _LLM:
    """Answers every question the same way, and remembers what was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def create_gateway(self, _provider: LLMProvider) -> _LLM:
        return self

    async def preview_assessment_usecase(self, system, ask, _model, metadata) -> dict:
        _ = metadata
        return {"request_messages": [system, ask]}

    async def preview_usecase(self, _system, ask, _tools, metadata) -> dict:
        _ = metadata
        self.asked.append(ask)
        return {}

    async def run_assessment_usecase(self, _system, ask, model, metadata):
        _ = metadata
        self.asked.append(ask)
        return LLMAssessmentRunResult(
            assessment=model(text=" Steady ", scores={"focus": 70})
        )


@pytest.fixture
def user_settings(user_settings: UserSettings, request) -> UserSettings:
    return replace(user_settings, **getattr(request, "param", {}))


@pytest.fixture
def llm() -> _LLM:
    return _LLM()


@pytest.fixture
def handlers(user_settings, background, pubsub, llm) -> CommandHandlerFactory:
    return CommandHandlerFactory(
        user_settings=user_settings,
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=pubsub, background=background
        ),
        llm_gateway_factory_provider=lambda: llm,
    )


@pytest.fixture
async def _today(handlers, setup_day_templates) -> None:
    await setup_day_templates
    await handlers.create(ScheduleDayHandler).handle(
        ScheduleDayCommand(date=DayClock().today())
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("user_settings", "has_signals"),
    [
        ({"llm_provider": LLMProvider.OPENAI}, True),
        ({"llm_provider": LLMProvider.OPENAI, "status_signals": []}, False),
    ],
    indirect=["user_settings"],
)
async def test_a_check_in_is_saved(handlers, llm, _today, has_signals) -> None:
    await _today

    await handlers.create(UserStatusUseCaseHandler).handle(UserStatusUseCaseCommand())
    snapshot = await handlers.query_factory.create(PreviewLLMSnapshotHandler).handle(
        PreviewLLMSnapshotQuery(usecase="user_status_use_case")
    )

    [check_in] = await UserCheckInRepository().all()
    assert (check_in.text, check_in.scores) == ("Steady", {"focus": 70})
    [asked] = llm.asked
    assert (_SIGNALS_HEADING in asked) is has_signals
    # The preview has to show the same.
    assert snapshot.messages[1] == asked


@pytest.mark.asyncio
async def test_nothing_is_asked_without_a_provider(
    handlers, llm, brain_dump_repo, _today
) -> None:
    await _today
    item = await brain_dump_repo.put(
        BrainDumpEntity(date=DayClock().today(), text="Call mom")
    )

    await handlers.create(UserStatusUseCaseHandler).handle(UserStatusUseCaseCommand())
    await handlers.create(ProcessBrainDumpHandler).handle(
        ProcessBrainDumpCommand(date=item.date, item_id=item.id)
    )

    assert llm.asked == []
    assert await UserCheckInRepository().all() == []
    assert (await brain_dump_repo.get(item.id)).llm_run_result is None
