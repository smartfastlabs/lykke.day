"""API response schemas (DTOs) for decoupling domain entities from presentation layer."""

from .action import ActionSchema
from .alarm import AlarmPresetSchema, AlarmSchema
from .auth import (
    DeviceSessionSchema,
    DeviceSessionUpdateSchema,
    LoginCodeSchema,
    LoginSchema,
)
from .base_personality import BasePersonalitySchema
from .brain_dump import BrainDumpCreateSchema, BrainDumpSchema, BrainDumpUpdateSchema
from .calendar import (
    CalendarCreateSchema,
    CalendarSchema,
    CalendarUpdateSchema,
    SyncCalendarsRequestSchema,
)
from .calendar_entry import (
    CalendarEntryCreateSchema,
    CalendarEntrySchema,
    CalendarEntryUpdateSchema,
)
from .calendar_entry_series import (
    CalendarEntrySeriesSchema,
    CalendarEntrySeriesUpdateSchema,
)
from .day import DaySchema, DayUpdateSchema
from .day_context import DayContextSchema
from .day_template import (
    DayTemplateCreateSchema,
    DayTemplateRoutineDefinitionCreateSchema,
    DayTemplateSchema,
    DayTemplateTimeBlockCreateSchema,
    DayTemplateTimeBlockSchema,
    DayTemplateUpdateSchema,
)
from .factoid import FactoidCreateSchema, FactoidSchema, FactoidUpdateSchema
from .high_level_plan import HighLevelPlanSchema
from .llm import LLMRunResultSnapshotSchema, SystemPromptPreviewSchema
from .message import MessageSchema, SendMessageRequestSchema, SendMessageResponseSchema
from .pagination import PagedResponseSchema
from .push_notification import PushNotificationSchema
from .push_subscription import (
    ApplicationServerKeySchema,
    PushSubscriptionCreateSchema,
    PushSubscriptionKeysSchema,
    PushSubscriptionSchema,
    PushSubscriptionUpdateSchema,
    SubscriptionTestPushSchema,
    TestPushSchema,
)
from .query import QuerySchema
from .routine import RoutineSchema
from .routine_definition import (
    RoutineDefinitionCreateSchema,
    RoutineDefinitionSchema,
    RoutineDefinitionTaskCreateSchema,
    RoutineDefinitionTaskUpdateSchema,
    RoutineDefinitionUpdateSchema,
    TimeWindowSchema,
)
from .settings import (
    CalendarEntryNotificationRuleSchema,
    CalendarEntryNotificationSettingsSchema,
    SettingsSchema,
    SettingsUpdateSchema,
    StatusSignalGoalSchema,
    StatusSignalSchema,
)
from .tactic import TacticCreateSchema, TacticSchema, TacticUpdateSchema
from .task import AdhocTaskCreateSchema, TaskRescheduleSchema, TaskSchema
from .task_definition import (
    TaskDefinitionCreateSchema,
    TaskDefinitionSchema,
    TaskDefinitionUpdateSchema,
)
from .time_block_definition import (
    TimeBlockDefinitionCreateSchema,
    TimeBlockDefinitionSchema,
    TimeBlockDefinitionUpdateSchema,
)
from .trigger import (
    TriggerCreateSchema,
    TriggerSchema,
    TriggerTacticsUpdateSchema,
    TriggerUpdateSchema,
)
from .usecase_config import (
    NotificationUseCaseConfigSchema,
    UserStatusCheckInPreviewSchema,
)
from .user_check_in import UserCheckInCreateSchema, UserCheckInSchema
from .websocket_message import (
    EntityChangeSchema,
    WebSocketConnectionAckSchema,
    WebSocketErrorSchema,
    WebSocketMessageEventSchema,
    WebSocketSyncRequestSchema,
    WebSocketSyncResponseSchema,
    WebSocketUserMessageSchema,
)

# Rebuild models with forward references after all classes are defined
CalendarCreateSchema.model_rebuild()
CalendarSchema.model_rebuild()
CalendarEntryCreateSchema.model_rebuild()
CalendarEntrySchema.model_rebuild()
CalendarEntryUpdateSchema.model_rebuild()
CalendarUpdateSchema.model_rebuild()
CalendarEntrySeriesSchema.model_rebuild()
CalendarEntrySeriesUpdateSchema.model_rebuild()
DaySchema.model_rebuild()
DayTemplateCreateSchema.model_rebuild()
DayTemplateRoutineDefinitionCreateSchema.model_rebuild()
DayTemplateSchema.model_rebuild()
DayTemplateUpdateSchema.model_rebuild()
DayUpdateSchema.model_rebuild()
HighLevelPlanSchema.model_rebuild()
TaskSchema.model_rebuild()
AdhocTaskCreateSchema.model_rebuild()
TaskRescheduleSchema.model_rebuild()
TaskDefinitionUpdateSchema.model_rebuild()
TacticSchema.model_rebuild()
DayContextSchema.model_rebuild()
AlarmSchema.model_rebuild()
AlarmPresetSchema.model_rebuild()
BrainDumpSchema.model_rebuild()
BrainDumpCreateSchema.model_rebuild()
BrainDumpUpdateSchema.model_rebuild()
RoutineDefinitionSchema.model_rebuild()
RoutineDefinitionTaskCreateSchema.model_rebuild()
RoutineDefinitionTaskUpdateSchema.model_rebuild()
TimeWindowSchema.model_rebuild()
RoutineDefinitionUpdateSchema.model_rebuild()
RoutineSchema.model_rebuild()
SettingsSchema.model_rebuild()
SettingsUpdateSchema.model_rebuild()
StatusSignalSchema.model_rebuild()
StatusSignalGoalSchema.model_rebuild()
UserCheckInSchema.model_rebuild()
UserCheckInCreateSchema.model_rebuild()
PushSubscriptionCreateSchema.model_rebuild()
PushSubscriptionKeysSchema.model_rebuild()
PushSubscriptionSchema.model_rebuild()
PushSubscriptionUpdateSchema.model_rebuild()
PushNotificationSchema.model_rebuild()
TimeBlockDefinitionCreateSchema.model_rebuild()
TimeBlockDefinitionSchema.model_rebuild()
TimeBlockDefinitionUpdateSchema.model_rebuild()
TriggerSchema.model_rebuild()
TriggerTacticsUpdateSchema.model_rebuild()
MessageSchema.model_rebuild()
SendMessageRequestSchema.model_rebuild()
SendMessageResponseSchema.model_rebuild()
BasePersonalitySchema.model_rebuild()
WebSocketUserMessageSchema.model_rebuild()
WebSocketMessageEventSchema.model_rebuild()
WebSocketConnectionAckSchema.model_rebuild()
WebSocketErrorSchema.model_rebuild()
EntityChangeSchema.model_rebuild()
WebSocketSyncRequestSchema.model_rebuild()
WebSocketSyncResponseSchema.model_rebuild()

__all__ = [
    "ApplicationServerKeySchema",
    "ActionSchema",
    "AdhocTaskCreateSchema",
    "AlarmPresetSchema",
    "AlarmSchema",
    "BasePersonalitySchema",
    "BrainDumpCreateSchema",
    "BrainDumpSchema",
    "BrainDumpUpdateSchema",
    "CalendarCreateSchema",
    "CalendarEntryNotificationRuleSchema",
    "CalendarEntryNotificationSettingsSchema",
    "StatusSignalGoalSchema",
    "StatusSignalSchema",
    "CalendarEntryCreateSchema",
    "CalendarEntrySchema",
    "CalendarEntrySeriesSchema",
    "CalendarEntrySeriesUpdateSchema",
    "CalendarEntryUpdateSchema",
    "CalendarSchema",
    "CalendarUpdateSchema",
    "DayContextSchema",
    "DaySchema",
    "DayTemplateCreateSchema",
    "DayTemplateRoutineDefinitionCreateSchema",
    "DayTemplateSchema",
    "DayTemplateTimeBlockCreateSchema",
    "DayTemplateTimeBlockSchema",
    "DayTemplateUpdateSchema",
    "DayUpdateSchema",
    "EntityChangeSchema",
    "FactoidCreateSchema",
    "FactoidSchema",
    "FactoidUpdateSchema",
    "HighLevelPlanSchema",
    "LLMRunResultSnapshotSchema",
    "MessageSchema",
    "NotificationUseCaseConfigSchema",
    "UserStatusCheckInPreviewSchema",
    "PagedResponseSchema",
    "PushNotificationSchema",
    "PushSubscriptionCreateSchema",
    "PushSubscriptionKeysSchema",
    "PushSubscriptionSchema",
    "PushSubscriptionUpdateSchema",
    "QuerySchema",
    "RoutineDefinitionCreateSchema",
    "RoutineDefinitionSchema",
    "RoutineDefinitionTaskCreateSchema",
    "RoutineDefinitionTaskUpdateSchema",
    "RoutineDefinitionUpdateSchema",
    "RoutineSchema",
    "SendMessageRequestSchema",
    "SendMessageResponseSchema",
    "SubscriptionTestPushSchema",
    "SyncCalendarsRequestSchema",
    "SystemPromptPreviewSchema",
    "TacticCreateSchema",
    "TacticSchema",
    "TacticUpdateSchema",
    "TaskDefinitionCreateSchema",
    "TaskDefinitionSchema",
    "TaskDefinitionUpdateSchema",
    "TaskRescheduleSchema",
    "TaskSchema",
    "TestPushSchema",
    "TimeBlockDefinitionCreateSchema",
    "TimeBlockDefinitionSchema",
    "TimeBlockDefinitionUpdateSchema",
    "TimeWindowSchema",
    "TriggerCreateSchema",
    "TriggerSchema",
    "TriggerTacticsUpdateSchema",
    "TriggerUpdateSchema",
    "UserCheckInCreateSchema",
    "UserCheckInSchema",
    "SettingsSchema",
    "SettingsUpdateSchema",
    "WebSocketConnectionAckSchema",
    "WebSocketErrorSchema",
    "WebSocketMessageEventSchema",
    "WebSocketSyncRequestSchema",
    "WebSocketSyncResponseSchema",
    "WebSocketUserMessageSchema",
]
