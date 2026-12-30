from typing import Any

from lykke.domain.entities import TaskDefinitionEntity
from lykke.infrastructure.database.tables import task_definitions_tbl

from .base import BaseQuery, BaseRepository


class TaskDefinitionRepository(BaseRepository[TaskDefinitionEntity, BaseQuery]):
    Object = TaskDefinitionEntity
    table = task_definitions_tbl
    QueryClass = BaseQuery

    @staticmethod
    def entity_to_row(task_definition: TaskDefinitionEntity) -> dict[str, Any]:
        """Convert a TaskDefinition entity to a database row dict."""
        row: dict[str, Any] = {
            "id": task_definition.id,
            "name": task_definition.name,
            "description": task_definition.description,
            "type": task_definition.type,
        }

        return row
