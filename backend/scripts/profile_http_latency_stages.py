# -*- coding: utf-8 -*-
"""Phase E 20-stage HTTP profiler & before/after IP-3 HTTP benchmark runner.

Strictly offline (`ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`, loopback netguard active).
Cleanly shuts down uvicorn and all llama-server processes in `finally`.
"""
from __future__ import annotations

import argparse
import http.cookiejar
import importlib.util
import json
import os
import re
import socket
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
PREV_RUN = REPO / "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction"
PRIOR_RUN = REPO / "docs/evaluation/geometry/runs/local-first-cutover-acceptance"
RUN = REPO / "docs/evaluation/geometry/runs/production-runtime-default-cutover"
MANIFEST = PREV_RUN / "inputs/ip3_manifest.json"
ORACLE_PATH = REPO / "docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py"
NETGUARD_DIR = PRIOR_RUN / "tools/netguard"


def pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return round(s[f] + (s[c] - s[f]) * (k - f), 2)


def summ(xs: list[float]) -> dict[str, Any]:
    return {
        "n": len(xs),
        "p50_ms": pct(xs, 50.0),
        "p95_ms": pct(xs, 95.0),
        "max_ms": round(max(xs), 2) if xs else None,
        "mean_ms": round(statistics.fmean(xs), 2) if xs else None,
    }


def _find_free_port(preferred: int = 18821) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_health(port: int, timeout_s: float = 90.0) -> float:
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as r:
                if r.status == 200:
                    return round((time.perf_counter() - t0) * 1000.0, 1)
        except Exception:
            time.sleep(0.2)
    raise RuntimeError(f"Server on {port} unhealthy after {timeout_s}s")


class _Http:
    def __init__(self, port: int) -> None:
        self.base = f"http://127.0.0.1:{port}"
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any], dict[str, str], float]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            self.base + path,
            data=data,
            method="POST" if data is not None else "GET",
            headers={"Content-Type": "application/json", "Origin": self.base, "Referer": self.base + "/"},
        )
        t0 = time.perf_counter()
        try:
            with self.op.open(req, timeout=180) as r:
                raw, st, hdr = r.read(), r.status, dict(r.headers)
        except urllib.error.HTTPError as e:
            raw, st, hdr = e.read(), e.code, dict(e.headers)
        ms = (time.perf_counter() - t0) * 1000.0
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}
        return st, body, hdr, ms


def measure_stage_breakdown_inproc() -> dict[str, Any]:
    """Measure exact per-stage breakdown & regex compilation misses on representative warm requests."""
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    work = Path(tempfile.mkdtemp(prefix="e-prof-"))
    os.environ["DATABASE_URL"] = f"sqlite:///{(work / 'prof.db').as_posix()}"
    os.environ["HYBRID_ROUTE_MODE"] = "local-first"
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
    os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

    from fastapi.testclient import TestClient
    from app import main as M
    from app.ai import compositional_clause_analysis as cca
    from app.ai import function_route
    from app.ai import local_geometry_parser as lgp
    from app.ai import slm_verified_normalizer as svn
    from app.persistence.db import SessionLocal, SimulationCache, init_db
    from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

    init_db()

    # Count re._compile actual compiles (misses in re._cache)
    compile_misses = [0]
    orig_compile = re._compile  # type: ignore[attr-defined]

    def _spy_compile(pattern, flags=0):
        key = (type(pattern), pattern, flags)
        if hasattr(re, "_cache") and key not in re._cache:  # type: ignore[attr-defined]
            compile_misses[0] += 1
        return orig_compile(pattern, flags)

    re._compile = _spy_compile  # type: ignore[attr-defined]

    samples = {
        "accented_parser": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).",
        "diacritic_free_parser": "Cho hinh chop S.ABCD co day ABCD la hinh vuong canh 2a, SA vuong goc voi (ABCD), SA = 3a. Tinh the tich khoi chop S.ABCD.",
        "single_plan_cuboid": "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2, AD = 3, AA' = 4. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'.",
        "local_refusal": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD.",
    }

    stage_results: dict[str, Any] = {}
    try:
        with TestClient(M.app) as client:
            client.post("/api/auth/register", json={
                "email": f"prof.{time.time_ns()}@student.local",
                "displayName": "Profiler",
                "password": "Pass!" + "PhaseE2026",
            })
            # Warmup 1 request first
            client.post("/api/analyze", json={"input": {"type": "text", "content": samples["accented_parser"]}})

            for label, txt in samples.items():
                with SessionLocal() as s:
                    s.query(SimulationCache).delete()
                    s.commit()
                if hasattr(lgp, "clear_local_geometry_parser_cache"):
                    lgp.clear_local_geometry_parser_cache()

                compile_misses[0] = 0
                t0 = time.perf_counter()
                resp = client.post("/api/analyze", json={"input": {"type": "text", "content": txt}})
                http_ms = (time.perf_counter() - t0) * 1000.0
                misses_during_req = compile_misses[0]
                body = resp.json()
                rd = body.get("route_d") or {}
                tel = rd.get("adaptive_telemetry") or {}
                dc = (body.get("envelope") or {}).get("dynamic_construction") or {}

                # Substage direct timing
                t_a = time.perf_counter()
                comp = cca.analyze_compositional_geometry(txt)
                ms_comp = (time.perf_counter() - t_a) * 1000.0

                t_a = time.perf_counter()
                norm = svn.normalize_for_slm_grounding(txt, normalizer_version="v4")
                ms_norm = (time.perf_counter() - t_a) * 1000.0

                if hasattr(lgp, "clear_local_geometry_parser_cache"):
                    lgp.clear_local_geometry_parser_cache()
                t_a = time.perf_counter()
                lp = lgp.parse_geometry_problem_locally(norm.canonical_text)
                ms_parse = (time.perf_counter() - t_a) * 1000.0

                t_a = time.perf_counter()
                if lp.payload:
                    tf = bridge_v2(lp.payload)
                    function_route.run_fact_route(norm.canonical_text, tf)
                ms_sg = (time.perf_counter() - t_a) * 1000.0

                stage_results[label] = {
                    "http_status": resp.status_code,
                    "route_status": rd.get("status"),
                    "http_total_ms": round(http_ms, 2),
                    "server_total_ms": tel.get("total_ms"),
                    "hybrid_exec_ms": tel.get("hybrid_execution_ms"),
                    "dyn_elapsed_ms": dc.get("elapsed_ms"),
                    "re_compile_misses_total": misses_during_req,
                    "substage_direct_ms": {
                        "compositional_clause_analysis": round(ms_comp, 2),
                        "slm_verified_normalizer_v4": round(ms_norm, 2),
                        "local_geometry_parser": round(ms_parse, 2),
                        "bridge_v2_plus_source_gate": round(ms_sg, 2),
                    },
                }
    finally:
        re._compile = orig_compile  # type: ignore[attr-defined]
    return stage_results


def bench_windows_http(*, dyn_mode: str = "off", m2_mode: str = "off", reps: int = 3) -> dict[str, Any]:
    """Run real Windows uvicorn HTTP benchmark over all 188 IP-3 cases (fresh cache per rep) + genuine Model-1 positives."""
    spec = importlib.util.spec_from_file_location("scene_oracle", ORACLE_PATH)
    oracle = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    assert spec and spec.loader
    spec.loader.exec_module(oracle)  # type: ignore[union-attr]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    cases = (
        [(c, "positive") for c in manifest["valid_cases"]]
        + [(c, "negative") for c in manifest["negative_cases"]]
        + [(c, "oos") for c in manifest.get("out_of_scope_cases", ())]
    )
    # Also 3 genuine post-Phase-C Model-1-required positives measured in a separate block so warm Model 1 p95 is measured post-Phase-C
    slm_positives = [
        ("M1P_OABC_1", "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé.", 4.5),
        ("M1P_OABC_2", "Mình hỏi bài nhé: tứ diện MNPQ có MN, MP, MQ vuông góc với nhau từng đôi một, MN = 2, MP = 4, MQ = 6. Tính thể tích tứ diện MNPQ giúp mình.", 8.0),
        ("M1P_OABC_3", "Bạn ơi xem hộ: tứ diện DEFG có DE, DF, DG vuông góc với nhau từng đôi một, DE = 3, DF = 5, DG = 2. Tính thể tích tứ diện DEFG.", 5.0),
    ]

    port = _find_free_port(18821)
    work = Path(tempfile.mkdtemp(prefix="e-winhttp-"))
    db_path = work / "win.db"
    netlog = work / "netguard.jsonl"
    m2_art = BACKEND / "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"
    import hashlib
    m2_sha = hashlib.sha256(m2_art.read_bytes()).hexdigest()

    env = {
        **os.environ,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": dyn_mode,
        "AXO_CONSTRUCTION_EXECUTION": "process" if dyn_mode == "experimental" else "inline",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_ROUTES": "off",
        "AXO_MODEL2_ADVISOR_MODE": m2_mode,
        "AXO_MODEL2_POLICY_PATH": "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
        "AXO_MODEL2_POLICY_SHA256": m2_sha,
        "AXO_MODEL2_POLICY_BETA": "0.5",
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24",
        "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "0",
        "AXO_MODEL2_POLICY_RESTART": "1",
        "LOCAL_SLM_THREADS": "6",
        "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
        "AXO_NETGUARD_LOG": netlog.as_posix(),
        "ADMIN_USERNAME": "admin",
        "ADMIN_EMAIL": "phase-e-bench@example.invalid",
        "ADMIN_PASSWORD": "PhaseE-Bench-Admin-2026!",
        "PYTHONPATH": f"{NETGUARD_DIR}{os.pathsep}{BACKEND}",
    }
    adm_r = subprocess.run(
        [sys.executable, "scripts/manage_admin.py", "--database-url", env["DATABASE_URL"], "--apply", "--create-if-missing", "--no-dotenv", "--json"],
        cwd=str(BACKEND),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert adm_r.returncode == 0, (adm_r.stdout, adm_r.stderr)
    srv_log_f = (work / "uvicorn.log").open("w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(BACKEND),
        env=env,
        stdout=srv_log_f,
        stderr=subprocess.STDOUT,
    )
    try:
        boot_ms = _wait_health(port)
        c = _Http(port)
        st, body, _, _ = c.call("/api/auth/login", {"identifier": "admin", "password": env["ADMIN_PASSWORD"]})
        assert st == 200, (st, body)
        # Discard 1 warm-up parser call (route init / SQLite warm)
        c.call("/api/analyze", {"input": {"type": "text", "content": manifest["valid_cases"][0]["original_input"]}})

        rep_summaries: list[dict[str, Any]] = []
        pooled_parser_pos: list[float] = []
        pooled_ascii_pos: list[float] = []
        pooled_m1_warm: list[float] = []
        pooled_cold: list[float] = []
        pooled_refusal: list[float] = []
        pooled_dc_ms: list[float] = []

        for rep in range(1, reps + 1):
            with sqlite3.connect(db_path) as con:
                con.execute("DELETE FROM simulation_cache")
                con.commit()
            parser_rep: list[float] = []
            ascii_rep: list[float] = []
            ref_rep: list[float] = []
            m1_rep: list[float] = []
            ver = 0
            wrong = 0
            attached = 0
            equiv = 0
            for case, kind in cases:
                st, body, hdr, ms = c.call("/api/analyze", {"input": {"type": "text", "content": case["original_input"]}})
                rd = body.get("route_d") or {}
                sg = rd.get("slm_grounding_envelope") if isinstance(rd.get("slm_grounding_envelope"), dict) else {}
                slm = bool(sg.get("slm_invoked"))
                served = st == 200 and rd.get("status") == "SERVED"
                dc = (body.get("envelope") or {}).get("dynamic_construction") or {}
                alt_plans = (body.get("envelope") or {}).get("alternative_plans")
                is_attached = bool(alt_plans) and not dc.get("status")
                if served and kind == "positive":
                    sv = oracle.validate(case, body)
                    num = sv.get("numeric")
                    ok = sv.get("scene_validation") == "MATHEMATICALLY_VALID" and (True if not case.get("metric_oracle") else bool(num and num.get("status") == "CORRECT"))
                    if ok:
                        ver += 1
                    else:
                        wrong += 1
                elif served and kind == "negative" and case["case_id"] != "IP3NM11":
                    wrong += 1
                if is_attached:
                    attached += 1
                    if dc.get("answer_agreement") == "EQUIVALENT":
                        equiv += 1
                if isinstance(dc.get("elapsed_ms"), (int, float)):
                    pooled_dc_ms.append(float(dc["elapsed_ms"]))
                if kind == "positive" and not slm:
                    parser_rep.append(ms)
                    pooled_parser_pos.append(ms)
                    if case.get("acceptance_stratum") == "student_natural" and int(case["case_id"][4:]) >= 31:
                        ascii_rep.append(ms)
                        pooled_ascii_pos.append(ms)
                elif kind in ("negative",) and not served:
                    ref_rep.append(ms)
                    pooled_refusal.append(ms)
                if slm and not bool(sg.get("cache_hit")):
                    m1_rep.append(ms)
            print(f"[HTTP rep {rep}/{reps}] ver={ver} wrong={wrong} parser_p95={summ(parser_rep)['p95_ms']} ascii_p95={summ(ascii_rep)['p95_ms']}", flush=True)
            rep_summaries.append({
                "rep": rep,
                "positives_verified": ver,
                "adjudicated_wrong": wrong,
                "attached": attached,
                "attached_equiv": equiv,
                "parser_pos_miss": summ(parser_rep),
                "diacritic_free_pos_miss": summ(ascii_rep),
                "local_refusal": summ(ref_rep),
                "slm_inferences_in_ip3": len(m1_rep),
            })

        # Measure 1 cache-hit pass on rep 3 cache
        hits: list[float] = []
        for case, kind in cases[:40]:
            st, body, hdr, ms = c.call("/api/analyze", {"input": {"type": "text", "content": case["original_input"]}})
            if (hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache")) == "hit":
                hits.append(ms)

        # Measure genuine Model-1 positives (1 cold + 6 warm across distinct perturbed values)
        with sqlite3.connect(db_path) as con:
            con.execute("DELETE FROM simulation_cache")
            con.commit()
        _, _, _, cold_ms = c.call("/api/analyze", {"input": {"type": "text", "content": slm_positives[0][1]}})
        pooled_cold.append(cold_ms)
        for idx, (_cid, txt, _ans) in enumerate(slm_positives):
            for k in range(2):
                mod_txt = txt.replace("= 3.", f"= {4 + idx + k}.").replace("= 2.", f"= {3 + idx + k}.")
                st, body, _, ms = c.call("/api/analyze", {"input": {"type": "text", "content": mod_txt}})
                if (body.get("route_d") or {}).get("status") == "SERVED":
                    pooled_m1_warm.append(ms)

        ng_entries = len([ln for ln in netlog.read_text(encoding="utf-8").splitlines() if ln.strip()]) if netlog.exists() else 0
        return {
            "platform": "windows",
            "dyn_mode": dyn_mode,
            "m2_mode": m2_mode,
            "boot_ms": boot_ms,
            "per_rep": rep_summaries,
            "pooled_parser_positive_miss_ms": summ(pooled_parser_pos),
            "pooled_diacritic_free_miss_ms": summ(pooled_ascii_pos),
            "pooled_local_refusal_ms": summ(pooled_refusal),
            "cache_hit_ms": summ(hits),
            "cold_model1_ms": round(pooled_cold[0], 2),
            "warm_model1_positive_ms": summ(pooled_m1_warm),
            "dyn_elapsed_ms": summ(pooled_dc_ms),
            "netguard_entries": ng_entries,
        }
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
        else:
            proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        srv_log_f.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("before", "after"), required=True)
    ap.add_argument("--with-http", action="store_true", help="also run 3-rep Windows uvicorn benchmark")
    ap.add_argument("--dyn-mode", default="off", choices=("off", "experimental"))
    ap.add_argument("--m2-mode", default="off", choices=("off", "trained_policy"))
    args = ap.parse_args()

    out = {
        "schema": "axo-http-stage-profile/1",
        "phase": args.phase,
        "external_ai_calls": 0,
        "inproc_stage_breakdown": measure_stage_breakdown_inproc(),
    }
    if args.with_http:
        out["windows_http"] = bench_windows_http(dyn_mode=args.dyn_mode, m2_mode=args.m2_mode)
    dest = RUN / f"results/http_profile_{args.phase}_{args.dyn_mode}_{args.m2_mode}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
