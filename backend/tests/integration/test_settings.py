"""Changing the settings, by hand and through the app."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from freezegun import freeze_time

from lykke.application.commands.settings import (
    UpdateSettingsCommand,
    UpdateSettingsHandler,
)
from lykke.core.exceptions import InvalidFileError
from lykke.domain.entities import CalendarEntryEntity
from lykke.domain.value_objects import (
    AlarmPreset,
    CalendarEntryQuery,
    Credentials,
    LLMProvider,
    Settings,
    SettingsUpdate,
    TaskFrequency,
)
from lykke.infrastructure.gateways import CredentialsFile, SettingsFile


def test_everything_survives_saving() -> None:
    assert SettingsFile().get() == Settings()

    settings = Settings(
        name="Sam",
        llm_provider=LLMProvider.ANTHROPIC,
        timezone="America/Chicago",
        day_starts_at=time(4, 30),
        morning_overview_time="07:30",
        alarm_presets=[AlarmPreset(name="Wake up")],
    )
    settings = Settings.from_dict(settings.__dict__)
    SettingsFile().save(settings)

    assert SettingsFile().get() == settings


@pytest.mark.asyncio
async def test_an_update_builds_on_what_is_saved_now(handlers) -> None:
    # The handler's own copy is from before this.
    handler = handlers.create(UpdateSettingsHandler)
    SettingsFile().save(Settings(name="Sam"))

    updated = await handler.handle(
        UpdateSettingsCommand(update=SettingsUpdate.from_dict({"timezone": "UTC"}))
    )

    assert (updated.name, updated.timezone) == ("Sam", "UTC")
    assert SettingsFile().get() == updated


@pytest.mark.asyncio
async def test_meetings_move_along_when_days_start_at_another_time(
    handlers, calendar_entry_repo, create_calendar
) -> None:
    now = datetime(2025, 11, 27, 12, tzinfo=UTC)
    calendar = await create_calendar()
    SettingsFile().save(Settings(timezone="UTC"))
    async with handlers.create(UpdateSettingsHandler).new_uow() as uow:
        for name, starts_at in (
            ("Over", now - timedelta(days=2, hours=10)),  # 02:00
            ("Late", now + timedelta(hours=14)),  # 02:00
            ("Lunch", now),
        ):
            entry = CalendarEntryEntity(
                name=name,
                calendar_id=calendar.id,
                platform_id=name,
                platform="testing",
                status="confirmed",
                starts_at=starts_at,
                frequency=TaskFrequency.ONCE,
            )
            await uow.create(entry)

    async def names_on(day: int) -> list[str]:
        query = CalendarEntryQuery(date=date(2025, 11, day))
        return sorted(entry.name for entry in await calendar_entry_repo.search(query))

    assert await names_on(24) == ["Over"]
    assert await names_on(27) == ["Late", "Lunch"]

    with freeze_time(now, real_asyncio=True):
        await handlers.create(UpdateSettingsHandler).handle(
            UpdateSettingsCommand(
                update=SettingsUpdate.from_dict({"day_starts_at": time(1)})
            )
        )

    assert await names_on(24) == ["Over"]  # what's over stays where it was
    assert await names_on(27) == ["Lunch"]
    assert await names_on(28) == ["Late"]


def test_settings_can_be_written_by_hand(tmp_path) -> None:
    (tmp_path / "settings.yaml").write_text(
        "# just what I care about\n"
        "name: Zoë\n"
        "morning_overview_time: 12:30\n"
        "alarm_presets:\n"
        "  - {name: Lunch, time: 12:15}\n"
    )

    settings = SettingsFile().get()

    assert settings.name == "Zoë"
    assert settings.morning_overview_time == time(12, 30)
    assert settings.alarm_presets[0].time == time(12, 15)
    assert settings.template_defaults == ["default"] * 7


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ("name: [oops", "line 1"),
        ("timezon: UTC", "unknown: timezon"),
        ("just text", "names and values"),
        ("llm_provider: skynet", "skynet"),
        ("morning_overview_time: soon", "07:30"),
        ("day_starts_at: early", "03:00"),
        ("day_starts_at: 18:00", "noon"),
    ],
)
@pytest.mark.asyncio
async def test_mistakes_are_explained_and_never_overwritten(
    tmp_path, handlers, content, problem
) -> None:
    path = tmp_path / "settings.yaml"
    path.write_text(content)

    with pytest.raises(InvalidFileError, match=problem):
        await handlers.create(UpdateSettingsHandler).handle(
            UpdateSettingsCommand(update=SettingsUpdate.from_dict({"name": "Sam"}))
        )

    assert path.read_text() == content


@pytest.mark.parametrize("content", ["", "{}", "[]", '{"password": "x"}'])
def test_broken_credentials_do_not_look_like_a_new_install(tmp_path, content) -> None:
    (tmp_path / "credentials.json").write_text(content)

    with pytest.raises(InvalidFileError):
        CredentialsFile().get()


def test_files_are_private_and_replaced_as_a_whole(tmp_path) -> None:
    real = tmp_path / "dotfiles.yaml"
    (tmp_path / "settings.yaml").symlink_to(real)

    SettingsFile().save(Settings(name="Sam"))
    CredentialsFile().save(Credentials(hashed_password="hash"))

    assert (tmp_path / "settings.yaml").is_symlink()
    for path in (real, tmp_path / "credentials.json"):
        assert path.stat().st_mode & 0o777 == 0o600
    assert not list(tmp_path.glob(".*"))
