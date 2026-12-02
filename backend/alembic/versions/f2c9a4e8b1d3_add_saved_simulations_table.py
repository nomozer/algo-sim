"""add saved_simulations table

Additive schema for authenticated Personal Library references (`public_sample`,
`personal_history`, `shared_link`). No existing table, column or row is modified
or deleted. Downgrade drops only `saved_simulations` and its indexes.

Revision ID: f2c9a4e8b1d3
Revises: e1b4c9d7a2f8
Create Date: 2026-12-02 02:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f2c9a4e8b1d3"
down_revision: Union[str, Sequence[str], None] = "e1b4c9d7a2f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create `saved_simulations` table, unique constraint and indexes."""
    op.create_table(
        "saved_simulations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source_kind", sa.String(length=24), nullable=False),
        sa.Column("source_ref", sa.String(length=128), nullable=False),
        sa.Column("title_snapshot", sa.String(length=240), nullable=False),
        sa.Column("simulation_id", sa.String(length=80), nullable=False),
        sa.Column("solid_family", sa.String(length=32), nullable=True),
        sa.Column("step_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "source_kind", "source_ref", name="uq_saved_sim_user_source"),
    )
    with op.batch_alter_table("saved_simulations", schema=None) as batch_op:
        batch_op.create_index("ix_saved_sim_user_id", ["user_id"], unique=False)
        batch_op.create_index("ix_saved_sim_user_updated", ["user_id", "updated_at"], unique=False)
        batch_op.create_index("ix_saved_sim_source", ["source_kind", "source_ref"], unique=False)


def downgrade() -> None:
    """Drop only `saved_simulations` table and indexes added by this revision."""
    with op.batch_alter_table("saved_simulations", schema=None) as batch_op:
        batch_op.drop_index("ix_saved_sim_source")
        batch_op.drop_index("ix_saved_sim_user_updated")
        batch_op.drop_index("ix_saved_sim_user_id")
    op.drop_table("saved_simulations")
