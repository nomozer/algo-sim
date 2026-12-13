# -*- coding: utf-8 -*-
"""Workstream K — Runtime & Deployment Qualification (Docker precheck + Native Integrated Runtime)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import tempfile
import sys
import time
from typing import Any
import urllib.error
import urllib.request

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
PY_BIN = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
OUT_JSON = RUN_DIR / "workstream_k_runtime_qualification.json"
SCRATCH_DIR = Path(
    os.environ.get("AXO_WS_K_SCRATCH") or str(Path(tempfile.gettempdir()) / "axo_ws_k")
)
P12_LOCK = (
    WT_ROOT
    / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json"
)
SLM_CACHE_DIR = Path(os.environ.get("LOCAL_SLM_CACHE_DIR") or "/tmp/axo-slm")
P11_SPEC = SLM_CACHE_DIR / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/model_spec.json"
P11_GGUF = SLM_CACHE_DIR / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf"
LINUX_LLAMA_ARCHIVE = SLM_CACHE_DIR / "archives/llama-b12470-bin-ubuntu-x64.tar.gz"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _pctl(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    xs = sorted(vals)
    idx = (len(xs) - 1) * q
    lo = math.floor(idx)
    hi = min(len(xs) - 1, math.ceil(idx))
    frac = idx - lo
    return round(xs[lo] * (1.0 - frac) + xs[hi] * frac, 2)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_psapi = ctypes.WinDLL("psapi", use_last_error=True)
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PROCESS_VM_READ = 0x0010


def _proc_mem(pid: int | None) -> dict[str, Any] | None:
    if os.name != "nt" or not pid:
        return None
    h = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, False, int(pid))
    if not h:
        return None
    try:
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        if not _psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return None
        ft_c, ft_e, ft_k, ft_u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        cpu_ms = None
        if _kernel32.GetProcessTimes(h, ctypes.byref(ft_c), ctypes.byref(ft_e), ctypes.byref(ft_k), ctypes.byref(ft_u)):
            k100 = (ft_k.dwHighDateTime << 32) | ft_k.dwLowDateTime
            u100 = (ft_u.dwHighDateTime << 32) | ft_u.dwLowDateTime
            cpu_ms = round((k100 + u100) / 10_000.0, 2)
        return {
            "pid": int(pid),
            "working_set_mib": round(pmc.WorkingSetSize / (1024**2), 2),
            "peak_working_set_mib": round(pmc.PeakWorkingSetSize / (1024**2), 2),
            "private_commit_mib": round(pmc.PrivateUsage / (1024**2), 2),
            "cpu_time_ms": cpu_ms,
        }
    finally:
        _kernel32.CloseHandle(h)


def _list_llama_pids() -> list[int]:
    out = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
        text=True,
        errors="replace",
    )
    pids: list[int] = []
    for line in out.splitlines():
        line = line.strip()
        if not line or "llama-server.exe" not in line.lower():
            continue
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[1].isdigit():
            pids.append(int(parts[1]))
    return sorted(pids)


class _HttpSession:
    def __init__(self, base_url: str, *, cookie_header: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.cj = http.cookiejar.CookieJar()
        self.cookie_header = cookie_header
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))

    def clone(self) -> "_HttpSession":
        pairs = [f"{c.name}={c.value}" for c in self.cj]
        return _HttpSession(self.base_url, cookie_header="; ".join(pairs) if pairs else self.cookie_header)

    def request(
        self, method: str, path: str, payload: dict[str, Any] | None = None, *, timeout: float = 120.0
    ) -> tuple[int, dict[str, str], Any]:
        url = f"{self.base_url}{path}"
        data = None
        headers: dict[str, str] = {}
        if self.cookie_header:
            headers["Cookie"] = self.cookie_header
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                try:
                    body = json.loads(raw) if raw.strip() else {}
                except json.JSONDecodeError:
                    body = raw
                return int(resp.status), hdrs, body
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            hdrs = {k.lower(): v for k, v in exc.headers.items()}
            try:
                body = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                body = raw
            return int(exc.code), hdrs, body


def _scan_student_answer_leak(body: dict[str, Any], forbidden_tokens: tuple[str, ...] = ()) -> list[str]:
    hits: list[str] = []
    rd = body.get("route_d") or {}
    env = body.get("envelope") or {}
    if body.get("audience") != "student":
        hits.append(f"unexpected_audience:{body.get('audience')}")
    for k in ("answers", "exact_results", "numeric_results"):
        if rd.get(k):
            hits.append(f"route_d.{k}")
    hp = env.get("hybrid_preview")
    if isinstance(hp, dict) and hp.get("answers"):
        hits.append("envelope.hybrid_preview.answers")
    sc = env.get("scene3d") or {}
    for st in sc.get("steps") or []:
        if isinstance(st, dict) and st.get("step_kind") == "FINAL_RESULT":
            hits.append("scene3d.steps.FINAL_RESULT")
    if forbidden_tokens:
        txt = json.dumps(body, ensure_ascii=False)
        for tok in forbidden_tokens:
            if tok and tok in txt:
                hits.append(f"token:{tok}")
    return hits


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if SCRATCH_DIR.exists():
        shutil.rmtree(SCRATCH_DIR, ignore_errors=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    pre_llama = set(_list_llama_pids())
    assert len(pre_llama) == 0, f"Pre-existing llama-server processes detected: {sorted(pre_llama)}"

    # Probe current docker state once (read-only check; startup already attempted)
    d_info = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=15)
    linux_docker_section: dict[str, Any] = {
        "status": "PASSED" if d_info.returncode == 0 else "BLOCKED_DOCKER_DAEMON_UNAVAILABLE",
        "docker_image_target": "axo-backend-c166:base",
        "constraint_target": {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none"},
        "observed_docker_info_exit_code": int(d_info.returncode),
        "observed_error": (d_info.stderr or d_info.stdout or "").strip()[:400],
        "host_service_observations": [
            "Docker Desktop.exe launched and docker desktop start exited 0",
            "docker desktop status subsequently exited 1 (Could not retrieve status)",
            "wsl --list -v showed docker-desktop Stopped; com.docker.service Stopped",
            "named pipe npipe:////./pipe/dockerDesktopLinuxEngine unavailable",
        ],
        "offline_linux_llama_archive_present": LINUX_LLAMA_ARCHIVE.is_file(),
        "offline_linux_llama_archive_sha256": _sha256_file(LINUX_LLAMA_ARCHIVE) if LINUX_LLAMA_ARCHIVE.is_file() else None,
        "cgroup_peak_mib": None,
        "oom_count": None,
        "non_equivalency_notice": (
            "Linux 4c/4G container execution did not run because the Docker daemon failed to start. "
            "Windows host RSS and latency below MUST NOT be equated with Linux cgroup memory.peak."
        ),
    }

    p12_cases = {c["case_id"]: c for c in json.loads(P12_LOCK.read_text(encoding="utf-8"))["cases"]}
    slm_10_prompt = p12_cases["P12L-SLM-10"]["text"]
    slm_06_prompt = p12_cases["P12L-SLM-06"]["text"]

    db_file = SCRATCH_DIR / "ws_k_runtime.db"
    cache_db = SCRATCH_DIR / "ws_k_cache.db"
    port = 18816
    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env.update(
        {
            "ALGOSIM_DISABLE_DOTENV": "1",
            "ALLOW_LIVE_AI": "0",
            "GEMINI_API_KEY": "",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HYBRID_ROUTE_MODE": "local-only-scoped",
            "HYBRID_LOCAL_FIRST": "1",
            "AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental",
            "AXO_CONSTRUCTION_SEARCH_ENGINE": "optimized",
            "AXO_CONSTRUCTION_EXECUTION": "inline",
            "AXO_CONSTRUCTION_EXECUTION_MODE": "inline",
            "AXO_SIMULATION_FIRST_MODE": "on",
            "ALGOSIM_TEACHER_SIGNUP_CODE": "MA-GIAO-VIEN-TEST",
            "LOCAL_SLM_CACHE_DIR": str(SLM_CACHE_DIR),
            "LOCAL_SLM_MODEL": "p11-r2-mixed-q5_k_m",
            "LOCAL_SLM_WIRE_FORMAT": "bounded_fallback_r2_v10",
            "LOCAL_SLM_RECOVERY_MODE": "same_model_bounded",
            "LOCAL_SLM_RUNTIME_PROFILE": "p4",
            "LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC": str(P11_SPEC),
            "LOCAL_SLM_MODEL_PATH": str(P11_GGUF),
            "DATABASE_URL": f"sqlite:///{db_file.as_posix()}",
            "ALGOSIM_CACHE_DB": str(cache_db),
        }
    )

    t_boot0 = time.perf_counter()
    proc = subprocess.Popen(
        [str(PY_BIN), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    peak_uvicorn_ws = 0.0
    peak_llama_ws = 0.0
    peak_combined_ws = 0.0
    saw_llama_pids: set[int] = set()
    cached_py_pids: list[int] | None = None

    def _uvicorn_tree_pids() -> list[int]:
        nonlocal cached_py_pids
        if cached_py_pids is not None:
            return cached_py_pids
        try:
            raw = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"Get-CimInstance Win32_Process | Where-Object {{ $_.ParentProcessId -eq {proc.pid} -or $_.ProcessId -eq {proc.pid} }} | Select-Object -ExpandProperty ProcessId",
                ],
                text=True,
                timeout=8,
            )
            pids = [int(ln.strip()) for ln in raw.splitlines() if ln.strip().isdigit()]
            if len(pids) > 1:
                cached_py_pids = sorted(set(pids))
                return cached_py_pids
        except Exception:
            pass
        return [int(proc.pid)] if proc.pid else []

    def _sample_resources() -> dict[str, Any]:
        nonlocal peak_uvicorn_ws, peak_llama_ws, peak_combined_ws
        umems = [m for m in (_proc_mem(p) for p in _uvicorn_tree_pids()) if m is not None]
        lpids = [p for p in _list_llama_pids() if p not in pre_llama]
        saw_llama_pids.update(lpids)
        lmems = [m for m in (_proc_mem(p) for p in lpids) if m is not None]
        uws = round(sum(float(m.get("peak_working_set_mib") or 0.0) for m in umems), 2)
        lws = round(sum(float(m.get("peak_working_set_mib") or 0.0) for m in lmems), 2)
        u_cpu = round(sum(float(m.get("cpu_time_ms") or 0.0) for m in umems), 2)
        u_summary = {
            "pids": [m["pid"] for m in umems],
            "working_set_mib": round(sum(float(m.get("working_set_mib") or 0.0) for m in umems), 2),
            "peak_working_set_mib": uws,
            "private_commit_mib": round(sum(float(m.get("private_commit_mib") or 0.0) for m in umems), 2),
            "cpu_time_ms": u_cpu,
        }
        peak_uvicorn_ws = max(peak_uvicorn_ws, uws)
        peak_llama_ws = max(peak_llama_ws, lws)
        peak_combined_ws = max(peak_combined_ws, round(uws + lws, 2))
        return {"uvicorn": u_summary, "llama_processes": lmems}

    win_report: dict[str, Any] = {}
    try:
        # 1. Cold start wait -> /api/health
        deadline = time.perf_counter() + 90.0
        health_body: Any = None
        anon = _HttpSession(base_url)
        while time.perf_counter() < deadline:
            if proc.poll() is not None:
                err_txt = (proc.stderr.read() if proc.stderr else "")[-1200:]
                raise RuntimeError(f"uvicorn exited early ({proc.returncode}): {err_txt}")
            try:
                st, _h, b = anon.request("GET", "/api/health", timeout=5.0)
                if st == 200:
                    health_body = b
                    break
            except Exception:
                time.sleep(0.15)
        assert health_body is not None, "Timed out waiting for /api/health"
        cold_start_ms = round((time.perf_counter() - t_boot0) * 1000.0, 2)
        cold_mem = _sample_resources()

        # Activate accounts directly inside scratch SQLite DB so role enforcement is active
        stu = _HttpSession(base_url)
        tch = _HttpSession(base_url)
        pwd = "AxoRuntimeTest!2026"
        s_reg = stu.request(
            "POST", "/api/auth/register", {"email": "wk.student@axo.test", "displayName": "WK Student", "password": pwd}
        )
        t_reg = tch.request(
            "POST",
            "/api/auth/register",
            {
                "email": "wk.teacher@axo.test",
                "displayName": "WK Teacher",
                "password": pwd,
                "role": "teacher",
                "teacherCode": "MA-GIAO-VIEN-TEST",
            },
        )
        assert s_reg[0] == 200 and t_reg[0] == 200, f"register failed: s_reg={s_reg}, t_reg={t_reg}"
        subprocess.run(
            [
                str(PY_BIN),
                "-c",
                (
                    "import app.persistence.db as d, app.persistence.classroom_models as cm, app.accounts.router as r; "
                    "db = d.SessionLocal(); "
                    "[setattr(r._ensure_user_meta_row(db, u.id), 'status', 'active') or "
                    "setattr(r._ensure_user_meta_row(db, u.id), 'custom_daily_limit', 1000) "
                    "for u in db.query(cm.User).all()]; db.commit(); db.close()"
                ),
            ],
            env=env,
            cwd=str(BACKEND_DIR),
            check=True,
        )
        assert stu.request("POST", "/api/auth/login", {"email": "wk.student@axo.test", "password": pwd})[0] == 200
        assert tch.request("POST", "/api/auth/login", {"email": "wk.teacher@axo.test", "password": pwd})[0] == 200

        # 2. Warm Parser-only Numeric (Teacher MISS -> Student HIT) & Reverse Order (Student MISS -> Teacher HIT)
        p_num_a = (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
            "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
        )
        p_num_b = (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, "
            "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
        )
        t0 = time.perf_counter()
        st_ta, hd_ta, bd_ta = tch.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_num_a}})
        t_miss_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        t0 = time.perf_counter()
        st_sa, hd_sa, bd_sa = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_num_a}})
        s_hit_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t0 = time.perf_counter()
        st_sb, hd_sb, bd_sb = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_num_b}})
        s_miss_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        t0 = time.perf_counter()
        st_tb, hd_tb, bd_tb = tch.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_num_b}})
        t_hit_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _sample_resources()

        role_isolation = {
            "teacher_miss_then_student_hit": {
                "teacher_status": st_ta,
                "teacher_cache": hd_ta.get("x-algosim-cache"),
                "teacher_has_answers": bool((bd_ta.get("route_d") or {}).get("answers")),
                "teacher_ms": t_miss_ms,
                "student_status": st_sa,
                "student_cache": hd_sa.get("x-algosim-cache"),
                "student_cache_control": hd_sa.get("cache-control"),
                "student_vary": hd_sa.get("vary"),
                "student_leaks": _scan_student_answer_leak(bd_sa, ("2a√5/5", "2√5/5", "√5/5")),
                "student_ms": s_hit_ms,
            },
            "student_miss_then_teacher_hit": {
                "student_status": st_sb,
                "student_cache": hd_sb.get("x-algosim-cache"),
                "student_leaks": _scan_student_answer_leak(bd_sb, ("2a√5/5", "2√5/5", "√5/5")),
                "student_ms": s_miss_ms,
                "teacher_status": st_tb,
                "teacher_cache": hd_tb.get("x-algosim-cache"),
                "teacher_has_answers": bool((bd_tb.get("route_d") or {}).get("answers")),
                "teacher_ms": t_hit_ms,
            },
            "cross_request_leakage_count": (
                len(_scan_student_answer_leak(bd_sa, ("2a√5/5", "2√5/5", "√5/5")))
                + len(_scan_student_answer_leak(bd_sb, ("2a√5/5", "2√5/5", "√5/5")))
                + (0 if (bd_ta.get("route_d") or {}).get("answers") and (bd_tb.get("route_d") or {}).get("answers") else 1)
            ),
        }

        # 3. F4 Simulation-First Illustrative (Student) & Refusal (separated)
        p_f4 = (
            "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', "
            "N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP)."
        )
        t0 = time.perf_counter()
        st_f4, _, bd_f4 = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_f4}})
        f4_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        p_ref = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tìm khoảng cách từ A đến mặt phẳng (SBC)."
        t0 = time.perf_counter()
        st_ref, _, bd_ref = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": p_ref}})
        ref_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        # 4. Real Local SLM + Bounded Fallback over HTTP (student)
        slm_probes: list[dict[str, Any]] = []
        for pid, prompt in (("P12L-SLM-10", slm_10_prompt), ("P12L-SLM-06", slm_06_prompt)):
            t0 = time.perf_counter()
            st_s, _, bd_s = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": prompt}})
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            mem_snap = _sample_resources()
            rd = bd_s.get("route_d") or {}
            slm_probes.append(
                {
                    "probe_id": pid,
                    "http_status": st_s,
                    "route_d_status": rd.get("status"),
                    "extraction_mode": rd.get("extraction_mode"),
                    "slm_inference_calls": rd.get("slm_inference_calls"),
                    "wire_fallback_attempted": rd.get("wire_fallback_attempted"),
                    "wire_fallback_recovered": rd.get("wire_fallback_recovered"),
                    "latency_ms": ms,
                    "student_leaks": _scan_student_answer_leak(bd_s),
                    "llama_server_active_count": len(mem_snap["llama_processes"]),
                }
            )

        # 5. Concurrency 1 / 2 / 4 workers (mixed unique warm workload, alternating student/teacher)
        base_conc_prompts = [
            ("student", p_num_a, True),
            ("teacher", p_num_a, True),
            ("student", p_num_b, True),
            ("teacher", p_num_b, True),
            ("student", p_f4, True),
            ("student", p_ref, False),
        ]
        concurrency_stats: dict[str, Any] = {}
        for workers, n_req in ((1, 6), (2, 8), (4, 12)):
            tasks = [base_conc_prompts[i % len(base_conc_prompts)] for i in range(n_req)]

            def _run_one(item: tuple[str, str, bool]) -> dict[str, Any]:
                role, pr, exp_served = item
                sess = stu.clone() if role == "student" else tch.clone()
                t_req0 = time.perf_counter()
                st, _, bd = sess.request("POST", "/api/analyze", {"input": {"type": "text", "content": pr}})
                lat = round((time.perf_counter() - t_req0) * 1000.0, 2)
                rd = bd.get("route_d") or {}
                leaks = _scan_student_answer_leak(bd) if role == "student" else []
                t_missing = (role == "teacher" and exp_served and not rd.get("answers"))
                return {
                    "http_ok": st == 200,
                    "status_match": rd.get("status") == ("SERVED" if exp_served else "REFUSED"),
                    "leak": bool(leaks) or t_missing,
                    "latency_ms": lat,
                }

            t_wall0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as ex:
                rows = list(ex.map(_run_one, tasks))
            wall_s = max(1e-6, time.perf_counter() - t_wall0)
            _sample_resources()
            lats = [r["latency_ms"] for r in rows]
            concurrency_stats[f"c{workers}"] = {
                "workers": workers,
                "requests": n_req,
                "wall_s": round(wall_s, 3),
                "throughput_req_s": round(n_req / wall_s, 2),
                "http_200_count": sum(1 for r in rows if r["http_ok"]),
                "status_match_count": sum(1 for r in rows if r["status_match"]),
                "cross_request_leaks": sum(1 for r in rows if r["leak"]),
                "p50_ms": _pctl(lats, 0.5),
                "p95_ms": _pctl(lats, 0.95),
            }

        # 6. Short-budget timeout + immediate recovery check
        uncached_prompt = (
            "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật AB = 3a, BC = 4a, "
            "SA vuông góc với (ABCD), SA = 5a. Tính thể tích khối chóp S.ABCD."
        )
        timeout_triggered = False
        try:
            stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": uncached_prompt}}, timeout=0.005)
        except Exception:
            timeout_triggered = True
        # Wait briefly and verify immediate healthy recovery on next request
        t0 = time.perf_counter()
        st_rec, _, bd_rec = stu.request("POST", "/api/analyze", {"input": {"type": "text", "content": uncached_prompt}}, timeout=30.0)
        rec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        final_mem = _sample_resources()

        win_report = {
            "platform": "win32_host_native",
            "offline_env": {
                "allow_live_ai": 0,
                "hybrid_route_mode": "local-only-scoped",
                "dynamic_construction_mode": "experimental",
                "simulation_first_mode": "on",
                "slm_model": "p11-r2-mixed-q5_k_m",
                "slm_wire_format": "bounded_fallback_r2_v10",
                "slm_runtime_profile": "p4",
            },
            "cold_start": {
                "boot_to_health_200_ms": cold_start_ms,
                "health_ok": bool(isinstance(health_body, dict) and (health_body.get("ok") or health_body.get("status"))),
                "initial_uvicorn_mem": cold_mem.get("uvicorn"),
            },
            "single_request_probes_ms": {
                "parser_numeric_teacher_miss_ms": t_miss_ms,
                "parser_numeric_student_hit_ms": s_hit_ms,
                "f4_illustrative_student_ms": f4_ms,
                "f4_scene_cfg": ((bd_f4.get("route_d") or {}).get("scene_configuration") or {}).get("kind"),
                "f4_status": (bd_f4.get("route_d") or {}).get("status"),
                "refusal_underdetermined_ms": ref_ms,
                "refusal_status": (bd_ref.get("route_d") or {}).get("status"),
                "refusal_code": ((bd_ref.get("route_d") or {}).get("refusal") or {}).get("code"),
            },
            "slm_and_fallback_probes": slm_probes,
            "role_and_cache_isolation": role_isolation,
            "concurrency_matrix": concurrency_stats,
            "timeout_and_recovery": {
                "short_http_timeout_triggered": timeout_triggered,
                "immediate_recovery_http_status": st_rec,
                "immediate_recovery_route_d_status": (bd_rec.get("route_d") or {}).get("status"),
                "immediate_recovery_student_leaks": _scan_student_answer_leak(bd_rec),
                "immediate_recovery_ms": rec_ms,
            },
            "resources": {
                "peak_uvicorn_working_set_mib": round(peak_uvicorn_ws, 2),
                "peak_llama_working_set_mib": round(peak_llama_ws, 2),
                "peak_combined_working_set_mib": round(peak_combined_ws, 2),
                "final_uvicorn": final_mem.get("uvicorn"),
                "observed_llama_pids_count": len(saw_llama_pids),
                "uvicorn_cpu_time_ms": (final_mem.get("uvicorn") or {}).get("cpu_time_ms"),
            },
        }
    finally:
        if os.name == "nt" and proc.pid:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        time.sleep(0.5)
        shutil.rmtree(SCRATCH_DIR, ignore_errors=True)

    post_llama = set(_list_llama_pids())
    leaked_llama = sorted(post_llama - pre_llama)
    win_report["resources"]["leaked_llama_workers_after_teardown"] = len(leaked_llama)

    report = {
        "schema": "workstream-k-runtime-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "linux_4c4g_docker": linux_docker_section,
        "windows_host_integrated_runtime": win_report,
        "verdict": {
            "linux_4c4g_status": linux_docker_section["status"],
            "windows_host_runtime_passed": bool(
                role_isolation["cross_request_leakage_count"] == 0
                and all(v["cross_request_leaks"] == 0 and v["http_200_count"] == v["requests"] for v in concurrency_stats.values())
                and len(leaked_llama) == 0
                and win_report["timeout_and_recovery"]["immediate_recovery_route_d_status"] == "SERVED"
            ),
            "orphan_llama_after_teardown": len(leaked_llama),
        },
    }
    _assert_zero_paths(report, "workstream_k_runtime_qualification.json")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["verdict"], ensure_ascii=False))
    print(f"ORPHAN_LLAMA={len(leaked_llama)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
