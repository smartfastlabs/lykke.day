"""Text helpers."""

_ENTITY_TYPE_OVERRIDES: dict[str, str] = {
    "BrainDumpEntity": "brain_dump",
    "RoutineDefinitionEntity": "routine_definition",
}


def entity_type_from_class_name(class_name: str) -> str:
    """Convert an entity class name into the audit log entity_type."""
    if class_name in _ENTITY_TYPE_OVERRIDES:
        return _ENTITY_TYPE_OVERRIDES[class_name]
    return class_name.replace("Entity", "").lower()
