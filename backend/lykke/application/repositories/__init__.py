"""Repository protocol interfaces for the application layer.

These protocols define the interface that repositories must implement,
allowing services to depend on abstractions rather than concrete implementations.
"""

from .auth_token_repository import (
    AuthTokenRepositoryReadOnlyProtocol,
    AuthTokenRepositoryReadWriteProtocol,
)
from .bot_personality_repository import (
    BotPersonalityRepositoryReadOnlyProtocol,
    BotPersonalityRepositoryReadWriteProtocol,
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
from .user_check_in_repository import (
    UserCheckInRepositoryReadOnlyProtocol,
    UserCheckInRepositoryReadWriteProtocol,
)
from .usecase_config_repository import (
    UseCaseConfigRepositoryReadOnlyProtocol,
    UseCaseConfigRepositoryReadWriteProtocol,
)

# Exported repository protocols (sorted alphabetically)
__all__ = [
    "AuthTokenRepositoryReadOnlyProtocol",
    "AuthTokenRepositoryReadWriteProtocol",
    "BotPersonalityRepositoryReadOnlyProtocol",
    "BotPersonalityRepositoryReadWriteProtocol",
    "BrainDumpRepositoryReadOnlyProtocol",
    "BrainDumpRepositoryReadWriteProtocol",
    "CalendarEntryRepositoryReadOnlyProtocol",
    "CalendarEntryRepositoryReadWriteProtocol",
    "CalendarEntrySeriesRepositoryReadOnlyProtocol",
    "CalendarEntrySeriesRepositoryReadWriteProtocol",
    "CalendarRepositoryReadOnlyProtocol",
    "CalendarRepositoryReadWriteProtocol",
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
