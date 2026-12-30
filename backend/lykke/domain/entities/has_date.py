from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as dt_date
from typing import cast
from uuid import UUID

from .day import DayEntity


@dataclass(kw_only=True)
class HasDateMixin:
    """Shared day-scoped fields/behavior for entities."""

    day_id: UUID = field(default=None)  # type: ignore[assignment]

    def resolve_day_id(self) -> UUID:
        """Return day_id, computing it from the date when missing."""
        current_day_id = cast(UUID | None, object.__getattribute__(self, "day_id"))
        if current_day_id is not None:
            return current_day_id

        date_value = getattr(self, "date", None)
        if not isinstance(date_value, dt_date):
            raise ValueError("HasDateMixin requires `date` to resolve day_id")

        self.day_id = DayEntity.id_from_date(date_value)
        return self.day_id
