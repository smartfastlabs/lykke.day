"""Task definitions table definition."""

from sqlalchemy import Column, ForeignKey, Index, String, Uuid

from .base import Base


class TaskDefinition(Base):
    """Task definition table for storing reusable task templates."""

    __tablename__ = "task_definitions"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    type = Column(String, nullable=False)  # TaskType enum as string

    __table_args__ = (Index("idx_task_definitions_user_id", "user_id"),)
