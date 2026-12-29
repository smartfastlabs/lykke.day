"""single owner login: device sessions, no email or account status

Revision ID: c4d8e1f7a902
Revises: eb7bd5ab25eb
Create Date: 2026-12-29 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4d8e1f7a902'
down_revision: Union[str, Sequence[str], None] = 'eb7bd5ab25eb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'device_sessions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('token_hash'),
    )
    op.create_index('ix_device_sessions_user_id', 'device_sessions', ['user_id'])

    # The assistant used to call people by their email address. Keep the part before
    # the @ as their name, except for addresses generated for SMS sign-ups and leads.
    op.add_column('users', sa.Column('name', sa.String(), nullable=True))
    op.execute(
        """
        UPDATE users SET name = split_part(email, '@', 1)
        WHERE email NOT LIKE '%@sms.lykke.day' AND email NOT LIKE '%@leads.lykke.day'
        """
    )

    # Every old password stops working: `lykke setup` picks the owner and gives them
    # a new one. A non-null hash is what marks a row as the owner.
    op.alter_column('users', 'hashed_password', existing_type=sa.String(length=1024), nullable=True)
    op.execute("UPDATE users SET hashed_password = NULL")
    op.alter_column('users', 'phone_number', existing_type=sa.String(), nullable=True)

    op.drop_index('ix_users_email', table_name='users')
    op.drop_column('users', 'email')
    op.drop_column('users', 'status')
    op.drop_column('users', 'is_active')
    op.drop_column('users', 'is_superuser')
    op.drop_column('users', 'is_verified')
    op.drop_table('sms_login_codes')


def downgrade() -> None:
    """Emails and passwords are gone, so there is nothing to go back to."""
    raise NotImplementedError("Restore a backup to undo this migration")
