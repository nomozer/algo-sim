# -*- coding: utf-8 -*-
"""Mixed workload on ONE real backend: Model 1 inference + construction workers + light routes (evaluation tooling).

N analyze clients loop over a mix of parser-only and Model-1-required texts; the first number of every request is
changed so neither the response cache nor Model 1's per-text cache answers (answers are not scored here). Meanwhile `/api/health` and
`/api/auth/me` are polled; their latency idle vs under load is the light-route gate. The process tree is sampled
(memory, CPU, non-loopback TCP) and the netguard log is read at the end.

usage: python mixed_load.py --manifest M --out OUT.json [--clients 4] [--seconds 120] [--dyn experimental]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import tempfile
import threading
import time
from pathlib import Path

from http_acceptance import Backend, Sampler, summ  # noqa: E402  (same folder)


def poll(be: Backend, path: str, stop: threading.Event, out: list[float], errors: list[int], period: float = 0.25):
    import urllib.request
    while not stop.is_set():
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{be.port}{path}")
            with be.opener.open(req, timeout=30) as r:
                r.read()
                if r.status != 200:
                    errors.append(r.status)
        except Exception:
            errors.append(-1)
        out.append((time.perf_counter() - t0) * 1000.0)
        stop.wait(period)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--clients", type=int, default=4)
    ap.add_argument("--seconds", type=float, default=120.0)
    ap.add_argument("--dyn", default="experimental")
    ap.add_argument("--mode", default="local-only-scoped")
    ap.add_argument("--slm-ids", required=True, help="case ids that need Model 1")
    ap.add_argument("--det-ids", required=True, help="case ids served by the parser")
    ap.add_argument("--extra-env", default="")
    a = ap.parse_args()

    m = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    by_id = {c["case_id"]: c for c in m["valid_cases"]}
    slm = [by_id[i]["original_input"] for i in a.slm_ids.split(",")]
    det = [by_id[i]["original_input"] for i in a.det_ids.split(",")]
    env = {"HYBRID_ROUTE_MODE": a.mode, "AXO_DYNAMIC_CONSTRUCTION_MODE": a.dyn}
    for kv in filter(None, a.extra_env.split(",")):
        k, v = kv.split("=", 1); env[k] = v
    work = Path(tempfile.mkdtemp(prefix="lfca-load-", dir=os.environ.get("LFCA_WORKDIR") or None))
    be = Backend(env, work, "load")
    be.start()
    sampler = Sampler(be.proc.pid); sampler.start()

    # idle baseline for the light routes
    stop = threading.Event()
    idle_h, idle_a, e1, e2 = [], [], [], []
    th = [threading.Thread(target=poll, args=(be, "/api/health", stop, idle_h, e1), daemon=True),
          threading.Thread(target=poll, args=(be, "/api/auth/me", stop, idle_a, e2), daemon=True)]
    for t in th: t.start()
    time.sleep(15); stop.set()
    for t in th: t.join()

    # warm Model 1 once (cold start measured separately by the Tier D runs)
    be.post("/api/analyze", {"input": {"type": "text", "content": slm[0]}})

    stop = threading.Event()
    load_h, load_a, eh, ea = [], [], [], []
    pollers = [threading.Thread(target=poll, args=(be, "/api/health", stop, load_h, eh), daemon=True),
               threading.Thread(target=poll, args=(be, "/api/auth/me", stop, load_a, ea), daemon=True)]
    results: list[dict] = []
    lock = threading.Lock()
    counter = [0]

    def client(idx: int):
        rnd = random.Random(idx)
        end = time.time() + a.seconds
        while time.time() < end:
            kind = "slm" if rnd.random() < 0.5 else "det"
            base = rnd.choice(slm if kind == "slm" else det)
            with lock:
                counter[0] += 1; n = counter[0]
            # a different number each request: the response cache AND Model 1's own per-text cache both miss
            text = re.sub(r"(?<![\w√'])\d+(?![\w,√])", lambda mm: str(2 + (int(mm.group(0)) + n) % 17), base, count=1)
            st, body, hdr, ms = be.post("/api/analyze", {"input": {"type": "text", "content": text}}, timeout=300)
            rd = (body or {}).get("route_d") or {}
            env_ = (body or {}).get("envelope") or {}
            dc = env_.get("dynamic_construction") if isinstance(env_, dict) else None
            with lock:
                results.append({"kind": kind, "status": st, "served": rd.get("status") == "SERVED", "ms": round(ms, 1),
                                "cache": hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache"),
                                "reason": (rd.get("refusal") or {}).get("code") or (body or {}).get("reason_code"),
                                "dyn": None if dc is None else dc.get("status", "ATTACHED")})

    for t in pollers: t.start()
    t0 = time.time()
    clients = [threading.Thread(target=client, args=(i,), daemon=True) for i in range(a.clients)]
    for t in clients: t.start()
    for t in clients: t.join()
    wall = time.time() - t0
    stop.set()
    for t in pollers: t.join()
    sampler.stop_ev.set(); sampler.join(timeout=90)
    be.stop()
    netlog = [json.loads(x) for x in be.netlog.read_text(encoding="utf-8").splitlines()] if be.netlog.exists() else []
    s_slm = [r for r in results if r["kind"] == "slm"]; s_det = [r for r in results if r["kind"] == "det"]
    out = {
        "schema": "axo-lfca-mixed-load/1", "env": env, "clients": a.clients, "seconds": a.seconds, "wall_s": round(wall, 1),
        "requests": len(results), "served": sum(r["served"] for r in results),
        "http_status_histogram": {str(k): sum(1 for r in results if r["status"] == k) for k in sorted({r["status"] for r in results})},
        "refusal_histogram": {str(k): sum(1 for r in results if r["reason"] == k) for k in sorted({str(r["reason"]) for r in results if not r["served"]})},
        "cache_header_histogram": {str(k): sum(1 for r in results if r["cache"] == k) for k in sorted({str(r["cache"]) for r in results})},
        "dynamic_construction_histogram": {str(k): sum(1 for r in results if r["dyn"] == k) for k in sorted({str(r["dyn"]) for r in results})},
        "throughput_served_per_min": round(sum(r["served"] for r in results) / wall * 60, 1),
        "latency_model1_ms": summ([r["ms"] for r in s_slm]), "latency_parser_ms": summ([r["ms"] for r in s_det]),
        "health_idle_ms": summ(idle_h), "health_under_load_ms": summ(load_h), "health_errors_under_load": len(eh),
        "auth_me_idle_ms": summ(idle_a), "auth_me_under_load_ms": summ(load_a), "auth_errors_under_load": len(ea),
        "resources": sampler.summary(),
        "network_boundary": {"netguard_blocked_attempts": len(netlog), "non_loopback_tcp_connection_count": len(sampler.remote)},
    }
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("requests", "served", "http_status_histogram", "throughput_served_per_min", "latency_model1_ms",
                                          "latency_parser_ms", "health_idle_ms", "health_under_load_ms", "auth_me_under_load_ms")}, ensure_ascii=False))
    print(json.dumps(out["resources"]), out["network_boundary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
