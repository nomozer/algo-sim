# -*- coding: utf-8 -*-
"""Measure Model 2 Product HTTP P2 (Windows) and Linux Worker L (`M0` vs `V2_k8`).

Drives real `POST /api/analyze` under `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`,
`AXO_CONSTRUCTION_EXECUTION=process`, `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`,
`AXO_CONSTRUCTION_ROUTES=off`, comparing `M0` (`off`) vs `V2_k8` (`trained_policy`).
Includes `P3T17`, `P3W07`, `P3W08`, `P3G11` (>8 expansions under V2_k8 so real
`policy_calls > 0` execute over HTTP on both Windows and Linux) plus 16 IP-3
parser-positive problems.

Zero external calls (`ALLOW_LIVE_AI=0`, `netguard` active on both Windows & Linux).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import http.cookiejar
import json
import os
import signal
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

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
RUN_DIR = resolve_script_out_dir("production-runtime-default-cutover", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
LFC_NETGUARD_DIR = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "semantic-grounding-adaptive-construction" / "tools" / "netguard"
IP3_MANIFEST_DEFAULT = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "semantic-grounding-adaptive-construction" / "inputs" / "ip3_manifest.json"

M2_SHA256 = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"
M2_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"

P3_ACTIVE_CASES: list[tuple[str, str]] = [
    ("P3T17", "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 4, AA' = 12. Tính góc giữa đường thẳng A'C và mặt phẳng (ABCD)."),
    ("P3W07", "Cho hình chóp đều S.ABC có cạnh đáy bằng 6 và chiều cao bằng 2. Tính góc giữa cạnh bên SA và mặt phẳng (ABC)."),
    ("P3W08", "Cho hình lập phương PQRS.P'Q'R'S' có cạnh bằng 2. Tính góc giữa đường thẳng PR' và mặt phẳng (PQRS)."),
    ("P3G11", "Cho tứ diện đều ABCD có cạnh bằng 2. Tính thể tích khối tứ diện ABCD và khoảng cách từ D đến mặt phẳng (ABC)."),
]

# Diverse IP-3 parser-positive cases (cover pyramid, prism, cube, distance, angle, volume)
IP3_CASE_IDS = [
    "IP3T01", "IP3T03", "IP3T05", "IP3T07",
    "IP3S01", "IP3S02", "IP3S03", "IP3S05",
    "IP3C01", "IP3C02", "IP3P01", "IP3P02",
    "IP3D01", "IP3D02", "IP3A01", "IP3A02",
]


def _pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return round(s[f] + (s[c] - s[f]) * (k - f), 3)


def _summ(xs: list[float]) -> dict[str, Any]:
    return {
        "n": len(xs),
        "p50": _pct(xs, 50),
        "p95": _pct(xs, 95),
        "max": round(max(xs), 3) if xs else None,
        "mean": round(statistics.fmean(xs), 3) if xs else None,
    }


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _load_cases(manifest_path: Path) -> list[dict[str, str]]:
    cases: list[dict[str, str]] = [{"case_id": cid, "problem_text": txt} for cid, txt in P3_ACTIVE_CASES]
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_id = {c["case_id"]: c for c in m["valid_cases"]}
    picked = 0
    for cid in IP3_CASE_IDS:
        if cid in by_id:
            cases.append({"case_id": cid, "problem_text": by_id[cid]["original_input"]})
            picked += 1
    if picked < 16:
        seen = {c["case_id"] for c in cases}
        for c in m["valid_cases"]:
            if c["case_id"] not in seen and len(cases) < 20:
                cases.append({"case_id": c["case_id"], "problem_text": c["original_input"]})
                seen.add(c["case_id"])
    return cases


class _Client:
    def __init__(self, base: str) -> None:
        self.base = base
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, path: str, payload: dict[str, Any] | None = None, timeout: float = 120.0) -> tuple[int, dict[str, Any], dict[str, str], float]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.base}{path}",
            data=data,
            method="POST" if data is not None else "GET",
            headers={"Content-Type": "application/json", "Origin": self.base, "Referer": f"{self.base}/"},
        )
        t0 = time.perf_counter()
        try:
            with self.op.open(req, timeout=timeout) as r:
                raw, st, hdr = r.read(), r.status, dict(r.headers)
        except urllib.error.HTTPError as e:
            raw, st, hdr = e.read(), e.code, dict(e.headers)
        ms = round((time.perf_counter() - t0) * 1000.0, 3)
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {"raw": raw.decode("utf-8", errors="replace")}
        return st, body, hdr, ms


def _arm_env(arm_name: str, db_path: Path, cache_path: Path, netlog_path: Path, netguard_dir: Path) -> dict[str, str]:
    base_pp = f"{netguard_dir}{os.pathsep}{BACKEND_DIR if (BACKEND_DIR / 'app').exists() else Path('/app')}"
    env = {
        **os.environ,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_CONSTRUCTION_EXECUTION": "process",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_ROUTES": "off",
        "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
        "ALGOSIM_CACHE_DB": cache_path.as_posix(),
        "AXO_NETGUARD_LOG": netlog_path.as_posix(),
        "ALGOSIM_NETGUARD_LOG": netlog_path.as_posix(),
        "PYTHONPATH": base_pp,
        "ADMIN_USERNAME": "admin",
        "ADMIN_EMAIL": "p2-admin@example.invalid",
        "ADMIN_PASSWORD": "P2-Accept-Password-2026!",
    }
    if arm_name == "M0":
        env["AXO_MODEL2_ADVISOR_MODE"] = "off"
        for k in (
            "AXO_MODEL2_POLICY_PATH", "AXO_MODEL2_POLICY_SHA256", "AXO_MODEL2_POLICY_BETA",
            "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
            "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS", "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
            "AXO_MODEL2_POLICY_RESTART",
        ):
            env.pop(k, None)
    else:
        env.update({
            "AXO_MODEL2_ADVISOR_MODE": "trained_policy",
            "AXO_MODEL2_POLICY_PATH": M2_PATH,
            "AXO_MODEL2_POLICY_SHA256": M2_SHA256,
            "AXO_MODEL2_POLICY_BETA": "0.5",
            "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
            "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24",
            "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "8",
            "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1",
            "AXO_MODEL2_POLICY_RESTART": "1",
        })
    return env


def _clear_cache(db_path: Path, cache_path: Path) -> None:
    for p in (db_path, cache_path):
        if p.exists():
            with sqlite3.connect(str(p)) as con:
                tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "simulation_cache" in tables:
                    con.execute("DELETE FROM simulation_cache")
                    con.commit()


def _measure_arm(arm_name: str, cases: list[dict[str, str]], netguard_dir: Path, cwd_dir: Path, reps: int = 2) -> dict[str, Any]:
    work = Path(tempfile.mkdtemp(prefix=f"m2-{arm_name}-"))
    db_path = work / "db.sqlite"
    cache_path = work / "cache.sqlite"
    netlog = work / "netguard.jsonl"
    log_path = work / "uvicorn.log"
    port = _find_free_port()
    base = f"http://127.0.0.1:{port}"
    env = _arm_env(arm_name, db_path, cache_path, netlog, netguard_dir)

    subprocess.run(
        [sys.executable, "scripts/manage_admin.py", "--database-url", env["DATABASE_URL"], "--apply", "--create-if-missing", "--no-dotenv", "--json"],
        cwd=str(cwd_dir),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=str(cwd_dir),
            env=env,
            stdout=logf,
            stderr=subprocess.STDOUT,
        )
    try:
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 90.0:
            try:
                with urllib.request.urlopen(f"{base}/api/health", timeout=3) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.25)
        else:
            raise RuntimeError(f"{arm_name} failed to boot:\n{log_path.read_text(encoding='utf-8', errors='replace')[-1500:]}")

        client = _Client(base)
        st, body, _, _ = client.call("/api/auth/login", {"identifier": "admin", "password": env["ADMIN_PASSWORD"]})
        if st != 200:
            raise RuntimeError(f"Admin login failed ({st}): {body}")

        # Warm worker pool once (untimed)
        client.call("/api/analyze", {"input": {"type": "text", "content": cases[0]["problem_text"]}})

        rows: list[dict[str, Any]] = []
        for rep in range(1, reps + 1):
            _clear_cache(db_path, cache_path)
            for c in cases:
                st, b, hdr, http_ms = client.call("/api/analyze", {"input": {"type": "text", "content": c["problem_text"]}})
                rd = b.get("route_d") or {}
                env_ = b.get("envelope") or {}
                dc = env_.get("dynamic_construction") if isinstance(env_.get("dynamic_construction"), dict) else {}
                alt = env_.get("alternative_plans") or []
                m2 = dc.get("model2_policy") if isinstance(dc.get("model2_policy"), dict) else {}
                cache_hdr = hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache")
                attached = bool(alt) and not dc.get("status")
                rows.append({
                    "rep": rep,
                    "case_id": c["case_id"],
                    "http_status": st,
                    "cache": cache_hdr,
                    "served": st == 200 and rd.get("status") == "SERVED",
                    "answers": rd.get("answers"),
                    "attached": attached,
                    "plans_count": dc.get("plans_count"),
                    "agreement": dc.get("answer_agreement"),
                    "dyn_work_ms": dc.get("work_ms"),
                    "dyn_elapsed_ms": dc.get("elapsed_ms"),
                    "http_ms": http_ms,
                    "model2_loaded": m2.get("loaded"),
                    "model2_calls": int(m2.get("policy_calls") or 0),
                    "model2_load_failure": m2.get("load_failure"),
                    "m0_restart": bool(m2.get("m0_restart")),
                })
        net_blocks = len([l for l in netlog.read_text(encoding="utf-8").splitlines() if l.strip()]) if netlog.exists() else 0
        return {
            "arm": arm_name,
            "requests": len(rows),
            "served_ok": sum(1 for r in rows if r["served"]),
            "attached_ok": sum(1 for r in rows if r["attached"]),
            "equivalent_ok": sum(1 for r in rows if r["agreement"] == "EQUIVALENT"),
            "model2_loaded_count": sum(1 for r in rows if r["model2_loaded"] is True),
            "model2_calls_total": sum(r["model2_calls"] for r in rows),
            "searches_with_policy_calls": sum(1 for r in rows if r["model2_calls"] > 0),
            "m0_restarts": sum(1 for r in rows if r["m0_restart"]),
            "load_failures": sorted({r["model2_load_failure"] for r in rows if r["model2_load_failure"]}),
            "http_ms": _summ([r["http_ms"] for r in rows]),
            "dyn_elapsed_ms": _summ([r["dyn_elapsed_ms"] for r in rows if isinstance(r["dyn_elapsed_ms"], (int, float))]),
            "dyn_work_ms": _summ([r["dyn_work_ms"] for r in rows if isinstance(r["dyn_work_ms"], (int, float))]),
            "netguard_entries": net_blocks,
            "rows": rows,
        }
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
        else:
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def _compare(arms: dict[str, Any]) -> dict[str, Any]:
    m0 = arms["M0"]
    v2 = arms["V2_k8"]
    m0_ans = {(r["rep"], r["case_id"]): r["answers"] for r in m0["rows"]}
    v2_ans = {(r["rep"], r["case_id"]): r["answers"] for r in v2["rows"]}
    mismatches = [k for k in m0_ans if m0_ans[k] != v2_ans.get(k)]
    return {
        "answer_mismatch_count": len(mismatches),
        "answer_mismatch_keys": mismatches,
        "http_p50_ratio_v2_over_m0": round(v2["http_ms"]["p50"] / m0["http_ms"]["p50"], 4) if m0["http_ms"]["p50"] else None,
        "http_p95_ratio_v2_over_m0": round(v2["http_ms"]["p95"] / m0["http_ms"]["p95"], 4) if m0["http_ms"]["p95"] else None,
        "dyn_elapsed_p50_ratio": round(v2["dyn_elapsed_ms"]["p50"] / m0["dyn_elapsed_ms"]["p50"], 4) if m0["dyn_elapsed_ms"]["p50"] else None,
        "dyn_elapsed_p95_ratio": round(v2["dyn_elapsed_ms"]["p95"] / m0["dyn_elapsed_ms"]["p95"], 4) if m0["dyn_elapsed_ms"]["p95"] else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inside-container", action="store_true")
    ap.add_argument("--manifest", default=str(IP3_MANIFEST_DEFAULT))
    ap.add_argument("--out", default=str(RUN_DIR / "results/model2_p2_linux_l.json"))
    ap.add_argument("--reps", type=int, default=2)
    args = ap.parse_args()

    manifest = Path(args.manifest)
    netguard_dir = Path("/netguard") if args.inside_container else LFC_NETGUARD_DIR
    cwd_dir = Path("/app") if args.inside_container else BACKEND_DIR
    cases = _load_cases(manifest)

    arms = {
        "M0": _measure_arm("M0", cases, netguard_dir, cwd_dir, reps=args.reps),
        "V2_k8": _measure_arm("V2_k8", cases, netguard_dir, cwd_dir, reps=args.reps),
    }
    res = {
        "schema": "axo-model2-p2-linux-l/1",
        "platform": sys.platform,
        "cases_count": len(cases),
        "reps": args.reps,
        "arms": {k: {ak: av for ak, av in v.items() if ak != "rows"} for k, v in arms.items()},
        "comparison": _compare(arms),
        "answers_sample": {r["case_id"]: r["answers"] for r in arms["M0"]["rows"] if r["rep"] == 1},
    }
    if args.inside_container:
        Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0

    # Launch Linux worker L inside wt3-p13-backend:model1 (--cpus=4, --network none, netguard)
    win_res = res
    linux_out_dir = RUN_DIR / "results/linux"
    linux_out_dir.mkdir(parents=True, exist_ok=True)
    linux_json = linux_out_dir / "model2_linux_l.json"
    if linux_json.exists():
        linux_json.unlink()
    cname = "wt3-p13-m2-linux-l"
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
    models_dir = Path(os.environ.get("AXO_MODEL1_DIR") or (Path(os.environ["LOCALAPPDATA"]) / "axo-slm/models/qwen3-0.6b-axo-v9-q4_k_m"))
    try:
        cmd = [
            "docker", "run", "--rm", "--name", cname,
            "--network", "none", "--cpus=4", "--memory=4g",
            "-v", f"{models_dir.resolve()}:/models:ro",
            "-v", f"{BACKEND_DIR / 'scripts'}:/app/scripts:ro",
            "-v", f"{LFC_NETGUARD_DIR}:/netguard:ro",
            "-v", f"{manifest.parent}:/inputs:ro",
            "-v", f"{linux_out_dir}:/out",
            "--entrypoint", "python", "wt3-p13-backend:model1",
            "/app/scripts/measure_model2_p2_linux_l.py",
            "--inside-container", "--manifest", f"/inputs/{manifest.name}",
            "--out", "/out/model2_linux_l.json", "--reps", str(args.reps),
        ]
        # Prevent Git Bash / MSYS path translation issues when invoked directly via python
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Linux L container failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    finally:
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)

    lin_res = json.loads(linux_json.read_text(encoding="utf-8"))
    win_ans = win_res["answers_sample"]
    lin_ans = lin_res["answers_sample"]
    cross_mismatches = [cid for cid in win_ans if win_ans[cid] != lin_ans.get(cid)]

    combined = {
        "schema": "axo-model2-p2-linux-l-combined/1",
        "external_ai_calls": 0,
        "cases_tested": [c["case_id"] for c in cases],
        "windows_p2": {k: v for k, v in win_res.items() if k != "answers_sample"},
        "linux_l": {k: v for k, v in lin_res.items() if k != "answers_sample"},
        "cross_platform": {
            "answer_mismatches_windows_vs_linux": len(cross_mismatches),
            "mismatch_case_ids": cross_mismatches,
        },
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out_p),
        "win_p2": combined["windows_p2"]["comparison"],
        "win_v2_calls": combined["windows_p2"]["arms"]["V2_k8"]["model2_calls_total"],
        "lin_l": combined["linux_l"]["comparison"],
        "lin_v2_calls": combined["linux_l"]["arms"]["V2_k8"]["model2_calls_total"],
        "cross_mismatches": len(cross_mismatches),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
