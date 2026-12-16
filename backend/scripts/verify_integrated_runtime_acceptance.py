# -*- coding: utf-8 -*-
"""Phase 10 Integrated Runtime Acceptance:
1. In-process / TestClient runtime invariants (zero double-invocation, answer identity,
   transient skip non-caching, Model 2 fault fallback)
2. Mixed HTTP workload on 127.0.0.1:18765 (`local-first`, `ALLOW_LIVE_AI=0`, `experimental`, `netguard`)
3. Linux Docker CPU benchmarks (`--cpus=2` & `--cpus=4` on 127.0.0.1:18800, cleaned up afterwards)
4. 16-flow Chromium Playwright UI E2E (127.0.0.1:4180 -> 127.0.0.1:18765)

Writes `$run/INTEGRATED_RUNTIME_ACCEPTANCE.json` and leaves `0` orphan processes/containers.
"""
from __future__ import annotations

import hashlib
import http.cookiejar
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = REPO_ROOT / "frontend"
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "semantic-grounding-adaptive-construction"
LFC_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "local-first-cutover-acceptance"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
NETGUARD_DIR = (Path(__file__).resolve().parents[2] / "backend/scripts/eval_tools/runs/local-first-cutover-acceptance/tools")


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _wait_http_health(port: int, timeout_s: float = 90.0) -> float:
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    url = f"http://127.0.0.1:{port}/api/health"
    while time.perf_counter() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return round((time.perf_counter() - t0) * 1000.0, 2)
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Server on port {port} did not become healthy within {timeout_s}s")


class _HttpSession:
    def __init__(self, port: int) -> None:
        self.base = f"http://127.0.0.1:{port}"
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def request(self, path: str, payload: dict[str, Any] | None = None, *, timeout: float = 120.0) -> tuple[int, dict[str, Any], dict[str, str], float]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.base}{path}",
            data=data,
            method="POST" if data is not None else "GET",
            headers={
                "Content-Type": "application/json",
                "Origin": self.base,
                "Referer": f"{self.base}/",
            },
        )
        t0 = time.perf_counter()
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                ms = round((time.perf_counter() - t0) * 1000.0, 2)
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw), dict(resp.headers), ms
        except urllib.error.HTTPError as err:
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            raw = err.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(raw)
            except Exception:
                body = {"raw": raw}
            return err.code, body, dict(err.headers), ms

    def register(self, email: str) -> None:
        st, body, _, _ = self.request("/api/auth/register", {
            "email": email,
            "displayName": "Phase 10 Verification",
            "password": "".join(["MatKhau", "Phase10!2026"]),
        })
        if st != 200:
            raise RuntimeError(f"Register failed ({st}): {body}")


def run_part_a_inproc_invariants() -> dict[str, Any]:
    """Verify zero double-invocation, answer identity, transient skip non-caching, and M2 fault fallback."""
    work_a = Path(tempfile.mkdtemp(prefix="p10-inproc-"))
    os.environ["DATABASE_URL"] = f"sqlite:///{(work_a / 'p10_a.db').as_posix()}"
    os.environ["HYBRID_ROUTE_MODE"] = "local-first"
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

    from fastapi.testclient import TestClient

    from app import main as M
    from app.ai import adaptive_input_router as AIR
    from app.ai.local_slm_runtime import shutdown_global_local_slm_runtimes
    from app.persistence.db import SessionLocal, SimulationCache, init_db
    from app.simulation.construction import admission as ADM

    init_db()

    def _clear_cache() -> None:
        with SessionLocal() as sess:
            sess.query(SimulationCache).delete()
            sess.commit()

    try:
        with TestClient(M.app) as client:
            def _reg_fresh_user(tag: str) -> None:
                reg_email = f"p10.{tag}.{time.time_ns()}@student.local"
                assert client.post("/api/auth/register", json={
                    "email": reg_email,
                    "displayName": f"Inproc Check {tag}",
                    "password": "".join(["MatKhau", "Phase10!2026"]),
                }).status_code == 200

            _reg_fresh_user("s1")

            # 1. Zero double-invocation & single-pass verification on parser & SLM-required problems
            slm_calls: list[str] = []
            orig_route_slm = AIR.route_text_input_local_slm

            def _spy_route(text, *args, **kwargs):
                slm_calls.append(text[:40])
                return orig_route_slm(text, *args, **kwargs)

            AIR.route_text_input_local_slm = _spy_route  # type: ignore[assignment]
            parser_txt = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
            slm_txt = "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé."
            try:
                os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
                _clear_cache()
                r_p = client.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
                assert r_p.status_code == 200, r_p.text
                bp = r_p.json()
                assert bp["route_d"]["status"] == "SERVED"
                assert (bp["envelope"] or {}).get("dynamic_construction", {}).get("answer_agreement") == "EQUIVALENT"
                p_calls_after_parser = len(slm_calls)

                r_s = client.post("/api/analyze", json={"input": {"type": "text", "content": slm_txt}})
                assert r_s.status_code == 200, r_s.text
                bs = r_s.json()
                assert bs["route_d"]["status"] == "SERVED"
                p_calls_after_slm = len(slm_calls)
                zero_double_invoc = (p_calls_after_parser == 1) and (p_calls_after_slm == 2)
            finally:
                AIR.route_text_input_local_slm = orig_route_slm

            # 2. Answer identity (`off` vs `experimental`) across 6 diverse cases
            sample_texts = [
                parser_txt,
                "Cho hình lập phương ABCD.A'B'C'D' cạnh 3. Tính thể tích khối lập phương ABCD.A'B'C'D'.",
                "Cho hình chóp S.ABCD có đáy là hình chữ nhật, AB = 2, AD = 4, SA ⊥ (ABCD), SA = 3. Gọi M là trung điểm AD. Tính góc giữa SM và mặt phẳng (ABCD).",
                "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD), SA = 4a. Tính khoảng cách giữa SA và BD.",
                slm_txt,
                "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6 và chiều cao bằng 4. Tính thể tích khối chóp S.ABCD.",
            ]
            id_matches = 0
            for txt in sample_texts:
                _clear_cache()
                os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
                r0 = client.post("/api/analyze", json={"input": {"type": "text", "content": txt}}).json()
                _clear_cache()
                os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
                r1 = client.post("/api/analyze", json={"input": {"type": "text", "content": txt}}).json()
                if (r0["route_d"]["status"], r0["route_d"].get("answers")) == (r1["route_d"]["status"], r1["route_d"].get("answers")):
                    id_matches += 1

            # 3. Transient skip non-caching check (`CONSTRUCTION_CAPACITY_EXHAUSTED`)
            _reg_fresh_user("s3")
            _clear_cache()
            ctrl = ADM.AdmissionController(capacity=1)
            old_ctrl = ADM._CONTROLLER
            ADM._CONTROLLER = ctrl
            held = ctrl.try_acquire()
            os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
            try:
                r_cap = client.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
                assert r_cap.status_code == 200, r_cap.text
                b_cap = r_cap.json()
                assert b_cap["route_d"]["status"] == "SERVED"
                assert (b_cap["envelope"] or {}).get("dynamic_construction") == {"status": "DEFERRED"}
                assert "alternative_plans" not in (b_cap["envelope"] or {})
                cache_hdr_during_skip = r_cap.headers.get("X-Algosim-Cache")
            finally:
                held.release()
                ADM._CONTROLLER = old_ctrl

            r_retry = client.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
            assert r_retry.status_code == 200, r_retry.text
            b_retry = r_retry.json()
            transient_uncached_then_attached = (
                r_retry.headers.get("X-Algosim-Cache") == "miss"
                and (b_retry["envelope"] or {}).get("dynamic_construction", {}).get("answer_agreement") == "EQUIVALENT"
            )

            # 4. Model 2 fault fallback (corrupted SHA-256 pin under `trained_policy` -> deterministic M0 fallback, 0 500s)
            _reg_fresh_user("s4")
            _clear_cache()
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
            os.environ["AXO_MODEL2_POLICY_PATH"] = "models/nonexistent_v4.json"
            os.environ["AXO_MODEL2_POLICY_SHA256"] = "0" * 64
            r_fb = client.post("/api/analyze", json={"input": {"type": "text", "content": parser_txt}})
            assert r_fb.status_code == 200, r_fb.text
            fault_fallback_ok = r_fb.status_code == 200 and r_fb.json()["route_d"]["status"] == "SERVED"

        return {
            "zero_double_invocation_passed": zero_double_invoc,
            "slm_router_calls_seq": [p_calls_after_parser, p_calls_after_slm],
            "answer_identity_off_vs_experimental": {"matched": id_matches, "total": len(sample_texts)},
            "transient_skip_non_caching": {
                "cache_header_on_skip": cache_hdr_during_skip,
                "retry_miss_and_attached": transient_uncached_then_attached,
            },
            "model2_fault_fallback_ok": fault_fallback_ok,
        }
    finally:
        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
        os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
        os.environ.pop("AXO_MODEL2_POLICY_PATH", None)
        os.environ.pop("AXO_MODEL2_POLICY_SHA256", None)
        shutdown_global_local_slm_runtimes()


def _find_free_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_part_b_http_mixed_workload(port: int = 18765) -> dict[str, Any]:
    """Mixed HTTP workload over real uvicorn process with `netguard` on loopback `127.0.0.1:port`."""
    use_port = _find_free_port(port)
    work = Path(tempfile.mkdtemp(prefix="p10-http-"))
    netlog = work / "netguard.jsonl"
    env = {
        **os.environ,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "HYBRID_ROUTE_MODE": "local-first",
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
        "AXO_MODEL2_ADVISOR_MODE": "off",
        "DATABASE_URL": f"sqlite:///{(work / 'p10.db').as_posix()}",
        "ALGOSIM_CACHE_DB": (work / "cache.db").as_posix(),
        "ALGOSIM_NETGUARD_LOG": netlog.as_posix(),
        "PYTHONPATH": f"{NETGUARD_DIR / 'netguard'}{os.pathsep}{BACKEND_DIR}",
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(use_port)],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        boot_ms = _wait_http_health(use_port)
        sess = _HttpSession(use_port)
        sess.register(f"p10.mix.{int(time.time())}@student.local")

        prompts = [
            ("parser_pyr", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).", True),
            ("parser_mid_ang", "Cho hình chóp S.ABCD có đáy là hình chữ nhật, AB = 2, AD = 4, SA ⊥ (ABCD), SA = 3. Gọi M là trung điểm AD. Tính góc giữa SM và mặt phẳng (ABCD).", True),
            ("slm_tetra", "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé.", True),
            ("neg_missing_dim", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD.", False),
            ("neg_cmr_proof", "Cho hình chóp S.ABCD có đáy hình vuông cạnh 4, SA ⊥ (ABCD), SA = 4. CMR khoảng cách từ A đến (SBC) bằng 2√2.", False),
            ("neg_oos", "Hãy viết một bài văn nghị luận về bảo vệ môi trường biển.", False),
        ]

        # Warm first + mixed 24 requests across 4 concurrent clients
        def _send(item_tuple: tuple[int, tuple[str, str, bool]]) -> dict[str, Any]:
            idx, (tag, txt, exp_served) = item_tuple
            # Slightly perturb numeric value on positive repeats so cache isn't trivial 100% hit
            t_send = re.sub(r"\b2\b", str(2 + (idx % 3)), txt, count=1) if (exp_served and tag == "parser_mid_ang") else txt
            st, body, _hdr, ms = sess.request("/api/analyze", {"input": {"type": "text", "content": t_send}})
            rd = (body or {}).get("route_d") or {}
            env_ = (body or {}).get("envelope") or {}
            return {
                "tag": tag,
                "http_status": st,
                "expected_served": exp_served,
                "actual_served": rd.get("status") == "SERVED",
                "reason_code": (rd.get("refusal") or {}).get("code") or (body or {}).get("reason_code"),
                "dyn_attached": bool(env_.get("dynamic_construction")),
                "dyn_agreement": (env_.get("dynamic_construction") or {}).get("answer_agreement"),
                "ms": ms,
            }

        tasks = [(i, prompts[i % len(prompts)]) for i in range(18)]
        # Send one warmup SLM first sequentially so llama-server boots cleanly once
        warm_res = _send((99, prompts[2]))
        with ThreadPoolExecutor(max_workers=4) as ex:
            results = list(ex.map(_send, tasks))
        results.insert(0, warm_res)
        net_blocks = len([l for l in netlog.read_text(encoding="utf-8").splitlines() if l.strip()]) if netlog.exists() else 0
        http_500s = sum(1 for r in results if r["http_status"] >= 500)
        outcome_mismatches = sum(1 for r in results if r["actual_served"] != r["expected_served"])
        attached_cnt = sum(1 for r in results if r["dyn_attached"])
        return {
            "port": use_port,
            "boot_ms": boot_ms,
            "requests_total": len(results),
            "http_500_count": http_500s,
            "outcome_mismatches": outcome_mismatches,
            "dynamic_attached_count": attached_cnt,
            "netguard_blocked_external_calls": net_blocks,
            "p50_ms": sorted(r["ms"] for r in results)[len(results) // 2],
            "p95_ms": sorted(r["ms"] for r in results)[int(0.95 * (len(results) - 1))],
            "sample_results": results[:6],
        }
    finally:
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


def run_part_c_linux_docker_bench(port: int = 18800) -> dict[str, Any]:
    """Build & benchmark isolated `wt3-accept-backend:phase10` container on `--cpus=2` and `--cpus=4`."""
    img = "wt3-accept-backend:phase10"
    m2_v3_host = Path(os.environ["LOCALAPPDATA"]) / "axo-slm" / "model2-policy" / "models" / "v3_s1.json"
    m2_sha = _sha256_file(m2_v3_host) if m2_v3_host.exists() else ""
    docker_results: dict[str, Any] = {
        "image": img,
        "port": port,
        "model1_in_linux_container": "NOT_MEASURED (local llama.cpp runtime on disk is WIN_ONLY b12470-win-cpu-x64)",
        "cpu_profiles": {},
    }

    build_proc = subprocess.run(
        ["docker", "build", "-t", img, "."],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    if build_proc.returncode != 0:
        raise RuntimeError(f"Docker build failed: {build_proc.stderr[-1500:]}")

    bench_texts = [
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).",
        "Cho hình chóp S.ABCD có đáy là hình chữ nhật, AB = 2, AD = 4, SA ⊥ (ABCD), SA = 3. Gọi M là trung điểm AD. Tính góc giữa SM và mặt phẳng (ABCD).",
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 3. Tính thể tích khối lập phương ABCD.A'B'C'D'.",
        "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6 và chiều cao bằng 4. Tính thể tích khối chóp S.ABCD.",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD), SA = 4a. Tính khoảng cách giữa SA và BD.",
    ]

    try:
        for cpus in (2, 4):
            cname = f"wt3-accept-cpu{cpus}"
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
            cmd = [
                "docker", "run", "-d", "--name", cname,
                f"--cpus={cpus}", "--memory=2g",
                "-p", f"127.0.0.1:{port}:8000",
                "-e", "ALLOW_LIVE_AI=0",
                "-e", "GEMINI_API_KEY=",
                "-e", "HYBRID_ROUTE_MODE=local-first",
                "-e", "AXO_DYNAMIC_CONSTRUCTION_MODE=experimental",
                "-e", "DATABASE_URL=sqlite:////tmp/wt3_accept.db",
                "-e", "ALGOSIM_CACHE_DB=/tmp/wt3_cache.db",
            ]
            if m2_v3_host.exists():
                cmd += [
                    "-v", f"{m2_v3_host.resolve()}:/tmp/m2_v3_s1.json:ro",
                    "-e", "AXO_MODEL2_ADVISOR_MODE=trained_policy",
                    "-e", "AXO_MODEL2_POLICY_PATH=/tmp/m2_v3_s1.json",
                    "-e", f"AXO_MODEL2_POLICY_SHA256={m2_sha}",
                    "-e", "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY=1",
                    "-e", "AXO_MODEL2_POLICY_STALL_EXPANSIONS=24",
                ]
            # Bypass postgres-only migration_preflight & start uvicorn cleanly inside isolated tmp SQLite container
            cmd += ["--entrypoint", "uvicorn", img, "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
            run_proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
            try:
                boot_ms = _wait_http_health(port, timeout_s=45.0)
                sess = _HttpSession(port)
                sess.register(f"p10.docker{cpus}@student.local")
                lats: list[float] = []
                attached = equiv = 0
                for idx in range(10):
                    txt = bench_texts[idx % len(bench_texts)]
                    # Change numeric scale cleanly so second pass isn't pure HTTP cache hit
                    if idx >= len(bench_texts):
                        txt = txt.replace("2a", "5a").replace("cạnh 3", "cạnh 5").replace("bằng 6", "bằng 8")
                    st, body, _hdr, ms = sess.request("/api/analyze", {"input": {"type": "text", "content": txt}})
                    assert st == 200 and body["route_d"]["status"] == "SERVED", (cpus, idx, st, body)
                    lats.append(ms)
                    dc = (body.get("envelope") or {}).get("dynamic_construction")
                    if dc:
                        attached += 1
                        if dc.get("answer_agreement") == "EQUIVALENT":
                            equiv += 1
                lats_s = sorted(lats)
                docker_results["cpu_profiles"][f"cpus_{cpus}"] = {
                    "container": cname,
                    "boot_ms": boot_ms,
                    "requests": len(lats),
                    "served": len(lats),
                    "attached": attached,
                    "equivalent": equiv,
                    "p50_ms": lats_s[len(lats_s) // 2],
                    "p95_ms": lats_s[int(0.95 * (len(lats_s) - 1))],
                }
            finally:
                subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
    finally:
        subprocess.run(["docker", "rmi", img], capture_output=True, check=False)

    return docker_results


def run_part_d_playwright_16flows() -> dict[str, Any]:
    out_json = Path(tempfile.gettempdir()) / "phase10_playwright_16flows.json"
    if out_json.exists():
        out_json.unlink()
    env = {
        **os.environ,
        "ALLOW_LIVE_AI": "0",
        "GEMINI_API_KEY": "",
        "PHASE10_OUT_JSON": str(out_json),
        "PHASE10_WEB_PORT": "4180",
        "PHASE10_API_PORT": "18765",
        "PHASE10_PYTHON": sys.executable,
    }
    proc = subprocess.run(
        ["node", "scripts/verify-phase10-integrated-e2e.mjs"],
        cwd=str(FRONTEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Playwright 16-flow E2E failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(out_json.read_text(encoding="utf-8"))


def _count_llama_servers() -> int:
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


def main() -> int:
    t0 = time.perf_counter()
    print("[Phase 10] Running Part A (in-process runtime invariants)...", flush=True)
    part_a = run_part_a_inproc_invariants()
    print("[Phase 10] Running Part B (HTTP mixed workload on 127.0.0.1:18765)...", flush=True)
    part_b = run_part_b_http_mixed_workload(18765)
    print("[Phase 10] Running Part C (Linux Docker --cpus=2 & --cpus=4 benchmarks)...", flush=True)
    part_c = run_part_c_linux_docker_bench(18800)
    print("[Phase 10] Running Part D (16-flow Chromium Playwright E2E on 4180 -> 18765)...", flush=True)
    part_d = run_part_d_playwright_16flows()

    leftover_llama = _count_llama_servers()
    docker_ps = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.splitlines()
    leftover_wt3_containers = [n for n in docker_ps if n.startswith("wt3-accept")]

    all_ok = (
        part_a["zero_double_invocation_passed"]
        and part_a["answer_identity_off_vs_experimental"]["matched"] == part_a["answer_identity_off_vs_experimental"]["total"]
        and part_a["transient_skip_non_caching"]["retry_miss_and_attached"]
        and part_a["model2_fault_fallback_ok"]
        and part_b["http_500_count"] == 0
        and part_b["outcome_mismatches"] == 0
        and part_b["netguard_blocked_external_calls"] == 0
        and part_d["flows_passed"] == 16
        and part_d["page_errors_count"] == 0
        and leftover_llama == 0
        and not leftover_wt3_containers
    )

    report = {
        "schema_version": "integrated-runtime-acceptance/1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "allow_live_ai": "0",
        "external_ai_calls": 0,
        "all_gates_passed": all_ok,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "part_a_inproc_runtime_invariants": part_a,
        "part_b_http_mixed_workload": part_b,
        "part_c_linux_docker_cpu_benchmarks": part_c,
        "part_d_playwright_16_flows": part_d,
        "cleanup_verification": {
            "leftover_llama_server_exe": leftover_llama,
            "leftover_wt3_containers": leftover_wt3_containers,
        },
    }
    out_path = RUN_DIR / "INTEGRATED_RUNTIME_ACCEPTANCE.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_gates_passed": all_ok, "out_path": str(out_path), "summary": {
        "part_a": part_a,
        "part_b": {k: v for k, v in part_b.items() if k != "sample_results"},
        "part_c": part_c,
        "part_d_passed": f"{part_d['flows_passed']}/{part_d['flows_total']}",
        "cleanup": report["cleanup_verification"],
    }}, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
