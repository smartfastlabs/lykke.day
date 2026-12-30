"""Task definitions table definition."""

from sqlalchemy import Column, String, Uuid

from .base import Base


class TaskDefinition(Base):
    """Task definition table for storing reusable task templates."""

    __tablename__ = "task_definitions"

    id = Column(Uuid, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    type = Column(String, nullable=False)  # TaskType enum as string
