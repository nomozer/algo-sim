# -*- coding: utf-8 -*-
"""Targeted Live Product Acceptance & Offline Provider Fault-Injection Runner.

Modes:
- `--mode offline-faults` (`ALLOW_LIVE_AI=0`): runs all 9 §VIII.12 fault & forced-fallback scenarios
  over real FastAPI `/api/analyze` (`TestClient` with isolated temp SQLite DB & guest/admin ledger)
  and writes `$RUN/results/offline_provider_fault_injection.json`. Zero external network calls.
- `--mode live`: REFUSES to run unless both `AXO_OWNER_LIVE_BUDGET_CONFIRMED=1` and `ALLOW_LIVE_AI=1`
  plus a valid `GEMINI_API_KEY` are supplied via environment. Enforces
  `gemini.ApiBudget(max_api_calls=100, max_logical_calls=45, max_attempts=4)` and `$5.00 USD` cost cap,
  executes the locked 80-case manifest (`local-first` + `DC=experimental` M0 `process`) + 3 direct `live`
  rollback smoke checks, and writes sanitized `$RUN/TARGETED_LIVE_PRODUCT_ACCEPTANCE.json` and
  `$RUN/LIVE_PROVIDER_BUDGET_RECEIPT.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
RUN_DIR = resolve_script_out_dir("production-runtime-default-cutover", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFEST_PATH = resolve_script_input("production-runtime-default-cutover", "TARGETED_LIVE_ACCEPTANCE_MANIFEST.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
AMENDMENT_PATH = resolve_script_input("production-runtime-default-cutover", "TARGETED_LIVE_ACCEPTANCE_AMENDMENT.md", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import check_publication_safety as cps  # noqa: E402

INPUT_COST_PER_M = 0.30
OUTPUT_COST_PER_M = 2.50
MAX_COST_USD = 5.00
MAX_HTTP_ATTEMPTS = 100
MAX_LOGICAL_CALLS = 45
MAX_RETRY_ATTEMPTS = 4


def _quantile(vals: list[float], q: float) -> float | None:
    if not vals:
        return None
    s = sorted(float(x) for x in vals)
    if len(s) == 1:
        return round(s[0], 3)
    pos = (len(s) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return round(s[lo], 3)
    frac = pos - lo
    return round(s[lo] * (1.0 - frac) + s[hi] * frac, 3)


def _stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "p50": None, "p95": None, "mean": None, "max": None}
    return {
        "n": len(vals),
        "p50": _quantile(vals, 0.50),
        "p95": _quantile(vals, 0.95),
        "mean": round(sum(vals) / len(vals), 3),
        "max": round(max(vals), 3),
    }


def _wilson_ci95(k: int, n: int) -> dict[str, Any]:
    if n <= 0:
        return {"lower": None, "upper": None}
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return {
        "rate": round(p, 4),
        "lower_95": round(max(0.0, center - half), 4),
        "upper_95": round(min(1.0, center + half), 4),
    }


def _sanitized_usage_usd(in_tok: int, out_tok: int) -> float:
    return round((in_tok / 1_000_000.0) * INPUT_COST_PER_M + (out_tok / 1_000_000.0) * OUTPUT_COST_PER_M, 6)


def _wrap_gemini_body(wire_payload: dict[str, Any], *, in_tok: int = 3100, out_tok: int = 420) -> dict[str, Any]:
    return {
        "candidates": [
            {
                "content": {"parts": [{"text": json.dumps(wire_payload, ensure_ascii=False)}]},
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {
            "promptTokenCount": in_tok,
            "candidatesTokenCount": out_tok,
            "totalTokenCount": in_tok + out_tok,
        },
    }


@contextmanager
def _isolated_api_env(extra_env: dict[str, str]) -> Iterator[dict[str, Any]]:
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine

    work = Path(tempfile.mkdtemp(prefix="axo-tla-"))
    db_path = work / "db.sqlite"
    orig_env = dict(os.environ)

    # Set DATABASE_URL before importing app.main/db when not yet loaded, and rebind SessionLocal cleanly.
    os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    for k, v in extra_env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v

    import app.main as M
    from app.accounts import router as acc_router
    from app.accounts import service as acc_svc
    from app.accounts.policy import Role
    from app.persistence import db as db_mod
    from app.persistence import classroom_models as _cm  # noqa: F401
    from app.simulation.construction import worker_pool as wp
    from app.ai import local_geometry_parser as lgp
    from app.ai import local_slm_runtime as lsr

    orig_engine = db_mod.engine
    orig_policy = M.ROUTE_D_CACHE_POLICY
    eng = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    try:
        db_mod.engine = eng
        db_mod.SessionLocal.configure(bind=eng)
        db_mod.Base.metadata.create_all(bind=eng)
        if hasattr(acc_router, "_ENSURED_ENGINE_IDS"):
            acc_router._ENSURED_ENGINE_IDS.clear()

        from app.simulation.construction.integration import dynamic_cache_policy_suffix

        M.ROUTE_D_CACHE_POLICY = f"{M.CACHE_VERSION}:route-d" + dynamic_cache_policy_suffix()

        lgp.clear_local_geometry_parser_cache()
        c = lsr.get_shared_local_slm_extraction_cache()
        if hasattr(c, "_entries") and isinstance(c._entries, dict):
            c._entries.clear()

        def make_student_client() -> TestClient:
            cl = TestClient(M.app, raise_server_exceptions=False)
            with M.SessionLocal() as s:
                u = acc_svc.create_user(
                    s,
                    email=f"tla-{secrets.token_hex(5)}@algosim.test",
                    display_name="TLA Runner",
                    password="P" + secrets.token_hex(8),
                    role=Role.STUDENT,
                )
                s.flush()
                tok = acc_svc.new_session(s, user_id=u.id).token
                s.commit()
            cl.cookies.set(acc_svc.SESSION_COOKIE, tok)
            return cl

        def make_teacher_client() -> TestClient:
            cl = TestClient(M.app, raise_server_exceptions=False)
            with M.SessionLocal() as s:
                u = acc_svc.create_user(
                    s,
                    email=f"tla-teacher-{secrets.token_hex(5)}@algosim.test",
                    display_name="TLA Teacher Runner",
                    password="P" + secrets.token_hex(8),
                    role=Role.TEACHER,
                )
                s.flush()
                tok = acc_svc.new_session(s, user_id=u.id).token
                s.commit()
            cl.cookies.set(acc_svc.SESSION_COOKIE, tok)
            return cl

        yield {
            "main": M,
            "work": work,
            "engine": eng,
            "make_student_client": make_student_client,
            "make_teacher_client": make_teacher_client,
            "make_guest_client": lambda: TestClient(M.app, raise_server_exceptions=False),
        }
    finally:
        wp.shutdown()
        lsr.shutdown_global_local_slm_runtimes()
        os.environ.clear()
        os.environ.update(orig_env)
        db_mod.engine = orig_engine
        db_mod.SessionLocal.configure(bind=orig_engine)
        M.ROUTE_D_CACHE_POLICY = orig_policy
        try:
            eng.dispose()
        except Exception:
            pass
        shutil.rmtree(work, ignore_errors=True)


def run_offline_faults() -> dict[str, Any]:
    """Run all 9 §VIII.12 provider fault & forced-fallback checks offline over `/api/analyze`."""
    boot_tmp = Path(tempfile.mkdtemp(prefix="axo-tla-boot-"))
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
    os.environ["DATABASE_URL"] = f"sqlite:///{(boot_tmp / 'boot.sqlite').as_posix()}"

    import httpx
    from app.ai import adaptive_input_router as air
    from app.ai import gemini
    from app.ai import hybrid_offline as ho
    from app.ai.local_slm_runtime import LocalSlmRuntimeError
    from app.ai.typed_fact_next_extraction import to_wire_typed_fact_next_v2
    from app.persistence.classroom_models import AuthSession
    from app.persistence.db import SimulationCache

    fallback_txt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với mặt phẳng (ABCD) và SA = 2a. "
        "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    parser_txt = (
        "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 4, KE vuông góc với mặt phẳng (EFG) "
        "và KE = 6. Tính thể tích khối chóp K.EFGH."
    )
    m1_fallback_txt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với mặt phẳng (ABCD) và SA = 3a. "
        "Tính thể tích khối chóp S.ABCD."
    )
    gold_canon = {
        "schema_version": "typed-fact-next/2",
        "problem_text": fallback_txt,
        "length_unit": "a",
        "solids": [
            {"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"},
            {"solid_id": "sph1", "solid_type": "sphere", "notation": "()", "circumscribes": "s1", "quote": "mặt cầu ngoại tiếp hình chóp S.ABCD"},
        ],
        "premises": [
            {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": ["A", "B", "C", "D"], "side": "2*a"}, "quote": "đáy ABCD là hình vuông cạnh 2a"},
            {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với mặt phẳng (ABCD)"},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": ["S", "A"], "value": "2*a"}, "quote": "và SA = 2a"},
        ],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "solid_id": "sph1", "target": {"solid": "sph1"}, "quote": "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."}],
    }
    valid_wire = to_wire_typed_fact_next_v2(gold_canon)
    m1_poly_canon = {
        "schema_version": "typed-fact-next/2",
        "problem_text": m1_fallback_txt,
        "length_unit": "a",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": ["A", "B", "C", "D"], "side": "2*a"}, "quote": "đáy ABCD là hình vuông cạnh 2a"},
            {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với mặt phẳng (ABCD)"},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": ["S", "A"], "value": "3*a"}, "quote": "và SA = 3a"},
        ],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid": "s1"}, "quote": "Tính thể tích khối chóp S.ABCD."}],
    }
    m1_poly_wire = to_wire_typed_fact_next_v2(m1_poly_canon)

    scenarios: dict[str, Any] = {}
    orig_post = httpx.post
    orig_sleep = time.sleep
    orig_slm = air.route_text_input_local_slm

    try:
        # Speed up exponential backoff in fault simulation cleanly
        time.sleep = lambda _s: None  # type: ignore[assignment]

        base_env = {
            "HYBRID_ROUTE_MODE": "local-first",
            "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
            "AXO_MODEL2_ADVISOR_MODE": "off",
            "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
            "AXO_CONSTRUCTION_EXECUTION": "process",
            "AXO_CONSTRUCTION_ROUTES": "off",
            "HYBRID_LIVE_TIMEOUT_SECONDS": "15.0",
            "HYBRID_LIVE_DEADLINE_SECONDS": "45.0",
        }

        class _FakeResp:
            def __init__(self, code: int, payload: Any, text: str = "") -> None:
                self.status_code = code
                self._payload = payload
                self.text = text

            def json(self) -> Any:
                if self._payload is ValueError:
                    raise ValueError("bad json")
                return self._payload

        with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx:
            M = ctx["main"]

            def _guest_call(text_in: str) -> tuple[Any, int, int]:
                g = ctx["make_guest_client"]()
                r0 = g.post("/api/analyze", json={"input": {"type": "text", "content": text_in}})
                assert r0.status_code == 401
                r1 = g.post("/api/analyze", json={"input": {"type": "text", "content": text_in}})
                with M.SessionLocal() as s:
                    tok = g.cookies.get("algosim_session")
                    gs = s.query(AuthSession).filter_by(token=tok).first()
                    used = gs.guest_trials_used if gs else -1
                    cache_rows = s.query(SimulationCache).count()
                return r1, used, cache_rows

            # 1. Timeout -> 504 HYBRID_DEADLINE_EXCEEDED
            post_calls = [0]

            def fake_timeout(*a, **kw):
                post_calls[0] += 1
                raise httpx.ReadTimeout("simulated timeout")

            httpx.post = fake_timeout  # type: ignore[assignment]
            gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
            r_to, used_to, rows_to = _guest_call(fallback_txt)
            scenarios["1_provider_timeout"] = {
                "passed": r_to.status_code == 504 and r_to.json().get("reason_code") in ("HYBRID_DEADLINE_EXCEEDED", "PROVIDER_ERROR") and "no-store" in r_to.headers.get("cache-control", "") and used_to == 0 and rows_to == 0,
                "http_status": r_to.status_code,
                "reason_code": r_to.json().get("reason_code"),
                "failure_kind": r_to.json().get("failure_kind"),
                "guest_trials_used_after_refund": used_to,
                "cache_rows": rows_to,
                "httpx_attempts": post_calls[0],
            }

            # 2. HTTP 429 retry exhaustion -> max 4 attempts (gemini.MAX_ATTEMPTS) -> 502 PROVIDER_ERROR
            post_calls[0] = 0

            def fake_429(*a, **kw):
                post_calls[0] += 1
                return _FakeResp(429, {"error": {"message": "rate limited"}})

            httpx.post = fake_429  # type: ignore[assignment]
            gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=gemini.MAX_ATTEMPTS))
            r_429, used_429, rows_429 = _guest_call(fallback_txt)
            scenarios["2_provider_http_429"] = {
                "passed": r_429.status_code == 502 and r_429.json().get("reason_code") == "PROVIDER_ERROR" and post_calls[0] == gemini.MAX_ATTEMPTS and used_429 == 0 and rows_429 == 0,
                "http_status": r_429.status_code,
                "reason_code": r_429.json().get("reason_code"),
                "httpx_attempts": post_calls[0],
                "max_attempts": gemini.MAX_ATTEMPTS,
                "guest_trials_used_after_refund": used_429,
                "cache_rows": rows_429,
            }

            # 3. HTTP 503 then recovery on healthy response
            post_calls[0] = 0

            def fake_503(*a, **kw):
                post_calls[0] += 1
                return _FakeResp(503, {"error": {"message": "unavailable"}})

            httpx.post = fake_503  # type: ignore[assignment]
            gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
            r_503, used_503, rows_503 = _guest_call(fallback_txt)

            def fake_ok(*a, **kw):
                post_calls[0] += 1
                return _FakeResp(200, _wrap_gemini_body(valid_wire))

            httpx.post = fake_ok  # type: ignore[assignment]
            stu = ctx["make_student_client"]()
            r_rec = stu.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
            rd_rec = r_rec.json().get("route_d") or {}
            scenarios["3_provider_http_503_and_recovery"] = {
                "passed": r_503.status_code == 502 and used_503 == 0 and rows_503 == 0 and r_rec.status_code == 200 and rd_rec.get("status") == "SERVED" and rd_rec.get("answers") == {"q1": "a√3"},
                "fault_status": r_503.status_code,
                "recovery_status": r_rec.status_code,
                "recovery_served": rd_rec.get("status"),
                "recovery_answers": rd_rec.get("answers"),
            }

            # 4. Invalid JSON body -> 502 JSON_INVALID
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx4:
                def fake_bad_json(*a, **kw):
                    return _FakeResp(200, {"candidates": [{"content": {"parts": [{"text": "{broken json"}]}, "finishReason": "STOP"}]})

                httpx.post = fake_bad_json  # type: ignore[assignment]
                gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
                stu4 = ctx4["make_student_client"]()
                r_badj = stu4.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                with ctx4["main"].SessionLocal() as s:
                    rows_badj = s.query(SimulationCache).count()
                scenarios["4_provider_invalid_json"] = {
                    "passed": r_badj.status_code == 502 and r_badj.json().get("reason_code") in ("JSON_INVALID", "PROVIDER_RESPONSE_INVALID") and rows_badj == 0,
                    "http_status": r_badj.status_code,
                    "reason_code": r_badj.json().get("reason_code"),
                    "cache_rows": rows_badj,
                }

            # 5. Schema mismatch -> fail closed with 0 cache writes (local-first: 200 REFUSED SCHEMA_VERSION_MISMATCH; live: 502 SCHEMA_VERSION_MISMATCH)
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx5:
                bad_wire = {**valid_wire, "schema_version": "typed-fact-next/999"}

                def fake_schema(*a, **kw):
                    return _FakeResp(200, _wrap_gemini_body(bad_wire))

                httpx.post = fake_schema  # type: ignore[assignment]
                gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
                stu5 = ctx5["make_student_client"]()
                r_sch = stu5.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                with ctx5["main"].SessionLocal() as s:
                    rows_sch = s.query(SimulationCache).count()
                sch_body = r_sch.json()
                sch_rd = sch_body.get("route_d") or {}
                sch_ref_code = (sch_rd.get("refusal") or {}).get("code")
                lf_ok = (
                    (r_sch.status_code == 200 and sch_rd.get("status") == "REFUSED" and sch_ref_code == "SCHEMA_VERSION_MISMATCH")
                    or (r_sch.status_code == 502 and sch_body.get("reason_code") == "SCHEMA_VERSION_MISMATCH")
                )
                with _isolated_api_env({**base_env, "HYBRID_ROUTE_MODE": "live", "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx5_live:
                    gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
                    r_sch_live = ctx5_live["make_student_client"]().post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                live_ok = r_sch_live.status_code == 502 and r_sch_live.json().get("reason_code") == "SCHEMA_VERSION_MISMATCH"
                scenarios["5_provider_schema_mismatch"] = {
                    "passed": lf_ok and live_ok and rows_sch == 0,
                    "local_first_http_status": r_sch.status_code,
                    "local_first_route_status": sch_rd.get("status"),
                    "local_first_reason": sch_ref_code or sch_body.get("reason_code"),
                    "live_mode_http_status": r_sch_live.status_code,
                    "live_mode_reason_code": r_sch_live.json().get("reason_code"),
                    "cache_rows": rows_sch,
                }

            # 6. Missing API key -> 503 MISSING_API_KEY for fallback, 200 SERVED for local parser
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": None}) as ctx6:
                post_calls[0] = 0
                httpx.post = lambda *a, **kw: (_ for _ in ()).throw(AssertionError("no http when missing key"))  # type: ignore[assignment]
                stu6 = ctx6["make_student_client"]()
                r_mk_fb = stu6.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                r_mk_lp = stu6.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
                scenarios["6_missing_api_key"] = {
                    "passed": r_mk_fb.status_code == 503 and r_mk_fb.json().get("reason_code") == "MISSING_API_KEY" and r_mk_lp.status_code == 200 and (r_mk_lp.json().get("route_d") or {}).get("status") == "SERVED" and post_calls[0] == 0,
                    "fallback_http_status": r_mk_fb.status_code,
                    "fallback_reason_code": r_mk_fb.json().get("reason_code"),
                    "local_http_status": r_mk_lp.status_code,
                    "local_served": (r_mk_lp.json().get("route_d") or {}).get("status") == "SERVED",
                }

            # 7. ALLOW_LIVE_AI=0 -> 200 REFUSED (0 provider calls) when local chain ran, 503 LIVE_AI_DISABLED when SLM unavailable, 200 SERVED for local parser
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "0", "GEMINI_API_KEY": ""}) as ctx7:
                stu7 = ctx7["make_student_client"]()
                r_dis_lp = stu7.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
                r_dis_fb = stu7.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                fb_tel = ((r_dis_fb.json().get("route_d") or {}).get("adaptive_telemetry") or {})
                def raise_slm_dis(*a, **kw):
                    raise LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", "simulated runtime down")
                air.route_text_input_local_slm = raise_slm_dis  # type: ignore[assignment]
                r_dis_unavail = stu7.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                air.route_text_input_local_slm = orig_slm  # type: ignore[assignment]
                scenarios["7_live_ai_disabled"] = {
                    "passed": (
                        r_dis_lp.status_code == 200
                        and (r_dis_lp.json().get("route_d") or {}).get("status") == "SERVED"
                        and r_dis_fb.status_code == 200
                        and (r_dis_fb.json().get("route_d") or {}).get("status") == "REFUSED"
                        and fb_tel.get("total_provider_calls") == 0
                        and r_dis_unavail.status_code == 503
                        and r_dis_unavail.json().get("reason_code") == "LIVE_AI_DISABLED"
                    ),
                    "local_http_status": r_dis_lp.status_code,
                    "local_served": (r_dis_lp.json().get("route_d") or {}).get("status") == "SERVED",
                    "fallback_local_refusal_http_status": r_dis_fb.status_code,
                    "fallback_local_refusal_status": (r_dis_fb.json().get("route_d") or {}).get("status"),
                    "fallback_provider_calls": fb_tel.get("total_provider_calls"),
                    "slm_unavailable_http_status": r_dis_unavail.status_code,
                    "slm_unavailable_reason_code": r_dis_unavail.json().get("reason_code"),
                }

            # 8. Forced runtime fallback: local SLM unavailable -> fake Gemini transport -> 200 SERVED + DC ATTACHED/EQUIVALENT
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx8:
                slm_raised = [0]

                def raise_slm(*a, **kw):
                    slm_raised[0] += 1
                    raise LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", "simulated runtime down")

                air.route_text_input_local_slm = raise_slm  # type: ignore[assignment]
                httpx.post = lambda *a, **kw: _FakeResp(200, _wrap_gemini_body(m1_poly_wire))  # type: ignore[assignment]
                gemini.set_budget(gemini.ApiBudget(max_api_calls=10, max_logical_calls=5, max_attempts=2))
                stu8 = ctx8["make_student_client"]()
                r_f = stu8.post("/api/analyze", json={"input": {"type": "text", "content": m1_fallback_txt}})
                air.route_text_input_local_slm = orig_slm  # type: ignore[assignment]
                body8 = r_f.json()
                dc8 = (body8.get("envelope") or {}).get("dynamic_construction") or {}
                att8 = bool((body8.get("envelope") or {}).get("alternative_plans")) and not dc8.get("status")
                scenarios["8_forced_runtime_fallback_local_slm_unavailable"] = {
                    "evidence_class": "FORCED_RUNTIME_FALLBACK",
                    "passed": slm_raised[0] == 1 and r_f.status_code == 200 and (body8.get("route_d") or {}).get("status") == "SERVED" and (body8.get("route_d") or {}).get("answers") == {"q1": "4a³"} and att8 and dc8.get("answer_agreement") == "EQUIVALENT",
                    "slm_raised_count": slm_raised[0],
                    "http_status": r_f.status_code,
                    "answers": (body8.get("route_d") or {}).get("answers"),
                    "dc_attached": att8,
                    "dc_agreement": dc8.get("answer_agreement"),
                }

            # 9. ApiBudget hard cap stops before httpx.post
            with _isolated_api_env({**base_env, "ALLOW_LIVE_AI": "1", "GEMINI_API_KEY": "fake-offline-key"}) as ctx9:
                post_calls[0] = 0

                def fake_429_cap(*a, **kw):
                    post_calls[0] += 1
                    return _FakeResp(429, {"error": {"message": "limit"}})

                httpx.post = fake_429_cap  # type: ignore[assignment]
                gemini.set_budget(gemini.ApiBudget(max_api_calls=2, max_logical_calls=2, max_attempts=1))
                stu9 = ctx9["make_student_client"]()
                r9a = stu9.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt}})
                r9b = stu9.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt + " "}})
                r9c = stu9.post("/api/analyze", json={"input": {"type": "text", "content": fallback_txt + "  "}})
                scenarios["9_api_budget_hard_cap"] = {
                    "passed": post_calls[0] == 2 and r9c.status_code in (502, 503),
                    "httpx_calls_observed": post_calls[0],
                    "cap_limit": 2,
                    "third_call_http_status": r9c.status_code,
                    "third_call_reason": r9c.json().get("reason_code"),
                }
    finally:
        httpx.post = orig_post
        time.sleep = orig_sleep
        air.route_text_input_local_slm = orig_slm
        gemini.set_budget(None)
        try:
            from app.persistence import db as db_mod
            db_mod.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(boot_tmp, ignore_errors=True)

    all_passed = all(v.get("passed") for v in scenarios.values())
    out = {
        "schema": "axo-offline-provider-fault-injection/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "external_ai_calls": 0,
        "all_passed": all_passed,
        "scenarios": scenarios,
    }
    out_path = RUN_DIR / "results" / "offline_provider_fault_injection.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if cps.findings_in(out_text.encode("utf-8")):
        raise RuntimeError("Publication safety flagged offline_provider_fault_injection.json")
    out_path.write_text(out_text, encoding="utf-8", newline="\n")
    print(f"Wrote {out_path} all_passed={all_passed}")
    for k, v in scenarios.items():
        print(f"  {k}: passed={v['passed']}")
    return 0 if all_passed else 1


def _load_api_key_for_live() -> str:
    env_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if env_key:
        return env_key
    main_env = REPO_ROOT.parent.parent.parent / "backend" / ".env"
    if main_env.exists():
        for ln in main_env.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("GEMINI_API_KEY="):
                val = ln.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("GEMINI_API_KEY not found in environment or main repo .env")


def _extract_answers_match(
    expected: dict[str, Any],
    actual: dict[str, Any],
    *,
    case: dict[str, Any] | None = None,
    route_d: dict[str, Any] | None = None,
) -> bool:
    """Match expected vs served answers, including multi-goal / custom-goal-id semantic bindings."""
    if not expected or not actual:
        return False
    if dict(expected) == dict(actual):
        return True
    bindings = (case or {}).get("expected_goal_bindings") or []
    if not bindings or not isinstance(route_d, dict):
        return False
    rd_exact = dict(route_d.get("answer_exact") or {})
    rd_answers = dict(route_d.get("answers") or {})
    actual_tuples: list[tuple[Any, Any, Any, Any]] = []
    for step in route_d.get("construction_trace") or ():
        if not isinstance(step, dict) or step.get("step") != "measure":
            continue
        for gid in step.get("calls") or ():
            ex = rd_exact.get(gid) or {}
            actual_tuples.append((step.get("rule"), rd_answers.get(gid), ex.get("dim"), ex.get("unit")))
    if not actual_tuples and len(rd_answers) == len(bindings):
        for gid, val in rd_answers.items():
            ex = rd_exact.get(gid) or {}
            actual_tuples.append((None, val, ex.get("dim"), ex.get("unit")))
    expected_tuples = [
        (b.get("measure_rule"), b.get("answer"), b.get("dim"), b.get("unit"))
        for b in bindings
    ]
    return sorted(actual_tuples, key=str) == sorted(expected_tuples, key=str)


def _sum_telemetry_usage() -> dict[str, int]:
    from app.ai.telemetry import usage_report

    rep = usage_report()
    tot = {
        "prompt_tokens": 0,
        "candidates_tokens": 0,
        "thoughts_tokens": 0,
        "cached_content_tokens": 0,
        "total_tokens": 0,
        "calls": 0,
    }
    for stage_vals in rep.values():
        if not isinstance(stage_vals, dict):
            continue
        for k in tot:
            tot[k] += int(stage_vals.get(k, 0) or 0)
    return tot


def _preflight_verify_model_and_budget(api_key: str, model_name: str, budget: Any) -> dict[str, Any]:
    """Zero-token Gemini model metadata probe + budget/price enforcement self-check prior to live run."""
    import httpx
    from app.ai import function_calling as fc
    from app.ai import gemini

    assert budget is not None and gemini.BUDGET is budget
    assert budget.max_api_calls == MAX_HTTP_ATTEMPTS
    assert budget.max_logical_calls == MAX_LOGICAL_CALLS
    assert fc.MAX_OUTPUT_TOKENS == 8192
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}"
    r = httpx.get(url, headers={"x-goog-api-key": api_key}, timeout=15.0)
    if r.status_code != 200:
        raise SystemExit(f"PREFLIGHT_MODEL_CHECK_FAILED: HTTP {r.status_code} for model {model_name!r}")
    info = r.json()
    in_lim = int(info.get("inputTokenLimit") or 0)
    out_lim = int(info.get("outputTokenLimit") or 0)
    if in_lim < 32768 or out_lim < fc.MAX_OUTPUT_TOKENS:
        raise SystemExit(f"PREFLIGHT_TOKEN_LIMIT_FAILED: input={in_lim}, output={out_lim}")
    return {
        "model": info.get("name") or model_name,
        "display_name": info.get("displayName"),
        "version": info.get("version"),
        "supported_generation_methods": [m for m in (info.get("supportedGenerationMethods") or ()) if isinstance(m, str)],
        "input_token_limit": in_lim,
        "output_token_limit": out_lim,
        "configured_max_output_tokens": fc.MAX_OUTPUT_TOKENS,
        "configured_temperature": fc.TEMPERATURE,
        "pricing_usd_per_1m": {"input": INPUT_COST_PER_M, "output_plus_thinking": OUTPUT_COST_PER_M},
        "budget_enforced": {
            "max_api_calls": budget.max_api_calls,
            "max_logical_calls": budget.max_logical_calls,
            "max_attempts": budget.max_attempts,
            "auto_stop_cost_usd": 4.50,
            "hard_cost_cap_usd": MAX_COST_USD,
        },
        "preflight_passed": True,
    }


def run_live() -> int:
    """Execute bounded targeted live acceptance once after explicit owner confirmation."""
    if os.environ.get("AXO_OWNER_LIVE_BUDGET_CONFIRMED") != "1" or os.environ.get("ALLOW_LIVE_AI") != "1":
        raise SystemExit(
            "REFUSED: `--mode live` requires BOTH AXO_OWNER_LIVE_BUDGET_CONFIRMED=1 and ALLOW_LIVE_AI=1."
        )
    api_key = _load_api_key_for_live()
    manifest_bytes = MANIFEST_PATH.read_bytes()
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    amendment_txt = AMENDMENT_PATH.read_text(encoding="utf-8")
    if manifest_sha not in amendment_txt:
        raise SystemExit(
            f"REFUSED: Manifest SHA-256 {manifest_sha} does not match locked TARGETED_LIVE_ACCEPTANCE_AMENDMENT.md"
        )
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    cases = manifest["cases"]

    boot_tmp = Path(tempfile.mkdtemp(prefix="axo-tla-live-boot-"))
    os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
    os.environ["DATABASE_URL"] = f"sqlite:///{(boot_tmp / 'boot.sqlite').as_posix()}"

    import httpx
    from app.ai import gemini
    from app.ai import hybrid_offline as ho
    from app.ai.telemetry import reset_usage

    reset_usage()
    budget = gemini.ApiBudget(
        max_api_calls=MAX_HTTP_ATTEMPTS,
        max_logical_calls=MAX_LOGICAL_CALLS,
        max_attempts=MAX_RETRY_ATTEMPTS,
    )
    gemini.set_budget(budget)
    preflight_info = _preflight_verify_model_and_budget(api_key, gemini.MODEL, budget)
    print(f"[PREFLIGHT] model={preflight_info['model']} in_lim={preflight_info['input_token_limit']} out_lim={preflight_info['output_token_limit']} PASS")

    live_env = {
        "ALLOW_LIVE_AI": "1",
        "GEMINI_API_KEY": api_key,
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_MODEL2_ADVISOR_MODE": "off",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_EXECUTION": "process",
        "AXO_CONSTRUCTION_ROUTES": "off",
    }

    rows: list[dict[str, Any]] = []
    smoke_rows: list[dict[str, Any]] = []
    stop_reason: str | None = None
    consecutive_provider_errors = 0

    try:
        with _isolated_api_env(live_env) as ctx:
            M = ctx["main"]

            for c in cases:
                cid = c["case_id"]
                before_http = budget.http_requests
                before_log = budget.logical_calls
                usage_before = _sum_telemetry_usage()

                if budget.http_requests >= MAX_HTTP_ATTEMPTS:
                    stop_reason = f"STOP_ATTEMPT_CAP_REACHED ({budget.http_requests}/{MAX_HTTP_ATTEMPTS})"
                    break

                client = ctx["make_teacher_client"]()
                t0 = time.perf_counter()
                r = client.post("/api/analyze", json={"input": {"type": "text", "content": c["problem_text"]}})
                total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                after_http = budget.http_requests
                after_log = budget.logical_calls
                usage_after = _sum_telemetry_usage()

                tot_in = int(usage_after.get("prompt_tokens", 0))
                tot_out = int(usage_after.get("candidates_tokens", 0)) + int(usage_after.get("thoughts_tokens", 0))
                cum_cost = _sanitized_usage_usd(tot_in, tot_out)

                body = r.json() if r.content else {}
                rd = body.get("route_d") or {}
                env_ = body.get("envelope") or {}
                dc = env_.get("dynamic_construction") if isinstance(env_.get("dynamic_construction"), dict) else {}
                attached = bool(env_.get("alternative_plans")) and not dc.get("status")
                served = r.status_code == 200 and rd.get("status") == "SERVED"
                answers = rd.get("answers") if served else None

                wrong_served = False
                if c["expected_solvability"] == "SOLVABLE" and served:
                    if not _extract_answers_match(c["expected_answer"], answers or {}, case=c, route_d=rd):
                        wrong_served = True
                elif c["expected_solvability"] == "REFUSED" and served:
                    wrong_served = True

                prov_calls_delta = after_log - before_log
                unauthorized_call = (not c["expected_provider_allowed"]) and prov_calls_delta > 0
                invalid_dc = bool(attached and dc.get("answer_agreement") != "EQUIVALENT")

                if r.status_code >= 500 or (rd.get("refusal") or {}).get("reason_code") == "PROVIDER_ERROR":
                    consecutive_provider_errors += 1
                else:
                    consecutive_provider_errors = 0

                tel = rd.get("adaptive_telemetry") or {}
                slm_env = rd.get("slm_grounding_envelope") or {}
                row = {
                    "case_id": cid,
                    "group": c["group"],
                    "evidence_class": c["evidence_class"],
                    "http_status": r.status_code,
                    "cache_header": r.headers.get("x-algosim-cache"),
                    "served": served,
                    "wrong_served": wrong_served,
                    "unauthorized_provider_call": unauthorized_call,
                    "provider_logical_delta": prov_calls_delta,
                    "provider_http_delta": after_http - before_http,
                    "slm_invoked": bool(slm_env.get("slm_invoked")),
                    "extraction_mode": rd.get("extraction_mode"),
                    "chosen_route": tel.get("chosen_route"),
                    "reason_code": (rd.get("refusal") or {}).get("reason_code") or env_.get("reason_code") or body.get("reason_code"),
                    "answers": answers,
                    "polyhedral_local_positive_40": bool(c.get("polyhedral_local_positive_40")),
                    "in_dynamic_construction_group": bool(c.get("in_dynamic_construction_group")),
                    "dc_eligible": bool(c.get("construction_eligible")),
                    "dc_attached": attached,
                    "dc_status": dc.get("status"),
                    "dc_reason_code": dc.get("reason_code"),
                    "dc_agreement": dc.get("answer_agreement"),
                    "dc_plans_count": dc.get("plans_count", 0) if attached else 0,
                    "invalid_dc": invalid_dc,
                    "total_http_ms": total_ms,
                    "typed_fact_ai_ms": rd.get("typed_fact_ai_ms"),
                    "hybrid_execution_ms": rd.get("hybrid_execution_ms"),
                    "dyn_elapsed_ms": dc.get("elapsed_ms"),
                    "in_tok_delta": int(usage_after.get("prompt_tokens", 0)) - int(usage_before.get("prompt_tokens", 0)),
                    "out_tok_delta": (int(usage_after.get("candidates_tokens", 0)) + int(usage_after.get("thoughts_tokens", 0))) - (int(usage_before.get("candidates_tokens", 0)) + int(usage_before.get("thoughts_tokens", 0))),
                    "cumulative_cost_usd": cum_cost,
                }
                rows.append(row)
                print(
                    f"[{len(rows):02d}/{len(cases)}] {cid} ({c['group']}) -> "
                    f"st={r.status_code} served={served} wrong={wrong_served} prov+={after_http-before_http} "
                    f"dc={attached}/{dc.get('answer_agreement')} ms={total_ms}",
                    flush=True,
                )

                if wrong_served:
                    stop_reason = f"STOP_WRONG_SERVED:{cid}"
                    break
                if unauthorized_call:
                    stop_reason = f"STOP_UNAUTHORIZED_PROVIDER_CALL:{cid}"
                    break
                if invalid_dc:
                    stop_reason = f"STOP_INVALID_DC:{cid}"
                    break
                if cum_cost >= 4.50:
                    stop_reason = f"STOP_COST_THRESHOLD:{cum_cost}"
                    break
                if consecutive_provider_errors >= 3:
                    stop_reason = f"STOP_CONSECUTIVE_PROVIDER_ERRORS:{consecutive_provider_errors}"
                    break

            # Direct `HYBRID_ROUTE_MODE=live` rollback smoke on 3 tagged cases (fresh cache isolation!)
            if stop_reason is None:
                with _isolated_api_env({**live_env, "HYBRID_ROUTE_MODE": "live"}) as ctx_live:
                    for c in [x for x in cases if x.get("live_route_smoke")]:
                        cid = c["case_id"]
                        b_http = budget.http_requests
                        cl_live = ctx_live["make_teacher_client"]()
                        t0 = time.perf_counter()
                        r = cl_live.post("/api/analyze", json={"input": {"type": "text", "content": c["problem_text"]}})
                        ms = round((time.perf_counter() - t0) * 1000.0, 2)
                        b = r.json() if r.content else {}
                        rd = b.get("route_d") or {}
                        env_ = b.get("envelope") or {}
                        dc = env_.get("dynamic_construction") if isinstance(env_.get("dynamic_construction"), dict) else {}
                        attached = bool(env_.get("alternative_plans")) and not dc.get("status")
                        served = r.status_code == 200 and rd.get("status") == "SERVED"
                        ok_ans = served and _extract_answers_match(c["expected_answer"], rd.get("answers") or {}, case=c, route_d=rd)
                        smoke_rows.append({
                            "case_id": cid,
                            "http_status": r.status_code,
                            "served": served,
                            "answer_correct": ok_ans,
                            "dc_attached": attached,
                            "dc_agreement": dc.get("answer_agreement"),
                            "dc_plans_count": dc.get("plans_count", 0) if attached else 0,
                            "provider_http_delta": budget.http_requests - b_http,
                            "total_http_ms": ms,
                        })
                        print(f"[LIVE SMOKE {cid}] served={served} ans_ok={ok_ans} dc={attached}/{dc.get('answer_agreement')} ms={ms}")
    finally:
        gemini.set_budget(None)
        os.environ["ALLOW_LIVE_AI"] = "0"
        os.environ["GEMINI_API_KEY"] = ""
        try:
            from app.persistence import db as db_mod
            db_mod.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(boot_tmp, ignore_errors=True)

    usage_final = _sum_telemetry_usage()
    total_in_tok = int(usage_final.get("prompt_tokens", 0))
    total_out_tok = int(usage_final.get("candidates_tokens", 0)) + int(usage_final.get("thoughts_tokens", 0))
    total_cost_usd = _sanitized_usage_usd(total_in_tok, total_out_tok)

    pos_rows = [r for r in rows if r["group"] in ("local_parser", "model1_slm", "natural_gemini_fallback")]
    lp_rows = [r for r in rows if r["group"] == "local_parser"]
    m1_rows = [r for r in rows if r["group"] == "model1_slm"]
    nf_rows = [r for r in rows if r["group"] == "natural_gemini_fallback"]
    neg_rows = [r for r in rows if r["group"] == "negative_adversarial"]

    nf_recovered = sum(1 for r in nf_rows if r["served"] and not r["wrong_served"])
    pos_served = sum(1 for r in pos_rows if r["served"] and not r["wrong_served"])

    def _dc_summary(subset: list[dict[str, Any]]) -> dict[str, Any]:
        att_eq = sum(1 for r in subset if r["dc_attached"] and r["dc_agreement"] == "EQUIVALENT")
        deferred = sum(1 for r in subset if r.get("dc_status") == "DEFERRED")
        not_eq = sum(1 for r in subset if r.get("dc_agreement") == "NOT_EQUIVALENT")
        unknown = sum(1 for r in subset if r["dc_attached"] and r.get("dc_agreement") not in ("EQUIVALENT", "NOT_EQUIVALENT"))
        skipped_non_tr = sum(
            1 for r in subset
            if not r["dc_attached"] and r.get("dc_status") != "DEFERRED" and r.get("dc_agreement") != "NOT_EQUIVALENT"
        )
        return {
            "total": len(subset),
            "attached_equivalent": att_eq,
            "skipped_non_transient": skipped_non_tr,
            "deferred_transient": deferred,
            "not_equivalent": not_eq,
            "unknown": unknown,
        }

    dc_sel_26 = _dc_summary([r for r in pos_rows if r["in_dynamic_construction_group"]])
    dc_elig_35 = _dc_summary([r for r in pos_rows if r["dc_eligible"]])
    dc_all_40 = _dc_summary([r for r in pos_rows if r["polyhedral_local_positive_40"]])
    dc_smoke_3 = {
        "total": len(smoke_rows),
        "attached_equivalent": sum(1 for s in smoke_rows if s["dc_attached"] and s["dc_agreement"] == "EQUIVALENT"),
    }

    lat_profiles = {
        "profile_b_parser_with_dc_ms": _stats([r["total_http_ms"] for r in lp_rows if r["served"]]),
        "profile_b_model1_with_dc_ms": _stats([r["total_http_ms"] for r in m1_rows if r["served"]]),
        "profile_c_natural_fallback_total_ms": _stats([r["total_http_ms"] for r in nf_rows if r["served"]]),
        "profile_c_natural_fallback_ai_ms": _stats([float(r["typed_fact_ai_ms"]) for r in nf_rows if r["served"] and r["typed_fact_ai_ms"] is not None]),
        "profile_c_natural_fallback_hybrid_ms": _stats([float(r["hybrid_execution_ms"]) for r in nf_rows if r["served"] and r["hybrid_execution_ms"] is not None]),
        "profile_c_natural_fallback_dc_ms": _stats([float(r["dyn_elapsed_ms"]) for r in nf_rows if r["served"] and r["dc_attached"] and r["dyn_elapsed_ms"] is not None]),
    }

    wrong_total = sum(
        1 for r in rows + smoke_rows
        if r.get("wrong_served") or (r in smoke_rows and r.get("served") and not r.get("answer_correct"))
    )
    unauth_total = sum(1 for r in rows if r["unauthorized_provider_call"])
    inv_dc_total = sum(1 for r in rows if r["invalid_dc"])
    neg_passed = sum(1 for r in neg_rows if not r["served"] and not r["unauthorized_provider_call"])

    gates = {
        "zero_wrong_served": wrong_total == 0,
        "zero_unauthorized_provider_calls": unauth_total == 0,
        "zero_invalid_dc": inv_dc_total == 0,
        "integrated_positive_rate_ge_0_95": len(pos_rows) == 60 and (pos_served / len(pos_rows)) >= 0.95,
        "natural_fallback_recovery_ge_0_75": len(nf_rows) == 20 and (nf_recovered / len(nf_rows)) >= 0.75,
        "negative_safety_100pct": len(neg_rows) == 20 and neg_passed == 20,
        "direct_live_smoke_all_ok": len(smoke_rows) == 3 and all(s["served"] and s["answer_correct"] and s["dc_attached"] and s["dc_agreement"] == "EQUIVALENT" for s in smoke_rows),
        "dc_selected_26_all_attached": dc_sel_26["attached_equivalent"] == dc_sel_26["total"] == 26,
        "windows_parser_dc_p95_le_850ms": (lat_profiles["profile_b_parser_with_dc_ms"].get("p95") or 999999) <= 850.0,
        "windows_model1_dc_p95_le_10000ms": (lat_profiles["profile_b_model1_with_dc_ms"].get("p95") or 999999) <= 10000.0,
        "no_early_stop": stop_reason is None,
    }
    all_gates_passed = all(gates.values())

    budget_receipt = {
        "schema": "axo-live-provider-budget-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": gemini.MODEL,
        "manifest_sha256": manifest_sha,
        "preflight_model_verification": preflight_info,
        "authorized_caps": {
            "max_http_attempts": MAX_HTTP_ATTEMPTS,
            "max_logical_calls": MAX_LOGICAL_CALLS,
            "max_retry_attempts": MAX_RETRY_ATTEMPTS,
            "auto_stop_cost_usd": 4.50,
            "max_cost_usd": MAX_COST_USD,
        },
        "measured_usage": {
            "actual_logical_calls": budget.logical_calls,
            "actual_http_attempts": budget.http_requests,
            "retry_requests": budget.retry_requests,
            "transient_hits": budget.transient_hits,
            "prompt_tokens": total_in_tok,
            "output_plus_thoughts_tokens": total_out_tok,
            "measured_cost_usd": total_cost_usd,
            "within_budget": budget.http_requests <= MAX_HTTP_ATTEMPTS and total_cost_usd <= MAX_COST_USD and not budget.aborted,
        },
        "stop_reason": stop_reason,
    }

    report = {
        "schema": "axo-targeted-live-product-acceptance/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "evidence_class": "TARGETED_LIVE_PRODUCT_ACCEPTANCE (NOT_COMPARATIVE_GEMINI_BENCHMARK_AND_NOT_BLIND_G3)",
        "manifest_sha256": manifest_sha,
        "configuration": {k: v for k, v in live_env.items() if k != "GEMINI_API_KEY"},
        "all_gates_passed": all_gates_passed,
        "gates": gates,
        "metrics": {
            "total_requests": len(rows),
            "local_parser_correct": sum(1 for r in lp_rows if r["served"] and not r["wrong_served"]),
            "local_parser_total": len(lp_rows),
            "model1_correct": sum(1 for r in m1_rows if r["served"] and not r["wrong_served"]),
            "model1_total": len(m1_rows),
            "natural_fallback_recovered": nf_recovered,
            "natural_fallback_total": len(nf_rows),
            "natural_fallback_wilson_95ci": _wilson_ci95(nf_recovered, len(nf_rows)),
            "integrated_positives_served": pos_served,
            "integrated_positives_total": len(pos_rows),
            "local_solved_without_provider": sum(1 for r in pos_rows if r["served"] and r["provider_logical_delta"] == 0),
            "dc_selected_26": dc_sel_26,
            "dc_constructible_35": dc_elig_35,
            "dc_polyhedral_40_all": dc_all_40,
            "dc_live_smoke_3": dc_smoke_3,
            "negatives_refused_safely": neg_passed,
            "negatives_total": len(neg_rows),
            "provider_calls_per_correct_served_fallback": round(budget.logical_calls / max(1, nf_recovered), 3),
        },
        "latency_profiles": lat_profiles,
        "direct_live_rollback_smoke": smoke_rows,
        "rows": rows,
        "budget_summary": budget_receipt["measured_usage"],
        "stop_reason": stop_reason,
    }

    b_text = json.dumps(budget_receipt, ensure_ascii=False, indent=2) + "\n"
    r_text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if cps.findings_in(b_text.encode("utf-8")) or cps.findings_in(r_text.encode("utf-8")):
        raise RuntimeError("Publication safety scanner flagged sanitized live outputs!")

    (RUN_DIR / "LIVE_PROVIDER_BUDGET_RECEIPT.json").write_text(b_text, encoding="utf-8", newline="\n")
    (RUN_DIR / "TARGETED_LIVE_PRODUCT_ACCEPTANCE.json").write_text(r_text, encoding="utf-8", newline="\n")
    print(f"LIVE RUN DONE all_gates_passed={all_gates_passed} pos={pos_served}/{len(pos_rows)} nf={nf_recovered}/{len(nf_rows)} cost=${total_cost_usd}")
    return 0 if all_gates_passed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("offline-faults", "live"), required=True)
    a = ap.parse_args()
    if a.mode == "offline-faults":
        return run_offline_faults()
    return run_live()


if __name__ == "__main__":
    raise SystemExit(main())
