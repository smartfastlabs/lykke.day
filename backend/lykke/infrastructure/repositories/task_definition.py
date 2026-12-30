from typing import Any

from lykke.domain import value_objects
from lykke.domain.entities import TaskDefinitionEntity
from lykke.infrastructure.database.tables import task_definitions_tbl

from .base import UserScopedBaseRepository


class TaskDefinitionRepository(
    UserScopedBaseRepository[TaskDefinitionEntity, value_objects.TaskDefinitionQuery]
):
    Object = TaskDefinitionEntity
    table = task_definitions_tbl
    QueryClass = value_objects.TaskDefinitionQuery

    @staticmethod
    def entity_to_row(task_definition: TaskDefinitionEntity) -> dict[str, Any]:
        """Convert a TaskDefinition entity to a database row dict."""
        row: dict[str, Any] = {
            "id": task_definition.id,
            "user_id": task_definition.user_id,
            "name": task_definition.name,
            "description": task_definition.description,
            "type": task_definition.type,
        }

        return row
