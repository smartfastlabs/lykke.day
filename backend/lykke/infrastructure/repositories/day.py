from datetime import datetime as dt_datetime, time as dt_time
from typing import Any
from uuid import UUID

from sqlalchemy.sql import Select

from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.infrastructure.database.tables import days_tbl
from lykke.infrastructure.repositories.base.utils import (
    ensure_datetimes_utc,
    filter_init_false_fields,
    normalize_list_fields,
)

from .base import UserScopedBaseRepository


class DayRepository(UserScopedBaseRepository[DayEntity, value_objects.DayQuery]):
    Object = DayEntity
    table = days_tbl
    QueryClass = value_objects.DayQuery

    def build_query(self, query: value_objects.DayQuery) -> Select[tuple]:
        """Build a SQLAlchemy Core select statement from a query object."""
        stmt = super().build_query(query)

        if query.date is not None:
            stmt = stmt.where(self.table.c.date == query.date)

        return stmt

    @staticmethod
    def entity_to_row(day: DayEntity) -> dict[str, Any]:
        """Convert a Day entity to a database row dict."""
        row: dict[str, Any] = {
            "id": day.id,
            "user_id": day.user_id,
            "date": day.date,
            "status": day.status.value,
            "scheduled_at": day.scheduled_at,
            "starts_at": day.starts_at,
            "ends_at": day.ends_at,
            "active_time_block_id": day.active_time_block_id,
        }

        # Always include JSONB fields, even if empty, so that clearing them works
        row["tags"] = [tag.value for tag in day.tags]
        row["template"] = dataclass_to_json_dict(day.template) if day.template else None
        row["time_blocks"] = [dataclass_to_json_dict(tb) for tb in day.time_blocks]
        row["high_level_plan"] = (
            dataclass_to_json_dict(day.high_level_plan) if day.high_level_plan else None
        )

        row["alarms"] = [dataclass_to_json_dict(alarm) for alarm in day.alarms]

        return row

    @classmethod
    def row_to_entity(cls, row: dict[str, Any]) -> DayEntity:
        """Convert a database row dict to a Day entity.

        Overrides base to handle JSONB fields (template) and enum conversion.
        """
        data = normalize_list_fields(dict(row), DayEntity)

        # Convert status string back to enum if needed
        if "status" in data and isinstance(data["status"], str):
            data["status"] = value_objects.DayStatus(data["status"])

        # Convert tags from strings to enums if needed
        if data.get("tags"):
            data["tags"] = [
                value_objects.DayTag(tag) if isinstance(tag, str) else tag
                for tag in data["tags"]
            ]

        # Handle time_blocks - they come as dicts from JSONB
        data["time_blocks"] = [
            value_objects.DayTimeBlock(
                time_block_definition_id=UUID(tb["time_block_definition_id"]),
                start_time=dt_time.fromisoformat(tb["start_time"]),
                end_time=dt_time.fromisoformat(tb["end_time"]),
                name=tb["name"],
                type=value_objects.TimeBlockType(tb["type"]),
                category=value_objects.TimeBlockCategory(tb["category"]),
            )
            for tb in data.get("time_blocks") or []
        ]

        # Handle high_level_plan - it comes as a dict from JSONB
        if data.get("high_level_plan") and isinstance(data["high_level_plan"], dict):
            plan_data = data["high_level_plan"]
            data["high_level_plan"] = value_objects.HighLevelPlan(
                title=plan_data.get("title"),
                text=plan_data.get("text"),
                intentions=plan_data.get("intentions") or [],
            )

        # Handle template - it comes as a dict from JSONB, need to convert to entity
        if data.get("template") and isinstance(data["template"], dict):
            template_data = dict(data["template"])
            # Convert string UUIDs to UUID objects (JSONB stores UUIDs as strings)
            if "id" in template_data and isinstance(template_data["id"], str):
                template_data["id"] = UUID(template_data["id"])
            if "user_id" in template_data and isinstance(template_data["user_id"], str):
                template_data["user_id"] = UUID(template_data["user_id"])

            # Backward compatibility: rename routine_ids -> routine_definition_ids
            if (
                "routine_ids" in template_data
                and "routine_definition_ids" not in template_data
            ):
                template_data["routine_definition_ids"] = template_data.pop(
                    "routine_ids"
                )
            else:
                template_data.pop("routine_ids", None)

            # Convert routine_definition_ids from strings to UUIDs
            if template_data.get("routine_definition_ids"):
                template_data["routine_definition_ids"] = [
                    UUID(routine_definition_id)
                    if isinstance(routine_definition_id, str)
                    else routine_definition_id
                    for routine_definition_id in template_data["routine_definition_ids"]
                ]

            # Convert start/end times from strings to time objects
            if "start_time" in template_data and isinstance(
                template_data["start_time"], str
            ):
                template_data["start_time"] = dt_time.fromisoformat(
                    template_data["start_time"]
                )
            if "end_time" in template_data and isinstance(
                template_data["end_time"], str
            ):
                template_data["end_time"] = dt_time.fromisoformat(
                    template_data["end_time"]
                )

            # Convert time_blocks from dicts to DayTemplateTimeBlock objects
            if template_data.get("time_blocks"):
                template_data["time_blocks"] = [
                    value_objects.DayTemplateTimeBlock(
                        time_block_definition_id=(
                            UUID(tb["time_block_definition_id"])
                            if isinstance(tb["time_block_definition_id"], str)
                            else tb["time_block_definition_id"]
                        ),
                        start_time=(
                            dt_time.fromisoformat(tb["start_time"])
                            if isinstance(tb["start_time"], str)
                            else tb["start_time"]
                        ),
                        end_time=(
                            dt_time.fromisoformat(tb["end_time"])
                            if isinstance(tb["end_time"], str)
                            else tb["end_time"]
                        ),
                        name=tb["name"],
                    )
                    for tb in template_data["time_blocks"]
                ]

            if template_data.get("alarms"):
                template_data["alarms"] = [
                    value_objects.Alarm.from_dict(alarm)
                    for alarm in template_data["alarms"]
                    if isinstance(alarm, dict)
                ]

            if template_data.get("high_level_plan"):
                high_level_plan = template_data.get("high_level_plan")
                if isinstance(high_level_plan, dict):
                    template_data["high_level_plan"] = value_objects.HighLevelPlan(
                        title=high_level_plan.get("title"),
                        text=high_level_plan.get("text"),
                        intentions=high_level_plan.get("intentions") or [],
                    )

            template_data = filter_init_false_fields(template_data, DayTemplateEntity)
            data["template"] = DayTemplateEntity(**template_data)

        # Reminders are now tasks (TaskType.REMINDER); ignore legacy reminders column if present
        data.pop("reminders", None)

        # Handle alarms - it comes as a list of dicts from JSONB, need to convert to Alarm value objects
        if data.get("alarms") and isinstance(data["alarms"], list):
            data["alarms"] = [
                value_objects.Alarm.from_dict(alarm)
                for alarm in data["alarms"]
                if isinstance(alarm, dict)
            ]

        data = filter_init_false_fields(data, DayEntity)
        data = ensure_datetimes_utc(data, keys=("scheduled_at", "starts_at", "ends_at"))
        return DayEntity(**data)
