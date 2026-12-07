"""Workstream I: Linux 4 vCPU / 4 GiB / --network none Docker qualification across P8-S, P10 r2 Hybrid, P11 r2 Hybrid, and P11 r2 Isolated."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any

IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"
REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]

_INNER_SCRIPT = r'''
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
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
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_phase11.db"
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
from app.ai.adaptive_input_router import route_text_input_local_slm
from app.ai.hybrid_offline import hybrid_offline_policy
from app.ai.local_geometry_parser import LOCAL_GEOMETRY_PARSER_VERSION, parse_geometry_problem_locally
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


def setup_cache_dirs():
    (CACHE / "logs").mkdir(parents=True, exist_ok=True)
    (CACHE / "runtime").mkdir(parents=True, exist_ok=True)
    for name in ("models", "archives", "active_model.json", "experimental"):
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


def run_one_case(arm, row, active, model_key, policy, timeout_s=45.0, use_cache=False):
    text = row["text"]
    cid = row["case_id"]
    exp = row.get("expected_status", "SERVED")
    t0 = time.perf_counter()
    schema_ok = False
    gate_ok = False
    correct_status = False
    reason = None
    chosen_route = None
    inf = None
    try:
        if arm in ("p8s_hybrid", "p10_hybrid", "p11_hybrid"):
            wf = "compact_clause_refs_v2" if arm in ("p10_hybrid", "p11_hybrid") else "compact_tuple_v10"
            rec_mode = "same_model_bounded" if arm == "p8s_hybrid" else "off"
            out = route_text_input_local_slm(
                text,
                model_key=model_key,
                wire_format=wf,
                runtime=active,
                strategy="compact_clause",
                closure_mode=lse.V9_CLOSURE_MODE,
                normalizer_version="v4",
                allow_download=False,
                recovery_mode=rec_mode,
                use_cache=use_cache,
                cache_prompt=False,
                threads=4,
                timeout_seconds=timeout_s,
                policy=policy,
            )
            chosen_route = getattr(out.telemetry, "chosen_route", None)
            resp = out.response or {}
            rd = resp.get("route_d") or {}
            reason = (rd.get("refusal") or {}).get("code") or (resp.get("envelope") or {}).get("reason_code")
            schema_ok = out.status == "SERVED" or chosen_route == "LOCAL_PARSER"
            gate_ok = out.status == "SERVED"
            correct_status = (out.status == exp)
            last_t = getattr(active, "_last_inf", None)
            inf = last_t
        else:  # p11_isolated
            inf = active.chat_completion_json(
                messages=w2.build_messages(text),
                grammar=w2.build_grammar(),
                model_key=model_key,
                ctx_size=1536,
                max_tokens=220,
                threads=4,
                cache_prompt=False,
                allow_download=False,
                timeout_s=timeout_s,
            )
            if inf.finish_reason == "length":
                schema_ok = False
                gate_ok = False
                reason = "TRUNCATED_OUTPUT"
                correct_status = (exp == "REFUSED")
            else:
                try:
                    payload = w2.lower(text, inf.raw_content)
                except w2.WireV2Error:
                    schema_ok = False
                    gate_ok = False
                    reason = "WIRE_V2_REJECTED"
                    correct_status = (exp == "REFUSED")
                else:
                    schema_ok = True
                    from app.ai.adapter4_route import run_typed_fact_next_v2_route
                    live = run_typed_fact_next_v2_route(payload)
                    gate_ok = (live.status == "SERVED")
                    reason = live.code
                    correct_status = (live.status == exp)
    except lsr.LocalSlmRuntimeError as exc:
        reason = exc.reason_code
    except Exception as exc:
        reason = type(exc).__name__

    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "case_id": cid,
        "expected_status": exp,
        "schema_valid": schema_ok,
        "served": gate_ok,
        "wrong_served": bool(gate_ok and exp == "REFUSED"),
        "correct_status": correct_status,
        "chosen_route": chosen_route,
        "reason": reason,
        "e2e_ms": dt_ms,
        "cache_hit_slm": bool(chosen_route == "LOCAL_PARSER" or (reason is None and dt_ms < 250)),
    }


def main():
    arm = os.environ["PHASE11_QUAL_ARM"]
    sustained_min_s = int(os.environ.get("PHASE11_SUSTAINED_MIN_S", "45"))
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
            model_key=model_key, role="experimental", repo_id="local/Qwen3-0.6B-AxoV10R", revision="axo-v10r",
            filename=v10_gguf.name, url="", size_bytes=v10_gguf.stat().st_size, sha256=v10_sha,
            license="Apache-2.0", family="qwen3", param_count_b=0.6, quantization="Q4_K_M", supports_thinking=True,
        )
        lsr.LOCAL_SLM_MODELS[model_key] = spec

    matched20 = [json.loads(l) for l in Path("/tmp/io/matched20.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    hyb_mix = [json.loads(l) for l in Path("/tmp/io/hyb_mix.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    parser_prompt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính thể tích khối chóp S.ABCD."
    slm_prompt = hyb_mix[2]["text"] if len(hyb_mix) > 2 else matched20[0]["text"]
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    active = lsr.LocalSlmRuntime(cache_dir=CACHE, parallel_slots=1, threads=4)
    try:
        cold = run_one_case(arm, matched20[0], active, model_key, policy)

        cpu0 = cgroup_keys("cpu.stat").get("usage_usec", 0)
        t0 = time.perf_counter()
        seq20 = [run_one_case(arm, r, active, model_key, policy) for r in matched20]
        seq_wall = time.perf_counter() - t0
        cpu1 = cgroup_keys("cpu.stat").get("usage_usec", cpu0)

        hyb_mix_res = [run_one_case(arm, r, active, model_key, policy) for r in hyb_mix]

        # Parser latency + HTTP cache hits
        p_lats = []
        for _ in range(8):
            tp = time.perf_counter()
            _ = parse_geometry_problem_locally(parser_prompt, use_cache=False)
            p_lats.append(round((time.perf_counter() - tp) * 1000.0, 2))

        cache_iso = {}
        if arm in ("p11_hybrid", "p8s_hybrid"):
            rec_mode = "same_model_bounded" if arm == "p8s_hybrid" else "off"

            def _wire_cache_key(wf_name: str) -> str:
                s_ver = "local-clause-refs/2" if wf_name == "compact_clause_refs_v2" else lse.SLM_COMPACT_TUPLE_V10_SCHEMA_VERSION
                key, _ = lsr.build_local_slm_cache_identity(
                    exact_input_text=slm_prompt,
                    model_key=model_key,
                    model_sha256=spec.sha256,
                    runtime_version=lsr.LOCAL_SLM_RUNTIME_V9_VERSION,
                    strategy="compact_clause",
                    schema_version=s_ver,
                    schema_sha256=lse._compact_schema_sha256(wf_name),
                    grounding_policy_version=lse._compact_grounding_policy_version(
                        False,
                        closure_mode=lse.V9_CLOSURE_MODE,
                        normalizer_version="v4",
                        grammar_mode="gbnf",
                        allow_parser_reconcile=False,
                        wire_format=wf_name,
                        recovery_mode=rec_mode,
                    ),
                    parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
                    capability_identity=lse.compute_local_slm_capability_identity(),
                    namespace=lsr.LOCAL_SLM_CACHE_V9_NAMESPACE,
                )
                return key

            k_v10 = _wire_cache_key("compact_tuple_v10")
            k_r2 = _wire_cache_key("compact_clause_refs_v2")
            cache_iso = {"v10_key": k_v10, "r2_key": k_r2, "keys_disjoint": k_v10 != k_r2}

        t_sus0 = time.perf_counter()
        sus_rows, rounds = [], 0
        sample = matched20[:3]
        with ThreadPoolExecutor(max_workers=4) as pool:
            while rounds < 2 or (rounds < 6 and time.perf_counter() - t_sus0 < sustained_min_s):
                futs = [pool.submit(run_one_case, arm, c, active, model_key, policy) for c in sample]
                for f in futs:
                    sus_rows.append(f.result())
                rounds += 1

        with ThreadPoolExecutor(max_workers=8) as pool:
            c8_rows = list(pool.map(lambda c: run_one_case(arm, c, active, model_key, policy, timeout_s=30.0), matched20[:8]))

        server_ctx = advertised_ctx()
        loaded_id = active.loaded_model_identity() or {}
        pid_before = active.status().get("server_pid")
        peak_mib = cgroup_peak_mib()
        mem_events = cgroup_keys("memory.events")
    finally:
        active.shutdown()

    leaked = Path(f"/proc/{pid_before}").exists() if pid_before else False
    out = {
        "arm": arm,
        "model_key": model_key,
        "model_sha256": loaded_id.get("actual_disk_sha256") or spec.sha256,
        "server_context": server_ctx,
        "cold_start": cold,
        "matched_20": {
            "n": len(seq20),
            "wall_s": round(seq_wall, 2),
            "correct_status": sum(r["correct_status"] for r in seq20),
            "wrong_served": sum(r["wrong_served"] for r in seq20),
            "e2e_ms": percentiles([r["e2e_ms"] for r in seq20]),
            "cpu_seconds_per_req": round((cpu1 - cpu0) / 1e6 / max(1, len(seq20)), 3),
        },
        "hybrid_mix": {
            "n": len(hyb_mix_res),
            "correct_status": sum(r["correct_status"] for r in hyb_mix_res),
            "wrong_served": sum(r["wrong_served"] for r in hyb_mix_res),
            "parser_only": sum(r["chosen_route"] == "LOCAL_PARSER" for r in hyb_mix_res),
            "e2e_ms": percentiles([r["e2e_ms"] for r in hyb_mix_res]),
        },
        "parser_latency_ms": percentiles(p_lats),
        "cache_isolation": cache_iso,
        "c4_sustained": {"rounds": rounds, "attempts": len(sus_rows), "correct_status": sum(r["correct_status"] for r in sus_rows), "busy": sum(r["reason"] == "LOCAL_SLM_BUSY" for r in sus_rows)},
        "c8_overload": {"attempts": len(c8_rows), "correct_status": sum(r["correct_status"] for r in c8_rows), "busy": sum(r["reason"] == "LOCAL_SLM_BUSY" for r in c8_rows), "timeouts": sum(r["reason"] == "LOCAL_SLM_TIMEOUT" for r in c8_rows)},
        "resources": {"cgroup_peak_mib": peak_mib, "oom_kill": int(mem_events.get("oom_kill", 0)), "worker_process_leaked": leaked},
    }
    Path("/tmp/io/result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"arm": arm, "m20": out["matched_20"], "peak_mib": peak_mib, "oom": out["resources"]["oom_kill"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
'''


def _run_arm(arm: str, slm_root: Path, m20: Path, mix: Path, spec_path: Path | None, model_path: Path | None, work_dir: Path, sustained_min_s: int, docker_image: str) -> dict[str, Any]:
    arm_dir = work_dir / arm
    if arm_dir.exists():
        shutil.rmtree(arm_dir, ignore_errors=True)
    arm_dir.mkdir(parents=True)
    shutil.copy2(m20, arm_dir / "matched20.jsonl")
    shutil.copy2(mix, arm_dir / "hyb_mix.jsonl")
    (arm_dir / "inner.py").write_text(_INNER_SCRIPT, encoding="utf-8", newline="\n")

    cname = f"algosim_p11_qual_{arm}"
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
    cmd = [
        "docker", "run", "--rm", "--pull=never", "--name", cname,
        "--cpus=4", "--memory=4g", "--memory-swap=4g", "--network", "none",
        "-v", f"{slm_root}:/tmp/axo-slm:ro",
        "-v", f"{REPO / 'backend/app'}:/app/app:ro",
        "-v", f"{REPO / 'backend/config'}:/app/config:ro",
        "-v", f"{arm_dir}:/tmp/io",
        "-e", f"PHASE11_QUAL_ARM={arm}",
        "-e", f"PHASE11_SUSTAINED_MIN_S={sustained_min_s}",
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
    p.add_argument("--slm-root", type=Path, default=Path(os.environ.get("AXO_SLM_ROOT", r"C:\tmp\axo-slm")))
    p.add_argument("--storage-root", type=Path, default=Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage")))
    p.add_argument("--p11-spec", type=Path, required=True)
    p.add_argument("--p11-model", type=Path, required=True)
    p.add_argument("--work-dir", type=Path, default=Path(r"C:\tmp\p11-scratch\linux_qual"))
    p.add_argument("--sustained-min-s", type=int, default=30)
    p.add_argument("--docker-image", default=IMAGE)
    args = p.parse_args()

    docker_info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if docker_info.returncode != 0:
        raise RuntimeError(f"Docker daemon unreachable: {docker_info.stderr.strip()}")
    img_id = subprocess.check_output(["docker", "image", "inspect", args.docker_image, "--format", "{{.Id}}"], text=True).strip()
    if img_id != IMAGE:
        raise RuntimeError(f"Docker image mismatch: {img_id} != {IMAGE}")

    p10_study = args.storage_root / "research/SS1/semantic-learning-generalization-20261206"
    p11_study = args.storage_root / "research/SS1/semantic-reliability-hybrid-20261206"
    p10_spec = p10_study / "p10-r2-full/model/model_spec.json"
    p10_model = p10_study / "p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf"

    if args.work_dir.exists():
        shutil.rmtree(args.work_dir, ignore_errors=True)
    args.work_dir.mkdir(parents=True)
    try:
        # Prepare matched 20-case workload (from P10 val40[:20]) + 12-case Hybrid parser/SLM/negative mix (from val_p11)
        m20_path = args.work_dir / "matched20.jsonl"
        val40 = [json.loads(l) for l in (p10_study / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        m20_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in val40[:20]) + "\n", encoding="utf-8")

        val60 = [json.loads(l) for l in (p11_study / "datasets/val_p11_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        neg_mix = [r for r in val60 if r.get("expected_status") != "SERVED"][:4]
        pos_mix = [r for r in val60 if r.get("expected_status") == "SERVED"][:8]
        mix_path = args.work_dir / "hyb_mix.jsonl"
        mix_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in (pos_mix + neg_mix)) + "\n", encoding="utf-8")

        arms = {}
        for arm_name, sp_f, mdl_f in (
            ("p8s_hybrid", None, None),
            ("p10_hybrid", p10_spec, p10_model),
            ("p11_hybrid", args.p11_spec, args.p11_model),
            ("p11_isolated", args.p11_spec, args.p11_model),
        ):
            print(f"[Docker 4c/4g] Running {arm_name} ...", flush=True)
            arms[arm_name] = _run_arm(arm_name, args.slm_root, m20_path, mix_path, sp_f, mdl_f, args.work_dir, args.sustained_min_s, args.docker_image)

        out = {
            "schema": "p11-linux-4c4g-qualification/1",
            "docker_image": img_id,
            "docker_server": docker_info.stdout.strip(),
            "container_constraints": {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none", "slots": 1, "threads": 4, "ctx_size": 1536},
            "arms": arms,
        }
        (RUN / "LINUX_4C4G_QUALIFICATION.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("LINUX_P11_QUAL_DONE")
    finally:
        if args.work_dir.exists():
            shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
