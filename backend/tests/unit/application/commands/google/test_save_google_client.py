"""Unit tests for SaveGoogleClientHandler."""

import json

import pytest

from lykke.application.commands.google import (
    SaveGoogleClientCommand,
    SaveGoogleClientHandler,
)
from lykke.application.gateways.google_sign_in_protocol import (
    GoogleSignInGatewayProtocol,
)
from lykke.core.exceptions import BadRequestError
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)
from tests.support.gateways import GatewayFactory

CLIENT = {"client_id": "mine", "client_secret": "shh"}


class RecordingGateway:
    def __init__(self) -> None:
        self.saved: list[dict] = []

    def save_client(self, config: dict) -> None:
        self.saved.append(config)


class RepositoryFactory:
    def create(self) -> object:
        return create_read_only_repos_double()


@pytest.fixture
def gateway() -> RecordingGateway:
    return RecordingGateway()


@pytest.fixture
def handler(gateway: RecordingGateway) -> SaveGoogleClientHandler:
    return SaveGoogleClientHandler(
        user_settings=UserSettings(),
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=RepositoryFactory(),
        gateway_factory=GatewayFactory({GoogleSignInGatewayProtocol: gateway}),
    )


@pytest.mark.asyncio
async def test_saves_a_desktop_client(handler, gateway) -> None:
    content = json.dumps({"installed": CLIENT})

    await handler.handle(SaveGoogleClientCommand(content=content))

    assert gateway.saved == [{"installed": CLIENT}]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ("not json", "JSON"),
        (json.dumps({"web": CLIENT}), "Desktop app"),
        (json.dumps({"installed": {"client_id": "mine"}}), "Google client"),
        (json.dumps(["installed"]), "Google client"),
    ],
)
async def test_rejects_other_files(handler, gateway, content, problem) -> None:
    with pytest.raises(BadRequestError, match=problem):
        await handler.handle(SaveGoogleClientCommand(content=content))
    assert gateway.saved == []
