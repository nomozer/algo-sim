# -*- coding: utf-8 -*-
"""Zero-port stdin/stdout ASGI worker bridging Playwright Teacher/Student Step Editor requests to WT-01 FastAPI app + temp SQLite."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

TOOLS_DIR = Path(__file__).resolve().parent
WT01_DIR = Path(__file__).resolve().parents[6]
assert (WT01_DIR / "backend" / "app").is_dir(), f"Invalid WT01_DIR: {WT01_DIR}"
for _p in (str(WT01_DIR / "backend"), str(WT01_DIR / "backend" / "tests"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import httpx  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.main import app  # noqa: E402
from app.persistence import db as db_mod  # noqa: E402
from app.persistence.step_edit_models import VerifiedStepFeedbackRecord, ensure_step_edit_tables  # noqa: E402
from app.simulation import step_edit_router  # noqa: E402
from step_edit_auth_helper import step_editor_auth_headers  # noqa: E402


def _collect_db_summary(TestSession) -> dict:
    db = TestSession()
    try:
        rows = db.query(VerifiedStepFeedbackRecord).order_by(VerifiedStepFeedbackRecord.id.asc()).all()
        items = []
        for row in rows:
            val_obj = {}
            try:
                val_obj = json.loads(row.validation_result_json or "{}")
            except Exception:
                val_obj = {}
            items.append(
                {
                    "feedback_id": row.feedback_id,
                    "original_step": row.original_step,
                    "corrected_step": row.corrected_step,
                    "user_acceptance_status": row.user_acceptance_status,
                    "dataset_eligibility": row.dataset_eligibility,
                    "edit_semantic_class": val_obj.get("edit_semantic_class"),
                    "premise_preserved": val_obj.get("premise_preserved"),
                    "equivalence_class": val_obj.get("equivalence_class"),
                    "reviewer_note": row.reviewer_note,
                }
            )
        return {"ok": True, "feedback_count": len(items), "feedback_rows": items}
    finally:
        db.close()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="gcrpq-ui-step-worker-", ignore_cleanup_errors=True) as td:
        db_file = Path(td) / "gcrpq_ui_step_edit.sqlite"
        engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
        TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        db_mod.engine = engine
        db_mod.SessionLocal = TestSession
        step_edit_router.SessionLocal = TestSession
        ensure_step_edit_tables(engine)

        with step_edit_router._SESSION_LOCKS_GUARD:
            step_edit_router._SESSION_LOCKS.clear()
            step_edit_router._CANCELLED_REQUESTS.clear()
            step_edit_router._LATEST_CLIENT_SEQ.clear()
            step_edit_router._LAST_COMMIT_SNAPSHOT.clear()

        role_hdrs = {
            "teacher": step_editor_auth_headers(TestSession, role="teacher", tag="gcrpq-ui-teacher"),
            "student": step_editor_auth_headers(TestSession, role="student", tag="gcrpq-ui-student"),
        }

        async def _serve_loop() -> None:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                print(json.dumps({"ready": True}), flush=True)
                for line in sys.stdin:
                    line = line.strip()
                    if not line:
                        continue
                    req = json.loads(line)
                    if req.get("cmd") == "quit":
                        print(json.dumps({"ok": True, "quit": True}), flush=True)
                        break
                    if req.get("cmd") == "db_summary":
                        summary = _collect_db_summary(TestSession)
                        summary["id"] = req.get("id")
                        print(json.dumps(summary, ensure_ascii=False), flush=True)
                        continue
                    method = str(req.get("method", "GET")).upper()
                    url_path = str(req.get("path", "/"))
                    body = req.get("body")
                    role = str(req.get("role", "teacher")).lower()
                    headers = dict(role_hdrs.get(role, role_hdrs["teacher"]))
                    for k, v in (req.get("headers") or {}).items():
                        if k.lower() in ("x-axo-client-session", "content-type"):
                            headers[k] = str(v)
                    if method == "POST":
                        resp = await ac.post(url_path, headers=headers, json=body)
                    elif method == "GET":
                        resp = await ac.get(url_path, headers=headers)
                    else:
                        resp = await ac.request(method, url_path, headers=headers, json=body)
                    print(
                        json.dumps(
                            {
                                "id": req.get("id"),
                                "status": resp.status_code,
                                "content_type": resp.headers.get("content-type", "application/json"),
                                "body_text": resp.text,
                            },
                            ensure_ascii=False,
                        ),
                        flush=True,
                    )

        try:
            asyncio.run(_serve_loop())
        finally:
            engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
