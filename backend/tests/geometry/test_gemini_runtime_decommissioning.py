# -*- coding: utf-8 -*-
"""Decommissioning tests proving Gemini is completely removed from the active runtime.

Covers:
1. Absence of `app.ai.gemini`, live transports, and cloud runtime symbols.
2. AST & static scan of `backend/app/` for 0 active Gemini imports, URLs, or key reads.
3. Fail-closed HTTP 503 `INVALID_HYBRID_ROUTE_MODE` for retired cloud/legacy route modes
   and offline local-native serving on `/api/analyze`.
4. Fail-closed `/api/image/extract` and image `/api/input/prepare`, while text DOCX works offline (`vlm_calls=0`).
5. `/api/health`, `/api/diagnostics/runtime`, and `/api/admin/overview` reporting local-native model identity.
"""
from __future__ import annotations

import ast
import base64
import importlib
import io
from pathlib import Path
import secrets

from docx import Document
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app import main as M
from app.accounts import router as accounts_router
from app.ai import function_calling as FC, hybrid_offline as HO
from tests.route_client import sign_in

APP_DIR = Path(__file__).resolve().parents[2] / "app"


def _png_b64() -> str:
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), "white").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _docx_b64(paragraphs: list[str]) -> str:
    doc = Document()
    for para in paragraphs:
        doc.add_paragraph(para)
    buf = io.BytesIO()
    doc.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _admin_client() -> TestClient:
    from app.accounts import service
    from app.accounts.policy import Role
    from app.persistence.classroom_models import User

    M.init_db()
    client = TestClient(M.app)
    with M.SessionLocal() as s:
        user = service.create_user(
            s,
            email=f"decomm-admin-{secrets.token_hex(5)}@algosim.test",
            display_name="Decomm Admin",
            password="p" + secrets.token_hex(8),
            role=Role.STUDENT,
        )
        s.get(User, user.id).role = "admin"
        s.flush()
        token = service.new_session(s, user_id=user.id).token
        s.commit()
    client.cookies.set(service.SESSION_COOKIE, token)
    return client


def test_gemini_module_and_cloud_transports_physically_absent() -> None:
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.ai.gemini")
    assert not (APP_DIR / "ai" / "gemini.py").exists()
    for retired_fc in ("live_transport", "ProviderHTTPError"):
        assert not hasattr(FC, retired_fc)
    for retired_ho in (
        "prepare_live_hybrid",
        "prepare_local_first_hybrid",
        "prepare_local_shadow_hybrid",
        "_live_provider_transport",
        "resolve_hybrid_gemini_model",
    ):
        assert not hasattr(HO, retired_ho)


def test_backend_app_ast_and_source_has_zero_gemini_runtime_imports_or_urls() -> None:
    forbidden_modules = ("app.ai.gemini", "google.generativeai", "google.genai")
    bad_imports: list[str] = []
    bad_urls: list[str] = []
    bad_key_reads: list[str] = []

    for py_file in sorted(APP_DIR.rglob("*.py")):
        rel = py_file.relative_to(APP_DIR.parent).as_posix()
        src = py_file.read_text(encoding="utf-8")
        if "generativelanguage.googleapis.com" in src:
            bad_urls.append(rel)
        tree = ast.parse(src, filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if any(alias.name == f or alias.name.startswith(f"{f}.") for f in forbidden_modules) or alias.name == "gemini":
                        bad_imports.append(f"{rel}:{node.lineno}:{alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if (
                    any(mod == f or mod.startswith(f"{f}.") for f in forbidden_modules)
                    or mod == "gemini"
                    or mod.endswith(".gemini")
                    or any(alias.name == "gemini" for alias in node.names)
                ):
                    bad_imports.append(f"{rel}:{node.lineno}:{mod}")
            elif isinstance(node, ast.Call):
                args_str = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                if "GEMINI_API_KEY" in args_str:
                    bad_key_reads.append(f"{rel}:{node.lineno}")
            elif isinstance(node, ast.Subscript):
                sl = node.slice
                if isinstance(sl, ast.Constant) and sl.value == "GEMINI_API_KEY":
                    bad_key_reads.append(f"{rel}:{node.lineno}")

    assert bad_imports == []
    assert bad_urls == []
    assert bad_key_reads == []


@pytest.mark.parametrize("retired_mode", ["live", "local-first", "local-shadow", "off"])
def test_analyze_rejects_retired_cloud_and_off_modes_fail_closed(
    monkeypatch: pytest.MonkeyPatch, retired_mode: str
) -> None:
    monkeypatch.setenv("HYBRID_ROUTE_MODE", retired_mode)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    M.init_db()
    text = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 4 và AA' = 5. "
        "Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."
    )
    with TestClient(M.app) as client:
        sign_in(client)
        res = client.post("/api/analyze", json={"input": {"type": "text", "content": text}})
    assert res.status_code == 503
    assert "no-store" in res.headers.get("cache-control", "")
    body = res.json()
    assert body["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert "GEMINI_API_KEY" not in res.text


def test_analyze_serves_default_local_only_scoped_without_keys_or_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert M.hybrid_route_mode() == "local-only-scoped"

    M.init_db()
    text = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 4 và AA' = 5. "
        "Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."
    )
    with M.SessionLocal() as s:
        s.query(M.SimulationCache).filter_by(problem_text=text).delete()
        s.commit()

    from app.accounts.policy import Role

    with TestClient(M.app) as client:
        sign_in(client, role=Role.TEACHER)
        res = client.post("/api/analyze", json={"input": {"type": "text", "content": text}})
    assert res.status_code == 200
    body = res.json()
    assert body["route_d"]["status"] == "SERVED"
    assert body["route_d"]["answer_exact"]["q1"]["coef"] == "60"
    assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0
    with TestClient(M.app) as stu_client:
        sign_in(stu_client, role=Role.STUDENT)
        stu_res = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": text}})
    assert stu_res.status_code == 200
    assert not stu_res.json()["route_d"].get("answers")
    assert not stu_res.json()["route_d"].get("answer_exact")


def test_vision_blocked_fail_closed_while_docx_prepares_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    M.init_db()
    png = _png_b64()
    docx = _docx_b64(["Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA = 3."])
    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    with TestClient(M.app) as client:
        sign_in(client)
        r_img_ext = client.post("/api/image/extract", json={"content": png, "mime_type": "image/png"})
        assert r_img_ext.status_code == 503
        assert "no-store" in r_img_ext.headers.get("cache-control", "")
        assert r_img_ext.json()["reason_code"] == "LOCAL_ONLY_CLOUD_VISION_DISABLED"

        r_img_prep = client.post(
            "/api/input/prepare",
            json={"content": png, "mime_type": "image/png", "filename": "de.png"},
        )
        assert r_img_prep.status_code == 503
        assert "no-store" in r_img_prep.headers.get("cache-control", "")
        assert r_img_prep.json()["reason_code"] == "LOCAL_ONLY_CLOUD_VISION_DISABLED"

        r_docx_prep = client.post(
            "/api/input/prepare",
            json={"content": docx, "mime_type": docx_mime, "filename": "de.docx"},
        )
        assert r_docx_prep.status_code == 200
        docx_body = r_docx_prep.json()
        assert docx_body["status"] == "ready"
        assert docx_body["metrics"]["vlm_calls"] == 0
        assert docx_body["metrics"]["used_vlm"] is False


def test_runtime_health_diagnostics_and_admin_overview_expose_local_native_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    M.init_db()
    with _admin_client() as admin:
        r_health = admin.get("/api/health")
        assert r_health.status_code == 200
        h = r_health.json()
        assert h["ok"] is True
        assert h["hasKey"] is False
        assert h["routeMode"] == "local-only-scoped"
        assert h["localOnlyMode"] is True
        assert h["localSlmModel"]
        assert "gemini" not in h["localSlmModel"].lower()

        r_diag = admin.get("/api/diagnostics/runtime")
        assert r_diag.status_code == 200
        rt = r_diag.json()
        assert rt["hybrid_route_mode"] == "local-only-scoped"
        assert "gemini_model" not in rt
        assert rt["local_slm_model"]
        assert "gemini" not in rt["local_slm_model"].lower()

        r_ov = admin.get("/api/admin/overview")
        assert r_ov.status_code == 200
        stats = r_ov.json()["stats"]
        assert stats["configuredModelId"] == accounts_router._configured_local_model_id()
        assert "gemini" not in stats["configuredModelId"].lower()
        assert stats["estimatedCostVnd"] is None
