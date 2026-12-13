# -*- coding: utf-8 -*-
"""Portable Planner, Scene3D Adapter & Local Route Latency Benchmark."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
import tracemalloc
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
CINSL_TOOLS_DIR = (
    REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs"
    / "construction-intelligence-neuro-symbolic-learning" / "tools"
)
SRFRA_TOOLS_DIR = (
    REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs"
    / "scientific-research-freeze-reproducibility-audit" / "tools"
)

ROUTE_PROBES = [
    ("pyr_dist", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."),
    ("prism_vol", "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh a, AA' = 2a. Tính thể tích khối lăng trụ ABC.A'B'C'."),
    ("pyr_circum", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với (ABCD) và SA = a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
]


def _default_storage_root() -> Path:
    env_val = str(os.environ.get("AXO_STORAGE_ROOT") or "").strip()
    if env_val:
        return Path(env_val)
    sibling = REPO_ROOT.parents[1] / "axo-storage"
    if sibling.is_dir():
        return sibling
    return REPO_ROOT / ".tmp-storage"


def _percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = (len(s) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(s) - 1)
    frac = idx - lo
    return s[lo] + (s[hi] - s[lo]) * frac


def _measure_planner_and_scene3d(storage_root: Path) -> dict[str, Any]:
    os.environ.setdefault("AXO_STORAGE_ROOT", str(storage_root))
    for p in (str(BACKEND_DIR), str(CINSL_TOOLS_DIR), str(SRFRA_TOOLS_DIR)):
        if p not in sys.path:
            sys.path.insert(0, p)

    import cinsl_common as C  # noqa: E402
    import srfra_common as S  # noqa: E402
    from app.simulation.construction import graph as GR, presentation_adapter as PA  # noqa: E402
    from app.simulation.geometry_functions import construction_continuity as CC  # noqa: E402

    pools = S.load_regression_pools()
    seen: set[str] = set()
    cases: list[dict[str, Any]] = []
    for src in (C.load_fresh56(), pools["Holdout150"]):
        for r in src:
            cid = str(r["case_id"])
            if cid not in seen and r.get("expected_positive", not r.get("expected_negative", False)):
                seen.add(cid)
                cases.append(r)

    pl = S.DynamicConstructionPlanner()
    guide_fac = S.CP.guide_factory("v5_shipped")

    planner_times: list[float] = []
    scene3d_times: list[float] = []
    phase_sums: dict[str, float] = {}
    peak_kibs: list[float] = []
    digest_rows: list[Any] = []
    solved = 0
    l4_fails = 0

    _warm_res, _ = S.run_case(pl, cases[0], engine=S.RECONCILED_ENGINE, guide_fac=guide_fac, max_plans=3, profiling=True)
    if _warm_res.plans:
        _wpg = _warm_res.plans[0].proof_graph
        _wpres = _warm_res.plans[0].presentation_graph or GR.project_to_presentation_graph(cases[0]["frame"], _wpg)
        PA.compile_proof_graph_to_scene3d(cases[0]["frame"], _wpg, _wpres)

    t_wall0 = time.perf_counter()
    for row in cases:
        res, ms = S.run_case(pl, row, engine=S.RECONCILED_ENGINE, guide_fac=guide_fac, max_plans=3, profiling=True)
        planner_times.append(ms)
        pp = (res.telemetry or {}).get("phase_profile") or {}
        for k, v in pp.items():
            if k.endswith("_ms") and isinstance(v, (int, float)):
                phase_sums[k] = phase_sums.get(k, 0.0) + float(v)
        pk = (res.telemetry or {}).get("peak_memory_kib")
        if isinstance(pk, (int, float)):
            peak_kibs.append(float(pk))

        plan_sigs = []
        sc_ms = 0.0
        if res.plans:
            solved += 1
            for plan in res.plans:
                pg = plan.proof_graph
                t_s0 = time.perf_counter()
                pres = plan.presentation_graph or GR.project_to_presentation_graph(row["frame"], pg)
                sc = PA.compile_proof_graph_to_scene3d(row["frame"], pg, pres)
                sc_ms += (time.perf_counter() - t_s0) * 1000.0
                errs = CC.validate_construction_continuity(sc)
                if errs:
                    l4_fails += 1
                plan_sigs.append({
                    "ops": [nd.producing_operation_id for nd in pg.nodes if nd.node_type != "GIVEN"],
                    "obj_ids": sorted(o["id"] for o in sc["objects"]),
                    "steps": [(st["created_ids"], st["retired_ids"]) for st in sc["formation"]["steps"]],
                    "l4_ok": len(errs) == 0,
                })
        scene3d_times.append(sc_ms)
        digest_rows.append({"case_id": row["case_id"], "status": res.status, "plans": plan_sigs})

    total_wall_ms = (time.perf_counter() - t_wall0) * 1000.0
    canon_sha256 = hashlib.sha256(
        json.dumps(digest_rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    return {
        "case_count": len(cases),
        "solved": solved,
        "l4_failures": l4_fails,
        "equivalence_digest_sha256": canon_sha256,
        "total_wall_ms": round(total_wall_ms, 2),
        "planner_ms": {
            "total": round(sum(planner_times), 2),
            "mean": round(statistics.mean(planner_times), 3),
            "p50": round(_percentile(planner_times, 0.50), 3),
            "p95": round(_percentile(planner_times, 0.95), 3),
        },
        "scene3d_adapter_ms": {
            "total": round(sum(scene3d_times), 2),
            "mean": round(statistics.mean(scene3d_times), 3),
            "p50": round(_percentile(scene3d_times, 0.50), 3),
            "p95": round(_percentile(scene3d_times, 0.95), 3),
        },
        "phase_profile_totals_ms": {k: round(v, 2) for k, v in sorted(phase_sums.items(), key=lambda kv: -kv[1])},
        "max_planner_peak_kib": round(max(peak_kibs) if peak_kibs else 0.0, 2),
    }


@contextmanager
def _isolated_route_client():
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker
    from fastapi.testclient import TestClient

    with tempfile.TemporaryDirectory() as tmpdir:
        old_env = {k: os.environ.get(k) for k in ("HYBRID_ROUTE_MODE", "ALLOW_LIVE_AI", "LOCAL_SLM_RUNTIME")}
        os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
        os.environ["ALLOW_LIVE_AI"] = "0"
        import app.accounts.router as router_mod
        import app.main as main_mod
        from app.simulation import step_edit_router as step_edit_router_mod
        import app.persistence.classroom_models  # noqa: F401
        from app.persistence import db as db_mod

        db_path = Path(tmpdir) / "perf.db"
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        db_mod.Base.metadata.create_all(engine)
        TestSession = sessionmaker(bind=engine, autoflush=False)
        old_sess = (router_mod.SessionLocal, main_mod.SessionLocal, step_edit_router_mod.SessionLocal)
        router_mod.SessionLocal = TestSession
        main_mod.SessionLocal = TestSession
        step_edit_router_mod.SessionLocal = TestSession
        sql_counts = [0]

        def _before_exec(*_args, **_kwargs):
            sql_counts[0] += 1

        event.listen(engine, "before_cursor_execute", _before_exec)
        try:
            with TestClient(main_mod.app) as client:
                yield client, sql_counts
        finally:
            event.remove(engine, "before_cursor_execute", _before_exec)
            router_mod.SessionLocal, main_mod.SessionLocal, step_edit_router_mod.SessionLocal = old_sess
            engine.dispose()
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def _measure_route_and_db() -> dict[str, Any]:
    import secrets
    results: dict[str, Any] = {}
    with _isolated_route_client() as (client, sql_counts):
        reg = client.post(
            "/api/auth/register",
            json={
                "email": f"perf_{secrets.token_hex(6)}@example.test",
                "displayName": "Perf Probe",
                "password": "P" + secrets.token_hex(12),
            },
        )
        assert reg.status_code in (200, 201), f"register failed: {reg.status_code} {reg.text}"
        for label, text in ROUTE_PROBES:
            latencies: list[float] = []
            payload_bytes = 0
            sql_per_req: list[int] = []
            peak_kib = 0.0
            statuses: list[int] = []
            cache_headers: list[str | None] = []
            for _ in range(3):
                c0 = sql_counts[0]
                tracemalloc.start()
                t0 = time.perf_counter()
                resp = client.post("/api/analyze", json={"input": {"type": "text", "content": text}})
                dt_ms = (time.perf_counter() - t0) * 1000.0
                _cur, pk = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                c1 = sql_counts[0] - c0
                statuses.append(resp.status_code)
                cache_headers.append(resp.headers.get("X-Algosim-Cache"))
                payload_bytes = len(resp.content)
                latencies.append(dt_ms)
                sql_per_req.append(c1)
                peak_kib = max(peak_kib, pk / 1024.0)
            results[label] = {
                "statuses": statuses,
                "cache_headers": cache_headers,
                "median_latency_ms": round(statistics.median(latencies), 2),
                "min_latency_ms": round(min(latencies), 2),
                "payload_bytes": payload_bytes,
                "sql_queries_first_cold": sql_per_req[0],
                "sql_queries_cached": sql_per_req[1:],
                "peak_traced_kib": round(peak_kib, 2),
            }
    return results


def _measure_frontend_bundle() -> dict[str, Any]:
    assets_dir = REPO_ROOT / "frontend" / "dist" / "assets"
    files = list(assets_dir.glob("*")) if assets_dir.exists() else []
    js_files = [f for f in files if f.suffix in (".js", ".mjs")]
    css_files = [f for f in files if f.suffix == ".css"]
    top_chunks = sorted(
        ({"name": f.name, "bytes": f.stat().st_size} for f in files),
        key=lambda x: -x["bytes"],
    )[:8]
    return {
        "asset_count": len(files),
        "total_bytes": sum(f.stat().st_size for f in files),
        "js_bytes": sum(f.stat().st_size for f in js_files),
        "css_bytes": sum(f.stat().st_size for f in css_files),
        "top_chunks": top_chunks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Portable planner/adapter/route latency benchmark.")
    parser.add_argument("--phase", choices=("baseline", "final"), default="final")
    parser.add_argument("--storage-root", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    storage_root = args.storage_root or _default_storage_root()
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

    snap = {
        "measured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "planner_and_scene3d_170": _measure_planner_and_scene3d(storage_root),
        "local_route_and_db": _measure_route_and_db(),
        "frontend_bundle": _measure_frontend_bundle(),
    }

    doc: dict[str, Any] = {}
    if args.json_out is not None and args.json_out.exists():
        doc = json.loads(args.json_out.read_text(encoding="utf-8"))
    doc["schema_version"] = "perf-baseline-vs-final/1"
    doc[args.phase] = snap
    if "baseline" in doc and "final" in doc:
        b170 = doc["baseline"]["planner_and_scene3d_170"]
        f170 = doc["final"]["planner_and_scene3d_170"]
        doc["comparison"] = {
            "equivalence_digest_match": b170["equivalence_digest_sha256"] == f170["equivalence_digest_sha256"],
            "planner_total_ms_delta": round(f170["planner_ms"]["total"] - b170["planner_ms"]["total"], 2),
            "planner_total_pct": round((f170["planner_ms"]["total"] - b170["planner_ms"]["total"]) * 100.0 / max(1e-6, b170["planner_ms"]["total"]), 2),
            "scene3d_total_ms_delta": round(f170["scene3d_adapter_ms"]["total"] - b170["scene3d_adapter_ms"]["total"], 2),
            "scene3d_total_pct": round((f170["scene3d_adapter_ms"]["total"] - b170["scene3d_adapter_ms"]["total"]) * 100.0 / max(1e-6, b170["scene3d_adapter_ms"]["total"]), 2),
            "wall_ms_delta": round(f170["total_wall_ms"] - b170["total_wall_ms"], 2),
        }
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
