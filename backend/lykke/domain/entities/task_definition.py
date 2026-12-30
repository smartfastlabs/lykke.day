from dataclasses import dataclass

from lykke.domain import value_objects
from lykke.domain.entities.base import BaseEntityObject


@dataclass(kw_only=True)
class TaskDefinitionEntity(BaseEntityObject):
    name: str
    description: str
    type: value_objects.TaskType
