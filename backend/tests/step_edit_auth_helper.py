# -*- coding: utf-8 -*-
"""Shared test helper for authenticating Teacher/Admin sessions in Step Editor HTTP tests."""
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone

from app.persistence.classroom_models import AuthSession, User, UserAccountMeta
from app.persistence.db import Base
from app.simulation import step_edit_router


def step_editor_auth_headers(
    session_factory=None,
    *,
    role: str = "teacher",
    status: str | None = None,
    tag: str | None = None,
    existing_email: str | None = None,
    raw_token: str | None = None,
) -> dict[str, str]:
    """Seed an authorized Teacher/Admin session in the active test DB and return Cookie headers.

    When `existing_email` is provided, attaches an AuthSession to that already-seeded User
    without mutating the `users` table (preserving table-digest invariants in migration tests).
    """
    sf = session_factory or step_edit_router.SessionLocal
    with sf() as db:
        bind = db.get_bind()
        if bind.dialect.name == "sqlite":
            Base.metadata.create_all(
                bind=bind,
                tables=[User.__table__, UserAccountMeta.__table__, AuthSession.__table__],
                checkfirst=True,
            )
        if existing_email:
            user = db.query(User).filter(User.email == existing_email).one()
        else:
            slug = (tag or uuid.uuid4().hex[:8]).lower().replace(" ", "-")
            email = f"step-editor-{role}-{slug}-{uuid.uuid4().hex[:6]}@algosim.test"
            user = User(
                email=email,
                display_name=f"Editor {slug}",
                password_hash="x",
                role=role,
                must_change_password=False,
            )
            db.add(user)
            db.flush()
            default_status = status or ("verified" if role == "teacher" else "active")
            db.add(UserAccountMeta(user_id=user.id, status=default_status))
        token = (raw_token or secrets.token_urlsafe(32))[:64]
        db.add(
            AuthSession(
                token=token,
                user_id=user.id,
                guest_trials_used=0,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            )
        )
        db.commit()
    return {"Cookie": f"algosim_session={token}"}
