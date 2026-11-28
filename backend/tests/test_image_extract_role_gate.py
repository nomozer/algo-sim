# -*- coding: utf-8 -*-
"""`POST /api/image/extract` per role (run production-runtime-default-cutover, Phase L).

Pre-existing defect, present on `main` (`d482ae988`, main.py:1363) and WT3: `_cong_luot_thu` calls `Role(user.role)` and
the closed signup enum `Role` has no `admin` (admins are server-owned, `manage_admin.py`), so an admin's image upload
raises `ValueError` → HTTP 500. Not fixed here: the accounts/admin code is owned by another session; this strict xfail
is the reproducer and turns red (XPASS) as soon as the owner's fix lands, so it cannot be forgotten.
Correction proposal: docs/evaluation/geometry/runs/production-runtime-default-cutover/ADMIN_IMAGE_EXTRACTION_PROPOSAL.md
"""
from __future__ import annotations

import base64
import io
import secrets

import pytest
from fastapi.testclient import TestClient

from app import main as M


def _png() -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (32, 24), "white").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _client_for(role: str) -> TestClient:
    from app.accounts import service
    from app.accounts.policy import Role
    from app.persistence.classroom_models import User

    c = TestClient(M.app, raise_server_exceptions=False)
    with M.SessionLocal() as s:
        user = service.create_user(s, email=f"img-{role}-{secrets.token_hex(5)}@algosim.test", display_name="Image gate",
                                   password="i" + secrets.token_hex(8), role=Role.STUDENT)
        if role != "student":
            s.get(User, user.id).role = role  # teacher/admin rows exist only through server-owned paths
        s.flush()
        token = service.new_session(s, user_id=user.id).token
        s.commit()
    c.cookies.set(service.SESSION_COOKIE, token)
    return c


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")  # the emergency stop answers before any provider work
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)


@pytest.mark.parametrize("role", ["student", "teacher"])
def test_signed_in_roles_reach_the_live_ai_stop(offline, role):
    r = _client_for(role).post("/api/image/extract", json={"content": _png(), "mime_type": "image/png"})
    assert r.status_code == 503 and r.json().get("error_code", r.json().get("reason_code")) in ("LIVE_AI_DISABLED", None), r.text


def test_guest_without_a_session_gets_session_required(offline):
    r = TestClient(M.app).post("/api/image/extract", json={"content": _png(), "mime_type": "image/png"})
    assert r.status_code == 401


@pytest.mark.xfail(strict=True, reason="pre-existing: Role('admin') raises in main._cong_luot_thu (owner: accounts session)")
def test_admin_reaches_the_live_ai_stop_instead_of_a_500(offline):
    r = _client_for("admin").post("/api/image/extract", json={"content": _png(), "mime_type": "image/png"})
    assert r.status_code == 503, r.status_code
