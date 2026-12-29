"""poll calendars instead of waiting for webhooks

Revision ID: e8b3d1f5c724
Revises: d7a2c9e4b613
Create Date: 2026-12-29 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e8b3d1f5c724'
down_revision: Union[str, Sequence[str], None] = 'd7a2c9e4b613'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('calendars', sa.Column('sync_enabled', sa.Boolean(), nullable=True))
    op.add_column('calendars', sa.Column('sync_failures', sa.Integer(), nullable=True))
    op.add_column('calendars', sa.Column('sync_token', sa.String(), nullable=True))
    op.add_column('calendars', sa.Column('sync_error', sa.String(), nullable=True))
    op.add_column('calendars', sa.Column('last_full_sync_at', sa.DateTime(), nullable=True))
    op.add_column('calendars', sa.Column('next_sync_at', sa.DateTime(), nullable=True))
    # Calendars Google was notifying us about keep syncing, from where they left off.
    # Google drops the old notification channels by itself within a week or so.
    op.execute(
        """
        UPDATE calendars
        SET sync_failures = 0,
            sync_enabled = COALESCE(jsonb_typeof(sync_subscription) = 'object', false),
            sync_token = CASE WHEN jsonb_typeof(sync_subscription) = 'object'
                              THEN sync_subscription->>'sync_token' END
        """
    )
    op.alter_column('calendars', 'sync_enabled', nullable=False)
    op.alter_column('calendars', 'sync_failures', nullable=False)
    op.drop_index('idx_calendars_sync_subscription_id', table_name='calendars')
    op.drop_column('calendars', 'sync_subscription')
    op.drop_column('calendars', 'sync_subscription_id')


def downgrade() -> None:
    """The old notification channels are gone, so there is nothing to go back to."""
    raise NotImplementedError("Restore a backup to undo this migration")
