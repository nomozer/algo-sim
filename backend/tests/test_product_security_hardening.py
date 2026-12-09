# -*- coding: utf-8 -*-
"""Comprehensive regression, independent, and combination tests for Product Security & Reliability Hardening."""

from __future__ import annotations

import asyncio
import io
import json
import secrets
import zipfile

import pytest
from fastapi.testclient import TestClient
from lxml import etree
from sqlalchemy import select

from app import idempotency
from app import main as main_mod
from app.accounts import mailer, passwords, service as accounts_service
from app.accounts import router as accounts_router
from app.ingestion import admission, document_reader, local_ocr
from app.persistence.classroom_models import (
    AdminAnalysisTelemetry,
    AdminAuditLogEntry,
    User,
)
from app.persistence.sharing_models import SharedSimulation
from app.sharing import snapshot as sharing_snapshot
from app.simulation import step_edit_router
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401
from tests.test_postgres_integration import _alembic, pg_container  # noqa: F401
from tests.test_simulation_sharing_postgres import pg_sharing_app  # noqa: F401


def _make_admin(email: str = "hardening-admin@example.test") -> int:
    with accounts_router.SessionLocal() as db:
        u, _, _ = accounts_service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email=email, display_name="Hardening Admin", create_if_missing=True
        )
        db.commit()
        return int(u.id)


def _minimal_valid_scene() -> dict:
    return {
        "objects": [
            {
                "id": "S",
                "type": "point3",
                "label": "S",
                "render": "point",
                "origin": "given",
                "producer": None,
                "depends": [],
                "xyz": ["0", "0", "3"],
            }
        ],
        "free_objects": ["S"],
        "events": [{"step_index": 0, "text": "Dựng điểm S", "objects": ["S"], "depends": []}],
    }


def _minimal_share_snapshot(title: str = "Chóp S.ABC") -> dict:
    return {
        "schemaVersion": "simulation-share-snapshot/1",
        "title": title,
        "problemStatement": "Cho hình chóp S.ABC.",
        "simulationId": "generic.semantic_program",
        "domain": "geometry",
        "scene3d": _minimal_valid_scene(),
    }


def _history_body(history_id: str, title: str = "Bài toán hardening") -> dict:
    return {
        "id": history_id,
        "timestamp": 1733550000000,
        "input": "Cho hình chóp S.ABC",
        "originalInput": "Cho hình chóp S.ABC",
        "simulationId": "generic.semantic_program",
        "title": title,
        "domain": "geometry",
        "envelope": {
            "simulation": "generic.semantic_program",
            "title": title,
            "scene3d": _minimal_valid_scene(),
        },
        "lastCursor": 0,
        "visualMode": "3d",
    }


def _build_docx_bytes(
    *,
    doc_xml: bytes | None = None,
    rels_xml: bytes | None = None,
    extra_entries: dict[str, bytes] | None = None,
    compression: int = zipfile.ZIP_DEFLATED,
) -> bytes:
    buf = io.BytesIO()
    default_doc = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        b"<w:body><w:p><w:r><w:t>Cho hinh chop S.ABCD.</w:t></w:r></w:p></w:body>"
        b"</w:document>"
    )
    default_rels = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>'
    )
    with zipfile.ZipFile(buf, "w", compression=compression) as zf:
        zf.writestr("[Content_Types].xml", b"<Types/>")
        zf.writestr("word/document.xml", doc_xml if doc_xml is not None else default_doc)
        zf.writestr("word/_rels/document.xml.rels", rels_xml if rels_xml is not None else default_rels)
        for name, raw in (extra_entries or {}).items():
            zf.writestr(name, raw)
    return buf.getvalue()


# ── Group A: SMTP TLS, Passwords, Rate Limits & Email Caps (F-01, F-02, F-03) ──────────────────────


def test_f01_smtp_non_loopback_refuses_plaintext_and_configures_verified_tls(monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("EMAIL_ENABLED", "true")
    monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@example.test>")
    monkeypatch.setenv("ALGOSIM_SMTP_HOST", "smtp.remote.example.test")
    monkeypatch.setenv("ALGOSIM_SMTP_PORT", "587")
    monkeypatch.setenv("ALGOSIM_SMTP_USER", "mailer-user")
    monkeypatch.setenv("ALGOSIM_SMTP_PASSWORD", "mailer-secret")
    monkeypatch.setenv("ALGOSIM_SMTP_STARTTLS", "0")
    monkeypatch.setenv("ALGOSIM_SMTP_SSL", "0")
    mailer.set_email_transport(None)
    mailer.reset_volume_limits()

    msg = mailer.OutgoingEmail(
        to="student@example.test",
        subject="Test",
        html="<p>Test</p>",
        text="Test",
        category="verify_email",
    )
    res = mailer.send_email(msg)
    assert res.status == "failed"
    assert res.reason == "SMTP_TLS_REQUIRED"

    # Unauthenticated non-loopback SMTP without credentials ALSO refuses plaintext SMTP (Medium F-01)
    monkeypatch.delenv("ALGOSIM_SMTP_USER", raising=False)
    monkeypatch.delenv("ALGOSIM_SMTP_PASSWORD", raising=False)
    res_unauth = mailer.send_email(msg)
    assert res_unauth.status == "failed"
    assert res_unauth.reason == "SMTP_TLS_REQUIRED"
    assert mailer._is_loopback_host("::ffff:127.0.0.1") is True
    assert mailer.is_definite_non_delivery(res) is True

    # Implicit SSL on port 465 uses ssl.create_default_context()
    captured: list[str] = []

    class _FakeSMTPSSL:
        def __init__(self, host, port, timeout=10, context=None):
            assert context is not None
            assert context.verify_mode != 0
            captured.append(f"ssl:{host}:{port}")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def login(self, user, pw):
            captured.append(f"login:{user}")

        def send_message(self, em):
            captured.append("sent")

    monkeypatch.setenv("ALGOSIM_SMTP_USER", "mailer-user")
    monkeypatch.setenv("ALGOSIM_SMTP_PASSWORD", "mailer-secret")
    monkeypatch.setenv("ALGOSIM_SMTP_PORT", "465")
    monkeypatch.setenv("ALGOSIM_SMTP_SSL", "1")
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", _FakeSMTPSSL)
    res_ssl = mailer.send_email(msg)
    assert res_ssl.status == "accepted"
    assert captured == ["ssl:smtp.remote.example.test:465", "login:mailer-user", "sent"]


def test_f02_dummy_kdf_parity_and_max_password_length(api, monkeypatch):
    monkeypatch.setattr(passwords, "DEFAULT_ITERATIONS", 1_000)
    calls: list[int] = []
    orig_dummy = passwords.dummy_verify_password

    def _spy_dummy(pw: str = "") -> None:
        calls.append(len(pw))
        return orig_dummy(pw)

    monkeypatch.setattr(passwords, "dummy_verify_password", _spy_dummy)
    assert passwords.verify_password("any-password-123", "corrupt-hash-format") is False
    assert calls == [len("any-password-123")]

    oversized = "A" * (passwords.MAX_PASSWORD_LENGTH + 1)
    assert passwords.verify_password(oversized, passwords.hash_password("ValidPass123!")) is False
    res_reg = api.post(
        "/api/auth/register",
        json={"email": "longpw@example.test", "displayName": "Long Pw", "password": oversized},
    )
    assert res_reg.status_code in (400, 422)


def test_f03_email_daily_cap_public_subcap_category_partition_and_ip_limits(api, monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_ENABLED", "true")
    monkeypatch.setenv("RESEND_API_KEY", "re_dummy_cap")
    monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@example.test>")
    monkeypatch.setenv("EMAIL_MAX_PER_DAY", "6")
    monkeypatch.setenv("EMAIL_MAX_PER_HOUR", "100")
    monkeypatch.setenv("EMAIL_MAX_PER_RECIPIENT_PER_HOUR", "5")
    mailer.set_email_transport(lambda m: mailer.SendResult("accepted", provider_id="ok"))
    mailer.reset_volume_limits()
    try:
        # With daily_cap=6 -> public_daily_cap = 6 // 2 = 3; 4th public send throttled without starving other categories
        for idx in range(3):
            ok_pub = mailer.send_email(
                mailer.OutgoingEmail(
                    to=f"pub{idx}@example.test",
                    subject="Verify",
                    html="<p>V</p>",
                    text="V",
                    category="verify_email",
                )
            )
            assert ok_pub.status == "accepted"

        throttled_pub = mailer.send_email(
            mailer.OutgoingEmail(
                to="pub3@example.test",
                subject="Verify",
                html="<p>V</p>",
                text="V",
                category="verify_email",
            )
        )
        assert throttled_pub.status == "throttled"
        assert throttled_pub.reason == "EMAIL_VOLUME_LIMIT"

        # Non-public category still succeeds within remaining daily quota and category partition per recipient
        ok_act = mailer.send_email(
            mailer.OutgoingEmail(
                to="pub0@example.test",
                subject="Activated",
                html="<p>A</p>",
                text="A",
                category="account_activation",
            )
        )
        assert ok_act.status == "accepted"

        # Verify default tighter IP limits in production (40 register, 20 recovery) when env unset
        monkeypatch.delenv("AUTH_REGISTER_IP_MAX_ATTEMPTS", raising=False)
        monkeypatch.delenv("AUTH_RECOVERY_IP_MAX_ATTEMPTS", raising=False)
        accounts_router._AUTH_RATE_BUCKETS.clear()
        for idx in range(20):
            r = api.post("/api/auth/forgot-password", json={"email": f"ipcap{idx}@example.test"})
            assert r.status_code == 200
        r_blocked = api.post("/api/auth/forgot-password", json={"email": "ipcap21@example.test"})
        assert r_blocked.status_code == 429
    finally:
        mailer.set_email_transport(None)
        mailer.reset_volume_limits()


# ── Group A: RBAC Projections, Maintenance, Must-Change-Password, Diagnostics, Idempotency ────────


def test_f04_f09_f10_f11_rbac_projection_maintenance_password_gate_and_diagnostics(api, monkeypatch):
    _make_admin("adm-f04@example.test")
    stu_email = "stu-f04@example.test"
    reg = register(api, email=stu_email, name="Student F04")
    assert reg.status_code == 200
    stu_id = reg.json()["user"]["id"]

    adm = new_client(api)
    assert login(adm, email="adm-f04@example.test", password=TEST_PASSWORD).status_code == 200

    # Admin sets sensitive adminNote & forces mustChangePassword=True
    p_res = adm.patch(
        f"/api/admin/users/{stu_id}",
        json={"adminNote": "Internal risk note SECRET-NOTE", "customDailyLimit": 77},
    )
    assert p_res.status_code == 200
    assert p_res.json()["user"]["adminNote"] == "Internal risk note SECRET-NOTE"

    # Self-service /api/auth/me NEVER exposes adminNote or admin-only fields (F-04)
    me = api.get("/api/auth/me").json()["user"]
    for hidden in (
        "adminNote",
        "customDailyLimit",
        "hasCustomDailyLimit",
        "tokenCap",
        "passwordResetRequestedAt",
        "activationInviteSentAt",
    ):
        assert hidden not in me

    # F-14: Admin toggling mustChangePassword=True immediately revokes all existing sessions of that user
    assert (
        adm.patch(f"/api/admin/users/{stu_id}", json={"mustChangePassword": True}).status_code == 200
    )
    assert api.get("/api/auth/me").json()["user"] is None

    # F-10: Logging in again yields session blocked with 403 PASSWORD_CHANGE_REQUIRED across protected routes
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "authenticated")
    stu_forced = new_client(api)
    assert login(stu_forced, email=stu_email, password=TEST_PASSWORD).status_code == 200
    for method, url, payload in (
        ("GET", "/api/library/saved", None),
        ("POST", "/api/history", _history_body("h-blocked")),
        ("POST", "/api/shares", {"sourceKey": "sample:demo", "snapshot": _minimal_share_snapshot()}),
        ("POST", "/api/simulation/construction/plan", {"problem_text": "Cho hình chóp S.ABC", "raw_facts_payload": {}}),
        ("POST", "/api/simulation/construction/analyze-text", {"text": "Cho hình chóp S.ABC"}),
        ("POST", "/api/analyze", {"input": {"type": "text", "content": "Cho hình chóp S.ABC"}}),
    ):
        req = stu_forced.post(url, json=payload, headers={"Idempotency-Key": "K" * 20}) if method == "POST" else stu_forced.get(url)
        assert req.status_code == 403, f"Expected 403 for {url}, got {req.status_code}: {req.text}"
        assert "PASSWORD_CHANGE_REQUIRED" in req.text or "đổi mật khẩu tạm thời" in req.text

    # Teacher with mustChangePassword=True also receives 403 on /api/simulation/steps/edit
    t_email = "teacher-f10@example.test"
    t_res = adm.post(
        "/api/admin/users",
        json={"email": t_email, "displayName": "Teacher F10", "role": "teacher", "password": TEST_PASSWORD},
    )
    assert t_res.status_code in (200, 201), t_res.text
    t_id = t_res.json()["user"]["id"]
    assert adm.patch(f"/api/admin/users/{t_id}", json={"status": "active", "mustChangePassword": True}).status_code == 200
    t_forced = new_client(api)
    assert login(t_forced, email=t_email, password=TEST_PASSWORD).status_code == 200
    r_step_edit = t_forced.post(
        "/api/simulation/steps/edit",
        json={"session_id": "s1", "step_id": "st0", "step_index": 0, "edited_instruction": "x", "scene3d": _minimal_valid_scene()},
    )
    assert r_step_edit.status_code == 403
    assert r_step_edit.headers.get("X-Axo-Error-Code") == "PASSWORD_CHANGE_REQUIRED"
    assert (
        t_forced.post(
            "/api/auth/password",
            json={"currentPassword": TEST_PASSWORD, "newPassword": "TeacherPass-" + secrets.token_hex(4) + "!"},
        ).status_code
        == 200
    )

    # Change password succeeds AND rotates session token (old cookie rejected, new cookie active - F-14)
    old_cookie = stu_forced.cookies.get(accounts_service.SESSION_COOKIE)
    assert old_cookie
    new_pw = "RotatedPass-" + secrets.token_hex(4) + "!"
    r_pw = stu_forced.post(
        "/api/auth/password",
        json={"currentPassword": TEST_PASSWORD, "newPassword": new_pw},
    )
    assert r_pw.status_code == 200, r_pw.text
    new_cookie = stu_forced.cookies.get(accounts_service.SESSION_COOKIE)
    assert new_cookie and new_cookie != old_cookie

    stale_client = new_client(api)
    stale_client.cookies.set(accounts_service.SESSION_COOKIE, old_cookie)
    assert stale_client.get("/api/auth/me").json()["user"] is None

    # F-09: Maintenance mode blocks non-admin write/analyze/library/sharing/step-edit/cancel/feedback-approve AND blocks unauth guest session minting
    from app.persistence.classroom_models import AuthSession

    assert adm.put("/api/admin/settings", json={"maintenanceMode": True}).status_code == 200
    assert stu_forced.post("/api/history", json=_history_body("h-maint")).status_code == 503
    assert stu_forced.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "chop-tu-giac-deu"}).status_code == 503
    assert stu_forced.post("/api/shares", json={"sourceKey": "sample:demo", "snapshot": _minimal_share_snapshot()}).status_code == 503
    assert t_forced.post("/api/simulation/steps/edit", json={"session_id": "s1", "step_id": "st0", "step_index": 0, "edited_instruction": "x", "scene3d": _minimal_valid_scene()}).status_code == 503
    assert t_forced.post("/api/simulation/steps/cancel", json={"session_id": "s1", "client_request_id": "req-1"}).status_code == 503
    assert t_forced.post("/api/simulation/feedback/fb-1/approve", json={"approved": False}).status_code == 503
    assert stu_forced.post(
        "/api/analyze",
        json={"input": {"type": "text", "content": "Cho hình chóp S.ABC"}},
        headers={"Idempotency-Key": "M" * 20},
    ).status_code == 503
    with accounts_router.SessionLocal() as db:
        before_sessions = db.query(AuthSession).count()
    anon_maint = new_client(api)
    r_prep_maint = anon_maint.post("/api/input/prepare", json={"content": "Cho hình chóp S.ABC"})
    assert r_prep_maint.status_code == 503
    with accounts_router.SessionLocal() as db:
        assert db.query(AuthSession).count() == before_sessions
    assert adm.get("/api/admin/overview").status_code == 200
    assert adm.put("/api/admin/settings", json={"maintenanceMode": False}).status_code == 200

    # F-11: /api/health omits runtime; diagnostics/runtime fails closed in prod for non-admins
    health = api.get("/api/health").json()
    assert "runtime" not in health
    monkeypatch.setenv("ALGOSIM_ENV", "production")
    monkeypatch.delenv("EXPOSE_RUNTIME_DIAGNOSTICS", raising=False)
    monkeypatch.delenv("ALGOSIM_DIAGNOSTICS_TOKEN", raising=False)
    assert stu_forced.get("/api/diagnostics/runtime").status_code == 403
    assert adm.get("/api/diagnostics/runtime").status_code == 200


def test_f07_streaming_body_limit_docs_gate_and_collection_bounds(api, monkeypatch):
    # Direct ASGI test for chunked request (NO Content-Length header!) > 64KB on /api/library/saved
    async def _send_chunked_over_limit() -> list[dict]:
        sent: list[dict] = []
        chunks = [
            {"type": "http.request", "body": b"x" * 40_000, "more_body": True},
            {"type": "http.request", "body": b"y" * 40_000, "more_body": False},
        ]

        async def _recv():
            return chunks.pop(0) if chunks else {"type": "http.disconnect"}

        async def _send(msg):
            sent.append(msg)

        async def _dummy_app(scope, receive, send):
            while True:
                m = await receive()
                if not m.get("more_body", False):
                    break
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        mw = main_mod._StreamingBodyLimitAndDocsGateMiddleware(_dummy_app)
        scope = {"type": "http", "method": "POST", "path": "/api/library/saved", "headers": []}
        await mw(scope, _recv, _send)
        return sent

    msgs = asyncio.run(_send_chunked_over_limit())
    assert msgs[0]["status"] == 413
    assert json.loads(msgs[1]["body"])["reason_code"] == "PAYLOAD_TOO_LARGE"

    # Docs gate in production fails closed unless explicitly enabled
    monkeypatch.setenv("ALGOSIM_ENV", "production")
    monkeypatch.delenv("ENABLE_API_DOCS", raising=False)
    assert api.get("/docs").status_code == 404
    assert api.get("/openapi.json").status_code == 404

    # Collection upper bounds (max_length=500 on admin bulk requests, max_length=256 on StepEditRequest)
    _make_admin("adm-bounds@example.test")
    adm = new_client(api)
    assert login(adm, email="adm-bounds@example.test", password=TEST_PASSWORD).status_code == 200
    assert (
        adm.post("/api/admin/users/bulk", json={"action": "suspend", "userIds": list(range(1, 502))}).status_code
        == 422
    )
    assert (
        adm.post(
            "/api/admin/users/bulk-activation",
            json={"mode": "selected", "userIds": list(range(1, 502))},
        ).status_code
        == 422
    )
    assert (
        adm.post(
            "/api/admin/notifications/mark-all-read",
            json={"eventKeys": [f"k{i}" for i in range(501)]},
        ).status_code
        == 422
    )
    with pytest.raises(ValueError):
        step_edit_router.StepEditRequest(
            session_id="s1",
            step_id="st0",
            step_index=0,
            edited_instruction="Dựng S",
            target_ids=[f"T{i}" for i in range(257)],
            scene3d=_minimal_valid_scene(),
        )


def test_f12_analyze_idempotency_reverifies_and_invalidates_on_logout(api):
    from fastapi.responses import JSONResponse

    idempotency._entries.clear()
    try:
        reg = register(api, email="idem-f12@example.test", name="Idem User")
        assert reg.status_code == 200
        uid = reg.json()["user"]["id"]
        cookie_val = api.cookies.get(accounts_service.SESSION_COOKIE)
        assert cookie_val

        async def _exercise():
            calls = 0

            async def _produce():
                nonlocal calls
                calls += 1
                return JSONResponse(status_code=200, content={"ok": True})

            async def _deny():
                return JSONResponse(status_code=403, content={"reason_code": "PASSWORD_CHANGE_REQUIRED"})

            r1 = await idempotency.run_once(
                "IDEMKEY_" + ("A" * 16),
                cookie_val,
                "payload-1",
                _produce,
                user_id=uid,
            )
            assert r1.status_code == 200 and calls == 1

            # Replay refused if verify_before_replay rejects (e.g. user later suspended / mustChangePassword)
            denied = await idempotency.run_once(
                "IDEMKEY_" + ("A" * 16),
                cookie_val,
                "payload-1",
                _produce,
                user_id=uid,
                verify_before_replay=_deny,
            )
            assert denied.status_code == 403
            assert calls == 1

            # Logout invalidates cached entries for this user/scope
            assert api.post("/api/auth/logout").status_code == 200
            r2 = await idempotency.run_once(
                "IDEMKEY_" + ("A" * 16),
                cookie_val,
                "payload-1",
                _produce,
                user_id=uid,
            )
            assert calls == 2 and r2.headers.get("Idempotent-Replayed") != "true"

        asyncio.run(_exercise())
    finally:
        idempotency._entries.clear()


def test_f13_snapshot_rejects_disallowed_types_case_keys_node_limits_and_foreign_edit_session(api):
    # Disallowed scene3d type
    bad_type = _minimal_share_snapshot()
    bad_type["scene3d"]["objects"][0]["type"] = "custom_xss_widget"
    with pytest.raises(sharing_snapshot.SnapshotValidationError):
        sharing_snapshot._validate_scene3d(bad_type["scene3d"])

    # Excess object id length
    long_id = _minimal_share_snapshot()
    long_id["scene3d"]["objects"][0]["id"] = "P" * 129
    with pytest.raises(sharing_snapshot.SnapshotValidationError):
        sharing_snapshot._validate_scene3d(long_id["scene3d"])

    # Events not list-of-dicts
    bad_events = _minimal_share_snapshot()
    bad_events["scene3d"]["events"] = ["not-a-dict"]
    with pytest.raises(sharing_snapshot.SnapshotValidationError):
        sharing_snapshot._validate_scene3d(bad_events["scene3d"])

    # Case-variant & prototype-pollution private keys stripped inside nested structures, plus trimmed obj type/id
    scrubbed = sharing_snapshot._scrub_and_validate_json_value(
        {
            "RawPrompt": "secret",
            "DebugInfo": {"k": 1},
            "__proto__": {"polluted": True},
            "constructor": "x",
            "prototype": "y",
            "nested": {"UsErId": 99, "ok": "yes"},
        }
    )
    assert "RawPrompt" not in scrubbed
    assert "DebugInfo" not in scrubbed
    assert "__proto__" not in scrubbed
    assert "constructor" not in scrubbed
    assert "prototype" not in scrubbed
    assert "UsErId" not in scrubbed["nested"]
    assert scrubbed["nested"]["ok"] == "yes"

    padded = _minimal_share_snapshot()
    padded["scene3d"]["objects"][0]["type"] = "  point3  "
    padded["scene3d"]["objects"][0]["id"] = "  S  "
    validated_padded = sharing_snapshot._validate_scene3d(padded["scene3d"])
    assert validated_padded["objects"][0]["type"] == "point3"
    assert validated_padded["objects"][0]["id"] == "S"

    # Deeply nested client_scene with alternative_plans fails cleanly 422 SNAPSHOT_DEPTH_EXCEEDED (never 500 RecursionError)
    hist_alt = _history_body("hist-alt-depth")
    hist_alt["envelope"]["alternative_plans"] = [{"scene3d": _minimal_valid_scene()}]
    owner_cli = new_client(api)
    assert register(owner_cli, email="alt-depth@example.test", name="Alt Depth").status_code == 200
    assert owner_cli.post("/api/history", json=hist_alt).status_code == 200
    nested: dict = {"leaf": 1}
    for _ in range(30):
        nested = {"sub": nested}
    deep_snap = _minimal_share_snapshot()
    deep_snap["scene3d"]["objects"][0]["meta"] = nested
    r_deep = owner_cli.post(
        "/api/shares",
        json={
            "sourceKey": "history:hist-alt-depth",
            "sourceHistoryKey": "hist-alt-depth",
            "snapshot": deep_snap,
        },
    )
    assert r_deep.status_code == 422
    assert r_deep.json().get("errorCode") == "SNAPSHOT_DEPTH_EXCEEDED"

    # Node budget exceeded
    huge = [{"x": i} for i in range(sharing_snapshot.MAX_JSON_NODES + 5)]
    with pytest.raises(sharing_snapshot.SnapshotValidationError) as exc_info:
        sharing_snapshot._scrub_and_validate_json_value(huge)
    assert exc_info.value.code == "SNAPSHOT_NODE_LIMIT_EXCEEDED"

    # Foreign editSessionId returns 403 OWNER_SPOOFING_REJECTED on POST /api/shares
    reg_a = register(api, email="owner-a@example.test", name="Owner A")
    assert reg_a.status_code == 200
    uid_a = reg_a.json()["user"]["id"]
    with accounts_router.SessionLocal() as db:
        step_edit_router.ensure_step_edit_tables(db.get_bind())
        from app.persistence.step_edit_models import StepEditSessionRecord

        db.add(
            StepEditSessionRecord(
                session_id="sess-foreign-a",
                owner_scope=f"user:{uid_a}",
                problem_key="k1",
                committed_scene_json="{}",
                revision_count=1,
            )
        )
        db.commit()

    _make_admin("adm-f13@example.test")
    adm = new_client(api)
    assert login(adm, email="adm-f13@example.test", password=TEST_PASSWORD).status_code == 200
    t_res = adm.post(
        "/api/admin/users",
        json={
            "email": "attacker-b@example.test",
            "displayName": "Teacher B",
            "role": "teacher",
            "password": TEST_PASSWORD,
        },
    )
    assert t_res.status_code in (200, 201), t_res.text
    user_b = new_client(api)
    assert login(user_b, email="attacker-b@example.test", password=TEST_PASSWORD).status_code == 200
    b_pw = "TeacherB-" + secrets.token_hex(4) + "!"
    assert (
        user_b.post("/api/auth/password", json={"currentPassword": TEST_PASSWORD, "newPassword": b_pw}).status_code
        == 200
    )
    r_spoof = user_b.post(
        "/api/shares",
        json={
            "sourceKey": "sample:chop-tu-giac-deu",
            "editSessionId": "sess-foreign-a",
            "snapshot": _minimal_share_snapshot(),
        },
    )
    assert r_spoof.status_code == 403
    assert "OWNER_SPOOFING_REJECTED" in r_spoof.text


def test_f15_f17_sec4_bulk_activation_isolation_deletion_anonymization_and_csv_escape(api, monkeypatch):
    _make_admin("adm-f15@example.test")
    stu_email = "stu-del@example.test"
    r_stu = register(api, email=stu_email, name="=CMD|'/c calc'!A0")
    assert r_stu.status_code == 200
    stu_id = r_stu.json()["user"]["id"]

    # Create a share + telemetry + step-edit RAM entry + audit log for student
    r_share = api.post(
        "/api/shares",
        json={"sourceKey": "sample:chop-tu-giac-deu", "snapshot": _minimal_share_snapshot()},
    )
    assert r_share.status_code in (200, 201)
    share_id = r_share.json()["shareId"]
    step_edit_router._LAST_COMMIT_SNAPSHOT[(f"user:{stu_id}", "s1", "r1")] = {"ok": True}

    with accounts_router.SessionLocal() as db:
        db.add(AdminAnalysisTelemetry(user_id=stu_id, role="student", outcome="ok"))
        db.add(
            AdminAuditLogEntry(
                audit_key="audit-f17",
                timestamp_display="t",
                time_ts=1,
                actor="adm-f15@example.test",
                action="seed",
                target=stu_email,
                detail="test",
                severity="info",
            )
        )
        db.commit()

    # Revoking share scrubs snapshot_json == "{}" (F-17)
    assert api.delete(f"/api/shares/{share_id}").status_code == 200
    with accounts_router.SessionLocal() as db:
        row = db.execute(select(SharedSimulation).where(SharedSimulation.share_id == share_id)).scalar_one()
        assert row.snapshot_json == "{}"

    adm = new_client(api)
    assert login(adm, email="adm-f15@example.test", password=TEST_PASSWORD).status_code == 200

    # CSV formula injection neutralization with leading whitespace / control chars (SEC-4)
    for payload in ("=1+1", "  +2+3", "\t-cmd", "\r\n@SUM(A1:A2)"):
        escaped = accounts_router._csv_safe_cell(payload)
        assert escaped.startswith("'"), f"Expected leading apostrophe for {payload!r}, got {escaped!r}"
    csv_resp = adm.get("/api/admin/export/users")
    assert csv_resp.status_code == 200
    assert "'=CMD|'/c calc'!A0" in csv_resp.text

    # Bulk activation isolates per-user commits so failure on a second pending user does not roll back the first valid commit (F-15)
    p1 = adm.post(
        "/api/admin/users",
        json={"email": "pending-ok@example.test", "displayName": "Pending OK", "role": "student"},
    )
    p2 = adm.post(
        "/api/admin/users",
        json={"email": "pending-fail@example.test", "displayName": "Pending Fail", "role": "student"},
    )
    assert p1.status_code in (200, 201) and p2.status_code in (200, 201)
    pending_1 = p1.json()["user"]["id"]
    pending_2 = p2.json()["user"]["id"]

    def _partial_transport(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        if "pending-fail" in msg.to:
            return mailer.SendResult("failed", reason="PROVIDER_HTTP_422")
        return mailer.SendResult("accepted", provider_id="bulk-1")

    mailer.set_email_transport(_partial_transport)
    mailer.reset_volume_limits()
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_ENABLED", "true")
    monkeypatch.setenv("RESEND_API_KEY", "re_dummy_bulk")
    monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@example.test>")
    try:
        bulk_act = adm.post(
            "/api/admin/users/bulk-activation",
            json={"mode": "selected", "userIds": [pending_1, pending_2]},
        )
        assert bulk_act.status_code == 200
        body = bulk_act.json()
        assert body["acceptedCount"] == 1
        assert body["failedCount"] == 1
    finally:
        mailer.set_email_transport(None)
        mailer.reset_volume_limits()

    # Delete student -> AdminAnalysisTelemetry.user_id anonymized to NULL, audit log retained, step-edit RAM purged (F-17)
    assert adm.delete(f"/api/admin/users/{stu_id}").status_code == 200
    assert not any(k[0] == f"user:{stu_id}" for k in step_edit_router._LAST_COMMIT_SNAPSHOT)
    with accounts_router.SessionLocal() as db:
        assert db.get(User, stu_id) is None
        t_rows = db.execute(select(AdminAnalysisTelemetry)).scalars().all()
        assert len(t_rows) >= 1 and all(r.user_id is None for r in t_rows)
        audits = db.execute(select(AdminAuditLogEntry).where(AdminAuditLogEntry.audit_key == "audit-f17")).scalars().all()
        assert len(audits) == 1


# ── Group B: DOCX Zip/OMML Hardening, Bounded Ingestion & OCR Worker Hygiene (F-05, F-06, §9.3, F-16) ──


def test_f05_docx_zip_and_omml_depth_fail_closed():
    # Excess ZIP entries
    too_many = {f"word/extra_{i}.xml": b"<x/>" for i in range(document_reader.MAX_DOCX_ZIP_ENTRIES + 2)}
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.extract_docx_structured(_build_docx_bytes(extra_entries=too_many))

    # Excess media entries
    too_many_media = {f"word/media/img{i}.png": b"\x89PNG\r\n\x1a\n" for i in range(document_reader.MAX_DOCX_MEDIA_COUNT + 1)}
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.extract_docx_structured(_build_docx_bytes(extra_entries=too_many_media))

    # Oversized document.xml streaming cap
    huge_doc = (
        b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
        + (b"A" * (document_reader.MAX_DOCX_XML_BYTES + 1024))
        + b"</w:t></w:r></w:p></w:body></w:document>"
    )
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.extract_docx_structured(_build_docx_bytes(doc_xml=huge_doc))

    # Oversized .rels cap
    huge_rels = (
        b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + (b"<!--" + b"R" * (document_reader.MAX_DOCX_RELS_BYTES + 1024) + b"-->")
        + b"</Relationships>"
    )
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.extract_docx_structured(_build_docx_bytes(rels_xml=huge_rels))

    # Compression ratio bomb (>1 MiB declared and >60x ratio)
    bomb_doc = (
        b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
        + (b"0" * 1_500_000)
        + b"</w:t></w:r></w:p></w:body></w:document>"
    )
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.extract_docx_structured(_build_docx_bytes(doc_xml=bomb_doc, compression=zipfile.ZIP_DEFLATED))

    # Nested OMML exceeding MAX_OMML_DEPTH=64
    ns_m = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    root = etree.Element(f"{{{ns_m}}}oMath")
    cur = root
    for _ in range(document_reader.MAX_OMML_DEPTH + 3):
        f = etree.SubElement(cur, f"{{{ns_m}}}f")
        num = etree.SubElement(f, f"{{{ns_m}}}num")
        den = etree.SubElement(f, f"{{{ns_m}}}den")
        etree.SubElement(den, f"{{{ns_m}}}t").text = "2"
        cur = num
    etree.SubElement(cur, f"{{{ns_m}}}t").text = "x"
    with pytest.raises(document_reader.InputPrepareRejected):
        document_reader.omml_to_text(root)


def test_f06_s93_f16_bounded_ingestion_and_ocr_worker_isolation(monkeypatch):
    monkeypatch.setenv("ALGOSIM_INGESTION_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("INGESTION_ADMISSION_TIMEOUT_S", "0.05")

    async def _contend():
        import threading
        import time

        entered = threading.Event()
        release = threading.Event()

        def _slow():
            entered.set()
            release.wait(timeout=2.0)
            return "done"

        task = asyncio.create_task(admission.run_bounded_ingestion(_slow))
        while not entered.is_set():
            await asyncio.sleep(0.005)
        try:
            with pytest.raises(admission.IngestionBusyError):
                await admission.run_bounded_ingestion(lambda: "second")
        finally:
            release.set()
        assert await task == "done"

    asyncio.run(_contend())

    # OCR worker env allowlist strips secrets while preserving explicit flags (F-16)
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSecretShouldBeStripped")
    monkeypatch.setenv("RESEND_API_KEY", "re_secret_stripped")
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret:pw@host/db")
    monkeypatch.setenv("APP_SESSION_SECRET", "session-secret-stripped")
    env = local_ocr._ocr_worker_env()
    for secret_key in ("GEMINI_API_KEY", "RESEND_API_KEY", "DATABASE_URL", "APP_SESSION_SECRET"):
        assert secret_key not in env
    assert env["ALLOW_LIVE_AI"] == "0"
    assert env["HF_HUB_OFFLINE"] == "1"

    # Idempotent shutdown_local_ocr terminates worker cleanly even on repeated calls
    killed: list[str] = []

    class _FakeWorker:
        def kill(self):
            killed.append("killed")

    local_ocr._WORKER = _FakeWorker()  # type: ignore[assignment]
    local_ocr.shutdown_local_ocr()
    local_ocr.shutdown_local_ocr()
    assert killed == ["killed"]
    assert local_ocr._WORKER is None


def test_s32_admission_slot_held_across_timeout_cancel_disconnect_and_exception(monkeypatch):
    """§3.2 synthetic workloads: timeout/cancel/disconnect NEVER release worker slot early."""
    import threading
    import time

    monkeypatch.setenv("ALGOSIM_INGESTION_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("INGESTION_ADMISSION_TIMEOUT_S", "0.04")
    monkeypatch.setenv("INGESTION_EXECUTION_TIMEOUT_S", "0.05")

    lock = threading.Lock()
    running = 0
    max_running = 0

    def _enter():
        nonlocal running, max_running
        with lock:
            running += 1
            if running > max_running:
                max_running = running

    def _exit():
        nonlocal running
        with lock:
            running -= 1

    async def _exercise():
        nonlocal max_running

        # 1. Normal completion
        def _fast(val: str) -> str:
            _enter()
            try:
                return f"ok:{val}"
            finally:
                _exit()

        assert await admission.run_bounded_ingestion(_fast, "alpha") == "ok:alpha"
        assert admission.get_ingestion_admission_stats() == {
            "active_workers": 0,
            "queued_waiters": 0,
            "capacity": 1,
        }

        # 2. Execution timeout + multiple follow-up requests + event loop responsiveness
        w1_entered = threading.Event()
        w1_release = threading.Event()

        def _slow_timeout():
            _enter()
            try:
                w1_entered.set()
                w1_release.wait(timeout=3.0)
                return "late"
            finally:
                _exit()

        with pytest.raises(admission.IngestionTimeoutError) as timeout_exc:
            await admission.run_bounded_ingestion(_slow_timeout)
        assert timeout_exc.value.code == "INGESTION_TIMEOUT"
        assert isinstance(timeout_exc.value, admission.IngestionBusyError)
        assert w1_entered.is_set()
        assert admission.get_ingestion_admission_stats()["active_workers"] == 1

        # Multiple consecutive follow-up requests MUST fail fast with INGESTION_BUSY while thread still runs
        for _ in range(3):
            with pytest.raises(admission.IngestionBusyError) as busy_exc:
                await admission.run_bounded_ingestion(_fast, "blocked-by-timeout")
            assert busy_exc.value.code == "INGESTION_BUSY"
        assert max_running == 1

        # Event loop remains responsive while thread slot is saturated
        t0 = time.monotonic()
        for _ in range(10):
            await asyncio.sleep(0)
        assert time.monotonic() - t0 < 0.1

        # Only after worker finishes does slot release and next request succeed
        w1_release.set()
        for _ in range(40):
            if admission.get_ingestion_admission_stats()["active_workers"] == 0:
                break
            await asyncio.sleep(0.01)
        assert admission.get_ingestion_admission_stats()["active_workers"] == 0
        assert await admission.run_bounded_ingestion(_fast, "after-timeout") == "ok:after-timeout"

        # 3. Task cancellation while running + queued waiter cancellation
        monkeypatch.setenv("INGESTION_EXECUTION_TIMEOUT_S", "5.0")
        w2_entered = threading.Event()
        w2_release = threading.Event()

        def _slow_cancel():
            _enter()
            try:
                w2_entered.set()
                w2_release.wait(timeout=3.0)
                return "done"
            finally:
                _exit()

        task_running = asyncio.create_task(admission.run_bounded_ingestion(_slow_cancel))
        while not w2_entered.is_set():
            await asyncio.sleep(0.005)
        monkeypatch.setenv("INGESTION_ADMISSION_TIMEOUT_S", "2.0")
        task_queued = asyncio.create_task(admission.run_bounded_ingestion(_fast, "queued-cancelled"))
        await asyncio.sleep(0.02)
        assert admission.get_ingestion_admission_stats()["queued_waiters"] == 1

        task_queued.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task_queued

        task_running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task_running

        # Cancelled running task STILL holds worker slot while _slow_cancel blocks!
        monkeypatch.setenv("INGESTION_ADMISSION_TIMEOUT_S", "0.04")
        assert admission.get_ingestion_admission_stats()["active_workers"] == 1
        with pytest.raises(admission.IngestionBusyError):
            await admission.run_bounded_ingestion(_fast, "blocked-by-cancel")
        assert max_running == 1

        w2_release.set()
        for _ in range(40):
            if admission.get_ingestion_admission_stats()["active_workers"] == 0:
                break
            await asyncio.sleep(0.01)
        assert admission.get_ingestion_admission_stats() == {
            "active_workers": 0,
            "queued_waiters": 0,
            "capacity": 1,
        }

        # 4. Simulated client disconnect mid-request & HTTP 503 check on concurrent call
        w3_entered = threading.Event()
        w3_release = threading.Event()

        def _slow_disconnect():
            _enter()
            try:
                w3_entered.set()
                w3_release.wait(timeout=3.0)
                return "disconnected-finished"
            finally:
                _exit()

        disconnected_req = asyncio.create_task(admission.run_bounded_ingestion(_slow_disconnect))
        while not w3_entered.is_set():
            await asyncio.sleep(0.005)
        # Simulate ASGI server cancelling handler on client disconnect
        disconnected_req.cancel()
        with pytest.raises(asyncio.CancelledError):
            await disconnected_req
        assert admission.get_ingestion_admission_stats()["active_workers"] == 1
        busy_resp = main_mod._ingestion_busy_response(admission.IngestionBusyError.code)
        assert busy_resp.status_code == 503
        timeout_resp = main_mod._ingestion_busy_response(admission.IngestionTimeoutError.code)
        assert timeout_resp.status_code == 503
        assert json.loads(timeout_resp.body)["reason_code"] == "INGESTION_TIMEOUT"

        w3_release.set()
        for _ in range(40):
            if admission.get_ingestion_admission_stats()["active_workers"] == 0:
                break
            await asyncio.sleep(0.01)

        # 5. Worker exception releases slot cleanly
        def _boom():
            _enter()
            try:
                raise RuntimeError("boom")
            finally:
                _exit()

        with pytest.raises(RuntimeError, match="boom"):
            await admission.run_bounded_ingestion(_boom)
        assert admission.get_ingestion_admission_stats()["active_workers"] == 0
        assert await admission.run_bounded_ingestion(_fast, "recovered") == "ok:recovered"
        assert max_running == 1

    asyncio.run(_exercise())


# ── PostgreSQL 16 Verification (marker-gated ONLY on this function) ─────────────────────────────────


@pytest.mark.postgres
def test_pg16_user_delete_anonymizes_telemetry_and_share_revoke_scrubs_snapshot(pg_sharing_app):
    app, TestSession, _engine = pg_sharing_app
    admin_pw = "PgHardAdmin-" + secrets.token_hex(6) + "!"
    with TestSession() as db:
        accounts_service.upsert_or_rotate_admin_credentials(
            db, password=admin_pw, email="pg.hard.adm@example.test", display_name="PG Hard Admin", create_if_missing=True
        )
        db.commit()

    stu_email = "pg.hard.stu@example.test"
    stu_pw = "PgHardStu-" + secrets.token_hex(6) + "!"
    with TestClient(app) as stu:
        r_reg = stu.post(
            "/api/auth/register",
            json={"email": stu_email, "displayName": "PG Hard Student", "password": stu_pw},
        )
        assert r_reg.status_code == 200, r_reg.text
        stu_id = r_reg.json()["user"]["id"]
        assert stu.post("/api/history", json=_history_body("pg-hard-h1")).status_code == 200
        r_share = stu.post(
            "/api/shares",
            json={
                "sourceKey": "history:pg-hard-h1",
                "sourceHistoryKey": "pg-hard-h1",
                "snapshot": _minimal_share_snapshot("PG Hard Share"),
            },
        )
        assert r_share.status_code in (200, 201), r_share.text
        share_id = r_share.json()["shareId"]
        assert stu.delete(f"/api/shares/{share_id}").status_code == 200

    with TestSession() as db:
        scrubbed = db.execute(select(SharedSimulation).where(SharedSimulation.share_id == share_id)).scalar_one()
        assert scrubbed.snapshot_json == "{}"
        db.add(AdminAnalysisTelemetry(user_id=stu_id, role="student", outcome="ok"))
        db.add(
            AdminAuditLogEntry(
                audit_key="pg-hard-audit-1",
                timestamp_display="t",
                time_ts=1,
                actor="pg.hard.adm@example.test",
                action="seed",
                target=stu_email,
                detail="pg",
                severity="info",
            )
        )
        db.commit()

    with TestClient(app) as adm:
        assert adm.post("/api/auth/login", json={"email": "pg.hard.adm@example.test", "password": admin_pw}).status_code == 200
        assert adm.delete(f"/api/admin/users/{stu_id}").status_code == 200

    with TestSession() as db:
        assert db.get(User, stu_id) is None
        telemetry = db.execute(select(AdminAnalysisTelemetry)).scalars().all()
        assert len(telemetry) >= 1
        assert all(row.user_id is None for row in telemetry)
        audits = db.execute(
            select(AdminAuditLogEntry).where(AdminAuditLogEntry.audit_key == "pg-hard-audit-1")
        ).scalars().all()
        assert len(audits) == 1
