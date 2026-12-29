"""chat replaces SMS: relabel messages, drop phone numbers

Revision ID: d7a2c9e4b613
Revises: c4d8e1f7a902
Create Date: 2026-12-29 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'd7a2c9e4b613'
down_revision: Union[str, Sequence[str], None] = 'c4d8e1f7a902'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("UPDATE messages SET type = 'CHAT_INBOUND' WHERE type = 'SMS_INBOUND'")
    op.execute("UPDATE messages SET type = 'CHAT_OUTBOUND' WHERE type = 'SMS_OUTBOUND'")
    # Keeps the instructions and settings people wrote for the SMS assistant.
    op.execute(
        "UPDATE usecase_configs SET usecase = 'process_chat_message' "
        "WHERE usecase = 'process_inbound_sms'"
    )
    # Calendar reminders sent as texts become push notifications.
    op.execute(
        """
        UPDATE users
        SET settings = jsonb_set(
            settings,
            '{calendar_entry_notification_settings,rules}',
            (
                SELECT jsonb_agg(
                    CASE WHEN rule->>'channel' = 'TEXT'
                         THEN jsonb_set(rule, '{channel}', '"PUSH"')
                         ELSE rule END
                    ORDER BY position
                )
                FROM jsonb_array_elements(
                    settings #> '{calendar_entry_notification_settings,rules}'
                ) WITH ORDINALITY AS rules(rule, position)
            )
        )
        WHERE settings @> '{"calendar_entry_notification_settings": {"rules": [{"channel": "TEXT"}]}}'
        """
    )
    op.drop_index('ix_users_phone_number', table_name='users')
    op.drop_column('users', 'phone_number')


def downgrade() -> None:
    """Phone numbers are gone, so there is nothing to go back to."""
    raise NotImplementedError("Restore a backup to undo this migration")
