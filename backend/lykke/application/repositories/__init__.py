"""Repository protocol interfaces for the application layer.

These protocols define the interface that repositories must implement,
allowing services to depend on abstractions rather than concrete implementations.
"""

from .auth_token_repository import (
    AuthTokenRepositoryReadOnlyProtocol,
    AuthTokenRepositoryReadWriteProtocol,
)
from .brain_dump_repository import (
    BrainDumpRepositoryReadOnlyProtocol,
    BrainDumpRepositoryReadWriteProtocol,
)
from .calendar_entry_repository import (
    CalendarEntryRepositoryReadOnlyProtocol,
    CalendarEntryRepositoryReadWriteProtocol,
)
from .calendar_entry_series_repository import (
    CalendarEntrySeriesRepositoryReadOnlyProtocol,
    CalendarEntrySeriesRepositoryReadWriteProtocol,
)
from .calendar_repository import (
    CalendarRepositoryReadOnlyProtocol,
    CalendarRepositoryReadWriteProtocol,
)
from .credentials_repository import (
    CredentialsRepositoryReadOnlyProtocol,
    CredentialsRepositoryReadWriteProtocol,
)
from .day_repository import (
    DayRepositoryReadOnlyProtocol,
    DayRepositoryReadWriteProtocol,
)
from .day_template_repository import (
    DayTemplateRepositoryReadOnlyProtocol,
    DayTemplateRepositoryReadWriteProtocol,
)
from .device_session_repository import (
    DeviceSessionRepositoryReadOnlyProtocol,
    DeviceSessionRepositoryReadWriteProtocol,
)
from .factoid_repository import (
    FactoidRepositoryReadOnlyProtocol,
    FactoidRepositoryReadWriteProtocol,
)
from .message_repository import (
    MessageRepositoryReadOnlyProtocol,
    MessageRepositoryReadWriteProtocol,
)
from .push_notification_repository import (
    PushNotificationRepositoryReadOnlyProtocol,
    PushNotificationRepositoryReadWriteProtocol,
)
from .push_subscription_repository import (
    PushSubscriptionRepositoryReadOnlyProtocol,
    PushSubscriptionRepositoryReadWriteProtocol,
)
from .routine_definition_repository import (
    RoutineDefinitionRepositoryReadOnlyProtocol,
    RoutineDefinitionRepositoryReadWriteProtocol,
)
from .routine_repository import (
    RoutineRepositoryReadOnlyProtocol,
    RoutineRepositoryReadWriteProtocol,
)
from .settings_repository import (
    SettingsRepositoryReadOnlyProtocol,
    SettingsRepositoryReadWriteProtocol,
)
from .tactic_repository import (
    TacticRepositoryReadOnlyProtocol,
    TacticRepositoryReadWriteProtocol,
)
from .task_definition_repository import (
    TaskDefinitionRepositoryReadOnlyProtocol,
    TaskDefinitionRepositoryReadWriteProtocol,
)
from .task_repository import (
    TaskRepositoryReadOnlyProtocol,
    TaskRepositoryReadWriteProtocol,
)
from .time_block_definition_repository import (
    TimeBlockDefinitionRepositoryReadOnlyProtocol,
    TimeBlockDefinitionRepositoryReadWriteProtocol,
)
from .trigger_repository import (
    TriggerRepositoryReadOnlyProtocol,
    TriggerRepositoryReadWriteProtocol,
)
from .usecase_config_repository import (
    UseCaseConfigRepositoryReadOnlyProtocol,
    UseCaseConfigRepositoryReadWriteProtocol,
)
from .user_check_in_repository import (
    UserCheckInRepositoryReadOnlyProtocol,
    UserCheckInRepositoryReadWriteProtocol,
)

# Exported repository protocols (sorted alphabetically)
__all__ = [
    "AuthTokenRepositoryReadOnlyProtocol",
    "AuthTokenRepositoryReadWriteProtocol",
    "BrainDumpRepositoryReadOnlyProtocol",
    "BrainDumpRepositoryReadWriteProtocol",
    "CalendarEntryRepositoryReadOnlyProtocol",
    "CalendarEntryRepositoryReadWriteProtocol",
    "CalendarEntrySeriesRepositoryReadOnlyProtocol",
    "CalendarEntrySeriesRepositoryReadWriteProtocol",
    "CalendarRepositoryReadOnlyProtocol",
    "CalendarRepositoryReadWriteProtocol",
    "CredentialsRepositoryReadOnlyProtocol",
    "CredentialsRepositoryReadWriteProtocol",
    "DayRepositoryReadOnlyProtocol",
    "DayRepositoryReadWriteProtocol",
    "DayTemplateRepositoryReadOnlyProtocol",
    "DayTemplateRepositoryReadWriteProtocol",
    "DeviceSessionRepositoryReadOnlyProtocol",
    "DeviceSessionRepositoryReadWriteProtocol",
    "FactoidRepositoryReadOnlyProtocol",
    "FactoidRepositoryReadWriteProtocol",
    "MessageRepositoryReadOnlyProtocol",
    "MessageRepositoryReadWriteProtocol",
    "PushNotificationRepositoryReadOnlyProtocol",
    "PushNotificationRepositoryReadWriteProtocol",
    "PushSubscriptionRepositoryReadOnlyProtocol",
    "PushSubscriptionRepositoryReadWriteProtocol",
    "RoutineDefinitionRepositoryReadOnlyProtocol",
    "RoutineDefinitionRepositoryReadWriteProtocol",
    "RoutineRepositoryReadOnlyProtocol",
    "RoutineRepositoryReadWriteProtocol",
    "SettingsRepositoryReadOnlyProtocol",
    "SettingsRepositoryReadWriteProtocol",
    "TacticRepositoryReadOnlyProtocol",
    "TacticRepositoryReadWriteProtocol",
    "TaskDefinitionRepositoryReadOnlyProtocol",
    "TaskDefinitionRepositoryReadWriteProtocol",
    "TaskRepositoryReadOnlyProtocol",
    "TaskRepositoryReadWriteProtocol",
    "TimeBlockDefinitionRepositoryReadOnlyProtocol",
    "TimeBlockDefinitionRepositoryReadWriteProtocol",
    "TriggerRepositoryReadOnlyProtocol",
    "TriggerRepositoryReadWriteProtocol",
    "UserCheckInRepositoryReadOnlyProtocol",
    "UserCheckInRepositoryReadWriteProtocol",
    "UseCaseConfigRepositoryReadOnlyProtocol",
    "UseCaseConfigRepositoryReadWriteProtocol",
]
