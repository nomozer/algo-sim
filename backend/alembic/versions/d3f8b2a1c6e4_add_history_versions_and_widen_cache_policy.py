"""add cache_version & policy_version to learning_history_entries and widen simulation_cache.policy_version

Additive schema evolution for safe lazy refresh of outdated historical simulations:
- Adds nullable `cache_version` (VARCHAR 16) and `policy_version` (VARCHAR 64) to
  `learning_history_entries` so pre-existing legacy rows remain identifiable (NULL)
  and up-to-date rows carry the exact runtime cache policy that produced them.
- Widens `simulation_cache.policy_version` from VARCHAR(16) to VARCHAR(64) so
  dynamic-construction policy keys (e.g. `181:route-d:dyn:<12hex>`) fit cleanly
  on PostgreSQL as well as SQLite.

Revision ID: d3f8b2a1c6e4
Revises: a4d7e2b9c5f1
Create Date: 2026-12-20 13:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d3f8b2a1c6e4"
down_revision: Union[str, Sequence[str], None] = "a4d7e2b9c5f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add version columns to `learning_history_entries` and widen `simulation_cache.policy_version`."""
    with op.batch_alter_table("learning_history_entries", schema=None) as batch_op:
        batch_op.add_column(sa.Column("cache_version", sa.String(length=16), nullable=True))
        batch_op.add_column(sa.Column("policy_version", sa.String(length=64), nullable=True))

    with op.batch_alter_table("simulation_cache", schema=None) as batch_op:
        batch_op.alter_column(
            "policy_version",
            existing_type=sa.String(length=16),
            type_=sa.String(length=64),
            existing_nullable=False,
        )


def downgrade() -> None:
    """Revert version columns on `learning_history_entries` and `simulation_cache.policy_version` width."""
    with op.batch_alter_table("simulation_cache", schema=None) as batch_op:
        batch_op.alter_column(
            "policy_version",
            existing_type=sa.String(length=64),
            type_=sa.String(length=16),
            existing_nullable=False,
        )

    with op.batch_alter_table("learning_history_entries", schema=None) as batch_op:
        batch_op.drop_column("policy_version")
        batch_op.drop_column("cache_version")
