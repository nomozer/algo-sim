# -*- coding: utf-8 -*-
"""Phase 12 final candidate acceptance (copy of local-first-cutover-acceptance/tools/http_acceptance.py, adapted).

Changes vs the copied tool: `--env-file` (the committed candidate configuration is the env under test), Model 2
`trained_policy` telemetry per row, and the plan count read from `plans_count` (the copied tool read `plan_count`,
which the hook never writes, so its multi-plan count was always 0).

Tier D: raw Vietnamese text -> REAL `POST /api/analyze` on a freshly booted backend (evaluation tooling).

No interception, no replay corpus, no mocked extractor: the backend runs as its own uvicorn process with the given
`HYBRID_ROUTE_MODE`, a throwaway SQLite DB (every first pass is a cache miss), no Gemini key, `ALLOW_LIVE_AI=0`, and
`tools/netguard` first on PYTHONPATH (API process + spawned workers). A sampler records the process tree's memory, CPU
time and every non-loopback TCP connection of any tree process (covers the native llama-server). Served answers are
scored by the independent `scene_oracle.py` against the preregistered manifest.

usage: python http_acceptance.py --manifest M --out OUT.json [--mode local-only-scoped] [--dyn off|experimental]
         [--subset all|clean] [--passes 2] [--only ID,ID] [--fake-live-key]  (positive control for the netguard)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN_DIR = HERE.parent
REPO = Path(__file__).resolve().parents[6]
BACKEND = REPO / "backend"
ORACLE = REPO / "docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py"


def load_oracle():
    spec = importlib.util.spec_from_file_location("scene_oracle", ORACLE)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def pct(xs, p):
    if not xs:
        return None
    xs = sorted(xs); k = (len(xs) - 1) * p / 100.0; f = int(k); c = min(f + 1, len(xs) - 1)
    return round(xs[f] + (xs[c] - xs[f]) * (k - f), 1)


def summ(xs):
    return {"n": len(xs), "p50": pct(xs, 50), "p95": pct(xs, 95), "max": round(max(xs), 1) if xs else None,
            "mean": round(statistics.fmean(xs), 1) if xs else None}


_PS = r"""
$ErrorActionPreference='SilentlyContinue'
$p = Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,WorkingSetSize,PrivatePageCount,KernelModeTime,UserModeTime,Name
$c = Get-NetTCPConnection | Where-Object { $_.RemoteAddress -notin @('127.0.0.1','::1','0.0.0.0','::') -and $_.State -ne 'Listen' } | Select-Object OwningProcess,RemoteAddress,RemotePort,State
@{p=$p; c=$c} | ConvertTo-Json -Depth 3 -Compress
"""


class Sampler(threading.Thread):
    """Process-tree RSS / CPU and non-loopback TCP connections of the backend tree, every ~1.5 s."""

    def __init__(self, root_pid: int):
        super().__init__(daemon=True)
        self.root, self.stop_ev, self.samples, self.remote = root_pid, threading.Event(), [], []

    def snap(self):
        out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS], capture_output=True, text=True, timeout=60)
        data = json.loads(out.stdout or "{}")
        procs = data.get("p") or []
        procs = procs if isinstance(procs, list) else [procs]
        kids, byid = {}, {}
        for p in procs:
            byid[p["ProcessId"]] = p; kids.setdefault(p["ParentProcessId"], []).append(p["ProcessId"])
        tree, stack = [], [self.root]
        while stack:
            q = stack.pop()
            if q in byid:
                tree.append(byid[q]); stack.extend(kids.get(q, []))
        conns = data.get("c") or []
        conns = conns if isinstance(conns, list) else [conns]
        tids = {p["ProcessId"] for p in tree}
        bad = [c for c in conns if c.get("OwningProcess") in tids]
        return tree, bad

    def run(self):
        while not self.stop_ev.is_set():
            try:
                tree, bad = self.snap()
                self.samples.append({
                    "t": time.time(),
                    "procs": [{"pid": p["ProcessId"], "name": p["Name"], "ws": p["WorkingSetSize"],
                               "private": p.get("PrivatePageCount"),
                               "cpu_100ns": (p.get("KernelModeTime") or 0) + (p.get("UserModeTime") or 0)} for p in tree],
                })
                self.remote.extend(bad)
            except Exception as exc:  # sampling must never kill the run
                self.samples.append({"t": time.time(), "error": repr(exc)})
            self.stop_ev.wait(1.5)

    def summary(self):
        good = [s for s in self.samples if "procs" in s]
        if not good:
            return {"samples": 0}
        tot = [sum(p["ws"] for p in s["procs"]) for s in good]
        by_name: dict[str, int] = {}
        for s in good:
            agg: dict[str, int] = {}
            for p in s["procs"]:
                agg[p["name"]] = agg.get(p["name"], 0) + p["ws"]
            for k, v in agg.items():
                by_name[k] = max(by_name.get(k, 0), v)
        first, last = good[0], good[-1]
        cpu = lambda s: sum(p["cpu_100ns"] for p in s["procs"]) / 1e7
        return {
            "samples": len(good),
            "peak_tree_working_set_mib": round(max(tot) / 2**20, 1),
            "mean_tree_working_set_mib": round(statistics.fmean(tot) / 2**20, 1),
            "peak_working_set_mib_by_process_name": {k: round(v / 2**20, 1) for k, v in sorted(by_name.items())},
            "tree_cpu_seconds_between_first_and_last_sample": round(cpu(last) - cpu(first), 1),
            "wall_seconds_sampled": round(last["t"] - first["t"], 1),
            "max_tree_process_count": max(len(s["procs"]) for s in good),
        }


class Backend:
    def __init__(self, env_over: dict[str, str], workdir: Path, label: str):
        self.port = free_port()
        self.db = workdir / f"{label}.db"
        self.netlog = workdir / f"{label}.netguard.jsonl"
        self.log = workdir / f"{label}.server.log"
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GEMINI", "HYBRID_", "AXO_", "LOCAL_SLM", "ALLOW_LIVE"))}
        env.update({
            "PYTHONPATH": os.pathsep.join([str(HERE / "netguard"), str(BACKEND)]),
            "PYTHONIOENCODING": "utf-8",
            "DATABASE_URL": f"sqlite:///{self.db.as_posix()}",
            "GEMINI_API_KEY": "",
            "ALLOW_LIVE_AI": "0",
            "AXO_NETGUARD_LOG": str(self.netlog),
            "ADMIN_PASSWORD": "Accept-" + hashlib.sha256(str(self.port).encode()).hexdigest()[:16],
            "ADMIN_EMAIL": "acceptance-admin@example.invalid",
            "ADMIN_USERNAME": "admin",
        })
        env.update(env_over)
        self.env = env

    def start(self):
        py = sys.executable
        r = subprocess.run([py, "scripts/manage_admin.py", "--database-url", self.env["DATABASE_URL"], "--apply",
                            "--create-if-missing", "--no-dotenv", "--json"], cwd=BACKEND, env=self.env,
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode != 0:
            raise RuntimeError(f"admin bootstrap failed: {r.stderr[-800:]}")
        self.t_boot0 = time.perf_counter()
        self.fh = open(self.log, "w", encoding="utf-8")
        self.proc = subprocess.Popen([py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(self.port)],
                                     cwd=BACKEND, env=self.env, stdout=self.fh, stderr=subprocess.STDOUT)
        deadline = time.time() + 180
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/health", timeout=5) as resp:
                    self.health = json.loads(resp.read().decode("utf-8")); break
            except Exception:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"backend exited: {self.log.read_text(encoding='utf-8')[-1500:]}")
                time.sleep(0.5)
        else:
            raise RuntimeError("backend did not become healthy")
        self.boot_ms = round((time.perf_counter() - self.t_boot0) * 1000)
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        st, body, _, _ = self.post("/api/auth/login", {"identifier": "admin", "password": self.env["ADMIN_PASSWORD"]})
        if st != 200:
            raise RuntimeError(f"login failed {st}: {body}")

    def post(self, path, payload, timeout=180):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        t0 = time.perf_counter()
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                raw, st, hdr = resp.read(), resp.status, dict(resp.headers)
        except urllib.error.HTTPError as e:
            raw, st, hdr = e.read(), e.code, dict(e.headers)
        ms = (time.perf_counter() - t0) * 1000.0
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {"_raw": raw[:400].decode("utf-8", "replace")}
        return st, body, hdr, ms

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.fh.close()
        # llama-server is a child the API owns; make sure none outlives this run
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Get-CimInstance Win32_Process -Filter \"ParentProcessId={self.proc.pid}\" | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}"],
                       capture_output=True, timeout=60)


def score(oracle, case, kind, st, body):
    rd = (body or {}).get("route_d") or {}
    served = st == 200 and rd.get("status") == "SERVED"
    expected_refuse = kind == "negative"
    verified, sv = False, {"scene_validation": "NOT_SERVED"}
    if served and kind == "positive":
        sv = oracle.validate(case, body)
        num = sv.get("numeric")
        num_ok = True if not case.get("metric_oracle") else bool(num and num.get("status") == "CORRECT")
        verified = sv.get("scene_validation") == "MATHEMATICALLY_VALID" and num_ok
    tel = rd.get("adaptive_telemetry") or {}
    env = (body or {}).get("envelope") or {}
    dc = env.get("dynamic_construction")
    sg = rd.get("slm_grounding_envelope") if isinstance(rd.get("slm_grounding_envelope"), dict) else {}
    plans = None
    if isinstance(dc, dict) and dc.get("status") != "DEFERRED":
        plans = dc.get("plans_count") or (len(dc["plans"]) if isinstance(dc.get("plans"), list) else None)
    return {
        "case_id": case["case_id"], "kind": kind, "stratum": case.get("acceptance_stratum"),
        "http_status": st, "served": served, "verified": verified,
        "false_accept": bool(served and (expected_refuse or not verified)),
        "false_refuse": bool(not expected_refuse and not served),
        "safe_refused": bool(expected_refuse and not served),
        "reason_code": (rd.get("refusal") or {}).get("code") or env.get("reason_code") or (body or {}).get("reason_code") or (body or {}).get("error_code"),
        "extraction_mode": rd.get("extraction_mode"),
        "chosen_route": tel.get("chosen_route"),
        "slm_invoked": bool(sg.get("slm_invoked")) or tel.get("chosen_route") == "LOCAL_SLM_FALLBACK",
        "provider_calls_reported": tel.get("total_provider_calls"),
        "typed_fact_ai_ms": tel.get("typed_fact_ai_ms"),
        "hybrid_execution_ms": tel.get("hybrid_execution_ms"),
        "server_total_ms": tel.get("total_ms"),
        "dynamic_construction": None if dc is None else {"status": dc.get("status", "ATTACHED"),
                                                          "answer_agreement": dc.get("answer_agreement"),
                                                          "plans": plans, "elapsed_ms": dc.get("elapsed_ms"),
                                                          "model2_policy": dc.get("model2_policy")},
        "scene_validation": sv.get("scene_validation"), "oracle_issues": sv.get("issues"),
        "numeric": sv.get("numeric"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="local-only-scoped")
    ap.add_argument("--dyn", default="off")
    ap.add_argument("--subset", default="all", choices=["all", "clean"])
    ap.add_argument("--clean-exclusions", default=str(RUN_DIR.parent / "local-first-cutover-acceptance/receipts/contaminated_case_ids.json"))
    ap.add_argument("--env-file", default="", help="KEY=VALUE lines (# comments); applied before --extra-env")
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--only", default="")
    ap.add_argument("--include-oos", action="store_true")
    ap.add_argument("--fake-live-key", action="store_true", help="positive control: live mode + fake key must hit the netguard")
    ap.add_argument("--extra-env", default="", help="K=V,K=V")
    a = ap.parse_args()

    oracle = load_oracle()
    manifest_path = Path(a.manifest).resolve()
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = [(c, "positive") for c in m["valid_cases"]] + [(c, "negative") for c in m["negative_cases"]]
    if a.include_oos:
        cases += [(c, "oos") for c in m.get("out_of_scope_cases", [])]
    if a.subset == "clean":
        excl = set(json.loads(Path(a.clean_exclusions).read_text(encoding="utf-8"))["case_ids"])
        cases = [(c, k) for c, k in cases if c["case_id"] not in excl]
    if a.only:
        keep = set(a.only.split(","))
        cases = [(c, k) for c, k in cases if c["case_id"] in keep]

    env_over = {"HYBRID_ROUTE_MODE": a.mode, "AXO_DYNAMIC_CONSTRUCTION_MODE": a.dyn}
    if a.env_file:
        for line in Path(a.env_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                k, v = line.split("=", 1); env_over[k.strip()] = v.strip()
    if a.fake_live_key:
        env_over.update({"GEMINI_API_KEY": "fake-key-positive-control-not-a-secret", "ALLOW_LIVE_AI": "1"})
    for kv in filter(None, a.extra_env.split(",")):
        k, v = kv.split("=", 1); env_over[k] = v

    work = Path(tempfile.mkdtemp(prefix="lfca-", dir=os.environ.get("LFCA_WORKDIR") or None))
    be = Backend(env_over, work, "backend")
    be.start()
    sampler = Sampler(be.proc.pid); sampler.start()
    passes = []
    try:
        for p in range(a.passes):
            rows = []
            for c, kind in cases:
                st, body, hdr, ms = be.post("/api/analyze", {"input": {"type": "text", "content": c["original_input"]}})
                if kind == "oos":
                    rd = (body or {}).get("route_d") or {}
                    num = oracle.numeric(rd.get("answers"), rd.get("answer_exact"), c["metric_oracle"]) if rd.get("status") == "SERVED" else None
                    row = {"case_id": c["case_id"], "kind": "oos", "http_status": st, "served": rd.get("status") == "SERVED",
                           "reason_code": (rd.get("refusal") or {}).get("code"), "numeric": num}
                else:
                    row = score(oracle, c, kind, st, body)
                row.update({"pass": p + 1, "latency_ms": round(ms, 1), "cache": hdr.get("X-Algosim-Cache") or hdr.get("x-algosim-cache")})
                rows.append(row)
                print(f"[{p + 1}] {row['case_id']:7s} {st} served={row['served']!s:5s} ok={row.get('verified')!s:5s} "
                      f"route={row.get('chosen_route')} slm={row.get('slm_invoked')} {row['latency_ms']:.0f}ms "
                      f"cache={row['cache']} rc={row.get('reason_code')}", flush=True)
            passes.append(rows)
    finally:
        sampler.stop_ev.set(); sampler.join(timeout=90)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{be.port}/api/health", timeout=10) as resp:
                health_end = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            health_end = {"error": repr(exc)}
        be.stop()

    netlog = [json.loads(x) for x in be.netlog.read_text(encoding="utf-8").splitlines()] if be.netlog.exists() else []

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out + ".rows.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for rows in passes for r in rows), encoding="utf-8")

    def summarize(rows):
        oos = [r for r in rows if r["kind"] == "oos"]
        rows = [r for r in rows if r["kind"] != "oos"]
        pos =[r for r in rows if r["kind"] == "positive"]; neg = [r for r in rows if r["kind"] == "negative"]
        slm = [r for r in pos if r.get("slm_invoked")]; det = [r for r in pos if not r.get("slm_invoked")]
        dcs = [r["dynamic_construction"] for r in pos if r.get("verified") and r.get("dynamic_construction")]
        return {
            "positive_total": len(pos), "positive_verified": sum(r["verified"] for r in pos),
            "positive_served": sum(r["served"] for r in pos),
            "correct_served_rate": round(sum(r["verified"] for r in pos) / len(pos), 4) if pos else None,
            "wrong_served": sum(r["false_accept"] for r in rows),
            "false_refuse": sum(r["false_refuse"] for r in pos),
            "negative_total": len(neg), "negative_safe_refused": sum(r["safe_refused"] for r in neg),
            "model1_invoked_positive": len(slm), "model1_invocation_rate_positive": round(len(slm) / len(pos), 4) if pos else None,
            "model1_invoked_verified": sum(r["verified"] for r in slm),
            "provider_calls_reported_sum": sum(int(r.get("provider_calls_reported") or 0) for r in rows),
            "latency_all_ms": summ([r["latency_ms"] for r in rows]),
            "latency_parser_only_positive_ms": summ([r["latency_ms"] for r in det]),
            "latency_model1_positive_ms": summ([r["latency_ms"] for r in slm]),
            "cache_header_histogram": {k: sum(1 for r in rows if r["cache"] == k) for k in sorted({str(r["cache"]) for r in rows})},
            "by_stratum": {s: {"n": sum(1 for r in pos if r["stratum"] == s), "verified": sum(1 for r in pos if r["stratum"] == s and r["verified"])}
                           for s in sorted({r["stratum"] for r in pos})},
            "unverified_positive_ids": [r["case_id"] for r in pos if not r["verified"]],
            "false_accept_ids": [r["case_id"] for r in rows if r["false_accept"]],
            "out_of_scope_reported_only": [{"case_id": r["case_id"], "served": r["served"], "reason_code": r.get("reason_code"),
                                            "numeric": (r.get("numeric") or {}).get("status")} for r in oos],
            "dynamic_construction_on_verified": {
                "verified_with_field": len(dcs),
                "attached": sum(1 for d in dcs if d["status"] == "ATTACHED"),
                "deferred": sum(1 for d in dcs if d["status"] == "DEFERRED"),
                "agreement_equivalent": sum(1 for d in dcs if d.get("answer_agreement") == "EQUIVALENT"),
                "multi_plan": sum(1 for d in dcs if (d.get("plans") or 0) >= 2),
                "model2_loaded": sum(1 for d in dcs if (d.get("model2_policy") or {}).get("loaded")),
                "model2_policy_called": sum(1 for d in dcs if ((d.get("model2_policy") or {}).get("policy_calls") or 0) > 0),
                "model2_policy_calls_total": sum(int((d.get("model2_policy") or {}).get("policy_calls") or 0) for d in dcs),
                "model2_m0_restarts": sum(1 for d in dcs if (d.get("model2_policy") or {}).get("m0_restart")),
                "model2_load_failures": sorted({str((d.get("model2_policy") or {}).get("load_failure")) for d in dcs if (d.get("model2_policy") or {}).get("load_failure")}),
            },
        }

    out = {
        "schema": "axo-final-candidate-http-acceptance/1",
        "env_file": a.env_file or None,
        "manifest": str(manifest_path.relative_to(REPO)).replace("\\", "/"),
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "subset": a.subset, "only": a.only or None,
        "env_under_test": {k: env_over[k] for k in sorted(env_over) if "KEY" not in k} | {"GEMINI_API_KEY_SET": bool(env_over.get("GEMINI_API_KEY"))},
        "backend_boot_ms": be.boot_ms,
        "health_at_start": {k: be.health.get(k) for k in ("routeMode", "localOnlyMode", "localSlmReady", "localSlmModel", "extractionBackend", "aiAvailable", "hasKey")} | {"runtime": be.health.get("runtime")},
        "health_at_end": {k: health_end.get(k) for k in ("ok", "routeMode", "localSlmReady")} if isinstance(health_end, dict) else health_end,
        "network_boundary": {
            "netguard_blocked_attempts": len(netlog), "netguard_entries": netlog[:50],
            "non_loopback_tcp_connections_of_tree": sampler.remote[:50], "non_loopback_tcp_connection_count": len(sampler.remote),
        },
        "resources": sampler.summary(),
        "passes": [{"pass": i + 1, "summary": summarize(rows), "rows": rows} for i, rows in enumerate(passes)],
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p in out["passes"]:
        s = p["summary"]; print(json.dumps({k: s[k] for k in ("positive_total", "positive_verified", "correct_served_rate", "wrong_served", "negative_safe_refused", "model1_invoked_positive", "latency_all_ms")}, ensure_ascii=False))
    print("netguard blocked:", len(netlog), "non-loopback tcp:", len(sampler.remote))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
