# -*- coding: utf-8 -*-
"""Linux Model 1 + Model 2 runtime acceptance, run INSIDE the backend container (evaluation tooling).

The container is started with `--network none`; this script starts the product's own uvicorn on 127.0.0.1 with the
netguard first on PYTHONPATH, bootstraps an admin on the throwaway SQLite DB with `scripts/manage_admin.py`, drives the
real `POST /api/analyze`, and scores served answers with the independent `scene_oracle.py`.

Model 1 inference is counted only when neither the route cache (`X-Algosim-Cache: hit`) nor the in-process Model 1
extraction cache (`slm_grounding_envelope.cache_hit`, an LRU only a process restart clears) answered: both replay the
original telemetry. The server is restarted before every rep; the first Model 1 request of a rep is its cold sample.
Model 2 calls are counted only on route-cache misses. Memory = cgroup v2 `memory.peak`/`memory.current`.

Protocol: `../LINUX_RUNTIME_PREREGISTRATION.md`. Output: one JSON with per-row data.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import signal
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from pathlib import Path

PORT = 8000
BASE = f"http://127.0.0.1:{PORT}"


def pct(xs, p):
    if not xs:
        return None
    xs = sorted(xs); k = (len(xs) - 1) * p / 100.0; f = int(k); c = min(f + 1, len(xs) - 1)
    return round(xs[f] + (xs[c] - xs[f]) * (k - f), 1)


def summ(xs):
    return {"n": len(xs), "p50": pct(xs, 50), "p95": pct(xs, 95), "max": round(max(xs), 1) if xs else None,
            "mean": round(statistics.fmean(xs), 1) if xs else None}


def cg(name):
    try:
        return int(Path(f"/sys/fs/cgroup/{name}").read_text().split()[0])
    except Exception:
        return None


def llama_pids():
    out = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if "llama-server" in (p / "cmdline").read_bytes().decode("utf-8", "replace"):
                    out.append(int(p.name))
            except OSError:
                pass
    return out


class Client:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def call(self, path, payload=None, timeout=300):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(BASE + path, data=data, method="POST" if data else "GET",
                                     headers={"Content-Type": "application/json"})
        t0 = time.perf_counter()
        try:
            with self.op.open(req, timeout=timeout) as r:
                raw, st, hdr = r.read(), r.status, dict(r.headers)
        except urllib.error.HTTPError as e:
            raw, st, hdr = e.read(), e.code, dict(e.headers)
        ms = (time.perf_counter() - t0) * 1000.0
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}
        return st, body, hdr, ms


def row(oracle, case, kind, st, body, hdr, ms):
    rd = body.get("route_d") or {}
    env = body.get("envelope") or {}
    tel = rd.get("adaptive_telemetry") or {}
    sg = rd.get("slm_grounding_envelope") if isinstance(rd.get("slm_grounding_envelope"), dict) else {}
    cache = hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache")
    served = st == 200 and rd.get("status") == "SERVED"
    verified, num = False, None
    if served and kind == "positive":
        sv = oracle.validate(case, body)
        num = sv.get("numeric")
        num_ok = True if not case.get("metric_oracle") else bool(num and num.get("status") == "CORRECT")
        verified = sv.get("scene_validation") == "MATHEMATICALLY_VALID" and num_ok
    dc = env.get("dynamic_construction") if isinstance(env.get("dynamic_construction"), dict) else None
    m2 = (dc or {}).get("model2_policy") or {}
    hit = cache == "hit"
    slm = bool(sg.get("slm_invoked")) or tel.get("chosen_route") == "LOCAL_SLM_FALLBACK"
    slm_hit = bool(sg.get("cache_hit"))
    return {
        "case_id": case["case_id"], "kind": kind, "stratum": case.get("acceptance_stratum"), "http": st, "cache": cache,
        "served": served, "verified": verified,
        "wrong_served": bool(served and (kind != "positive" or not verified)),
        "reason_code": (rd.get("refusal") or {}).get("code") or body.get("reason_code") or body.get("error_code"),
        "route": tel.get("chosen_route"), "slm_route": slm, "slm_extraction_cache_hit": slm_hit,
        "model1_inference": bool(slm and not hit and not slm_hit),
        "attached": bool(env.get("alternative_plans")), "plans_count": (dc or {}).get("plans_count"),
        "agreement": (dc or {}).get("answer_agreement"),
        "model2_loaded": m2.get("loaded"), "model2_calls_reported": m2.get("policy_calls"),
        "model2_calls_executed": 0 if hit else int(m2.get("policy_calls") or 0), "model2_load_failure": m2.get("load_failure"),
        "server_total_ms": tel.get("total_ms"), "typed_fact_ai_ms": tel.get("typed_fact_ai_ms"),
        "hybrid_execution_ms": tel.get("hybrid_execution_ms"), "dyn_elapsed_ms": (dc or {}).get("elapsed_ms"),
        "ms": round(ms, 1), "numeric": (num or {}).get("status"),
    }


def summarize(rows):
    pos = [r for r in rows if r["kind"] == "positive"]
    neg = [r for r in rows if r["kind"] == "negative"]
    miss = [r for r in rows if r["cache"] != "hit"]
    return {
        "n": len(rows), "positives_verified": sum(r["verified"] for r in pos), "positives": len(pos),
        "wrong_served": sum(r["wrong_served"] for r in rows if r["kind"] != "oos"),
        "negatives_refused": sum(not r["served"] for r in neg), "negatives": len(neg),
        "model1_inferences": sum(r["model1_inference"] for r in rows),
        "slm_extraction_cache_hits": sum(r["slm_extraction_cache_hit"] for r in rows),
        "attached": sum(r["attached"] for r in rows), "attached_equivalent": sum(r["agreement"] == "EQUIVALENT" for r in rows),
        "model2_loaded_on_attached": sum(1 for r in rows if r["attached"] and r["model2_loaded"]),
        "multi_plan": sum(1 for r in rows if (r["plans_count"] or 0) >= 2),
        "model2_calls_executed": sum(r["model2_calls_executed"] for r in rows),
        "searches_with_policy_calls": sum(1 for r in rows if r["model2_calls_executed"] > 0),
        "cache_hist": {k: sum(1 for r in rows if str(r["cache"]) == k) for k in sorted({str(r["cache"]) for r in rows})},
        "lat_parser_positive_miss_ms": summ([r["ms"] for r in miss if r["kind"] == "positive" and not r["slm_route"]]),
        "lat_model1_warm_miss_ms": summ([r["ms"] for r in miss if r["model1_inference"] and not r.get("cold_in_rep")]),
        "lat_all_ms": summ([r["ms"] for r in rows]),
        "wrong_served_ids": [r["case_id"] for r in rows if r["wrong_served"] and r["kind"] != "oos"],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--oracle", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--label", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-concurrency", action="store_true")
    ap.add_argument("--skip-fault", action="store_true")
    ap.add_argument("--skip-hit-pass", action="store_true")
    a = ap.parse_args()

    spec = importlib.util.spec_from_file_location("scene_oracle", a.oracle)
    oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)  # type: ignore[union-attr]
    m = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    cases = [(c, "positive") for c in m["valid_cases"]] + [(c, "negative") for c in m["negative_cases"]] + \
            [(c, "oos") for c in m.get("out_of_scope_cases", [])]
    if a.only:
        keep = set(a.only.split(",")); cases = [x for x in cases if x[0]["case_id"] in keep]
    by_id = {c["case_id"]: (c, k) for c, k in cases}
    db = os.environ["DATABASE_URL"].split("sqlite:///", 1)[1]
    netlog = Path(os.environ.get("AXO_NETGUARD_LOG", "/tmp/netguard.jsonl"))
    env = dict(os.environ)
    r = subprocess.run([sys.executable, "scripts/manage_admin.py", "--database-url", env["DATABASE_URL"], "--apply",
                        "--create-if-missing", "--no-dotenv", "--json"], cwd="/app", env=env, capture_output=True, text=True)
    srv: dict = {}

    def start_server():
        t_boot = time.perf_counter()
        srv["p"] = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
                                    cwd="/app", env=env, stdout=open("/tmp/server.log", "a"), stderr=subprocess.STDOUT)
        while time.perf_counter() - t_boot < 180:
            try:
                with urllib.request.urlopen(BASE + "/api/health", timeout=5) as h:
                    srv["health"] = json.loads(h.read()); break
            except Exception:
                time.sleep(0.25)
        return round((time.perf_counter() - t_boot) * 1000)

    def stop_server():
        p = srv.get("p")
        if p is None:
            return
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            p.kill()
        srv["p"] = None
        time.sleep(1.0)

    def client():
        c = Client()
        st, *_ = c.call("/api/auth/login", {"identifier": "admin", "password": env["ADMIN_PASSWORD"]})
        assert st == 200, st
        return c

    def clear_cache():
        with sqlite3.connect(db) as con:
            con.execute("DELETE FROM simulation_cache"); con.commit()

    def post(c, cid):
        case, kind = by_id[cid]
        return row(oracle, case, kind, *c.call("/api/analyze", {"input": {"type": "text", "content": case["original_input"]}}))

    peaks: list = []
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            peaks.append((cg("memory.current"), len(llama_pids()))); stop.wait(1.0)

    out = {"schema": "axo-linux-runtime-acceptance/2", "label": a.label, "admin_bootstrap_ok": r.returncode == 0,
           "cpu_count_visible": os.cpu_count(),
           "cgroup_cpu_max": Path("/sys/fs/cgroup/cpu.max").read_text().strip() if Path("/sys/fs/cgroup/cpu.max").exists() else None,
           "cgroup_memory_max": Path("/sys/fs/cgroup/memory.max").read_text().strip() if Path("/sys/fs/cgroup/memory.max").exists() else None,
           "env": {k: v for k, v in env.items() if k.startswith(("HYBRID_", "AXO_", "LOCAL_SLM", "ALLOW_LIVE"))}, "boot_ms": []}
    threading.Thread(target=sampler, daemon=True).start()
    try:
        reps = []
        for rep in range(1, a.reps + 1):
            stop_server(); out["boot_ms"].append(start_server()); c = client()
            if rep == 1:
                h = srv.get("health") or {}
                out["health"] = {k: h.get(k) for k in ("routeMode", "localSlmReady", "localSlmModel")}
                out["platform"] = (h.get("runtime") or {}).get("hybrid_route", {}).get("local_slm_platform")
            clear_cache()
            order = [x[0]["case_id"] for x in cases]; random.Random(13000 + rep).shuffle(order)
            rows = []
            for cid in order:
                x = post(c, cid)
                if x["model1_inference"] and not any(y.get("cold_in_rep") for y in rows):
                    x["cold_in_rep"] = True
                rows.append(x)
            cold = next((y["ms"] for y in rows if y.get("cold_in_rep")), None)
            reps.append({"rep": rep, "cold_model1_ms": cold, "summary": summarize(rows), "rows": rows})
            print(a.label, "rep", rep, json.dumps({k: reps[-1]["summary"][k] for k in ("positives_verified", "wrong_served", "model1_inferences", "slm_extraction_cache_hits", "lat_parser_positive_miss_ms", "lat_model1_warm_miss_ms")}), "cold", cold, flush=True)
        out["reps"] = reps
        if not a.skip_hit_pass:
            hit_rows = [post(c, x[0]["case_id"]) for x in cases]
            out["cache_hit_pass"] = {"summary": summarize(hit_rows),
                                     "route_hits_counted_as_model1": sum(1 for y in hit_rows if y["cache"] == "hit" and y["model1_inference"]),
                                     "route_hits_with_replayed_slm_telemetry": sum(1 for y in hit_rows if y["cache"] == "hit" and y["slm_route"])}
        slm_all = sorted(y["case_id"] for y in reps[0]["rows"] if y["model1_inference"])
        if not a.skip_concurrency and slm_all:
            stop_server(); start_server(); clear_cache()
            par_ids = sorted(y["case_id"] for y in reps[0]["rows"] if y["kind"] == "positive" and not y["slm_route"] and y["served"])[:12]
            work = slm_all[:8] + par_ids
            random.Random(14000).shuffle(work)
            clients = [client() for _ in range(4)]
            t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=4) as ex:
                crow = list(ex.map(lambda ij: post(clients[ij[0] % 4], ij[1]), enumerate(work)))
            ref = {y["case_id"]: (y["served"], y["numeric"]) for y in reps[0]["rows"]}
            out["concurrency"] = {"clients": 4, "requests": len(crow), "wall_s": round(time.perf_counter() - t0, 1),
                                  "http_5xx": sum(1 for y in crow if y["http"] >= 500),
                                  "outcome_mismatch_vs_rep1": sum(1 for y in crow if (y["served"], y["numeric"]) != ref[y["case_id"]]),
                                  "model1_inferences": sum(y["model1_inference"] for y in crow),
                                  "lat_model1_ms": summ([y["ms"] for y in crow if y["model1_inference"]]),
                                  "lat_parser_ms": summ([y["ms"] for y in crow if not y["slm_route"]]),
                                  "attached": sum(y["attached"] for y in crow), "rows": crow}
        if not a.skip_fault and len(slm_all) >= 3:
            stop_server(); start_server(); c = client(); clear_cache()
            before = post(c, slm_all[0])
            pids = llama_pids()
            for p in pids:
                os.kill(p, signal.SIGKILL)
            time.sleep(1.0)
            after = [post(c, cid) for cid in slm_all[1:3]]  # not yet seen by this process ⇒ real inference needed
            out["fault_llama_kill"] = {"before": before, "killed_pids": pids, "after": after, "llama_running_after": len(llama_pids())}
    finally:
        stop.set()
        out["memory"] = {"cgroup_memory_peak_mib": round((cg("memory.peak") or 0) / 2**20, 1),
                         "sampled_current_max_mib": round(max((p[0] or 0) for p in peaks) / 2**20, 1) if peaks else None,
                         "max_llama_processes": max((p[1] for p in peaks), default=0)}
        out["netguard_entries"] = len(netlog.read_text().splitlines()) if netlog.exists() else 0
        stop_server()
        out["llama_left_after_shutdown"] = len(llama_pids())
        Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
