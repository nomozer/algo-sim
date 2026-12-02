"""ORM model for authenticated Personal Library references (`saved_simulations`).

Stores normalized references (`public_sample`, `personal_history`, `shared_link`)
instead of duplicating heavy 3D scene snapshots, enabling real-time share revocation
and History LRU protection without touching core geometry modules.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, _now


class SavedSimulation(Base):
    """Saved Personal Library item belonging strictly to `user_id`."""

    __tablename__ = "saved_simulations"
    __table_args__ = (
        UniqueConstraint("user_id", "source_kind", "source_ref", name="uq_saved_sim_user_source"),
        Index("ix_saved_sim_user_id", "user_id"),
        Index("ix_saved_sim_user_updated", "user_id", "updated_at"),
        Index("ix_saved_sim_source", "source_kind", "source_ref"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source_kind: Mapped[str] = mapped_column(String(24), nullable=False)
    source_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    title_snapshot: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    simulation_id: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    solid_family: Mapped[str | None] = mapped_column(String(32), nullable=True)
    step_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
