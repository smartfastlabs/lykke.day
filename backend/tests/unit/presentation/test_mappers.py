"""Unit tests for presentation layer mappers."""

from lykke.domain.value_objects import UserSettings
from lykke.presentation.api.schemas.mappers import map_settings_to_schema


def test_map_settings_to_schema() -> None:
    user_settings = UserSettings(
        name="Test", template_defaults=["a", "b", "c", "d", "e", "f", "g"]
    )

    schema = map_settings_to_schema(user_settings)

    assert schema.name == "Test"
    assert schema.template_defaults == ["a", "b", "c", "d", "e", "f", "g"]
    assert schema.calendar_entry_notification_settings.rules
