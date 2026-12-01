"""ORM model for read-only simulation sharing snapshots (`shared_simulations`).

Kept separate from core geometry modules (`backend/app/simulation/**` and `backend/app/ai/**`)
so product sharing persistence evolves independently without modifying the geometry kernel.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, _now


class SharedSimulation(Base):
    """Immutable read-only snapshot shared via an opaque unguessable `share_id`."""

    __tablename__ = "shared_simulations"
    __table_args__ = (
        Index(
            "ix_shared_simulations_owner_source_state",
            "owner_user_id",
            "source_key",
            "access_state",
        ),
        Index(
            "ix_shared_simulations_owner_history",
            "owner_user_id",
            "source_history_key",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    share_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    owner_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    source_key: Mapped[str] = mapped_column(String(128), index=True)
    source_history_key: Mapped[str | None] = mapped_column(
        String(80), nullable=True, index=True
    )
    source_sample_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    schema_version: Mapped[str] = mapped_column(
        String(48), default="simulation-share-snapshot/1"
    )
    title: Mapped[str] = mapped_column(String(240))
    snapshot_json: Mapped[str] = mapped_column(Text)
    snapshot_sha256: Mapped[str] = mapped_column(String(64))
    access_state: Mapped[str] = mapped_column(String(24), default="public_link")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
