"""add history_hidden_at to learning_history_entries

Additive column to decouple Learning History visibility from Personal Library
and active share lifecycles (DP-2 AE1): deleting a personal history entry sets
`history_hidden_at` only while still referenced by `saved_simulations`, and hard-
deletes unreferenced rows immediately or upon subsequent Unsave/LRU prune.

Revision ID: a4d7e2b9c5f1
Revises: f2c9a4e8b1d3
Create Date: 2026-12-02 12:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a4d7e2b9c5f1"
down_revision: Union[str, Sequence[str], None] = "f2c9a4e8b1d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable `history_hidden_at` column to `learning_history_entries`."""
    with op.batch_alter_table("learning_history_entries", schema=None) as batch_op:
        batch_op.add_column(sa.Column("history_hidden_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    """Drop only `history_hidden_at` column from `learning_history_entries`."""
    with op.batch_alter_table("learning_history_entries", schema=None) as batch_op:
        batch_op.drop_column("history_hidden_at")
