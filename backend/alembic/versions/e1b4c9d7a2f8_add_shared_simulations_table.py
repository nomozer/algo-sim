"""add shared_simulations table

Additive schema for immutable simulation sharing snapshots and revocable share links.
No existing table, column or row is modified or deleted. Downgrade drops only
`shared_simulations` and its indexes.

Revision ID: e1b4c9d7a2f8
Revises: c7e3a1f9d2b4
Create Date: 2026-12-01 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "e1b4c9d7a2f8"
down_revision: Union[str, Sequence[str], None] = "c7e3a1f9d2b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create `shared_simulations` table and indexes."""
    op.create_table(
        "shared_simulations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("share_id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.Integer(), nullable=False),
        sa.Column("source_key", sa.String(length=128), nullable=False),
        sa.Column("source_history_key", sa.String(length=80), nullable=True),
        sa.Column("source_sample_id", sa.String(length=80), nullable=True),
        sa.Column("schema_version", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False),
        sa.Column("snapshot_sha256", sa.String(length=64), nullable=False),
        sa.Column("access_state", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("shared_simulations", schema=None) as batch_op:
        batch_op.create_index("ix_shared_simulations_share_id", ["share_id"], unique=True)
        batch_op.create_index("ix_shared_simulations_owner_user_id", ["owner_user_id"], unique=False)
        batch_op.create_index("ix_shared_simulations_source_key", ["source_key"], unique=False)
        batch_op.create_index(
            "ix_shared_simulations_source_history_key", ["source_history_key"], unique=False
        )
        batch_op.create_index(
            "ix_shared_simulations_owner_source_state",
            ["owner_user_id", "source_key", "access_state"],
            unique=False,
        )
        batch_op.create_index(
            "ix_shared_simulations_owner_history",
            ["owner_user_id", "source_history_key"],
            unique=False,
        )


def downgrade() -> None:
    """Drop only `shared_simulations` table and indexes added by this revision."""
    with op.batch_alter_table("shared_simulations", schema=None) as batch_op:
        batch_op.drop_index("ix_shared_simulations_owner_history")
        batch_op.drop_index("ix_shared_simulations_owner_source_state")
        batch_op.drop_index("ix_shared_simulations_source_history_key")
        batch_op.drop_index("ix_shared_simulations_source_key")
        batch_op.drop_index("ix_shared_simulations_owner_user_id")
        batch_op.drop_index("ix_shared_simulations_share_id")
    op.drop_table("shared_simulations")
