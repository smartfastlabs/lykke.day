"""Repository factories for handlers (non-transactional).

These factories provide read-only repository collections that manage their own
connections (i.e., they are not bound to a Unit of Work transaction).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    BrainDumpRepository,
    CalendarEntryRepository,
    CalendarEntrySeriesRepository,
    CalendarRepository,
    CredentialsRepository,
    DayRepository,
    DayTemplateRepository,
    DeviceSessionRepository,
    FactoidRepository,
    MessageRepository,
    PushNotificationRepository,
    PushSubscriptionRepository,
    RoutineDefinitionRepository,
    RoutineRepository,
    SettingsRepository,
    TacticRepository,
    TaskDefinitionRepository,
    TaskRepository,
    TimeBlockDefinitionRepository,
    TriggerRepository,
    UseCaseConfigRepository,
    UserCheckInRepository,
)

if TYPE_CHECKING:
    from lykke.application.repositories import (
        AuthTokenRepositoryReadOnlyProtocol,
        BrainDumpRepositoryReadOnlyProtocol,
        CalendarEntryRepositoryReadOnlyProtocol,
        CalendarEntrySeriesRepositoryReadOnlyProtocol,
        CalendarRepositoryReadOnlyProtocol,
        CredentialsRepositoryReadOnlyProtocol,
        DayRepositoryReadOnlyProtocol,
        DayTemplateRepositoryReadOnlyProtocol,
        DeviceSessionRepositoryReadOnlyProtocol,
        FactoidRepositoryReadOnlyProtocol,
        MessageRepositoryReadOnlyProtocol,
        PushNotificationRepositoryReadOnlyProtocol,
        PushSubscriptionRepositoryReadOnlyProtocol,
        RoutineDefinitionRepositoryReadOnlyProtocol,
        RoutineRepositoryReadOnlyProtocol,
        SettingsRepositoryReadOnlyProtocol,
        TacticRepositoryReadOnlyProtocol,
        TaskDefinitionRepositoryReadOnlyProtocol,
        TaskRepositoryReadOnlyProtocol,
        TimeBlockDefinitionRepositoryReadOnlyProtocol,
        TriggerRepositoryReadOnlyProtocol,
        UseCaseConfigRepositoryReadOnlyProtocol,
        UserCheckInRepositoryReadOnlyProtocol,
    )
    from lykke.application.unit_of_work import ReadOnlyRepositories


class SqlAlchemyReadOnlyRepositories:
    """SQLAlchemy implementation of ReadOnlyRepositories.

    Provides read-only access to repositories without write capabilities.
    Each repository manages its own database connections for read operations.
    """

    def __init__(self) -> None:
        self.auth_token_ro_repo = cast(
            "AuthTokenRepositoryReadOnlyProtocol",
            AuthTokenRepository(),
        )
        self.calendar_ro_repo = cast(
            "CalendarRepositoryReadOnlyProtocol",
            CalendarRepository(),
        )
        self.credentials_ro_repo = cast(
            "CredentialsRepositoryReadOnlyProtocol",
            CredentialsRepository(),
        )
        self.settings_ro_repo = cast(
            "SettingsRepositoryReadOnlyProtocol",
            SettingsRepository(),
        )
        self.day_ro_repo = cast("DayRepositoryReadOnlyProtocol", DayRepository())
        self.day_template_ro_repo = cast(
            "DayTemplateRepositoryReadOnlyProtocol",
            DayTemplateRepository(),
        )
        self.device_session_ro_repo = cast(
            "DeviceSessionRepositoryReadOnlyProtocol",
            DeviceSessionRepository(),
        )
        self.calendar_entry_ro_repo = cast(
            "CalendarEntryRepositoryReadOnlyProtocol",
            CalendarEntryRepository(),
        )
        self.calendar_entry_series_ro_repo = cast(
            "CalendarEntrySeriesRepositoryReadOnlyProtocol",
            CalendarEntrySeriesRepository(),
        )
        self.push_subscription_ro_repo = cast(
            "PushSubscriptionRepositoryReadOnlyProtocol",
            PushSubscriptionRepository(),
        )
        self.routine_definition_ro_repo = cast(
            "RoutineDefinitionRepositoryReadOnlyProtocol",
            RoutineDefinitionRepository(),
        )
        self.routine_ro_repo = cast(
            "RoutineRepositoryReadOnlyProtocol",
            RoutineRepository(),
        )
        self.tactic_ro_repo = cast(
            "TacticRepositoryReadOnlyProtocol",
            TacticRepository(),
        )
        self.task_definition_ro_repo = cast(
            "TaskDefinitionRepositoryReadOnlyProtocol",
            TaskDefinitionRepository(),
        )
        self.task_ro_repo = cast("TaskRepositoryReadOnlyProtocol", TaskRepository())
        self.time_block_definition_ro_repo = cast(
            "TimeBlockDefinitionRepositoryReadOnlyProtocol",
            TimeBlockDefinitionRepository(),
        )
        self.trigger_ro_repo = cast(
            "TriggerRepositoryReadOnlyProtocol",
            TriggerRepository(),
        )
        self.usecase_config_ro_repo = cast(
            "UseCaseConfigRepositoryReadOnlyProtocol",
            UseCaseConfigRepository(),
        )
        self.user_check_in_ro_repo = cast(
            "UserCheckInRepositoryReadOnlyProtocol",
            UserCheckInRepository(),
        )

        # Chatbot-related repositories
        self.brain_dump_ro_repo = cast(
            "BrainDumpRepositoryReadOnlyProtocol",
            BrainDumpRepository(),
        )
        self.message_ro_repo = cast(
            "MessageRepositoryReadOnlyProtocol",
            MessageRepository(),
        )
        self.factoid_ro_repo = cast(
            "FactoidRepositoryReadOnlyProtocol",
            FactoidRepository(),
        )

        self.push_notification_ro_repo = cast(
            "PushNotificationRepositoryReadOnlyProtocol",
            PushNotificationRepository(),
        )


class SqlAlchemyReadOnlyRepositoryFactory:
    """Factory for creating SqlAlchemyReadOnlyRepositories instances."""

    def create(self) -> ReadOnlyRepositories:
        return SqlAlchemyReadOnlyRepositories()
