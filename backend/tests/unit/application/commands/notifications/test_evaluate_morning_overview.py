"""Unit tests for MorningOverviewHandler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date as dt_date, datetime, time, timedelta
from typing import Any

import pytest
from freezegun import freeze_time

from lykke.application.commands.notifications import (
    MorningOverviewCommand,
    MorningOverviewHandler,
)
from lykke.application.gateways.llm_protocol import LLMTool, LLMToolRunResult
from lykke.application.llm.mixin import LLMRunSnapshotContext
from lykke.application.queries.compute_task_risk import TaskRiskResult, TaskRiskScore
from lykke.application.repositories import PushNotificationRepositoryReadOnlyProtocol
from lykke.core.config import app_config
from lykke.domain import value_objects
from lykke.domain.entities import (
    DayEntity,
    DayTemplateEntity,
    PushSubscriptionEntity,
    TaskEntity,
)
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_push_subscription_repo_double,
    create_read_only_repos_double,
    create_repo_double,
    create_uow_double,
    create_uow_factory_double,
)

A_MINUTE_AGO = datetime.now(UTC) - timedelta(minutes=1)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


class _LLMGateway:
    async def run_usecase(
        self,
        system_prompt: str,
        ask_prompt: str,
        tools: list[LLMTool],
        metadata: dict[str, Any] | None = None,
    ) -> LLMToolRunResult | None:
        _ = system_prompt
        _ = ask_prompt
        _ = tools
        _ = metadata
        return None

    async def preview_usecase(
        self,
        system_prompt: str,
        ask_prompt: str,
        tools: list[LLMTool],
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        _ = tools
        _ = metadata
        return {
            "request_messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": ask_prompt},
            ],
            "request_tools": [],
            "request_tool_choice": "auto",
            "request_model_params": {},
        }


class _LLMGatewayFactory:
    def create_gateway(self, provider: value_objects.LLMProvider) -> _LLMGateway:
        _ = provider
        return _LLMGateway()


@dataclass
class _PromptContextHandler:
    prompt_context: value_objects.LLMPromptContext

    async def handle(self, _: Any) -> value_objects.LLMPromptContext:
        return self.prompt_context


@dataclass
class _TaskRiskHandler:
    result: TaskRiskResult

    async def handle(self, _: Any) -> TaskRiskResult:
        return self.result


@dataclass
class _Recorder:
    commands: list[object]

    async def handle(self, command: object) -> None:
        self.commands.append(command)


def _build_prompt_context() -> value_objects.LLMPromptContext:
    template = DayTemplateEntity(slug="default")
    day = DayEntity.create_for_date(dt_date(2025, 11, 27), template)
    return value_objects.LLMPromptContext(
        day=day,
        tasks=[],
        calendar_entries=[],
        brain_dumps=[],
        messages=[],
        push_notifications=[],
    )


def _build_subscription() -> PushSubscriptionEntity:
    return PushSubscriptionEntity(
        endpoint="https://example.com/push/overview",
        p256dh="p256dh",
        auth="auth",
    )


@pytest.mark.asyncio
async def test_morning_overview_skips_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(create_read_only_repos_double()),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=_build_prompt_context()
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = _Recorder(commands=[])

    called = False

    async def run_llm_side_effect() -> None:
        nonlocal called
        called = True

    handler.run_llm = run_llm_side_effect  # type: ignore[method-assign]
    monkeypatch.setitem(vars(app_config), "SMART_NOTIFICATIONS_ENABLED", False)

    await handler.handle(MorningOverviewCommand(since=A_MINUTE_AGO))

    assert called is False


@pytest.mark.asyncio
async def test_morning_overview_skips_without_llm_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    handler_settings = value_objects.UserSettings()
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double()
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=_build_prompt_context()
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = _Recorder(commands=[])
    monkeypatch.setitem(vars(app_config), "SMART_NOTIFICATIONS_ENABLED", True)

    await handler.handle(MorningOverviewCommand(since=A_MINUTE_AGO))


@pytest.mark.asyncio
async def test_morning_overview_skips_without_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    handler_settings = value_objects.UserSettings(
            llm_provider=value_objects.LLMProvider.OPENAI,
            timezone="UTC",
        )
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double()
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=_build_prompt_context()
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = _Recorder(commands=[])

    called = False

    async def run_llm_side_effect() -> None:
        nonlocal called
        called = True

    handler.run_llm = run_llm_side_effect  # type: ignore[method-assign]
    monkeypatch.setitem(vars(app_config), "SMART_NOTIFICATIONS_ENABLED", True)

    await handler.handle(MorningOverviewCommand(since=A_MINUTE_AGO))

    assert called is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("last_checked", "now", "already_sent", "expected"),
    [
        (time(7, 59), time(8, 0), False, True),
        (time(7, 58), time(7, 59), False, False),
        (time(8, 0), time(8, 1), False, False),
        # The machine woke up later.
        (time(6, 0), time(9, 30), False, True),
        (time(6, 0), time(9, 30), True, False),
        (time(6, 0), time(15, 0), False, False),
    ],
)
async def test_morning_overview_runs_once_when_its_time_came(
    monkeypatch: pytest.MonkeyPatch,
    last_checked: time,
    now: time,
    already_sent: bool,
    expected: bool,
) -> None:
    today = dt_date(2025, 11, 27)
    handler_settings = UserSettings(
        llm_provider=value_objects.LLMProvider.OPENAI,
        morning_overview_time=time(8, 0),
        timezone="UTC",
    )
    push_notification_repo = create_repo_double(PushNotificationRepositoryReadOnlyProtocol)

    async def search(_: object) -> list[object]:
        return [object()] if already_sent else []

    push_notification_repo.search = search
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(push_notification_repo=push_notification_repo)
        ),
    )
    called = False

    async def run_llm_side_effect() -> None:
        nonlocal called
        called = True

    handler.run_llm = run_llm_side_effect  # type: ignore[method-assign]
    monkeypatch.setitem(vars(app_config), "SMART_NOTIFICATIONS_ENABLED", True)

    with freeze_time(datetime.combine(today, now, tzinfo=UTC)):
        await handler.handle(
            MorningOverviewCommand(
                since=datetime.combine(today, last_checked, tzinfo=UTC)
            )
        )

    assert called is expected


@pytest.mark.asyncio
async def test_morning_overview_build_prompt_input_includes_risk_data() -> None:
    template = DayTemplateEntity(slug="default")
    day = DayEntity.create_for_date(dt_date(2025, 11, 27), template)
    task = TaskEntity(
        scheduled_date=day.date,
        name="Draft report",
        status=value_objects.TaskStatus.READY,
        type=value_objects.TaskType.WORK,
        category=value_objects.TaskCategory.WORK,
        frequency=value_objects.TaskFrequency.ONCE,
    )
    prompt_context = value_objects.LLMPromptContext(
        day=day,
        tasks=[task],
        calendar_entries=[],
        brain_dumps=[],
        messages=[],
        push_notifications=[],
    )

    risk_result = TaskRiskResult(
        high_risk_tasks=[
            TaskRiskScore(
                task_id=task.id,
                completion_rate=42.1,
                risk_reason="low completion rate",
            )
        ]
    )
    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(create_read_only_repos_double()),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(result=risk_result)
    handler.send_push_notification_handler = _Recorder(commands=[])

    result = await handler.build_prompt_input(day.date)

    assert result.prompt_context == prompt_context
    high_risk_tasks = result.extra_template_vars["high_risk_tasks"]
    assert high_risk_tasks[0]["name"] == "Draft report"
    assert high_risk_tasks[0]["completion_rate"] == 42.1


@pytest.mark.asyncio
async def test_morning_overview_build_prompt_input_skips_unrated_tasks() -> None:
    template = DayTemplateEntity(slug="default")
    day = DayEntity.create_for_date(dt_date(2025, 11, 27), template)
    task = TaskEntity(
        scheduled_date=day.date,
        name="Low risk",
        status=value_objects.TaskStatus.READY,
        type=value_objects.TaskType.WORK,
        category=value_objects.TaskCategory.WORK,
        frequency=value_objects.TaskFrequency.ONCE,
    )
    prompt_context = value_objects.LLMPromptContext(
        day=day,
        tasks=[task],
        calendar_entries=[],
        brain_dumps=[],
        messages=[],
        push_notifications=[],
    )

    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(create_read_only_repos_double()),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = _Recorder(commands=[])

    result = await handler.build_prompt_input(day.date)

    assert result.extra_template_vars["high_risk_tasks"] == []


@pytest.mark.asyncio
async def test_morning_overview_tool_creates_skipped_notification() -> None:
    prompt_context = _build_prompt_context()
    uow = create_uow_double()
    push_subscription_repo = create_push_subscription_repo_double()
    send_recorder = _Recorder(commands=[])
    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(uow),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(
                push_subscription_repo=push_subscription_repo
            )
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = send_recorder
    handler._llm_snapshot_context = LLMRunSnapshotContext(
        prompt_context=prompt_context,
        current_time=datetime(2025, 11, 27, 9, 0, tzinfo=UTC),
        llm_provider=value_objects.LLMProvider.OPENAI,
        system_prompt="system",
    )

    async def no_subscriptions() -> list[PushSubscriptionEntity]:
        return []

    push_subscription_repo.all = no_subscriptions

    tools = handler.build_tools(
        current_time=datetime.now(UTC),
        prompt_context=prompt_context,
        llm_provider=value_objects.LLMProvider.OPENAI,
    )
    tool = tools[0]

    await tool.callback(should_notify=True, message="Morning plan", priority="high")

    assert len(uow.created) == 1
    notification = uow.created[0]
    assert notification.status == "skipped"
    assert notification.error_message == "no_subscriptions"
    assert notification.triggered_by == "morning_overview"
    assert notification.llm_snapshot is not None
    assert send_recorder.commands == []


@pytest.mark.asyncio
async def test_morning_overview_tool_skips_when_llm_declines() -> None:
    prompt_context = _build_prompt_context()
    uow = create_uow_double()
    push_subscription_repo = create_push_subscription_repo_double()
    send_recorder = _Recorder(commands=[])
    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(uow),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(
                push_subscription_repo=push_subscription_repo
            )
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = send_recorder

    tools = handler.build_tools(
        current_time=datetime.now(UTC),
        prompt_context=prompt_context,
        llm_provider=value_objects.LLMProvider.OPENAI,
    )
    tool = tools[0]

    await tool.callback(should_notify=False, message="No thanks", priority="low")

    assert uow.created == []
    assert send_recorder.commands == []


@pytest.mark.asyncio
async def test_morning_overview_tool_sends_notification() -> None:
    prompt_context = _build_prompt_context()
    push_subscription_repo = create_push_subscription_repo_double()
    subscription = _build_subscription()
    send_recorder = _Recorder(commands=[])

    async def return_subscriptions() -> list[PushSubscriptionEntity]:
        return [subscription]

    push_subscription_repo.all = return_subscriptions
    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(
                push_subscription_repo=push_subscription_repo
            )
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = send_recorder

    tools = handler.build_tools(
        current_time=datetime.now(UTC),
        prompt_context=prompt_context,
        llm_provider=value_objects.LLMProvider.OPENAI,
    )
    tool = tools[0]

    await tool.callback(should_notify=True, message="Morning plan", priority="high")

    assert len(send_recorder.commands) == 1
    command = send_recorder.commands[0]
    assert command.subscriptions == [subscription]
    assert command.message == "Morning plan"


@pytest.mark.asyncio
async def test_morning_overview_tool_handles_send_errors() -> None:
    prompt_context = _build_prompt_context()
    push_subscription_repo = create_push_subscription_repo_double()
    subscription = _build_subscription()

    async def return_subscriptions() -> list[PushSubscriptionEntity]:
        return [subscription]

    push_subscription_repo.all = return_subscriptions

    send_recorder = _Recorder(commands=[])

    async def raise_send(_: object) -> None:
        raise RuntimeError("send failed")

    send_recorder.handle = raise_send

    handler_settings = UserSettings(name="Test")
    handler = MorningOverviewHandler(
        user_settings=handler_settings,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(
                push_subscription_repo=push_subscription_repo
            )
        ),
    )
    handler.llm_gateway_factory = _LLMGatewayFactory()
    handler.get_llm_prompt_context_handler = _PromptContextHandler(
        prompt_context=prompt_context
    )
    handler.compute_task_risk_handler = _TaskRiskHandler(
        TaskRiskResult(high_risk_tasks=[])
    )
    handler.send_push_notification_handler = send_recorder

    tools = handler.build_tools(
        current_time=datetime.now(UTC),
        prompt_context=prompt_context,
        llm_provider=value_objects.LLMProvider.OPENAI,
    )
    tool = tools[0]

    await tool.callback(should_notify=True, message="Morning plan", priority="high")
    await tool.callback(should_notify=True, message="Morning plan", priority="high")
