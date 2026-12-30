"""Date and time utility functions."""

import datetime
from dataclasses import dataclass
from datetime import UTC
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def ensure_utc(dt: datetime.datetime | str | None) -> datetime.datetime | None:
    """Return a datetime guaranteed to be timezone-aware in UTC."""
    if dt is None:
        return None
    if isinstance(dt, str):
        normalized = dt.replace("Z", "+00:00")
        try:
            parsed = datetime.datetime.fromisoformat(normalized)
        except ValueError:
            return None
        dt = parsed
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def resolve_timezone(timezone: str | None) -> datetime.tzinfo:
    """Resolve a timezone string to tzinfo with UTC fallback."""
    if timezone:
        try:
            return ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError):
            return UTC
    return UTC


def get_current_datetime() -> datetime.datetime:
    """Get current datetime in UTC."""
    return datetime.datetime.now(tz=UTC)


def get_current_datetime_in_timezone(
    timezone: str | None,
) -> datetime.datetime:
    """Get current datetime in a specific timezone."""
    desired_timezone = resolve_timezone(timezone)
    return datetime.datetime.now(tz=desired_timezone)


def get_current_time(timezone: str | None = None) -> datetime.time:
    """Get current time in the provided timezone (UTC fallback)."""
    desired_timezone = resolve_timezone(timezone)
    return datetime.datetime.now(tz=desired_timezone).time()


@dataclass(frozen=True)
class DayClock:
    """Tells which day a moment belongs to.

    A day starts at `day_starts_at` rather than at midnight, so that staying up late
    still counts as the same day. Everything that needs a day should ask this.
    """

    timezone: str | None = None
    day_starts_at: datetime.time = datetime.time(3)

    def now(self) -> datetime.datetime:
        """Get the current local time."""
        return get_current_datetime_in_timezone(self.timezone)

    def today(self) -> datetime.date:
        """Get the day it is now."""
        return self.date_of(get_current_datetime())

    def tomorrow(self) -> datetime.date:
        """Get the day after today."""
        return self.today() + datetime.timedelta(days=1)

    def date_of(self, moment: datetime.datetime) -> datetime.date:
        """Get the day a moment belongs to."""
        local = moment.astimezone(resolve_timezone(self.timezone))
        if local.time() < self.day_starts_at:
            return local.date() - datetime.timedelta(days=1)
        return local.date()

    def at(self, date: datetime.date, time: datetime.time) -> datetime.datetime:
        """Get when a time comes by during a day. 01:00 is at the end of it."""
        zone = resolve_timezone(self.timezone)
        if time >= self.day_starts_at:
            return datetime.datetime.combine(date, time, tzinfo=zone)

        moment = datetime.datetime.combine(
            date + datetime.timedelta(days=1), time, tzinfo=zone
        )
        if moment.astimezone(UTC).astimezone(zone).time() != time:
            # Clocks going forward skip this time, and by default that means an hour
            # later. The day would be over by then, so take the hour before.
            moment = moment.replace(fold=1)
        return moment

    def bounds(
        self, date: datetime.date
    ) -> tuple[datetime.datetime, datetime.datetime]:
        """Get when a day starts and ends, in UTC."""
        next_date = date + datetime.timedelta(days=1)
        return (
            self.at(date, self.day_starts_at).astimezone(UTC),
            self.at(next_date, self.day_starts_at).astimezone(UTC),
        )
