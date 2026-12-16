# -*- coding: utf-8 -*-
"""Phase N — Final Integrated Windows + Linux + 16-Flow Browser E2E Acceptance.

Writes `$RUN/INTEGRATED_WINDOWS_LINUX_ACCEPTANCE.json` and
`$RUN/results/browser_e2e.json` without mutating any frozen artifact.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import http.cookiejar
import json
import os
import re
import secrets
import signal
import socket
import sqlite3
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
FRONTEND_DIR = REPO_ROOT / "frontend"
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "production-runtime-default-cutover"
LFC_NETGUARD_DIR = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "semantic-grounding-adaptive-construction" / "tools" / "netguard"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

M2_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"
M2_SHA256 = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"

PARSER_TXT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
P3W07_TXT = "Cho hình chóp đều S.ABC có cạnh đáy bằng 6 và chiều cao bằng 2. Tính góc giữa cạnh bên SA và mặt phẳng (ABC)."
P3G11_TXT = "Cho tứ diện đều ABCD có cạnh bằng 2. Tính thể tích khối tứ diện ABCD và khoảng cách từ D đến mặt phẳng (ABC)."
SLM_TXT = "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé."
MISSING_TXT = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD."
CMR_TXT = "Cho hình chóp S.ABCD có đáy hình vuông cạnh 4, SA ⊥ (ABCD), SA = 4. CMR khoảng cách từ A đến (SBC) bằng 2√2."
COND_TXT = "Cho hình chóp S.ABC có đáy là tam giác đều cạnh 2. Nếu SA ⊥ (ABC) thì tính thể tích khối chóp S.ABC biết SA = 3."
OOS_TXT = "Hãy viết một bài văn nghị luận về bảo vệ môi trường biển."


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _is_attached(body: dict[str, Any]) -> bool:
    env_ = body.get("envelope") or {}
    dc = env_.get("dynamic_construction") if isinstance(env_.get("dynamic_construction"), dict) else {}
    return bool(env_.get("alternative_plans")) and not dc.get("status")


def _count_llama_win() -> int:
    if os.name != "nt":
        return 0
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "(Get-Process -Name 'llama-server' -ErrorAction SilentlyContinue | Measure-Object).Count"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        return int((proc.stdout or "0").strip())
    except ValueError:
        return -1


def _llama_pids_linux() -> list[int]:
    out: list[int] = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if "llama-server" in (p / "cmdline").read_bytes().decode("utf-8", "replace"):
                    out.append(int(p.name))
            except OSError:
                pass
    return out


class _HttpSession:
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
                raw, st, hdr = r.read(), r.status, {k.lower(): v for k, v in r.headers.items()}
        except urllib.error.HTTPError as e:
            raw, st, hdr = e.read(), e.code, {k.lower(): v for k, v in e.headers.items()}
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {"raw": raw.decode("utf-8", errors="replace")}
        return st, body, hdr, ms


class _UvicornRunner:
    def __init__(self, *, cwd_dir: Path, netguard_dir: Path, extra_env: dict[str, str], prefix: str) -> None:
        self.cwd_dir = cwd_dir
        self.work = Path(tempfile.mkdtemp(prefix=prefix))
        self.db_path = self.work / "db.sqlite"
        self.cache_path = self.work / "cache.sqlite"
        self.netlog = self.work / "netguard.jsonl"
        self.log_path = self.work / "uvicorn.log"
        self.port = 8000 if os.name != "nt" else _find_free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.admin_pw = f"PhN-{secrets.token_hex(8)}!Aa1"
        pp_root = BACKEND_DIR if (BACKEND_DIR / "app").exists() else Path("/app")
        self.env = {
            **os.environ,
            "ALLOW_LIVE_AI": "0",
            "GEMINI_API_KEY": "",
            "DATABASE_URL": f"sqlite:///{self.db_path.as_posix()}",
            "ALGOSIM_CACHE_DB": self.cache_path.as_posix(),
            "AXO_NETGUARD_LOG": self.netlog.as_posix(),
            "ALGOSIM_NETGUARD_LOG": self.netlog.as_posix(),
            "PYTHONPATH": f"{netguard_dir}{os.pathsep}{pp_root}",
            "ADMIN_USERNAME": "admin",
            "ADMIN_EMAIL": "phasen-admin@example.invalid",
            "ADMIN_PASSWORD": self.admin_pw,
            **extra_env,
        }
        self.proc: subprocess.Popen[str] | None = None

    def __enter__(self) -> "_UvicornRunner":
        subprocess.run(
            [sys.executable, "scripts/manage_admin.py", "--database-url", self.env["DATABASE_URL"], "--apply", "--create-if-missing", "--no-dotenv", "--json"],
            cwd=str(self.cwd_dir),
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        )
        self._logf = open(self.log_path, "w", encoding="utf-8")
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(self.port)],
            cwd=str(self.cwd_dir),
            env=self.env,
            stdout=self._logf,
            stderr=subprocess.STDOUT,
        )
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 120.0:
            try:
                with urllib.request.urlopen(f"{self.base}/api/health", timeout=3) as r:
                    if r.status == 200:
                        return self
            except Exception:
                time.sleep(0.25)
        raise RuntimeError(f"Server failed boot:\n{self.log_path.read_text(encoding='utf-8', errors='replace')[-2000:]}")

    def login_admin(self) -> _HttpSession:
        s = _HttpSession(self.base)
        st, body, _, _ = s.call("/api/auth/login", {"identifier": "admin", "password": self.admin_pw})
        if st != 200:
            raise RuntimeError(f"Admin login failed ({st}): {body}")
        return s

    def netguard_count(self) -> int:
        if not self.netlog.exists():
            return 0
        return len([l for l in self.netlog.read_text(encoding="utf-8").splitlines() if l.strip()])

    def __exit__(self, *args: Any) -> None:
        if self.proc is not None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True, check=False)
                try:
                    self.proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
            else:
                self.proc.send_signal(signal.SIGTERM)
                try:
                    self.proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
        if hasattr(self, "_logf"):
            self._logf.close()


def run_part_a_config_matrix_windows() -> dict[str, Any]:
    out: dict[str, Any] = {}

    # 1. live + DC=off + ALLOW_LIVE_AI=0 -> 503 LIVE_AI_DISABLED
    with _UvicornRunner(
        cwd_dir=BACKEND_DIR,
        netguard_dir=LFC_NETGUARD_DIR,
        extra_env={"HYBRID_ROUTE_MODE": "live", "AXO_DYNAMIC_CONSTRUCTION_MODE": "off", "AXO_MODEL2_ADVISOR_MODE": "off", "AXO_CONSTRUCTION_ROUTES": "off"},
        prefix="phn-cfg1-",
    ) as srv:
        s = srv.login_admin()
        st, body, hdr, _ = s.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        out["cfg1_live_default_503"] = {
            "passed": st == 503 and body.get("reason_code") == "LIVE_AI_DISABLED" and body.get("failure_kind") == "INFRASTRUCTURE_FAILURE" and "no-store" in hdr.get("cache-control", "") and srv.netguard_count() == 0,
            "http_status": st,
            "reason_code": body.get("reason_code"),
            "netguard": srv.netguard_count(),
        }

    # 2. staging-replay + DC=experimental + M0
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism
    prism_payload = _prism()
    corpus_tmp = Path(tempfile.mkdtemp(prefix="phn-replay-")) / "corpus.json"
    corpus_tmp.write_text(json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {prism_payload["problem_text"]: prism_payload}}, ensure_ascii=False), encoding="utf-8")
    with _UvicornRunner(
        cwd_dir=BACKEND_DIR,
        netguard_dir=LFC_NETGUARD_DIR,
        extra_env={
            "HYBRID_ROUTE_MODE": "staging-replay",
            "HYBRID_REPLAY_CORPUS": str(corpus_tmp),
            "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
            "AXO_MODEL2_ADVISOR_MODE": "off",
            "AXO_CONSTRUCTION_EXECUTION": "process",
            "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
            "AXO_CONSTRUCTION_ROUTES": "off",
        },
        prefix="phn-cfg2-",
    ) as srv:
        s = srv.login_admin()
        st, body, _, _ = s.call("/api/analyze", {"input": {"type": "text", "content": prism_payload["problem_text"]}})
        dc = (body.get("envelope") or {}).get("dynamic_construction") or {}
        out["cfg2_staging_replay_dc_m0"] = {
            "passed": st == 200 and (body.get("route_d") or {}).get("status") == "SERVED" and _is_attached(body) and dc.get("answer_agreement") == "EQUIVALENT" and srv.netguard_count() == 0,
            "attached": _is_attached(body),
            "agreement": dc.get("answer_agreement"),
        }

    # 3. local-first + DC=off
    with _UvicornRunner(
        cwd_dir=BACKEND_DIR,
        netguard_dir=LFC_NETGUARD_DIR,
        extra_env={"HYBRID_ROUTE_MODE": "local-first", "AXO_DYNAMIC_CONSTRUCTION_MODE": "off", "AXO_MODEL2_ADVISOR_MODE": "off", "AXO_CONSTRUCTION_ROUTES": "off"},
        prefix="phn-cfg3-",
    ) as srv:
        s = srv.login_admin()
        st, body, _, _ = s.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        env_ = body.get("envelope") or {}
        out["cfg3_local_first_dc_off"] = {
            "passed": st == 200 and (body.get("route_d") or {}).get("status") == "SERVED" and "dynamic_construction" not in env_ and srv.netguard_count() == 0,
            "has_dynamic_construction": "dynamic_construction" in env_,
        }

    # 4. local-first + DC=experimental + M0 (cache miss/hit + guest usage ledger + routes 404)
    with _UvicornRunner(
        cwd_dir=BACKEND_DIR,
        netguard_dir=LFC_NETGUARD_DIR,
        extra_env={
            "HYBRID_ROUTE_MODE": "local-first",
            "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
            "AXO_MODEL2_ADVISOR_MODE": "off",
            "AXO_CONSTRUCTION_EXECUTION": "process",
            "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
            "AXO_CONSTRUCTION_ROUTES": "off",
        },
        prefix="phn-cfg4-",
    ) as srv:
        # Guest usage ledger (GUEST_TRIAL_LIMIT = 1: 401 session_required -> REFUSED refunded -> 1 SERVED charged -> 402 guest_trial_exhausted)
        guest = _HttpSession(srv.base)
        g_st0, g_b0, _, _ = guest.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        g_st_ref, g_b_ref, _, _ = guest.call("/api/analyze", {"input": {"type": "text", "content": MISSING_TXT}})
        txt_k = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 5a, SA ⊥ (ABC), SA = 2a. Tính thể tích khối chóp S.ABC."
        gst_ok, gb_ok, _, _ = guest.call("/api/analyze", {"input": {"type": "text", "content": txt_k}})
        g_st402, g_b402, _, _ = guest.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})
        guest_ok = (
            g_st0 == 401
            and g_b0.get("reason_code") == "session_required"
            and g_st_ref == 200
            and (g_b_ref.get("route_d") or {}).get("status") == "REFUSED"
            and gst_ok == 200
            and (gb_ok.get("route_d") or {}).get("status") == "SERVED"
            and _is_attached(gb_ok)
            and g_st402 == 402
            and g_b402.get("reason_code") == "guest_trial_exhausted"
        )

        admin = srv.login_admin()
        st1, b1, h1, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        st2, b2, h2, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        r404_st, _, _, _ = admin.call("/api/simulation/construction/plan", {"problem_text": PARSER_TXT})
        out["cfg4_local_first_dc_m0"] = {
            "passed": (
                guest_ok
                and st1 == 200
                and _is_attached(b1)
                and (b1.get("envelope") or {}).get("dynamic_construction", {}).get("answer_agreement") == "EQUIVALENT"
                and h1.get("x-algosim-cache") == "miss"
                and st2 == 200
                and h2.get("x-algosim-cache") == "hit"
                and r404_st == 404
                and srv.netguard_count() == 0
            ),
            "guest_ledger_passed": guest_ok,
            "cache_miss_then_hit": [h1.get("x-algosim-cache"), h2.get("x-algosim-cache")],
            "construction_routes_status": r404_st,
        }

    # 5a. local-first + DC=experimental + trained_policy V2_k8
    v2_env = {
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_MODEL2_ADVISOR_MODE": "trained_policy",
        "AXO_CONSTRUCTION_EXECUTION": "process",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_ROUTES": "off",
        "AXO_MODEL2_POLICY_PATH": M2_PATH,
        "AXO_MODEL2_POLICY_SHA256": M2_SHA256,
        "AXO_MODEL2_POLICY_BETA": "0.5",
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24",
        "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "8",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1",
        "AXO_MODEL2_POLICY_RESTART": "1",
    }
    with _UvicornRunner(cwd_dir=BACKEND_DIR, netguard_dir=LFC_NETGUARD_DIR, extra_env=v2_env, prefix="phn-cfg5-") as srv:
        admin = srv.login_admin()
        st, body, _, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})
        dc = (body.get("envelope") or {}).get("dynamic_construction") or {}
        m2 = dc.get("model2_policy") or {}
        ans_v2_p3w07 = (body.get("route_d") or {}).get("answers")
        out["cfg5_local_first_dc_v2_k8"] = {
            "passed": st == 200 and _is_attached(body) and dc.get("answer_agreement") == "EQUIVALENT" and m2.get("loaded") is True and (m2.get("policy_calls") or 0) > 0 and srv.netguard_count() == 0,
            "model2_loaded": m2.get("loaded"),
            "policy_calls": m2.get("policy_calls"),
        }

    # 5b. Missing artifact fallback
    miss_env = {**v2_env, "AXO_MODEL2_POLICY_PATH": "models/nonexistent_v4.json", "AXO_MODEL2_POLICY_SHA256": "0" * 64}
    with _UvicornRunner(cwd_dir=BACKEND_DIR, netguard_dir=LFC_NETGUARD_DIR, extra_env=miss_env, prefix="phn-cfg5-miss-") as srv:
        admin = srv.login_admin()
        st, body, _, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})
        dc = (body.get("envelope") or {}).get("dynamic_construction") or {}
        m2 = dc.get("model2_policy") or {}
        out["cfg5_missing_artifact_fallback"] = {
            "passed": st == 200 and _is_attached(body) and dc.get("answer_agreement") == "EQUIVALENT" and m2.get("loaded") is False and bool(m2.get("load_failure")) and (body.get("route_d") or {}).get("answers") == ans_v2_p3w07,
            "load_failure": m2.get("load_failure"),
        }
    return out


def run_part_b_windows_mixed_workload() -> dict[str, Any]:
    with _UvicornRunner(
        cwd_dir=BACKEND_DIR,
        netguard_dir=LFC_NETGUARD_DIR,
        extra_env={
            "HYBRID_ROUTE_MODE": "local-first",
            "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
            "AXO_MODEL2_ADVISOR_MODE": "off",
            "AXO_CONSTRUCTION_EXECUTION": "process",
            "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
            "AXO_CONSTRUCTION_ROUTES": "off",
        },
        prefix="phn-partb-",
    ) as srv:
        admin = srv.login_admin()
        # Warm SLM once sequentially
        st_w, bw, _, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": SLM_TXT}})
        prompts = [
            ("parser", PARSER_TXT, True),
            ("slm_oabc", SLM_TXT, True),
            ("missing_dim", MISSING_TXT, False),
            ("cmr", CMR_TXT, False),
            ("conditional", COND_TXT, False),
            ("oos", OOS_TXT, False),
        ]
        items = [(i, prompts[i % len(prompts)]) for i in range(18)]

        def _send(pair: tuple[int, tuple[str, str, bool]]) -> dict[str, Any]:
            idx, (tag, txt, exp_served) = pair
            t_send = re.sub(r"\b2a\b", f"{2 + (idx % 3)}a", txt, count=1) if tag == "parser" else txt
            st, b, _, ms = admin.call("/api/analyze", {"input": {"type": "text", "content": t_send}})
            rd = b.get("route_d") or {}
            return {
                "tag": tag,
                "http_status": st,
                "actual_served": st == 200 and rd.get("status") == "SERVED",
                "expected_served": exp_served,
                "attached": _is_attached(b),
                "agreement": ((b.get("envelope") or {}).get("dynamic_construction") or {}).get("answer_agreement"),
                "ms": ms,
            }

        with ThreadPoolExecutor(max_workers=4) as ex:
            results = list(ex.map(_send, items))
        results.insert(0, {
            "tag": "slm_warm",
            "http_status": st_w,
            "actual_served": st_w == 200 and (bw.get("route_d") or {}).get("status") == "SERVED",
            "expected_served": True,
            "attached": _is_attached(bw),
            "agreement": ((bw.get("envelope") or {}).get("dynamic_construction") or {}).get("answer_agreement"),
            "ms": 0.0,
        })
        mismatches = sum(1 for r in results if r["actual_served"] != r["expected_served"])
        http_500s = sum(1 for r in results if r["http_status"] >= 500)
        return {
            "passed": http_500s == 0 and mismatches == 0 and srv.netguard_count() == 0,
            "requests": len(results),
            "http_500_count": http_500s,
            "outcome_mismatches": mismatches,
            "attached_positives": sum(1 for r in results if r["expected_served"] and r["attached"] and r["agreement"] == "EQUIVALENT"),
            "expected_positives": sum(1 for r in results if r["expected_served"]),
            "netguard_entries": srv.netguard_count(),
            "windows_reference_answers": {
                "parser": ((_send((0, prompts[0]))) and admin.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})[1].get("route_d") or {}).get("answers"),
                "p3w07": (admin.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})[1].get("route_d") or {}).get("answers"),
                "slm_oabc": (bw.get("route_d") or {}).get("answers"),
            },
        }


def run_part_c_inside_linux_container(out_path: str) -> int:
    cwd_dir = Path("/app")
    netguard_dir = Path("/netguard")
    v2_env = {
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_MODEL2_ADVISOR_MODE": "trained_policy",
        "AXO_CONSTRUCTION_EXECUTION": "process",
        "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
        "AXO_CONSTRUCTION_ROUTES": "off",
        "AXO_MODEL2_POLICY_PATH": M2_PATH,
        "AXO_MODEL2_POLICY_SHA256": M2_SHA256,
        "AXO_MODEL2_POLICY_BETA": "0.5",
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24",
        "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "8",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1",
        "AXO_MODEL2_POLICY_RESTART": "1",
        "LOCAL_SLM_THREADS": "4",
    }
    res: dict[str, Any] = {"platform": sys.platform}
    with _UvicornRunner(cwd_dir=cwd_dir, netguard_dir=netguard_dir, extra_env=v2_env, prefix="phn-lin-") as srv:
        admin = srv.login_admin()

        st_p, b_p, h_p, ms_p = admin.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        dc_p = (b_p.get("envelope") or {}).get("dynamic_construction") or {}
        sg_p = (b_p.get("route_d") or {}).get("slm_grounding_envelope") or {}

        st_w, b_w, _, ms_w = admin.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})
        dc_w = (b_w.get("envelope") or {}).get("dynamic_construction") or {}
        m2_w = dc_w.get("model2_policy") or {}

        st_g, b_g, _, ms_g = admin.call("/api/analyze", {"input": {"type": "text", "content": P3G11_TXT}})
        dc_g = (b_g.get("envelope") or {}).get("dynamic_construction") or {}
        m2_g = dc_g.get("model2_policy") or {}

        # Real Model 1 llama-server inference inside Linux container!
        st_m1, b_m1, h_m1, ms_m1 = admin.call("/api/analyze", {"input": {"type": "text", "content": SLM_TXT}})
        rd_m1 = b_m1.get("route_d") or {}
        sg_m1 = rd_m1.get("slm_grounding_envelope") if isinstance(rd_m1.get("slm_grounding_envelope"), dict) else {}
        dc_m1 = (b_m1.get("envelope") or {}).get("dynamic_construction") or {}
        m1_real_ok = (
            st_m1 == 200
            and rd_m1.get("status") == "SERVED"
            and bool(sg_m1.get("slm_invoked"))
            and not sg_m1.get("cache_hit")
            and h_m1.get("x-algosim-cache") == "miss"
            and _is_attached(b_m1)
            and dc_m1.get("answer_agreement") == "EQUIVALENT"
        )

        # Cache hit replay + negatives
        st_hit, b_hit, h_hit, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": PARSER_TXT}})
        st_neg, b_neg, _, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": MISSING_TXT}})
        st_oos, b_oos, _, _ = admin.call("/api/analyze", {"input": {"type": "text", "content": OOS_TXT}})

        res["main_v2_k8_plus_model1"] = {
            "parser_fast_path": {
                "passed": st_p == 200 and _is_attached(b_p) and dc_p.get("answer_agreement") == "EQUIVALENT" and not sg_p.get("slm_invoked"),
                "ms": ms_p,
                "plans": dc_p.get("plans_count"),
            },
            "model2_real_execution": {
                "passed": (
                    st_w == 200 and _is_attached(b_w) and m2_w.get("loaded") is True and (m2_w.get("policy_calls") or 0) > 0
                    and st_g == 200 and _is_attached(b_g) and m2_g.get("loaded") is True and (m2_g.get("policy_calls") or 0) > 0
                ),
                "p3w07_calls": m2_w.get("policy_calls"),
                "p3g11_calls": m2_g.get("policy_calls"),
                "p3w07_ms": ms_w,
                "p3g11_ms": ms_g,
            },
            "model1_real_llama_server_inference": {
                "passed": m1_real_ok,
                "slm_invoked": sg_m1.get("slm_invoked"),
                "slm_cache_hit": sg_m1.get("cache_hit"),
                "ms": ms_m1,
            },
            "cache_hit_and_negatives": {
                "passed": h_hit.get("x-algosim-cache") == "hit" and st_neg == 200 and (b_neg.get("route_d") or {}).get("status") == "REFUSED" and st_oos == 200 and b_oos.get("failure_category") == "out_of_scope",
            },
            "netguard_entries": srv.netguard_count(),
            "answers": {
                "parser": (b_p.get("route_d") or {}).get("answers"),
                "p3w07": (b_w.get("route_d") or {}).get("answers"),
                "slm_oabc": rd_m1.get("answers"),
            },
        }
    after_main_llama = _llama_pids_linux()

    # Sub-check: corrupt Model 2 SHA256 -> CHECKSUM_MISMATCH fallback to M0
    corrupt_env = {**v2_env, "AXO_MODEL2_POLICY_SHA256": "0" * 64}
    with _UvicornRunner(cwd_dir=cwd_dir, netguard_dir=netguard_dir, extra_env=corrupt_env, prefix="phn-lin-corrupt-") as srv2:
        admin2 = srv2.login_admin()
        st_c, b_c, _, _ = admin2.call("/api/analyze", {"input": {"type": "text", "content": P3W07_TXT}})
        dc_c = (b_c.get("envelope") or {}).get("dynamic_construction") or {}
        m2_c = dc_c.get("model2_policy") or {}
        res["corrupt_model2_fallback"] = {
            "passed": st_c == 200 and _is_attached(b_c) and dc_c.get("answer_agreement") == "EQUIVALENT" and m2_c.get("loaded") is False and m2_c.get("load_failure") == "CHECKSUM_MISMATCH" and (b_c.get("route_d") or {}).get("answers") == res["main_v2_k8_plus_model1"]["answers"]["p3w07"],
            "load_failure": m2_c.get("load_failure"),
            "netguard_entries": srv2.netguard_count(),
        }
    after_corrupt_llama = _llama_pids_linux()
    res["cleanup"] = {"llama_pids_after_main": after_main_llama, "llama_pids_after_corrupt": after_corrupt_llama}
    Path(out_path).write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


def run_part_c_host() -> dict[str, Any]:
    out_dir = RUN_DIR / "results" / "linux"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "phase_n_linux.json"
    if out_file.exists():
        out_file.unlink()
    cname = "wt3-p13-phase-n"
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
    models_dir = Path(os.environ.get("AXO_MODEL1_DIR") or (Path(os.environ["LOCALAPPDATA"]) / "axo-slm/models/qwen3-0.6b-axo-v9-q4_k_m"))
    try:
        cmd = [
            "docker", "run", "--rm", "--name", cname,
            "--network", "none", "--cpus=4", "--memory=4g",
            "-v", f"{models_dir.resolve()}:/models:ro",
            "-v", f"{BACKEND_DIR / 'scripts'}:/app/scripts:ro",
            "-v", f"{LFC_NETGUARD_DIR}:/netguard:ro",
            "-v", f"{out_dir}:/out",
            "--entrypoint", "python", "wt3-p13-backend:model1",
            "/app/scripts/verify_phase_n_integrated_acceptance.py",
            "--inside-container", "--out", "/out/phase_n_linux.json",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Linux Phase N failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    finally:
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
    return json.loads(out_file.read_text(encoding="utf-8"))


def run_part_d_browser_16flows() -> dict[str, Any]:
    out_json = RUN_DIR / "results" / "browser_e2e.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    if out_json.exists():
        out_json.unlink()
    web_port = _find_free_port()
    api_port = _find_free_port()
    while api_port == web_port:
        api_port = _find_free_port()
    env = {
        **os.environ,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "PHASE10_OUT_JSON": str(out_json),
        "PHASE10_WEB_PORT": str(web_port),
        "PHASE10_API_PORT": str(api_port),
        "PHASE10_PYTHON": sys.executable,
    }
    proc = subprocess.run(["node", "scripts/verify-phase10-integrated-e2e.mjs"], cwd=str(FRONTEND_DIR), env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Browser 16-flow E2E failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(out_json.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inside-container", action="store_true")
    ap.add_argument("--out", default=str(RUN_DIR / "INTEGRATED_WINDOWS_LINUX_ACCEPTANCE.json"))
    args = ap.parse_args()
    if args.inside_container:
        return run_part_c_inside_linux_container(args.out)

    t0 = time.perf_counter()
    part_a = run_part_a_config_matrix_windows()
    part_b = run_part_b_windows_mixed_workload()
    win_refs = part_b.pop("windows_reference_answers")
    part_c = run_part_c_host()
    lin_ans = part_c["main_v2_k8_plus_model1"]["answers"]
    cross_mismatches = [k for k in win_refs if win_refs[k] != lin_ans.get(k)]
    part_d = run_part_d_browser_16flows()

    leftover_llama = _count_llama_win()
    docker_names = subprocess.run(["docker", "ps", "-a", "--filter", "name=wt3-", "--format", "{{.Names}}"], capture_output=True, text=True, check=False).stdout.splitlines()
    leftover_wt3 = [n for n in docker_names if n.strip()]

    c_main = part_c["main_v2_k8_plus_model1"]
    all_ok = (
        all(v["passed"] for v in part_a.values())
        and part_b["passed"]
        and c_main["parser_fast_path"]["passed"]
        and c_main["model2_real_execution"]["passed"]
        and c_main["model1_real_llama_server_inference"]["passed"]
        and c_main["cache_hit_and_negatives"]["passed"]
        and c_main["netguard_entries"] == 0
        and part_c["corrupt_model2_fallback"]["passed"]
        and not part_c["cleanup"]["llama_pids_after_main"]
        and not part_c["cleanup"]["llama_pids_after_corrupt"]
        and not cross_mismatches
        and part_d["flows_passed"] == 16
        and part_d["flows_total"] == 16
        and part_d["page_errors_count"] == 0
        and leftover_llama == 0
        and not leftover_wt3
    )

    report = {
        "schema": "axo-phase-n-integrated-windows-linux-acceptance/1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "allow_live_ai": "0",
        "external_ai_calls": 0,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "all_gates_passed": all_ok,
        "part_a_supported_configuration_matrix_windows": part_a,
        "part_b_windows_mixed_concurrent_http": part_b,
        "part_c_linux_real_model1_and_model2_container": part_c,
        "cross_platform_windows_vs_linux": {"mismatch_count": len(cross_mismatches), "mismatch_keys": cross_mismatches},
        "part_d_playwright_16flows": {
            "source": "results/browser_e2e.json",
            "flows_passed": part_d["flows_passed"],
            "flows_total": part_d["flows_total"],
            "page_errors_count": part_d["page_errors_count"],
            "console_errors_before_503_flow": part_d.get("console_errors_before_503_flow"),
        },
        "cleanup_verification": {"leftover_llama_server_exe": leftover_llama, "leftover_wt3_containers": leftover_wt3},
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": args.out, "all_gates_passed": all_ok, "cross_mismatches": len(cross_mismatches), "browser": f"{part_d['flows_passed']}/{part_d['flows_total']}", "cleanup": report["cleanup_verification"]}, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
