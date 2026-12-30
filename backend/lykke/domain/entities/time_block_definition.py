from dataclasses import dataclass

from lykke.domain import value_objects
from lykke.domain.entities.base import BaseEntityObject


@dataclass(kw_only=True)
class TimeBlockDefinitionEntity(BaseEntityObject):
    name: str
    description: str
    type: value_objects.TimeBlockType
    category: value_objects.TimeBlockCategory
