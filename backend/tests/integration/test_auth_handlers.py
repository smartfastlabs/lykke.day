"""Setting Lykke up, signing in, and resetting the password."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from lykke.application.commands.auth import (
    AuthenticateDeviceCommand,
    AuthenticateDeviceHandler,
    LogInCommand,
    LogInHandler,
    ResetPasswordCommand,
    ResetPasswordHandler,
    SetUpCommand,
    SetUpHandler,
)
from lykke.core.exceptions import AuthenticationError, BadRequestError
from lykke.core.utils.device_tokens import hash_device_token
from lykke.core.utils.passwords import verify_password
from lykke.domain.entities import DayTemplateEntity, DeviceSessionEntity
from lykke.domain.value_objects import Settings
from lykke.infrastructure.repositories import CredentialsRepository, SettingsRepository


@pytest.fixture
def handle(handlers):
    """Run a command."""

    async def _handle(handler_class, command):
        return await handlers.create(handler_class).handle(command)

    return _handle


@pytest.mark.asyncio
async def test_set_up_saves_a_name_password_and_day_templates(
    handle, day_template_repo
) -> None:
    password = await handle(SetUpHandler, SetUpCommand(name="Sam"))

    assert (await SettingsRepository().get()).name == "Sam"
    credentials = await CredentialsRepository().get()
    assert credentials is not None
    assert verify_password(password, credentials.hashed_password)
    slugs = {template.slug for template in await day_template_repo.all()}
    assert slugs == {"default", "workday", "weekday", "weekend"}


@pytest.mark.asyncio
async def test_set_up_keeps_what_was_imported(handle, day_template_repo) -> None:
    await SettingsRepository().save(Settings(name="Old", timezone="America/Chicago"))
    await day_template_repo.put(DayTemplateEntity(slug="default", icon="sun"))

    await handle(SetUpHandler, SetUpCommand(name="Sam"))

    settings = await SettingsRepository().get()
    assert (settings.name, settings.timezone) == ("Sam", "America/Chicago")
    icons = {t.slug: t.icon for t in await day_template_repo.all()}
    assert len(icons) == 4
    assert icons["default"] == "sun"


@pytest.mark.asyncio
async def test_set_up_only_works_once(handle) -> None:
    await handle(SetUpHandler, SetUpCommand(name="Sam"))
    credentials = await CredentialsRepository().get()

    with pytest.raises(BadRequestError):
        await handle(SetUpHandler, SetUpCommand(name="Eve"))

    assert (await SettingsRepository().get()).name == "Sam"
    assert await CredentialsRepository().get() == credentials


@pytest.mark.asyncio
async def test_log_in_stores_only_a_hash_of_the_token(
    handle, device_session_repo
) -> None:
    password = await handle(SetUpHandler, SetUpCommand())

    token = await handle(
        LogInHandler, LogInCommand(password=password, device_name="iPhone")
    )

    [session] = await device_session_repo.all()
    assert session.name == "iPhone"
    assert session.token_hash == hash_device_token(token) != token


@pytest.mark.asyncio
@pytest.mark.parametrize("is_set_up", [True, False])
async def test_log_in_rejects_wrong_passwords(
    handle, device_session_repo, is_set_up: bool
) -> None:
    if is_set_up:
        await handle(SetUpHandler, SetUpCommand())

    with pytest.raises(AuthenticationError):
        await handle(LogInHandler, LogInCommand(password="wrong", device_name="iPhone"))
    assert await device_session_repo.all() == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("unused_for", "accepted", "saved"),
    [
        (timedelta(minutes=5), True, False),
        (timedelta(hours=2), True, True),
        (timedelta(days=91), False, False),
    ],
)
async def test_authenticate_device(
    handle, device_session_repo, unused_for, accepted, saved
) -> None:
    session = DeviceSessionEntity(
        token_hash=hash_device_token("token"),
        name="iPhone",
        last_seen_at=datetime.now(UTC) - unused_for,
    )
    await device_session_repo.insert(session)
    other = replace(session, id=uuid4(), token_hash="x" * 64)
    await device_session_repo.insert(other)

    if accepted:
        device = await handle(
            AuthenticateDeviceHandler, AuthenticateDeviceCommand(token="token")
        )
        assert device.id == session.id
    else:
        with pytest.raises(AuthenticationError):
            await handle(
                AuthenticateDeviceHandler, AuthenticateDeviceCommand(token="token")
            )
    after = await device_session_repo.get(session.id)
    assert (after.last_seen_at != session.last_seen_at) is saved

    with pytest.raises(AuthenticationError):
        await handle(
            AuthenticateDeviceHandler, AuthenticateDeviceCommand(token="unknown")
        )


@pytest.mark.asyncio
async def test_reset_password_signs_every_device_out(
    handle, device_session_repo
) -> None:
    old = await handle(SetUpHandler, SetUpCommand())
    for name in ("iPhone", "Mac"):
        await handle(LogInHandler, LogInCommand(password=old, device_name=name))

    new = await handle(ResetPasswordHandler, ResetPasswordCommand())

    assert await device_session_repo.all() == []
    credentials = await CredentialsRepository().get()
    assert credentials is not None
    assert verify_password(new, credentials.hashed_password)
    assert not verify_password(old, credentials.hashed_password)
