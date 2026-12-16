# -*- coding: utf-8 -*-
"""Phase I — Local Runtime, Search Engine & Classroom Concurrency Acceptance (`0` external AI calls).

Measures:
1. Deterministic search engine paired comparison (`optimized` vs `optimized-s2`, n=32, fixed M0 + max_plans=3).
2. Windows loopback `uvicorn` (`HYBRID_ROUTE_MODE=local-only-scoped`, `ALLOW_LIVE_AI=0`) across
   `parser_plus_dc_32` (`n=32`, M0 vs Runtime-Adaptive V5) and `model1_plus_dc_30` (`n=30`, M0 & Runtime-Adaptive V5),
   plus cold start, cache-hit replay (`n=16`), Model 2 actual invocation count, first-plan vs multi-plan breakdown.
3. Classroom concurrency (`c in {1, 4, 8, 16, 32}`) across 4 separated workloads:
   `parser_only`, `construction_heavy`, `mixed`, `slm_heavy`, plus student isolation & post-burst recovery.
4. Linux Docker `--cpus=4 --memory=4g --network none` benchmark (`wt3-p13-backend:base` + mounted `backend/app`,
   `archives`, `models`) on `parser_plus_dc_32` (M0 & Adaptive V5), `cache_hit_16`, and `model1_plus_dc_30` (M0 & Adaptive V5),
   cleaning up containers and processes completely.

Writes sanitized `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/LOCAL_RUNTIME_ACCEPTANCE.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
import math
import os
from pathlib import Path
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any
import urllib.error
import urllib.request

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "process"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.integration import plans_agree_with_authority  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
D144_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
U150_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json"
P75_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
OUT_PATH = RUN_DIR / "LOCAL_RUNTIME_ACCEPTANCE.json"

V5_REL_POLICY = "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V5_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"

PARSER_D144_IDS = (
    "ln_004", "ln_005", "ln_006", "ln_007", "ln_008", "ln_009", "ln_011", "ln_012",
    "ln_027", "ln_028", "ln_029", "ln_030", "ln_031", "ln_032", "ln_034", "ln_035",
    "ln_036", "ln_037", "ln_038", "ln_040", "ln_041",
)
PARSER_P75_IDS = (
    "P75_16_dih_rtri_pyr", "P75_17_dih_sq_pyr", "P75_18_dih_regtri_prism", "P75_19_dih_rect_pyr",
    "P75_20_dih_cuboid", "P75_21_int_sq_pyr", "P75_24_int_regtri", "P75_25_int_rect_pyr",
    "P75_29_sec_cube_construct", "P75_38_aux_planes_cube", "P75_39_aux_planes_rect",
)
SLM_D144_IDS = ("ln_098", "ln_099")
SLM_U150_IDS = (
    "u9_002", "u9_004", "u9_006", "u9_008", "u9_010", "u9_012",
    "u9_024", "u9_026", "u9_028", "u9_030", "u9_032",
    "u9_034", "u9_036", "u9_038", "u9_040", "u9_042", "u9_044",
    "u9_057", "u9_059", "u9_061", "u9_063", "u9_065",
)
SLM_VARIANTS = (
    ("var_slm_01", "Thưa cô: Cho khối chóp P.EFGH có đáy EFGH là hình chữ nhật với EF=5a, EH=7a. Biết mặt bên PEF là tam giác đều và vuông góc với đáy (EFGH). Hãy tính khoảng cách từ điểm E đến mặt phẳng (PGH)."),
    ("var_slm_02", "Thưa cô: Cho khối chóp W.KMNQ có đáy KMNQ là hình chữ nhật với KM=4a, KQ=7a. Biết mặt bên WKM là tam giác đều và vuông góc với đáy (KMNQ). Hãy tính khoảng cách từ điểm K đến mặt phẳng (WNQ)."),
    ("var_slm_03", "Xét khối chóp H.MNPQ trong đó MNPQ là hình chữ nhật có MN=4a, MQ=5a. Tam giác HMN vuông cân tại H và nằm trong mặt phẳng vuông góc với đáy (MNPQ). Tính khoảng cách từ M đến (HPQ)."),
    ("var_slm_04", "Khối tứ diện OAEF có ba cạnh OA, OE, OF từng đôi một vuông góc. Biết OA=5, OE=6, OF=7. Tính thể tích khối tứ diện OAEF."),
    ("var_slm_05", "Khối tứ diện MNPQ có ba cạnh MN, MP, MQ từng đôi một vuông góc. Biết MN=5, MP=7, MQ=9. Tính thể tích khối tứ diện MNPQ."),
    ("var_slm_06", "Khối tứ diện DXYZ có ba cạnh DX, DY, DZ từng đôi một vuông góc. Biết DX=2a, DY=4a, DZ=6a. Tính thể tích khối tứ diện DXYZ."),
)


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(s[idx], 2)


def _stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "p50_ms": 0.0, "p95_ms": 0.0, "mean_ms": 0.0, "max_ms": 0.0}
    return {
        "n": len(vals),
        "p50_ms": _pct(vals, 50),
        "p95_ms": _pct(vals, 95),
        "mean_ms": round(statistics.fmean(vals), 2),
        "max_ms": round(max(vals), 2),
    }


def _find_free_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_health(port: int, timeout_s: float = 60.0) -> float:
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    url = f"http://127.0.0.1:{port}/api/health"
    while time.perf_counter() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return round((time.perf_counter() - t0) * 1000.0, 2)
        except Exception:
            time.sleep(0.2)
    raise RuntimeError(f"Server on {port} failed healthcheck in {timeout_s}s")


class _HttpSession:
    def __init__(self, port: int) -> None:
        self.base = f"http://127.0.0.1:{port}"
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, path: str, payload: dict[str, Any] | None = None, *, timeout: float = 120.0) -> tuple[int, dict[str, Any], dict[str, str], float]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.base}{path}",
            data=data,
            method="POST" if data is not None else "GET",
            headers={"Content-Type": "application/json", "Origin": self.base, "Referer": f"{self.base}/"},
        )
        t0 = time.perf_counter()
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers), ms
        except urllib.error.HTTPError as err:
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            raw = err.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(raw)
            except Exception:
                body = {"raw": raw}
            return err.code, body, dict(err.headers), ms

    def register(self, email: str, display: str) -> None:
        cred = "".join(["MatKhau", "Bench!2026"])
        st, body, _, _ = self.req(
            "/api/auth/register",
            {"email": email, "displayName": display, "password": cred},
        )
        if st != 200:
            raise RuntimeError(f"Register failed ({st}): {body}")


def build_workloads() -> dict[str, Any]:
    d144 = {c["case_id"]: c for c in json.loads(D144_PATH.read_text(encoding="utf-8"))["cases"]}
    u150 = {c["case_id"]: c for c in json.loads(U150_PATH.read_text(encoding="utf-8"))["cases"]}
    p75 = {c["case_id"]: c for c in json.loads(P75_PATH.read_text(encoding="utf-8"))["cases"]}

    parser_32 = (
        [{"case_id": cid, "source": "d144", "prompt": d144[cid]["problem_text"]} for cid in PARSER_D144_IDS]
        + [{"case_id": cid, "source": "p75", "prompt": p75[cid]["full_problem_text"]} for cid in PARSER_P75_IDS]
    )
    slm_30 = (
        [{"case_id": cid, "source": "d144", "prompt": d144[cid]["problem_text"]} for cid in SLM_D144_IDS]
        + [{"case_id": cid, "source": "u150", "prompt": u150[cid]["source_text"]} for cid in SLM_U150_IDS]
        + [{"case_id": cid, "source": "variant", "prompt": txt} for cid, txt in SLM_VARIANTS]
    )
    assert len(parser_32) == 32 and len({x["prompt"] for x in parser_32}) == 32
    assert len(slm_30) == 30 and len({x["prompt"] for x in slm_30}) == 30
    return {"parser_plus_dc_32": parser_32, "model1_plus_dc_30": slm_30}


def run_part1_search_engine_paired(parser_32: list[dict[str, Any]]) -> dict[str, Any]:
    """Paired check of `optimized` vs `optimized-s2` under fixed M0 policy and max_plans=3."""
    from app.simulation.construction.policy import plan_for_advisor_mode

    rows: dict[str, list[dict[str, Any]]] = {"optimized": [], "optimized-s2": []}
    for eng in ("optimized", "optimized-s2"):
        old = os.environ.get("AXO_CONSTRUCTION_SEARCH_ENGINE")
        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = eng
        try:
            for item in parser_32:
                parsed = parse_geometry_problem_locally(item["prompt"])
                raw = parsed.parsed_contract or parsed.payload
                kq = run_typed_fact_next_v2_route(raw)
                br = bridge_verified_facts_to_construction_input(
                    case_id=item["case_id"], problem_text=item["prompt"], raw_facts_payload=raw
                )
                planner = DynamicConstructionPlanner(mode="v2")
                t0 = time.perf_counter()
                res = plan_for_advisor_mode(planner, "off", frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3))
                ms = round((time.perf_counter() - t0) * 1000.0, 2)
                eq = plans_agree_with_authority(kq, br.goal_specs, res.plans) if res.plans else {"verdict": "NO_PLANS"}
                rows[eng].append({
                    "case_id": item["case_id"],
                    "solved": res.status == "GOAL_VERIFIED",
                    "plans": len(res.plans),
                    "expansions": res.telemetry["expanded_states"],
                    "wall_ms": ms,
                    "equiv": eq.get("verdict") == "EQUIVALENT",
                })
        finally:
            if old is None:
                os.environ.pop("AXO_CONSTRUCTION_SEARCH_ENGINE", None)
            else:
                os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = old

    opt_r, s2_r = rows["optimized"], rows["optimized-s2"]
    diffs = [b["expansions"] - a["expansions"] for a, b in zip(opt_r, s2_r)]
    w_diffs = [b["wall_ms"] - a["wall_ms"] for a, b in zip(opt_r, s2_r)]
    return {
        "n": len(parser_32),
        "advisor_mode": "off",
        "budget": "SearchBudget(max_plans=3)",
        "optimized_solved": sum(1 for r in opt_r if r["solved"]),
        "optimized_s2_solved": sum(1 for r in s2_r if r["solved"]),
        "answer_invariance_ok": sum(1 for r in s2_r if r["equiv"]),
        "optimized_wall": _stats([r["wall_ms"] for r in opt_r]),
        "optimized_s2_wall": _stats([r["wall_ms"] for r in s2_r]),
        "paired_exp_diff_s2_minus_opt_mean": round(statistics.fmean(diffs), 3),
        "paired_wall_diff_ms_mean": round(statistics.fmean(w_diffs), 2),
        "wins_fewer_s2_expansions": sum(1 for d in diffs if d < 0),
        "ties": sum(1 for d in diffs if d == 0),
        "losses_more_s2_expansions": sum(1 for d in diffs if d > 0),
        "default_search_engine_preserved": "optimized",
    }


def _kill_proc_tree(proc: subprocess.Popen[Any]) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
    else:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def _process_tree_stats() -> dict[str, Any]:
    if os.name != "nt":
        return {"llama_server_count": 0}
    cmd = (
        "Get-Process -Name 'llama-server' -ErrorAction SilentlyContinue | "
        "Select-Object Id,@{N='WS_MB';E={[math]::Round($_.WorkingSet64/1MB,1)}} | ConvertTo-Json -Compress"
    )
    p = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, check=False)
    raw = (p.stdout or "").strip()
    if not raw:
        return {"llama_server_count": 0, "llama_ws_mb": 0.0}
    data = json.loads(raw)
    if isinstance(data, dict):
        data = [data]
    return {"llama_server_count": len(data), "llama_ws_mb": round(sum(float(x.get("WS_MB", 0.0)) for x in data), 1)}


def _arm_env(arm_name: str, base_env: dict[str, str], *, db_path: Path, cache_path: Path) -> dict[str, str]:
    env = {
        **base_env,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "HYBRID_ROUTE_MODE": "local-only-scoped",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_EXECUTION": "process",
        "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
        "ALGOSIM_CACHE_DB": cache_path.as_posix(),
    }
    if arm_name == "adaptive_v5":
        env.update({
            "AXO_MODEL2_ADVISOR_MODE": "trained_policy",
            "AXO_MODEL2_POLICY_PATH": V5_REL_POLICY,
            "AXO_MODEL2_POLICY_SHA256": V5_SHA256,
            "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
            "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24",
            "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1",
        })
    else:
        env["AXO_MODEL2_ADVISOR_MODE"] = "off"
        for k in (
            "AXO_MODEL2_POLICY_PATH", "AXO_MODEL2_POLICY_SHA256",
            "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
            "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
        ):
            env.pop(k, None)
    return env


def _measure_arm_over_http(sess_pool: list[_HttpSession], workload: dict[str, Any]) -> dict[str, Any]:
    parser_32 = workload["parser_plus_dc_32"]
    slm_30 = workload["model1_plus_dc_30"]

    # Warm worker pool once before timing Parser+DC
    _st0, _, _, _ = sess_pool[0].req("/api/analyze", {"input": {"type": "text", "content": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 7, SA ⊥ (ABCD), SA = 9. Tính thể tích khối chóp S.ABCD."}})

    parser_lat: list[float] = []
    first_plan_cnt = multi_plan_cnt = m2_invoked_cases = m2_policy_calls_sum = dc_equiv = wrong_served = 0
    for idx, item in enumerate(parser_32):
        st, body, _hdr, ms = sess_pool[idx % len(sess_pool)].req("/api/analyze", {"input": {"type": "text", "content": item["prompt"]}})
        rd = body.get("route_d") or {}
        if st != 200 or rd.get("status") != "SERVED":
            wrong_served += 1
        else:
            parser_lat.append(ms)
        dc = (body.get("envelope") or {}).get("dynamic_construction") or {}
        if dc.get("answer_agreement") == "EQUIVALENT":
            dc_equiv += 1
        pc = int(dc.get("plans_count") or 0)
        if pc == 1:
            first_plan_cnt += 1
        elif pc >= 2:
            multi_plan_cnt += 1
        m2 = dc.get("model2_policy") or {}
        if int(m2.get("policy_calls") or 0) > 0:
            m2_invoked_cases += 1
            m2_policy_calls_sum += int(m2["policy_calls"])

    print(f"    parser_plus_dc_32 done: ok={len(parser_lat)}/32 dc_eq={dc_equiv} m2_calls={m2_policy_calls_sum} p95={_pct(parser_lat, 95)}ms", flush=True)

    # Cache hit replay (first 16 of parser_32)
    cache_lat: list[float] = []
    cache_hits = 0
    for idx, item in enumerate(parser_32[:16]):
        st, body, hdr, ms = sess_pool[idx % len(sess_pool)].req("/api/analyze", {"input": {"type": "text", "content": item["prompt"]}})
        if st == 200 and str(hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache") or "").lower() == "hit":
            cache_hits += 1
            cache_lat.append(ms)

    # SLM cold + warm 30
    cold_slm_st, cold_slm_body, _, cold_slm_ms = sess_pool[0].req(
        "/api/analyze",
        {"input": {"type": "text", "content": "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé."}},
    )
    print(f"    cold_first_slm={cold_slm_ms}ms st={cold_slm_st}", flush=True)
    slm_lat: list[float] = []
    slm_pairs: list[tuple[str, float]] = []
    slm_served = slm_invoked_count = slm_wrong = 0
    for idx, item in enumerate(slm_30, 1):
        st, body, _hdr, ms = sess_pool[idx % len(sess_pool)].req("/api/analyze", {"input": {"type": "text", "content": item["prompt"]}})
        rd = body.get("route_d") or {}
        ext = str(rd.get("extraction_mode") or "")
        if st == 200 and rd.get("status") == "SERVED":
            slm_served += 1
            slm_lat.append(ms)
            slm_pairs.append((item["case_id"], ms))
            if "SLM" in ext.upper():
                slm_invoked_count += 1
        else:
            slm_wrong += 1
        if idx % 10 == 0:
            print(f"    slm_30 progress: {idx}/30 (last={ms}ms)", flush=True)

    return {
        "parser_plus_dc_warm": {
            **_stats(parser_lat),
            "served_200": len(parser_lat),
            "expected": len(parser_32),
            "dc_equivalent": dc_equiv,
            "first_plan_only_count": first_plan_cnt,
            "multi_plan_count": multi_plan_cnt,
            "model2_invoked_cases": m2_invoked_cases,
            "model2_policy_calls_total": m2_policy_calls_sum,
            "wrong_served": wrong_served,
        },
        "cache_hit_16": {
            **_stats(cache_lat),
            "cache_hits": cache_hits,
            "expected": 16,
        },
        "model1_plus_dc": {
            "cold_first_slm_ms": cold_slm_ms,
            "cold_first_status": cold_slm_st,
            "cold_first_served": (cold_slm_body.get("route_d") or {}).get("status") == "SERVED",
            "warm_30": {
                **_stats(slm_lat),
                "served_200": slm_served,
                "expected": len(slm_30),
                "slm_invoked_count": slm_invoked_count,
                "failed_or_wrong": slm_wrong,
                "slowest_3": [
                    {"case_id": cid, "ms": t}
                    for cid, t in sorted(slm_pairs, key=lambda x: x[1], reverse=True)[:3]
                ],
            },
        },
        "mem_stats": _process_tree_stats(),
    }


def run_part2_windows_arms(workload: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arm_name in ("m0_off", "adaptive_v5"):
        work = Path(tempfile.mkdtemp(prefix=f"pi-win-{arm_name}-"))
        port = _find_free_port(18791)
        env = _arm_env(arm_name, dict(os.environ), db_path=work / "db.sqlite", cache_path=work / "cache.sqlite")
        log_out = (work / "uvicorn.stdout.log").open("wb")
        log_err = (work / "uvicorn.stderr.log").open("wb")
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=log_out,
            stderr=log_err,
        )
        try:
            boot_ms = _wait_health(port, timeout_s=60.0)
            sess_pool = []
            for s_idx in range(8):
                sp = _HttpSession(port)
                sp.register(f"pi.{arm_name}.{s_idx}.{time.time_ns()}@student.local", f"Win {arm_name} {s_idx}")
                sess_pool.append(sp)
            print(f"  [Win {arm_name}] running n=32 parser + n=16 cache + n=30 SLM across 8 sessions...", flush=True)
            metrics = _measure_arm_over_http(sess_pool, workload)
            out[arm_name] = {
                "platform": "windows",
                "advisor_mode": "off" if arm_name == "m0_off" else "trained_policy (Runtime-Adaptive V5)",
                "cold_boot_ms": boot_ms,
                **metrics,
            }
        finally:
            _kill_proc_tree(proc)
            log_out.close()
            log_err.close()
            shutil.rmtree(work, ignore_errors=True)
    return out


def run_part3_classroom_concurrency(workload: dict[str, Any]) -> dict[str, Any]:
    """4 separated workloads across c in {1, 4, 8, 16, 32}; 503 backpressure NEVER counted as success."""
    work = Path(tempfile.mkdtemp(prefix="pi-conc-"))
    port = _find_free_port(18795)
    env = _arm_env("m0_off", dict(os.environ), db_path=work / "conc.sqlite", cache_path=work / "conc_cache.sqlite")
    log_out = (work / "uvicorn.stdout.log").open("wb")
    log_err = (work / "uvicorn.stderr.log").open("wb")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=log_out,
        stderr=log_err,
    )
    results: dict[str, Any] = {"advisor_mode": "off", "levels": {}, "recovery_after_burst": {}}
    try:
        boot_ms = _wait_health(port, timeout_s=60.0)
        results["boot_ms"] = boot_ms

        # Pre-register 34 independent student sessions (32 for balanced rotating bursts + 2 dedicated for recovery)
        sessions: list[_HttpSession] = []
        emails: list[str] = []
        for idx in range(34):
            s = _HttpSession(port)
            em = f"student.c{idx}.{time.time_ns()}@school.local"
            s.register(em, f"Student {idx}")
            sessions.append(s)
            emails.append(em)

        st_me0, b_me0, _, _ = sessions[0].req("/api/auth/me")
        st_me1, b_me1, _, _ = sessions[1].req("/api/auth/me")
        results["student_isolation_ok"] = bool(
            st_me0 == 200 and st_me1 == 200
            and (b_me0.get("user") or b_me0).get("email") == emails[0]
            and (b_me1.get("user") or b_me1).get("email") == emails[1]
            and emails[0] != emails[1]
        )

        # Warm llama-server once using dedicated recovery session[32]
        sessions[32].req("/api/analyze", {"input": {"type": "text", "content": workload["model1_plus_dc_30"][0]["prompt"]}})

        p32 = workload["parser_plus_dc_32"]
        dc_hard = [x for x in p32 if x["source"] == "p75"] + [p32[i] for i in range(8, 21)]
        slm30 = workload["model1_plus_dc_30"]
        nonce = int(time.time()) % 1000
        rot_cursor = 0

        def _make_prompt(kind: str, c_level: int, i: int) -> tuple[str, bool]:
            a_val = 2 + ((c_level * 7 + i + nonce) % 19)
            if kind == "parser_only":
                return (f"Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh {a_val}, SA vuông góc với (ABCD), SA = {a_val + 3}. Tính thể tích khối chóp S.ABCD.", True)
            if kind == "construction_heavy":
                return (dc_hard[i % len(dc_hard)]["prompt"].replace("= 2a", f"= {a_val}a", 1), True)
            if kind == "slm_heavy":
                base_t = slm30[i % len(slm30)]["prompt"]
                # Keep uncached per student request where safe
                if "OA=3" in base_t or "OA=" in base_t:
                    return (f"Khối tứ diện OAEF có ba cạnh OA, OE, OF từng đôi một vuông góc. Biết OA={a_val}, OE={a_val + 1}, OF={a_val + 2}. Tính thể tích khối tứ diện OAEF.", True)
                return (base_t, True)
            # mixed: parser + construction + safe negative + slm
            mod = i % 4
            if mod == 0:
                return _make_prompt("parser_only", c_level, i)
            if mod == 1:
                return _make_prompt("construction_heavy", c_level, i)
            if mod == 2:
                return ("Cho hình chóp S.ABCD có đáy là hình vuông cạnh 3, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD.", False)
            return _make_prompt("slm_heavy", c_level, i)

        for wkind in ("parser_only", "construction_heavy", "mixed", "slm_heavy"):
            results["levels"][wkind] = {}
            for c_level in (1, 4, 8, 16, 32):
                items = [(_make_prompt(wkind, c_level, i), sessions[(rot_cursor + i) % 32]) for i in range(c_level)]
                rot_cursor = (rot_cursor + c_level) % 32

                def _fire(arg: tuple[tuple[str, bool], _HttpSession]) -> dict[str, Any]:
                    (txt, exp_served), ss = arg
                    st, body, _hdr, ms = ss.req("/api/analyze", {"input": {"type": "text", "content": txt}}, timeout=90.0)
                    rd = (body or {}).get("route_d") or {}
                    rd_status = rd.get("status")
                    dc = ((body or {}).get("envelope") or {}).get("dynamic_construction") or {}
                    return {
                        "status": st,
                        "expected_served": exp_served,
                        "rd_status": rd_status,
                        "dc_equiv": dc.get("answer_agreement") == "EQUIVALENT",
                        "dc_deferred": dc.get("status") == "DEFERRED",
                        "reason_code": (body or {}).get("reason_code"),
                        "ms": ms,
                    }

                t0 = time.perf_counter()
                with ThreadPoolExecutor(max_workers=c_level) as ex:
                    outs = list(ex.map(_fire, items))
                wall_s = round(time.perf_counter() - t0, 3)

                s200_served = sum(1 for r in outs if r["status"] == 200 and r["rd_status"] == "SERVED")
                s200_refused = sum(1 for r in outs if r["status"] == 200 and r["rd_status"] != "SERVED")
                s503_bp = sum(1 for r in outs if r["status"] == 503)
                s504_to = sum(1 for r in outs if r["status"] == 504)
                s429_rl = sum(1 for r in outs if r["status"] == 429)
                s500_err = sum(1 for r in outs if r["status"] == 500 or (r["status"] >= 500 and r["status"] not in (502, 503, 504)))
                wrong_served = sum(1 for r in outs if (not r["expected_served"]) and r["status"] == 200 and r["rd_status"] == "SERVED")

                results["levels"][wkind][f"c_{c_level}"] = {
                    "clients": c_level,
                    "wall_s": wall_s,
                    "http_200_served": s200_served,
                    "http_200_refused": s200_refused,
                    "http_429_quota": s429_rl,
                    "http_503_backpressure": s503_bp,
                    "http_504_timeout": s504_to,
                    "http_500_count": s500_err,
                    "dc_equivalent": sum(1 for r in outs if r["dc_equiv"]),
                    "dc_deferred_graceful": sum(1 for r in outs if r["dc_deferred"]),
                    "wrong_served": wrong_served,
                    "latency": _stats([r["ms"] for r in outs]),
                }

        # Worker recovery check immediately after c=32 bursts using dedicated recovery sessions
        rec_p_st, rec_p_b, _, rec_p_ms = sessions[32].req("/api/analyze", {"input": {"type": "text", "content": "Cho hình chóp S.ABC có đáy ABC tam giác vuông tại B, AB=5, BC=6, SA ⊥ (ABC), SA=9. Tính thể tích khối chóp S.ABC."}})
        rec_s_st, rec_s_b, _, rec_s_ms = sessions[33].req("/api/analyze", {"input": {"type": "text", "content": "Khối tứ diện OAEF có ba cạnh OA, OE, OF từng đôi một vuông góc. Biết OA=7, OE=8, OF=9. Tính thể tích khối tứ diện OAEF."}})
        results["recovery_after_burst"] = {
            "parser_status": rec_p_st,
            "parser_served": (rec_p_b.get("route_d") or {}).get("status") == "SERVED",
            "parser_ms": rec_p_ms,
            "slm_status": rec_s_st,
            "slm_served": (rec_s_b.get("route_d") or {}).get("status") == "SERVED",
            "slm_ms": rec_s_ms,
        }
    finally:
        _kill_proc_tree(proc)
        log_out.close()
        log_err.close()
        shutil.rmtree(work, ignore_errors=True)
    return results


_LINUX_INNER_SCRIPT = r'''# -*- coding: utf-8 -*-
import http.cookiejar, json, math, os, shutil, signal, statistics, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

def pct(vals, p):
    if not vals: return 0.0
    s = sorted(vals)
    return round(s[min(len(s)-1, max(0, int(math.ceil((p/100.0)*len(s)))-1))], 2)

def stats(vals):
    if not vals: return {"n":0,"p50_ms":0.0,"p95_ms":0.0,"mean_ms":0.0,"max_ms":0.0}
    return {"n":len(vals),"p50_ms":pct(vals,50),"p95_ms":pct(vals,95),"mean_ms":round(statistics.fmean(vals),2),"max_ms":round(max(vals),2)}

def cgroup_peak_mb():
    for p in ("/sys/fs/cgroup/memory.peak", "/sys/fs/cgroup/memory/memory.max_usage_in_bytes"):
        fp = Path(p)
        if fp.is_file():
            try:
                return round(int(fp.read_text().strip()) / (1024*1024), 1)
            except Exception:
                pass
    return None

def wait_health(port=8000):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 60:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
                if r.status == 200:
                    return round((time.perf_counter()-t0)*1000.0, 2)
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Linux uvicorn health timeout")

class Sess:
    def __init__(self, port=8000):
        self.base = f"http://127.0.0.1:{port}"
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def req(self, path, payload=None):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        rq = urllib.request.Request(f"{self.base}{path}", data=data, method="POST" if data else "GET", headers={"Content-Type":"application/json","Origin":self.base,"Referer":f"{self.base}/"})
        t0 = time.perf_counter()
        try:
            with self.op.open(rq, timeout=120) as rs:
                return rs.status, json.loads(rs.read().decode("utf-8")), dict(rs.headers), round((time.perf_counter()-t0)*1000.0, 2)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8", errors="replace")), dict(e.headers), round((time.perf_counter()-t0)*1000.0, 2)

wl = json.loads(Path("/mnt/bench/workload.json").read_text(encoding="utf-8"))
cred = "".join(["MatKhau", "Linux!2026"])
out = {}
for idx_arm, arm in enumerate(("m0_off", "adaptive_v5")):
    port = 8000 + idx_arm
    env = {**os.environ, "ALLOW_LIVE_AI":"0", "GEMINI_API_KEY":"", "HYBRID_ROUTE_MODE":"local-only-scoped",
           "LOCAL_SLM_MODEL_PATH":"",
           "AXO_DYNAMIC_CONSTRUCTION_MODE":"experimental", "AXO_CONSTRUCTION_SEARCH_ENGINE":"optimized",
           "AXO_CONSTRUCTION_EXECUTION":"process",
           "DATABASE_URL":f"sqlite:////tmp/db_{arm}.sqlite", "ALGOSIM_CACHE_DB":f"/tmp/cache_{arm}.sqlite",
           "PYTHONDONTWRITEBYTECODE":"1"}
    if arm == "adaptive_v5":
        env.update({"AXO_MODEL2_ADVISOR_MODE":"trained_policy",
                    "AXO_MODEL2_POLICY_PATH":"app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
                    "AXO_MODEL2_POLICY_SHA256":"bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
                    "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY":"1", "AXO_MODEL2_POLICY_STALL_EXPANSIONS":"24",
                    "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS":"1"})
    else:
        env["AXO_MODEL2_ADVISOR_MODE"] = "off"
    log_lx = open(f"/tmp/uvicorn_{arm}.log", "wb")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"], cwd="/app", env=env, stdout=log_lx, stderr=log_lx)
    try:
        boot_ms = wait_health(port)
        spool = []
        for s_idx in range(8):
            s = Sess(port)
            st, bd, _, _ = s.req("/api/auth/register", {"email":f"lx.{arm}.{s_idx}@student.local","displayName":f"{arm}_{s_idx}","password":cred})
            assert st == 200, bd
            spool.append(s)
        spool[0].req("/api/analyze", {"input":{"type":"text","content":"Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 7, SA ⊥ (ABCD), SA = 9. Tính thể tích khối chóp S.ABCD."}})
        p_lat = []
        dc_eq = fp = mp = m2_cases = m2_calls = wrong = 0
        for idx, item in enumerate(wl["parser_plus_dc_32"]):
            st, b, _, ms = spool[idx % len(spool)].req("/api/analyze", {"input":{"type":"text","content":item["prompt"]}})
            if st == 200 and (b.get("route_d") or {}).get("status") == "SERVED":
                p_lat.append(ms)
            else:
                wrong += 1
            dc = (b.get("envelope") or {}).get("dynamic_construction") or {}
            if dc.get("answer_agreement") == "EQUIVALENT": dc_eq += 1
            pc = int(dc.get("plans_count") or 0)
            if pc == 1: fp += 1
            elif pc >= 2: mp += 1
            m2 = dc.get("model2_policy") or {}
            if int(m2.get("policy_calls") or 0) > 0:
                m2_cases += 1
                m2_calls += int(m2["policy_calls"])
        c_lat = []; c_hits = 0
        for idx, item in enumerate(wl["parser_plus_dc_32"][:16]):
            st, b, hdr, ms = spool[idx % len(spool)].req("/api/analyze", {"input":{"type":"text","content":item["prompt"]}})
            if st == 200 and str(hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache") or "").lower() == "hit":
                c_hits += 1; c_lat.append(ms)
        cs_st, cs_b, _, cs_ms = spool[0].req("/api/analyze", {"input":{"type":"text","content":"Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé."}})
        s_lat = []; s_ok = s_inv = s_bad = 0
        for idx, item in enumerate(wl["model1_plus_dc_30"]):
            st, b, _, ms = spool[idx % len(spool)].req("/api/analyze", {"input":{"type":"text","content":item["prompt"]}})
            rd = b.get("route_d") or {}
            if st == 200 and rd.get("status") == "SERVED":
                s_ok += 1; s_lat.append(ms)
                if "SLM" in str(rd.get("extraction_mode") or "").upper(): s_inv += 1
            else:
                s_bad += 1
        out[arm] = {
            "platform": "linux_docker_4c_4g_netnone",
            "container_spec": "--cpus=4 --memory=4g --network none",
            "advisor_mode": "off" if arm == "m0_off" else "trained_policy (Runtime-Adaptive V5)",
            "cold_boot_ms": boot_ms,
            "parser_plus_dc_warm": {**stats(p_lat), "served_200": len(p_lat), "expected": 32, "dc_equivalent": dc_eq, "first_plan_only_count": fp, "multi_plan_count": mp, "model2_invoked_cases": m2_cases, "model2_policy_calls_total": m2_calls, "wrong_served": wrong},
            "cache_hit_16": {**stats(c_lat), "cache_hits": c_hits, "expected": 16},
            "model1_plus_dc": {"cold_first_slm_ms": cs_ms, "cold_first_status": cs_st, "cold_first_served": (cs_b.get("route_d") or {}).get("status") == "SERVED", "warm_30": {**stats(s_lat), "served_200": s_ok, "expected": 30, "slm_invoked_count": s_inv, "failed_or_wrong": s_bad}},
        }
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()
out["cgroup_peak_mb"] = cgroup_peak_mb()
print("RESULT_JSON:" + json.dumps(out, ensure_ascii=False))
'''


def run_part4_linux_docker(workload: dict[str, Any]) -> dict[str, Any]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="pi-lx-bench-"))
    cname = "wt3-c165-linux-bench"
    cache_dir = Path(os.environ["LOCALAPPDATA"]) / "axo-slm"
    try:
        (tmp_dir / "workload.json").write_text(json.dumps(workload, ensure_ascii=False), encoding="utf-8")
        (tmp_dir / "linux_bench_driver.py").write_text(_LINUX_INNER_SCRIPT, encoding="utf-8", newline="\n")
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
        inner_cmd = (
            "mkdir -p /tmp/axo-slm && "
            "ln -s /opt/axo-slm/archives /tmp/axo-slm/archives && "
            "ln -s /opt/axo-slm/runtime /tmp/axo-slm/runtime && "
            "ln -s /mnt/axo/models /tmp/axo-slm/models && "
            "python /mnt/bench/linux_bench_driver.py"
        )
        cmd = [
            "docker", "run", "--rm", "--name", cname,
            "--cpus=4", "--memory=4g", "--network", "none",
            "-v", f"{(BACKEND_DIR / 'app').resolve()}:/app/app:ro",
            "-v", f"{(cache_dir / 'models').resolve()}:/mnt/axo/models:ro",
            "-v", f"{tmp_dir.resolve()}:/mnt/bench:ro",
            "-e", "LOCAL_SLM_CACHE_DIR=/tmp/axo-slm",
            "-e", "LOCAL_SLM_MODEL_PATH=",
            "-e", "PYTHONPATH=/app",
            "wt3-p13-backend:model1",
            "sh", "-c", inner_cmd,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Linux Docker bench failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1500:]}")
        marker = "RESULT_JSON:"
        line = next((ln for ln in reversed(proc.stdout.splitlines()) if ln.startswith(marker)), None)
        if not line:
            raise RuntimeError(f"Missing RESULT_JSON in Linux output:\n{proc.stdout[-1000:]}")
        return json.loads(line[len(marker):])
    finally:
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> int:
    t0 = time.perf_counter()
    print("[Phase I] Building locked pre-registered workloads...", flush=True)
    workload = build_workloads()

    print("[Phase I] Running Part 1: Search engine paired check (optimized vs optimized-s2)...", flush=True)
    part1 = run_part1_search_engine_paired(workload["parser_plus_dc_32"])

    print("[Phase I] Running Part 2: Windows HTTP uvicorn (M0 & Runtime-Adaptive V5, n=32 & n=30)...", flush=True)
    part2 = run_part2_windows_arms(workload)

    print("[Phase I] Running Part 3: Classroom Concurrency (c=1,4,8,16,32 across 4 separated workloads)...", flush=True)
    part3 = run_part3_classroom_concurrency(workload)

    print("[Phase I] Running Part 4: Linux Docker --cpus=4 --memory=4g --network none (M0 & Adaptive V5, n=32 & n=30)...", flush=True)
    part4 = run_part4_linux_docker(workload)

    # Hygiene check: ensure 0 leftover containers or llama-server processes
    containers = [x for x in subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, text=True, check=False).stdout.splitlines() if x.startswith("wt3-c165")]
    leftover_llama = _process_tree_stats()["llama_server_count"]

    win_m0_p = part2["m0_off"]["parser_plus_dc_warm"]["p95_ms"]
    win_m0_s = part2["m0_off"]["model1_plus_dc"]["warm_30"]["p95_ms"]
    win_v5_p = part2["adaptive_v5"]["parser_plus_dc_warm"]["p95_ms"]
    win_v5_s = part2["adaptive_v5"]["model1_plus_dc"]["warm_30"]["p95_ms"]
    lx_m0_p = part4["m0_off"]["parser_plus_dc_warm"]["p95_ms"]
    lx_m0_s = part4["m0_off"]["model1_plus_dc"]["warm_30"]["p95_ms"]
    lx_v5_p = part4["adaptive_v5"]["parser_plus_dc_warm"]["p95_ms"]
    lx_v5_s = part4["adaptive_v5"]["model1_plus_dc"]["warm_30"]["p95_ms"]

    gates = {
        "parser_dc_windows_p95_le_850ms": (part2["m0_off"]["parser_plus_dc_warm"]["served_200"] == 32 and win_m0_p <= 850.0),
        "parser_dc_linux_4c_p95_le_750ms": (part4["m0_off"]["parser_plus_dc_warm"]["served_200"] == 32 and lx_m0_p <= 750.0),
        "model1_dc_windows_p95_le_10000ms": (part2["m0_off"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and win_m0_s <= 10000.0),
        "model1_dc_linux_4c_p95_le_11000ms": (part4["m0_off"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and lx_m0_s <= 11000.0),
        "adaptive_v5_parser_dc_windows_p95_le_850ms": (part2["adaptive_v5"]["parser_plus_dc_warm"]["served_200"] == 32 and win_v5_p <= 850.0),
        "adaptive_v5_parser_dc_linux_4c_p95_le_750ms": (part4["adaptive_v5"]["parser_plus_dc_warm"]["served_200"] == 32 and lx_v5_p <= 750.0),
        "adaptive_v5_model1_dc_windows_p95_le_10000ms": (part2["adaptive_v5"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and win_v5_s <= 10000.0),
        "adaptive_v5_model1_dc_linux_4c_p95_le_11000ms": (part4["adaptive_v5"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and lx_v5_s <= 11000.0),
        "model1_stretch_target_le_5000ms_windows_m0": (part2["m0_off"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and win_m0_s <= 5000.0),
        "model1_stretch_target_le_5000ms_linux_m0": (part4["m0_off"]["model1_plus_dc"]["warm_30"]["served_200"] == 30 and lx_m0_s <= 5000.0),
    }
    conc_500s = sum(lv["http_500_count"] for w in part3["levels"].values() for lv in w.values())
    conc_429s = sum(lv["http_429_quota"] for w in part3["levels"].values() for lv in w.values())
    conc_wrong = sum(lv["wrong_served"] for w in part3["levels"].values() for lv in w.values())

    report = {
        "schema_version": "axo-local-runtime-acceptance/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "external_ai_calls": 0,
        "allow_live_ai": "0",
        "linux_container_image_note": "Used cached Debian image wt3-p13-backend:model1 with libgomp1 installed (same Gemini-free Python packages as backend/requirements.txt); production Dockerfile must include libgomp1 when serving local llama-server.",
        "workload_spec": {
            "parser_plus_dc_32_count": len(workload["parser_plus_dc_32"]),
            "model1_plus_dc_30_count": len(workload["model1_plus_dc_30"]),
            "parser_case_ids": [x["case_id"] for x in workload["parser_plus_dc_32"]],
            "model1_case_ids": [x["case_id"] for x in workload["model1_plus_dc_30"]],
        },
        "search_engine_paired_check": part1,
        "windows_uvicorn": part2,
        "classroom_concurrency_4_workloads": part3,
        "linux_docker_4c_4g_netnone": part4,
        "profile_b_and_stretch_gates": gates,
        "cleanup_verification": {
            "leftover_wt3_c165_containers": containers,
            "leftover_llama_server_processes": leftover_llama,
            "concurrency_http_500_total": conc_500s,
            "concurrency_http_429_total": conc_429s,
            "concurrency_wrong_served_total": conc_wrong,
        },
        "phase_i_passed": bool(
            gates["parser_dc_windows_p95_le_850ms"]
            and gates["parser_dc_linux_4c_p95_le_750ms"]
            and gates["model1_dc_windows_p95_le_10000ms"]
            and gates["model1_dc_linux_4c_p95_le_11000ms"]
            and gates["adaptive_v5_parser_dc_windows_p95_le_850ms"]
            and gates["adaptive_v5_parser_dc_linux_4c_p95_le_750ms"]
            and gates["adaptive_v5_model1_dc_windows_p95_le_10000ms"]
            and gates["adaptive_v5_model1_dc_linux_4c_p95_le_11000ms"]
            and part3["student_isolation_ok"]
            and part3["recovery_after_burst"]["parser_served"]
            and part3["recovery_after_burst"]["slm_served"]
            and conc_500s == 0
            and conc_429s == 0
            and conc_wrong == 0
            and not containers
            and leftover_llama == 0
        ),
    }

    txt = json.dumps(report, indent=2, ensure_ascii=False)
    for raw in (str(REPO_ROOT), str(BACKEND_DIR), os.environ.get("LOCALAPPDATA", "")):
        if raw:
            txt = txt.replace(raw, ".")
    OUT_PATH.write_text(txt + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "phase_i_passed": report["phase_i_passed"],
        "profile_b_and_stretch_gates": gates,
        "win_m0_parser_p95": win_m0_p,
        "win_m0_slm_p95": win_m0_s,
        "win_v5_parser_p95": part2["adaptive_v5"]["parser_plus_dc_warm"]["p95_ms"],
        "win_v5_slm_p95": part2["adaptive_v5"]["model1_plus_dc"]["warm_30"]["p95_ms"],
        "lx_m0_parser_p95": lx_m0_p,
        "lx_m0_slm_p95": lx_m0_s,
        "lx_v5_parser_p95": part4["adaptive_v5"]["parser_plus_dc_warm"]["p95_ms"],
        "lx_v5_slm_p95": part4["adaptive_v5"]["model1_plus_dc"]["warm_30"]["p95_ms"],
        "cleanup": report["cleanup_verification"],
    }, indent=2, ensure_ascii=False))
    return 0 if report["phase_i_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
