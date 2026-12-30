"""Setting Lykke up, signing in with a code, and signing devices out."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from freezegun import freeze_time

from lykke.application.commands.auth import (
    AuthenticateDeviceCommand,
    AuthenticateDeviceHandler,
    CreateLoginCodeCommand,
    CreateLoginCodeHandler,
    LogInCommand,
    LogInHandler,
    RemoveAllDevicesCommand,
    RemoveAllDevicesHandler,
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    SetUpCommand,
    SetUpHandler,
)
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import hash_device_token
from lykke.domain.entities import DayTemplateEntity, DeviceSessionEntity
from lykke.domain.value_objects import UserSettings
from lykke.infrastructure.gateways import LoginCodeFile, UserSettingsFile


@pytest.fixture
def handle(handlers):
    """Run a command."""

    async def _handle(handler_class, command):
        return await handlers.create(handler_class).handle(command)

    return _handle


@pytest.fixture
def get_code(handle):
    """Get a code for a new device."""

    async def _get_code() -> str:
        return (await handle(CreateLoginCodeHandler, CreateLoginCodeCommand())).code

    return _get_code


@pytest.fixture
def log_in(handle):
    """Sign a device in, and return its token."""

    async def _log_in(code: str, device_name: str = "iPhone") -> str:
        return await handle(
            LogInHandler, LogInCommand(code=code, device_name=device_name)
        )

    return _log_in


@pytest.mark.asyncio
async def test_set_up_saves_a_name_and_day_templates(handle, day_template_repo) -> None:
    assert not UserSettingsFile().is_saved()

    await handle(SetUpHandler, SetUpCommand(name="Sam"))

    assert UserSettingsFile().is_saved()
    assert UserSettingsFile().get().name == "Sam"
    slugs = {template.slug for template in await day_template_repo.all()}
    assert slugs == {"default", "workday", "weekday", "weekend"}


@pytest.mark.asyncio
async def test_set_up_keeps_what_is_there(handle, day_template_repo) -> None:
    UserSettingsFile().save(UserSettings(name="Old", timezone="America/Chicago"))
    await day_template_repo.put(DayTemplateEntity(slug="default", icon="sun"))

    await handle(SetUpHandler, SetUpCommand(name="Sam"))
    await handle(SetUpHandler, SetUpCommand())

    user_settings = UserSettingsFile().get()
    assert (user_settings.name, user_settings.timezone) == ("Sam", "America/Chicago")
    icons = {t.slug: t.icon for t in await day_template_repo.all()}
    assert len(icons) == 4
    assert icons["default"] == "sun"


@pytest.mark.asyncio
async def test_a_code_signs_one_device_in(
    get_code, log_in, device_session_repo, tmp_path
) -> None:
    code = await get_code()
    assert code not in (tmp_path / "login-code.json").read_text()

    token = await log_in(code)

    with pytest.raises(AuthenticationError):
        await log_in(code)
    [session] = await device_session_repo.all()
    assert session.name == "iPhone"
    assert session.token_hash == hash_device_token(token) != token


@pytest.mark.asyncio
async def test_two_devices_at_once_cannot_share_a_code(
    get_code, log_in, device_session_repo
) -> None:
    code = await get_code()

    results = await asyncio.gather(
        *(log_in(code) for _ in range(5)), return_exceptions=True
    )

    assert sum(isinstance(result, str) for result in results) == 1
    assert len(await device_session_repo.all()) == 1


@pytest.mark.asyncio
async def test_a_code_works_for_ten_minutes(get_code, log_in) -> None:
    with freeze_time("2025-11-27 12:00:00", real_asyncio=True) as clock:
        code = await get_code()
        clock.move_to("2025-11-27 12:10:00")
        with pytest.raises(AuthenticationError):
            await log_in(code)
        clock.move_to("2025-11-27 12:09:59")
        assert await log_in(code)


@pytest.mark.asyncio
async def test_a_new_code_replaces_the_last(get_code, log_in) -> None:
    old, new = await get_code(), await get_code()

    with pytest.raises(AuthenticationError):
        await log_in(old)
    assert await log_in(new)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content",
    [
        None,
        "",
        "[]",
        "{}",
        "not json",
        '{"code_hash": "x", "expires_at": "soon"}',
        '{"code_hash": "x", "expires_at": "2999-01-01T00:00:00"}',
    ],
)
async def test_without_a_usable_code_nothing_works(
    get_code, log_in, device_session_repo, tmp_path, content
) -> None:
    if content is not None:
        (tmp_path / "login-code.json").write_text(content)

    for guess in ("", "wrong", "k7m2-p9xd"):
        with pytest.raises(AuthenticationError):
            await log_in(guess)
    assert await device_session_repo.all() == []

    assert await log_in(await get_code())


@pytest.mark.asyncio
async def test_a_wrong_guess_leaves_the_code_alone(get_code, log_in) -> None:
    code = await get_code()

    with pytest.raises(AuthenticationError):
        await log_in("wrong")
    assert await log_in(code)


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
async def test_signing_a_device_out_also_ends_the_code(
    handle, get_code, log_in, device_session_repo
) -> None:
    await log_in(await get_code(), "Lost phone")
    [lost] = await device_session_repo.all()
    await get_code()

    await handle(RemoveDeviceHandler, RemoveDeviceCommand(device_session_id=lost.id))

    assert await device_session_repo.all() == []
    assert LoginCodeFile().get() is None


@pytest.mark.asyncio
async def test_signing_every_device_out_also_ends_the_code(
    handle, get_code, log_in, device_session_repo
) -> None:
    for name in ("iPhone", "Mac"):
        await log_in(await get_code(), name)
    code = await get_code()

    await handle(RemoveAllDevicesHandler, RemoveAllDevicesCommand())

    assert await device_session_repo.all() == []
    with pytest.raises(AuthenticationError):
        await log_in(code)
