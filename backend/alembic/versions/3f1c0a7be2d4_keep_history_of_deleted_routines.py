"""keep the history of deleted routines

Revision ID: 3f1c0a7be2d4
Revises: e658e2348cc7
Create Date: 2026-12-30 01:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f1c0a7be2d4"
down_revision: Union[str, Sequence[str], None] = "e658e2348cc7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = ("routines", "tasks")
# The constraints have no names in the database, so Alembic needs a way to name them.
_NAMING = {"fk": "fk_%(table_name)s_%(column_0_name)s"}


def upgrade() -> None:
    """Upgrade schema."""
    for table in _TABLES:
        with op.batch_alter_table(table, naming_convention=_NAMING) as batch_op:
            batch_op.drop_constraint(
                f"fk_{table}_routine_definition_id", type_="foreignkey"
            )


def downgrade() -> None:
    """Downgrade schema."""
    for table in _TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.create_foreign_key(
                f"fk_{table}_routine_definition_id",
                "routine_definitions",
                ["routine_definition_id"],
                ["id"],
            )
