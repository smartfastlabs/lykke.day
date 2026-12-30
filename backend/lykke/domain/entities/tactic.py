from dataclasses import dataclass

from lykke.domain.entities.base import BaseEntityObject


@dataclass(kw_only=True)
class TacticEntity(BaseEntityObject):
    name: str
    description: str
