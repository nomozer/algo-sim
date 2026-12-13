"""Linux 4 vCPU / 4 GiB / --network none Docker qualification across V10 (AxoV10-R), r1 (P9), and r2 (P10)."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"
REPO = Path(__file__).resolve().parents[6]

_INNER_SCRIPT = r'''
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import re
import secrets
import sys
import time

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_phase10.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
os.environ["LOCAL_SLM_CTX_SIZE"] = "1536"
os.environ["LOCAL_SLM_THREADS"] = "4"
os.environ["LOCAL_SLM_PARALLEL_SLOTS"] = "1"
os.environ["LOCAL_SLM_DEADLINE_ADMISSION"] = "1"
os.environ["LOCAL_SLM_SS1_DEV_BASELINE"] = "0"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

if "/app" not in sys.path:
    sys.path.insert(0, "/app")

from fastapi.testclient import TestClient
from sqlalchemy import select
from app.accounts import policy as acc_policy, service as accounts_service
from app.ai import (
    local_clause_refs_wire as w2,
    local_semantic_wire as w1,
    local_slm_extractor as lse,
    local_slm_runtime as lsr,
)
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.main import app
from app.persistence.classroom_models import UserAccountMeta
from app.persistence.db import SessionLocal
from app.simulation.geometry_functions import TuChoi, planner, registry
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

CGROUP = Path("/sys/fs/cgroup")
CACHE = Path("/tmp/slm_cache")
RO_SLM = Path("/tmp/axo-slm")


def cgroup_keys(name):
    p = CGROUP / name
    if not p.is_file():
        return {}
    return {k: int(v) for k, v in (row.split() for row in p.read_text().splitlines() if len(row.split()) == 2)}


def cgroup_peak_mib():
    for path in (CGROUP / "memory.peak", CGROUP / "memory/memory.max_usage_in_bytes"):
        if path.exists():
            return round(int(path.read_text().strip()) / (1024 * 1024), 2)
    return None


def percentiles(vals):
    xs = sorted(float(v) for v in vals if v is not None)
    if not xs:
        return {"n": 0, "p50": None, "p95": None, "max": None, "mean": None}
    return {
        "n": len(xs),
        "p50": round(xs[math.ceil(len(xs) * 0.5) - 1], 2),
        "p95": round(xs[math.ceil(len(xs) * 0.95) - 1], 2),
        "max": round(xs[-1], 2),
        "mean": round(sum(xs) / len(xs), 2),
    }


def check_v2_gate(norm_text, payload):
    if not isinstance(payload, dict):
        return False, "NO_PAYLOAD"
    try:
        spec = parse_typed_fact_next_v2(payload)
        bridged = bridge_v2(spec)
        plan = planner.lap_ke_hoach({"facts": bridged["facts"]}, norm_text)
        doc_quotes = tuple(q for g in (*plan.goals, *plan.negated) if g.get("call") for q in g["call"]["source"]["quotes"])
        calls_t = registry.doc_ke_hoach({"calls": plan.calls})
        tok_pol = registry._CHINH_SACH_XUAT.set(bridged["bridge"].get("output_policies"))
        try:
            registry.kiem_nguon(calls_t, norm_text, tuple(plan.auxiliary), doc_quotes)
        finally:
            registry._CHINH_SACH_XUAT.reset(tok_pol)
        return True, None
    except TuChoi as exc:
        return False, str(exc.code or "SOURCE_GATE_REFUSED")
    except Exception as exc:
        return False, f"SOURCE_GATE_EXC:{type(exc).__name__}"


def setup_cache_dirs():
    (CACHE / "logs").mkdir(parents=True, exist_ok=True)
    (CACHE / "runtime").mkdir(parents=True, exist_ok=True)
    for name in ("models", "archives", "active_model.json"):
        src = RO_SLM / name
        dst = CACHE / name
        if src.exists() and not dst.exists():
            dst.symlink_to(src, target_is_directory=src.is_dir())


def advertised_ctx():
    logs = sorted((CACHE / "logs").glob("llama-server-*.log"))
    if not logs:
        return {}
    txt = logs[-1].read_text(errors="replace")
    return {k: int(v) for k, v in re.findall(r"(?<!\w)(n_ctx_slot|n_ctx_per_seq|n_ctx|n_seq_max)\s*=\s*(\d+)", txt)}


def run_one_case(arm, row, active, model_key, timeout_s=45.0):
    text = row["text"]
    cid = row["case_id"]
    t0 = time.perf_counter()
    schema_ok = False
    gate_ok = False
    served_ok = False
    reason = None
    inf = None
    gate_text = text
    try:
        if arm == "v10r":
            res = lse.run_local_slm_extraction(
                text,
                runtime=active,
                model_key=model_key,
                allow_download=False,
                use_cache=False,
                cache_prompt=False,
                allow_parser_reconcile=False,
                wire_format="compact_tuple_v10",
                strategy="compact_clause",
                closure_mode=lse.V9_CLOSURE_MODE,
                recovery_mode="off",
                normalizer_version="v4",
                threads=4,
                timeout_s=timeout_s,
            )
            inf = res.inference
            payload = res.canonical_payload
            gate_text = res.norm_text
            reason = res.reason_code
            schema_ok = bool(payload)
        else:
            mod = w2 if arm == "p10_full" else w1
            max_tok = 220 if arm == "p10_full" else 400
            inf = active.chat_completion_json(
                messages=mod.build_messages(text),
                grammar=mod.build_grammar(),
                model_key=model_key,
                ctx_size=1536,
                max_tokens=max_tok,
                threads=4,
                cache_prompt=False,
                allow_download=False,
                timeout_s=timeout_s,
            )
            payload = mod.lower(text, inf.raw_content) if inf.finish_reason != "length" else None
            schema_ok = bool(payload)
            if not schema_ok and inf.finish_reason == "length":
                reason = "TRUNCATED_OUTPUT"
        if payload:
            gate_ok, gate_reason = check_v2_gate(gate_text, payload)
            reason = reason or gate_reason
            if gate_ok:
                live = run_typed_fact_next_v2_route(payload)
                served_ok = live.status == "SERVED"
                reason = reason or live.code
    except lsr.LocalSlmRuntimeError as exc:
        reason = exc.reason_code
    except Exception as exc:
        reason = type(exc).__name__

    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "case_id": cid,
        "schema_valid": schema_ok,
        "source_gate": gate_ok,
        "served": served_ok,
        "reason": reason,
        "e2e_ms": dt_ms,
        "inference_ms": round(inf.inference_time_ms, 2) if inf and inf.inference_time_ms is not None else None,
        "prefill_ms": round(inf.prompt_eval_ms, 2) if inf and inf.prompt_eval_ms is not None else None,
        "decode_ms": round(inf.token_gen_ms, 2) if inf and inf.token_gen_ms is not None else None,
        "queue_ms": round(inf.queue_wait_ms, 2) if inf and inf.queue_wait_ms is not None else None,
        "load_ms": round(inf.server_load_time_ms, 2) if inf and inf.server_load_time_ms is not None else None,
        "prompt_tokens": inf.prompt_tokens if inf else None,
        "completion_tokens": inf.completion_tokens if inf else None,
        "finish_reason": inf.finish_reason if inf else None,
        "server_restarted": bool(inf.server_restarted) if inf else False,
        "model_rss_mib": round(inf.server_rss_mib, 2) if inf and inf.server_rss_mib is not None else None,
        "combined_rss_mib": round(inf.combined_rss_mib, 2) if inf and inf.combined_rss_mib is not None else None,
    }


def main():
    arm = os.environ["PHASE10_QUAL_ARM"]
    sustained_min_s = int(os.environ.get("PHASE10_SUSTAINED_MIN_S", "45"))
    setup_cache_dirs()
    lsr.ensure_local_slm_provisioned(allow_download=False, platform_name="ubuntu-x64")

    spec_file = Path("/tmp/io/spec.json")
    if spec_file.is_file():
        spec_data = json.loads(spec_file.read_text(encoding="utf-8"))
        model_key = spec_data["model_key"]
        os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = str(spec_file)
        os.environ["LOCAL_SLM_MODEL_PATH"] = "/tmp/model.gguf"
        spec = lsr._load_experimental_model_spec(model_key)
        with Path("/tmp/model.gguf").open("rb") as f:
            actual_sha = file_digest(f, "sha256").hexdigest()
        assert spec is not None and actual_sha == spec.sha256
        lsr.LOCAL_SLM_MODELS[model_key] = spec
    else:
        model_key = "qwen3-0.6b-axo-v10r-q4_k_m"
        v10_gguf = RO_SLM / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"
        with v10_gguf.open("rb") as f:
            v10_sha = file_digest(f, "sha256").hexdigest()
        os.environ["LOCAL_SLM_MODEL_PATH"] = str(v10_gguf)
        spec = lsr.LocalSlmModelSpec(
            model_key=model_key,
            role="experimental",
            repo_id="local/Qwen3-0.6B-AxoV10R",
            revision="axo-v10r",
            filename=v10_gguf.name,
            url="",
            size_bytes=v10_gguf.stat().st_size,
            sha256=v10_sha,
            license="Apache-2.0",
            family="qwen3",
            param_count_b=0.6,
            quantization="Q4_K_M",
            supports_thinking=True,
        )
        lsr.LOCAL_SLM_MODELS[model_key] = spec

    val_rows = [json.loads(l) for l in Path("/tmp/io/val20.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    parser_prompt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính thể tích khối chóp S.ABCD."

    active = lsr.LocalSlmRuntime(cache_dir=CACHE, parallel_slots=1, threads=4)
    try:
        # 1. Cold start request
        cold = run_one_case(arm, val_rows[0], active, model_key)
        server_ctx = advertised_ctx()
        loaded_id = active.loaded_model_identity()

        # 2. Sequential 20-case warm uncached validation benchmark
        cpu0 = cgroup_keys("cpu.stat").get("usage_usec", 0)
        t_seq0 = time.perf_counter()
        seq_rows = [run_one_case(arm, r, active, model_key) for r in val_rows]
        seq_wall_s = time.perf_counter() - t_seq0
        cpu1 = cgroup_keys("cpu.stat").get("usage_usec", cpu0)

        toks_out = [r["completion_tokens"] for r in seq_rows if r["completion_tokens"]]
        decode_ms = [r["decode_ms"] for r in seq_rows if r["decode_ms"]]
        mean_tps = round(sum(toks_out) / (sum(decode_ms) / 1000.0), 2) if toks_out and sum(decode_ms) > 0 else None

        # 3. HTTP /api/analyze repeated cache hits (parser fast path)
        cache_lats = []
        cache_hits = 0
        with TestClient(app) as client:
            with SessionLocal() as db:
                u = accounts_service.create_user(db, email="qual_p10@test.local", display_name="Qual", password=secrets.token_urlsafe(16), role=acc_policy.Role.TEACHER)
                u.role = "admin"
                meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
                if meta is not None:
                    meta.status = "active"
                tok = accounts_service.new_session(db, user_id=u.id).token
                db.commit()
            client.cookies.set("algosim_session", tok)
            hdrs = {"Origin": "http://localhost:3000"}
            body = {"input": {"type": "text", "content": parser_prompt}}
            prime = client.post("/api/analyze", json=body, headers=hdrs)
            for _ in range(8):
                t_c = time.perf_counter()
                resp = client.post("/api/analyze", json=body, headers=hdrs)
                cache_lats.append(round((time.perf_counter() - t_c) * 1000.0, 2))
                if resp.status_code == 200 and (resp.headers.get("X-Algosim-Cache") or "").lower() == "hit":
                    cache_hits += 1

        # 4. Mixed c=4 sustained probe
        t_sus0 = time.perf_counter()
        sus_rows = []
        parser_sus_ms = []
        rounds = 0
        sample_cases = val_rows[:3]
        with ThreadPoolExecutor(max_workers=4) as pool:
            while rounds < 2 or (rounds < 10 and time.perf_counter() - t_sus0 < sustained_min_s):
                futs = [pool.submit(run_one_case, arm, c, active, model_key) for c in sample_cases]
                tp0 = time.perf_counter()
                p_fut = pool.submit(parse_geometry_problem_locally, parser_prompt, use_cache=False)
                for f in futs:
                    sus_rows.append(f.result())
                _ = p_fut.result()
                parser_sus_ms.append(round((time.perf_counter() - tp0) * 1000.0, 2))
                rounds += 1
        sus_wall_s = time.perf_counter() - t_sus0

        # 5. c=8 overload + tiny-timeout recovery probe
        with ThreadPoolExecutor(max_workers=8) as pool:
            c8_rows = list(pool.map(lambda c: run_one_case(arm, c, active, model_key, timeout_s=30.0), val_rows[:8]))
        timeout_probe = run_one_case(arm, val_rows[0], active, model_key, timeout_s=0.05)
        after_timeout = run_one_case(arm, val_rows[0], active, model_key, timeout_s=45.0)

        pid_before = active.status().get("server_pid")
        peak_mib = cgroup_peak_mib()
        mem_events = cgroup_keys("memory.events")
    finally:
        active.shutdown()

    leaked = Path(f"/proc/{pid_before}").exists() if pid_before else False
    infra_fails = sum(
        1 for r in seq_rows
        if r["reason"] in ("LOCAL_SLM_SERVER_UNAVAILABLE", "LOCAL_SLM_TIMEOUT", "LOCAL_SLM_RESPONSE_INVALID")
    )

    out = {
        "arm": arm,
        "model_key": model_key,
        "model_sha256": loaded_id.get("actual_disk_sha256") or spec.sha256,
        "model_size_bytes": Path("/tmp/model.gguf").stat().st_size if Path("/tmp/model.gguf").exists() else loaded_id.get("actual_disk_bytes"),
        "server_context": server_ctx,
        "cold_start": {
            "e2e_ms": cold["e2e_ms"],
            "load_ms": cold["load_ms"],
            "schema_valid": cold["schema_valid"],
            "source_gate": cold["source_gate"],
        },
        "val20_warm_uncached": {
            "n": len(seq_rows),
            "wall_s": round(seq_wall_s, 2),
            "schema_valid": sum(r["schema_valid"] for r in seq_rows),
            "source_gate": sum(r["source_gate"] for r in seq_rows),
            "served": sum(r["served"] for r in seq_rows),
            "server_restarts": sum(r["server_restarted"] for r in seq_rows),
            "infra_failures": infra_fails,
            "e2e_ms": percentiles([r["e2e_ms"] for r in seq_rows]),
            "inference_ms": percentiles([r["inference_ms"] for r in seq_rows]),
            "prefill_ms": percentiles([r["prefill_ms"] for r in seq_rows]),
            "decode_ms": percentiles([r["decode_ms"] for r in seq_rows]),
            "prompt_tokens": percentiles([r["prompt_tokens"] for r in seq_rows]),
            "completion_tokens": percentiles([r["completion_tokens"] for r in seq_rows]),
            "mean_decode_tok_s": mean_tps,
            "grounded_req_per_min": round(sum(r["source_gate"] for r in seq_rows) * 60.0 / max(1e-6, seq_wall_s), 2),
            "cpu_seconds_per_req": round((cpu1 - cpu0) / 1e6 / max(1, len(seq_rows)), 3),
        },
        "http_cache_hit_8x": {
            "prime_http": prime.status_code,
            "cache_hits": cache_hits,
            "latency_ms": percentiles(cache_lats),
        },
        "mixed_c4_sustained": {
            "rounds": rounds,
            "wall_s": round(sus_wall_s, 2),
            "slm_attempts": len(sus_rows),
            "slm_grounded": sum(r["source_gate"] for r in sus_rows),
            "slm_busy": sum(r["reason"] == "LOCAL_SLM_BUSY" for r in sus_rows),
            "slm_timeouts": sum(r["reason"] == "LOCAL_SLM_TIMEOUT" for r in sus_rows),
            "slm_e2e_ms": percentiles([r["e2e_ms"] for r in sus_rows]),
            "parser_ms": percentiles(parser_sus_ms),
        },
        "busy_c8_probe": {
            "attempts": len(c8_rows),
            "grounded": sum(r["source_gate"] for r in c8_rows),
            "busy": sum(r["reason"] == "LOCAL_SLM_BUSY" for r in c8_rows),
            "timeouts": sum(r["reason"] == "LOCAL_SLM_TIMEOUT" for r in c8_rows),
        },
        "timeout_recovery": {
            "probe_reason": timeout_probe["reason"],
            "after_timeout_grounded": after_timeout["source_gate"],
            "after_timeout_e2e_ms": after_timeout["e2e_ms"],
        },
        "resources": {
            "cgroup_peak_mib": peak_mib,
            "oom_kill": int(mem_events.get("oom_kill", 0)),
            "memory_events": mem_events,
            "worker_process_leaked": leaked,
        },
        "per_case_summary": [
            {
                "case_id": r["case_id"],
                "schema_valid": r["schema_valid"],
                "source_gate": r["source_gate"],
                "served": r["served"],
                "e2e_ms": r["e2e_ms"],
                "prompt_tokens": r["prompt_tokens"],
                "completion_tokens": r["completion_tokens"],
            }
            for r in seq_rows
        ],
    }
    Path("/tmp/io/result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"arm": arm, "val20_e2e": out["val20_warm_uncached"]["e2e_ms"], "peak_mib": peak_mib, "oom_kill": out["resources"]["oom_kill"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
'''


def _run_arm(
    arm: str,
    slm_root: Path,
    val20_path: Path,
    spec_path: Path | None,
    model_path: Path | None,
    work_dir: Path,
    sustained_min_s: int,
    docker_image: str,
) -> dict[str, Any]:
    arm_dir = work_dir / arm
    if arm_dir.exists():
        shutil.rmtree(arm_dir, ignore_errors=True)
    arm_dir.mkdir(parents=True)
    shutil.copy2(val20_path, arm_dir / "val20.jsonl")
    (arm_dir / "inner.py").write_text(_INNER_SCRIPT, encoding="utf-8", newline="\n")

    cname = f"algosim_p10_qual_{arm}"
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
    cmd = [
        "docker", "run", "--rm", "--pull=never", "--name", cname,
        "--cpus=4", "--memory=4g", "--memory-swap=4g", "--network", "none",
        "-v", f"{slm_root}:/tmp/axo-slm:ro",
        "-v", f"{REPO / 'backend/app'}:/app/app:ro",
        "-v", f"{REPO / 'backend/config'}:/app/config:ro",
        "-v", f"{arm_dir}:/tmp/io",
        "-e", f"PHASE10_QUAL_ARM={arm}",
        "-e", f"PHASE10_SUSTAINED_MIN_S={sustained_min_s}",
    ]
    if spec_path and model_path:
        shutil.copy2(spec_path, arm_dir / "spec.json")
        cmd.extend(["-v", f"{model_path}:/tmp/model.gguf:ro"])
    cmd.extend([docker_image, "python", "/tmp/io/inner.py"])

    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"Docker arm {arm} failed (rc={res.returncode}): {res.stderr[-1200:]}")
    return json.loads((arm_dir / "result.json").read_text(encoding="utf-8"))


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--slm-root", type=Path, default=Path(os.environ.get("AXO_SLM_ROOT", ".")))
    p.add_argument("--val20", required=True, type=Path)
    p.add_argument("--p9-spec", required=True, type=Path)
    p.add_argument("--p9-model", required=True, type=Path)
    p.add_argument("--p10-spec", required=True, type=Path)
    p.add_argument("--p10-model", required=True, type=Path)
    p.add_argument("--work-dir", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--sustained-min-s", type=int, default=45)
    p.add_argument("--docker-image", default=IMAGE)
    args = p.parse_args()

    docker_info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if docker_info.returncode != 0:
        raise RuntimeError(f"Docker daemon unreachable: {docker_info.stderr.strip()}")
    img_id = subprocess.check_output(["docker", "image", "inspect", args.docker_image, "--format", "{{.Id}}"], text=True).strip()
    if img_id != IMAGE:
        raise RuntimeError(f"Docker image mismatch: {img_id} != {IMAGE}")

    if args.work_dir.exists():
        shutil.rmtree(args.work_dir, ignore_errors=True)
    args.work_dir.mkdir(parents=True)
    try:
        arms: dict[str, Any] = {}
        arm_defs = [
            ("v10r", None, None),
            ("p9_r1", args.p9_spec, args.p9_model),
            ("p10_full", args.p10_spec, args.p10_model),
        ]
        for arm_name, sp_file, mdl_file in arm_defs:
            print(f"[Docker 4c/4g] Running arm={arm_name} ...", flush=True)
            arms[arm_name] = _run_arm(
                arm_name,
                args.slm_root,
                args.val20,
                sp_file,
                mdl_file,
                args.work_dir,
                args.sustained_min_s,
                args.docker_image,
            )

        out = {
            "schema": "p10-linux-4c4g-qualification/1",
            "docker_image": img_id,
            "docker_server": docker_info.stdout.strip(),
            "container_constraints": {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none", "slots": 1, "threads": 4, "ctx_size": 1536},
            "val20_sha256": file_digest(args.val20.open("rb"), "sha256").hexdigest(),
            "arms": arms,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("LINUX_QUAL_DONE", flush=True)
    finally:
        if args.work_dir.exists():
            shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
