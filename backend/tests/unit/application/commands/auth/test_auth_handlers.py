"""Unit tests for the auth command handlers."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from dobles import allow

from lykke.application.commands.auth import (
    AuthenticateDeviceCommand,
    AuthenticateDeviceHandler,
    LogInCommand,
    LogInHandler,
    ResetPasswordCommand,
    ResetPasswordHandler,
    SetUpOwnerCommand,
    SetUpOwnerHandler,
)
from lykke.core.exceptions import AuthenticationError, BadRequestError, NotFoundError
from lykke.core.utils.device_tokens import hash_device_token
from lykke.core.utils.passwords import hash_password, verify_password
from lykke.domain.entities import DayTemplateEntity, DeviceSessionEntity, UserEntity
from lykke.domain.value_objects import UserCredentials
from tests.support.dobles import (
    create_device_session_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)


class FakeIdentityAccess:
    """Users, credentials and device sessions, in memory."""

    def __init__(self, *users: UserEntity) -> None:
        self.users = {user.id: user for user in users}
        self.credentials: UserCredentials | None = None
        self.device_sessions: list[DeviceSessionEntity] = []

    async def get_user_by_id(self, user_id):
        return self.users.get(user_id)

    async def create_user(self, user):
        self.users[user.id] = user
        return user

    async def get_owner_credentials(self):
        return self.credentials

    async def save_owner(self, user, *, hashed_password):
        self.users[user.id] = user
        self.credentials = UserCredentials(
            user_id=user.id, hashed_password=hashed_password
        )

    async def get_device_session_by_token_hash(self, token_hash):
        return next(
            (s for s in self.device_sessions if s.token_hash == token_hash), None
        )


@pytest.fixture
def uow():
    return create_uow_double()


def _create(handler_class, identity_access, uow):
    return handler_class(
        identity_access=identity_access, uow_factory=create_uow_factory_double(uow)
    )


@pytest.mark.asyncio
async def test_set_up_creates_the_owner_with_day_templates(uow) -> None:
    access = FakeIdentityAccess()

    password = await _create(SetUpOwnerHandler, access, uow).handle(
        SetUpOwnerCommand(name="Sam")
    )

    [user] = access.users.values()
    assert user.name == "Sam"
    assert access.credentials is not None
    assert access.credentials.user_id == user.id
    assert verify_password(password, access.credentials.hashed_password)
    templates = [e for e in uow.created if isinstance(e, DayTemplateEntity)]
    assert {t.slug for t in templates} == {"default", "workday", "weekday", "weekend"}


@pytest.mark.asyncio
async def test_set_up_can_adopt_an_existing_user_as_is(uow) -> None:
    keep, other = UserEntity(name="Old name"), UserEntity(name="Other")
    access = FakeIdentityAccess(keep, other)

    await _create(SetUpOwnerHandler, access, uow).handle(
        SetUpOwnerCommand(name="Sam", existing_user_id=keep.id)
    )

    assert access.credentials is not None
    assert access.credentials.user_id == keep.id
    assert access.users[keep.id].name == "Sam"
    assert len(access.users) == 2
    assert not uow.created


@pytest.mark.asyncio
async def test_set_up_refuses_a_second_owner_and_unknown_users(uow) -> None:
    access = FakeIdentityAccess()
    handler = _create(SetUpOwnerHandler, access, uow)
    with pytest.raises(NotFoundError):
        await handler.handle(SetUpOwnerCommand(existing_user_id=uuid4()))

    await handler.handle(SetUpOwnerCommand(name="Sam"))
    with pytest.raises(BadRequestError):
        await handler.handle(SetUpOwnerCommand(name="Eve"))


@pytest.mark.asyncio
async def test_log_in_stores_only_a_hash_of_the_token(uow) -> None:
    user = UserEntity(name="Sam")
    access = FakeIdentityAccess(user)
    await access.save_owner(user, hashed_password=hash_password("right"))

    token = await _create(LogInHandler, access, uow).handle(
        LogInCommand(password="right", device_name="iPhone")
    )

    [session] = uow.created
    assert (session.user_id, session.name) == (user.id, "iPhone")
    assert session.token_hash == hash_device_token(token) != token


@pytest.mark.asyncio
@pytest.mark.parametrize("has_owner", [True, False])
async def test_log_in_rejects_wrong_passwords(uow, has_owner: bool) -> None:
    user = UserEntity(name="Sam")
    access = FakeIdentityAccess(user)
    if has_owner:
        await access.save_owner(user, hashed_password=hash_password("right"))

    with pytest.raises(AuthenticationError):
        await _create(LogInHandler, access, uow).handle(
            LogInCommand(password="wrong", device_name="iPhone")
        )
    assert not uow.created


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("unused_for", "accepted", "saved"),
    [
        (timedelta(minutes=5), True, False),
        (timedelta(hours=2), True, True),
        (timedelta(days=91), False, False),
    ],
)
async def test_authenticate_device(uow, unused_for, accepted, saved) -> None:
    user = UserEntity(name="Sam")
    access = FakeIdentityAccess(user)
    session = DeviceSessionEntity(
        user_id=user.id,
        token_hash=hash_device_token("token"),
        name="iPhone",
        last_seen_at=datetime.now(UTC) - unused_for,
    )
    access.device_sessions.append(session)
    handler = _create(AuthenticateDeviceHandler, access, uow)

    if accepted:
        device = await handler.handle(AuthenticateDeviceCommand(token="token"))
        assert (device.session_id, device.user) == (session.id, user)
    else:
        with pytest.raises(AuthenticationError):
            await handler.handle(AuthenticateDeviceCommand(token="token"))
    assert bool(uow.added) is saved

    with pytest.raises(AuthenticationError):
        await handler.handle(AuthenticateDeviceCommand(token="other"))


@pytest.mark.asyncio
async def test_reset_password_signs_every_device_out(uow) -> None:
    user = UserEntity(name="Sam")
    sessions = [
        DeviceSessionEntity(user_id=user.id, token_hash=name, name=name)
        for name in ("iPhone", "Mac")
    ]
    repo = create_device_session_repo_double()
    allow(repo).all.and_return(sessions)
    ro_repos = create_read_only_repos_double(device_session_repo=repo)

    class RepositoryFactory:
        def create(self, _user):
            return ro_repos

    class FakeCurrentUserAccess:
        hashed_password = ""

        async def update_password(self, hashed_password: str) -> None:
            self.hashed_password = hashed_password

    handler = ResetPasswordHandler(
        user=user,
        uow_factory=create_uow_factory_double(uow),
        repository_factory=RepositoryFactory(),
    )
    access = FakeCurrentUserAccess()
    handler.current_user_access = access  # type: ignore[assignment]

    password = await handler.handle(ResetPasswordCommand())

    assert verify_password(password, access.hashed_password)
    assert uow.deleted == sessions
