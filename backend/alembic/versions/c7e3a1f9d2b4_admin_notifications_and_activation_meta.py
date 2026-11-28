"""admin notifications and activation meta

Additive schema for persistent Admin Notification Bell states and imported-account
activation lifecycle tracking:

- `admin_notification_states`: per-admin read/dismiss state keyed by stable server-owned
  `(admin_user_id, event_key)` (cascade-deleted if admin user removed).
- `user_account_meta`: additive columns `teacher_request_epoch` (server-managed request cycle
  counter so re-requests create independent unread events), `activation_invite_status`, and
  `activation_invite_sent_at`.

No existing table, column or row is modified or deleted. Downgrade drops only these additions.

Revision ID: c7e3a1f9d2b4
Revises: b6d2f0a8c4e1
Create Date: 2026-11-28 18:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c7e3a1f9d2b4"
down_revision: Union[str, Sequence[str], None] = "b6d2f0a8c4e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create `admin_notification_states` and add additive tracking columns on `user_account_meta`."""
    op.create_table(
        "admin_notification_states",
        sa.Column("admin_user_id", sa.Integer(), nullable=False),
        sa.Column("event_key", sa.String(length=120), nullable=False),
        sa.Column("read_at", sa.DateTime(), nullable=True),
        sa.Column("dismissed_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["admin_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("admin_user_id", "event_key"),
    )
    with op.batch_alter_table("admin_notification_states", schema=None) as batch_op:
        batch_op.create_index(
            "ix_admin_notif_states_admin_dismissed",
            ["admin_user_id", "dismissed_at"],
            unique=False,
        )

    with op.batch_alter_table("user_account_meta", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "teacher_request_epoch",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )
        batch_op.add_column(
            sa.Column("activation_invite_status", sa.String(length=32), nullable=True)
        )
        batch_op.add_column(
            sa.Column("activation_invite_sent_at", sa.DateTime(), nullable=True)
        )


def downgrade() -> None:
    """Drop only the table, index and columns added by this revision."""
    with op.batch_alter_table("user_account_meta", schema=None) as batch_op:
        batch_op.drop_column("activation_invite_sent_at")
        batch_op.drop_column("activation_invite_status")
        batch_op.drop_column("teacher_request_epoch")

    with op.batch_alter_table("admin_notification_states", schema=None) as batch_op:
        batch_op.drop_index("ix_admin_notif_states_admin_dismissed")
    op.drop_table("admin_notification_states")
