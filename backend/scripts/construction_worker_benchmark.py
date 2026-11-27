# -*- coding: utf-8 -*-
"""Construction worker isolation benchmark (run construction-worker-isolation).

One real uvicorn server per ARM (`<execution>:<K>`, e.g. `inline:2`, `process:2`). N clients POST
`/api/simulation/construction/analyze-text` (local parser → Hybrid → planner; accept3 texts, as `admission-bench`)
while a poller times `/api/health` (async) and `/api/auth/me` (sync + DB). Every (N, repetition) cell is reported, not
only an average. Memory is read from OUTSIDE the server (this process samples the whole server process tree: the venv
launcher, the API interpreter and every spawned worker), so the measurement does not run in the server's GIL.

    python scripts/construction_worker_benchmark.py load --arms inline:2 process:1 process:2 process:4 \
        --clients 1 2 4 8 16 --reps 5 --write <file>
    python scripts/construction_worker_benchmark.py ipc --write <file>        # in-process: inline vs worker, same inputs

Memory: Windows reads PeakWorkingSetSize / WorkingSetSize per process; Linux reads VmHWM / RSS and, when present,
PSS (`smaps_rollup`) and the cgroup's `memory.peak`. A sum of per-process PEAKS is an upper bound (peaks at different
times); `sampled_tree_peak_mb` is the largest simultaneous sum seen by the 250 ms sampler.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import construction_production_hardening as CPH  # noqa: E402  (ALLOW_LIVE_AI=0, backend on sys.path)

BACKEND = SCRIPTS.parent


# ------------------------------------------------------------------------------------------------ process-tree memory
def _tree(root: int) -> list[int]:
    """`root` and all its descendants."""
    parent: dict[int, int] = {}
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class PE(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                        ("szExeFile", ctypes.c_char * 260)]

        k32 = ctypes.windll.kernel32
        k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        snap = k32.CreateToolhelp32Snapshot(0x2, 0)
        e = PE()
        e.dwSize = ctypes.sizeof(PE)
        ok = k32.Process32First(snap, ctypes.byref(e))
        while ok:
            parent[e.th32ProcessID] = e.th32ParentProcessID
            ok = k32.Process32Next(snap, ctypes.byref(e))
        k32.CloseHandle(snap)
    else:
        for d in Path("/proc").iterdir():
            if d.name.isdigit():
                try:
                    parent[int(d.name)] = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
                except (OSError, ValueError, IndexError):
                    pass
    out, todo = [], [root]
    while todo:
        p = todo.pop()
        out.append(p)
        todo += [c for c, pp in parent.items() if pp == p and c != p]
    return out


def _mem(pid: int) -> dict[str, Any] | None:
    """{ws_mb, peak_mb, cpu_s[, pss_mb]} of one process, or None if gone."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

        k32 = ctypes.windll.kernel32
        k32.OpenProcess.restype = wintypes.HANDLE
        h = k32.OpenProcess(0x0400 | 0x0010, False, pid)
        if not h:
            return None
        try:
            c = PMC()
            c.cb = ctypes.sizeof(PMC)
            k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            if not k32.K32GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
                return None
            ft = [wintypes.FILETIME() for _ in range(4)]
            k32.GetProcessTimes(h, *[ctypes.byref(f) for f in ft])
            cpu = sum((f.dwHighDateTime << 32 | f.dwLowDateTime) for f in ft[2:]) / 1e7
            return {"ws_mb": round(c.WorkingSetSize / 2**20, 1), "peak_mb": round(c.PeakWorkingSetSize / 2**20, 1), "cpu_s": round(cpu, 2)}
        finally:
            k32.CloseHandle(h)
    try:
        st = {ln.split(":")[0]: ln.split()[1] for ln in Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in ln and len(ln.split()) > 1}
        f = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        out = {"ws_mb": round(int(st["VmRSS"]) / 1024, 1), "peak_mb": round(int(st["VmHWM"]) / 1024, 1),
               "cpu_s": round((int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK"), 2)}
        try:
            for ln in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
                if ln.startswith("Pss:"):
                    out["pss_mb"] = round(int(ln.split()[1]) / 1024, 1)
        except OSError:
            pass
        return out
    except (OSError, KeyError, ValueError, IndexError):
        return None


def _cgroup_peak_mb() -> float | None:
    for p in ("/sys/fs/cgroup/memory.peak", "/sys/fs/cgroup/memory/memory.max_usage_in_bytes"):
        try:
            return round(int(Path(p).read_text().strip()) / 2**20, 1)
        except (OSError, ValueError):
            continue
    return None


class TreeSampler(threading.Thread):
    def __init__(self, root: int) -> None:
        super().__init__(daemon=True)
        self.root, self.stop, self.peak_sum, self.peak_pss, self.max_procs = root, threading.Event(), 0.0, 0.0, 0
        self.last: dict[int, dict[str, Any]] = {}

    def run(self) -> None:
        while not self.stop.is_set():
            ms = {p: m for p in _tree(self.root) if (m := _mem(p))}
            self.last.update(ms)
            self.peak_sum = max(self.peak_sum, sum(m["ws_mb"] for m in ms.values()))
            self.peak_pss = max(self.peak_pss, sum(m.get("pss_mb", 0) for m in ms.values()))
            self.max_procs = max(self.max_procs, len(ms))
            time.sleep(0.25)


# ------------------------------------------------------------------------------------------------------------- load
def _texts() -> list[str]:
    from construction_policy_pipeline import DEFAULT_OUT, load_problems

    out = []
    for p in load_problems(Path(os.getenv("AXO_BENCH_CORPUS_DIR") or DEFAULT_OUT), "accept3"):
        gs = p["goal_specs"]
        q = CPH._GOAL_TEXT.get(gs[0]["goal_kind"]) if len(gs) == 1 and not p.get("pending") else None
        if q and (qt := q(gs[0]["operands"])):
            out.append(f"{p['problem_text']} {qt}")
    return out


def _stats(v: list[float]) -> dict[str, Any] | None:
    return {"p50": round(CPH._pct(v, 50), 1), "p95": round(CPH._pct(v, 95), 1), "max": round(max(v), 1), "n": len(v)} if v else None


def _cell(base: str, texts: list[str], n: int, per_client: int) -> dict[str, Any]:
    import httpx

    res, light, lock, stop = [], {"health": [], "me": []}, threading.Lock(), threading.Event()
    url = f"{base}/api/simulation/construction/analyze-text"

    def client(i: int) -> None:
        with httpx.Client(timeout=60) as c:
            for j in range(per_client):
                t0 = time.perf_counter()
                r = c.post(url, json={"problem_text": texts[(i * per_client + j) % len(texts)]})
                body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                with lock:
                    res.append({"status": r.status_code, "ms": (time.perf_counter() - t0) * 1000.0,
                                "reason": body.get("reason_code") if r.status_code >= 500 else None,
                                "answer": body.get("answer") if r.status_code == 200 else None})

    def poller() -> None:
        with httpx.Client(timeout=60) as c:
            while not stop.is_set():
                for key, path in (("health", "/api/health"), ("me", "/api/auth/me")):
                    t0 = time.perf_counter()
                    c.get(f"{base}{path}")
                    light[key].append((time.perf_counter() - t0) * 1000.0)
                time.sleep(0.02)

    pt = threading.Thread(target=poller)
    pt.start()
    t_all = time.perf_counter()
    th = [threading.Thread(target=client, args=(i,)) for i in range(n)]
    [t.start() for t in th]
    [t.join() for t in th]
    wall = time.perf_counter() - t_all
    stop.set()
    pt.join()
    t_rec = time.perf_counter()
    rec = httpx.post(url, json={"problem_text": texts[0]}, timeout=60)
    ok = [r["ms"] for r in res if r["status"] in (200, 422)]
    rej = [r for r in res if r["status"] >= 500]
    return {
        "clients": n, "requests": len(res), "wall_s": round(wall, 3), "served_200": sum(r["status"] == 200 for r in res),
        "refused_422": sum(r["status"] == 422 for r in res), "infra_5xx": len(rej),
        "infra_by_status_reason": sorted({f"{r['status']}:{r['reason']}" for r in rej}),
        "other_status": sorted({r["status"] for r in res if r["status"] not in (200, 422) and r["status"] < 500}),
        "accepted_throughput_rps": round(len(ok) / wall, 2), "accepted_latency_ms": _stats(ok),
        "light_route_ms": {k: _stats(v) for k, v in light.items()},
        "recovery_first_request": {"status": rec.status_code, "ms": round((time.perf_counter() - t_rec) * 1000.0, 1)},
        "served_answers": sorted({str(r["answer"]) for r in res if r["answer"]}),
    }


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def cmd_load(args: argparse.Namespace) -> None:
    import httpx

    texts = _texts()
    arms = []
    for spec in args.arms:
        execution, k = spec.split(":")
        port = _free_port()
        env = {**os.environ, "AXO_CONSTRUCTION_ROUTES": "open", "AXO_CONSTRUCTION_EXECUTION": execution,
               "AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES": k, "ALLOW_LIVE_AI": "0", "GEMINI_API_KEY": "", "PYTHONIOENCODING": "utf-8"}
        t_boot = time.perf_counter()
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                               cwd=str(BACKEND), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"
        sampler = TreeSampler(srv.pid)
        arm: dict[str, Any] = {"arm": spec, "execution": execution, "capacity": int(k), "cells": []}
        try:
            for _ in range(480):
                try:
                    if httpx.get(f"{base}/api/health", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.25)
            arm["boot_to_health_s"] = round(time.perf_counter() - t_boot, 2)  # includes worker pre-spawn (lifespan) when process
            sampler.start()
            idle_tree = {p: m for p in _tree(srv.pid) if (m := _mem(p))}
            arm["idle_tree"] = {"processes": len(idle_tree), "ws_sum_mb": round(sum(m["ws_mb"] for m in idle_tree.values()), 1),
                                "per_process_ws_mb": sorted(m["ws_mb"] for m in idle_tree.values())}
            t0 = time.perf_counter()
            r0 = httpx.post(f"{base}/api/simulation/construction/analyze-text", json={"problem_text": texts[0]}, timeout=60)
            arm["first_construction_request"] = {"status": r0.status_code, "ms": round((time.perf_counter() - t0) * 1000.0, 1)}
            idle: dict[str, list[float]] = {"health": [], "me": []}
            with httpx.Client(timeout=30) as c:
                for _ in range(60):
                    for key, path in (("health", "/api/health"), ("me", "/api/auth/me")):
                        t1 = time.perf_counter()
                        c.get(f"{base}{path}")
                        idle[key].append((time.perf_counter() - t1) * 1000.0)
            arm["idle_light_route_ms"] = {k2: _stats(v) for k2, v in idle.items()}
            for rep in range(1, args.reps + 1):
                for n in args.clients:
                    cell = _cell(base, texts, n, args.per_client)
                    cell["rep"] = rep
                    arm["cells"].append(cell)
                    print(json.dumps({"arm": spec, "rep": rep, "n": n, "health_p95": (cell["light_route_ms"]["health"] or {}).get("p95"),
                                      "acc_p50": (cell["accepted_latency_ms"] or {}).get("p50"), "5xx": cell["infra_5xx"]}), flush=True)
            tree = {p: m for p in _tree(srv.pid) if (m := _mem(p))}
            arm["memory"] = {
                "sampled_tree_peak_ws_mb": round(sampler.peak_sum, 1), "sampled_tree_peak_pss_mb": round(sampler.peak_pss, 1) or None,
                "max_processes_seen": sampler.max_procs, "end_tree_processes": len(tree),
                "per_process_peak_mb": sorted((m["peak_mb"] for m in tree.values()), reverse=True),
                "sum_of_per_process_peaks_mb_upper_bound": round(sum(m["peak_mb"] for m in tree.values()), 1),
                "cgroup_peak_mb": _cgroup_peak_mb(),
            }
            arm["cpu_s_tree"] = round(sum(m["cpu_s"] for m in tree.values()), 2)
        finally:
            sampler.stop.set()
            pids_before = _tree(srv.pid)
            srv.terminate()
            try:
                srv.wait(timeout=20)
            except subprocess.TimeoutExpired:
                srv.kill()
            time.sleep(2.0)
            # Windows `terminate` is a hard kill of the launcher: report survivors instead of assuming none
            arm["after_terminate_survivors"] = [p for p in pids_before if _mem(p) is not None]
            for p in arm["after_terminate_survivors"]:
                subprocess.run(["taskkill", "/F", "/PID", str(p)] if os.name == "nt" else ["kill", "-9", str(p)], capture_output=True)
        arms.append(arm)
    CPH._write(args.write, {"schema": "construction-worker-benchmark/1",
                            "host": {"platform": sys.platform, "python": sys.version.split()[0], "cpu_count": os.cpu_count(), "in_container": Path("/.dockerenv").exists()},
                            "server": "1 uvicorn process per arm; default AnyIO threadpool", "route": "POST /api/simulation/construction/analyze-text",
                            "texts": len(texts), "per_client": args.per_client, "reps": args.reps, "arms": arms})


# --------------------------------------------------------------------------------------------------------------- ipc
def cmd_ipc(args: argparse.Namespace) -> None:
    """Same verified inputs, inline vs one warm worker: identical outputs (exactness) and the per-job IPC overhead."""
    import pickle

    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction import integration as I
    from app.simulation.construction.worker_pool import WorkerPool

    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    payloads = []
    for t in _texts()[: args.limit]:
        lp = parse_geometry_problem_locally(t)
        if lp.status == "LOCAL_PARSE_COMPLETE" and isinstance(lp.payload, dict):
            payloads.append(lp.payload)
    wp = WorkerPool(1)
    t0 = time.perf_counter()
    wp.warm()
    cold_ms = (time.perf_counter() - t0) * 1000.0
    rows, ipc = [], []
    for p in payloads:
        a0 = time.perf_counter()
        inline = I._hook_work(p, p["problem_text"], "ipc", 3)
        inline_ms = (time.perf_counter() - a0) * 1000.0
        b0 = time.perf_counter()
        proc = wp.submit(I._hook_work, p, p["problem_text"], "ipc", 3).result()
        proc_ms = (time.perf_counter() - b0) * 1000.0
        same = repr(_strip_ms(inline)) == repr(_strip_ms(proc))  # types, order and values; pickle bytes differ by memo sharing
        rows.append({"problem": p.get("problem_text", "")[:60], "status": inline.get("status"), "identical": same,
                     "inline_ms": round(inline_ms, 1), "process_ms": round(proc_ms, 1), "result_bytes": len(pickle.dumps(proc))})
        ipc.append(proc_ms - inline_ms)
    wp.shutdown()
    CPH._write(args.write, {"schema": "construction-ipc-exactness/1", "jobs": len(rows), "identical": sum(r["identical"] for r in rows),
                            "worker_cold_start_ms": round(cold_ms, 1), "ipc_overhead_ms": _stats(ipc), "rows": rows})


def _strip_ms(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: _strip_ms(v) for k, v in x.items() if not k.endswith("_ms")}
    if isinstance(x, (list, tuple)):
        return [_strip_ms(v) for v in x]
    return x


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ld = sub.add_parser("load")
    ld.add_argument("--arms", nargs="+", default=["inline:2", "process:2"])
    ld.add_argument("--clients", nargs="+", type=int, default=[2, 4, 8, 16])
    ld.add_argument("--per-client", type=int, default=8)
    ld.add_argument("--reps", type=int, default=5)
    ld.add_argument("--write")
    ip = sub.add_parser("ipc")
    ip.add_argument("--limit", type=int, default=40)
    ip.add_argument("--write")
    args = ap.parse_args()
    {"load": cmd_load, "ipc": cmd_ipc}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
