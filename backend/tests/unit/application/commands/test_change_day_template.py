"""Unit tests for changing templates that weekdays are planned from."""

import pytest
from dobles import allow

from lykke.application.commands.day_template import (
    DeleteDayTemplateCommand,
    DeleteDayTemplateHandler,
    UpdateDayTemplateCommand,
    UpdateDayTemplateHandler,
)
from lykke.core.exceptions import BadRequestError
from lykke.domain.entities import DayTemplateEntity
from lykke.domain.value_objects import DayTemplateUpdateObject, UserSettings
from tests.support.dobles import (
    create_day_template_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)

WEEKEND = DayTemplateEntity(slug="weekend")


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


class _SettingsStore:
    def __init__(self) -> None:
        self.user_settings = UserSettings(
            template_defaults=["default"] * 5 + ["weekend"] * 2
        )

    def get(self) -> UserSettings:
        return self.user_settings

    def save(self, user_settings: UserSettings) -> None:
        self.user_settings = user_settings


@pytest.fixture
def user_settings_store() -> _SettingsStore:
    return _SettingsStore()


@pytest.fixture
def make_handler(user_settings_store: _SettingsStore):
    def make(handler_class, found: list[DayTemplateEntity]):
        repo = create_day_template_repo_double()
        allow(repo).get.and_return(WEEKEND)
        allow(repo).search.and_return(found)
        handler = handler_class(
            user_settings=user_settings_store.user_settings,
            uow_factory=create_uow_factory_double(create_uow_double()),
            repository_factory=_RepositoryFactory(
                create_read_only_repos_double(day_template_repo=repo)
            ),
        )
        handler.user_settings_store = user_settings_store
        return handler

    return make


def _rename(slug: str) -> UpdateDayTemplateCommand:
    return UpdateDayTemplateCommand(WEEKEND.id, DayTemplateUpdateObject(slug=slug))


@pytest.mark.asyncio
async def test_a_template_in_use_cannot_be_deleted(make_handler) -> None:
    handler = make_handler(DeleteDayTemplateHandler, [])
    with pytest.raises(BadRequestError, match="used on Saturday, Sunday"):
        await handler.handle(DeleteDayTemplateCommand(WEEKEND.id))


@pytest.mark.asyncio
async def test_weekdays_keep_their_template_when_it_is_renamed(
    make_handler, user_settings_store: _SettingsStore
) -> None:
    await make_handler(UpdateDayTemplateHandler, []).handle(_rename("lazy"))
    assert (
        user_settings_store.user_settings.template_defaults
        == ["default"] * 5 + ["lazy"] * 2
    )


@pytest.mark.asyncio
async def test_two_templates_cannot_have_the_same_name(
    make_handler, user_settings_store: _SettingsStore
) -> None:
    handler = make_handler(UpdateDayTemplateHandler, [DayTemplateEntity(slug="lazy")])
    with pytest.raises(BadRequestError, match='already a template called "lazy"'):
        await handler.handle(_rename("lazy"))
    assert "lazy" not in user_settings_store.user_settings.template_defaults
