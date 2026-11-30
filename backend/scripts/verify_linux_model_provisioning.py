# -*- coding: utf-8 -*-
"""Linux clean Docker provisioning & persistence verification (`4 vCPU / 4 GiB / LOCAL_SLM_THREADS=4 / --network none`).

Strictly uses isolated `wt3-c163-*` container names and cleans up every temporary container and temp staging directory.
Never touches sibling containers (`polish-backend`, `polish-pg`).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.local_slm_runtime import (  # noqa: E402
    FINETUNED_LOCAL_SLM_MODEL_KEY,
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
    LOCAL_SLM_MODELS,
    V9_LOCAL_SLM_MODEL_KEY,
    resolve_local_slm_cache_dir,
)

MODEL2_SHIPPED_POLICY = (
    BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"
)
MODEL2_V3_SHA256 = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"
DOCKER_IMAGE = "wt3-p13-backend:model1"


def _run(cmd: list[str], *, timeout: int = 120, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "MSYS_NO_PATHCONV": "1"}
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return res


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _provision_linux_storage(root: Path, fault_dir: Path, cache_dir: Path) -> dict[str, Any]:
    """Populate `/opt/axo/storage`-shaped persistent directory from existing host cache (`0` downloads)."""
    models_dir = root / "models"
    runtime_dir = root / "runtime"
    manifests_dir = root / "manifests"
    m2_dir = models_dir / "model2"
    corr_dir = fault_dir / "corrupt_v9"
    for d in (
        models_dir / V9_LOCAL_SLM_MODEL_KEY,
        models_dir / FINETUNED_LOCAL_SLM_MODEL_KEY,
        m2_dir,
        runtime_dir,
        manifests_dir,
        root / "logs",
        corr_dir / "models" / V9_LOCAL_SLM_MODEL_KEY,
        corr_dir / "logs",
    ):
        d.mkdir(parents=True, exist_ok=True)

    # Copy V9 & V7 GGUFs
    v9_src = cache_dir / "models" / V9_LOCAL_SLM_MODEL_KEY / LOCAL_SLM_MODELS[V9_LOCAL_SLM_MODEL_KEY].filename
    v7_src = cache_dir / "models" / FINETUNED_LOCAL_SLM_MODEL_KEY / LOCAL_SLM_MODELS[FINETUNED_LOCAL_SLM_MODEL_KEY].filename
    shutil.copy2(v9_src, models_dir / V9_LOCAL_SLM_MODEL_KEY / v9_src.name)
    shutil.copy2(v7_src, models_dir / FINETUNED_LOCAL_SLM_MODEL_KEY / v7_src.name)
    shutil.copy2(MODEL2_SHIPPED_POLICY, m2_dir / MODEL2_SHIPPED_POLICY.name)

    # Verify pinned Linux llama.cpp binary archive SHA-256 and extract cleanly inside Linux container
    tgz = cache_dir / "archives" / LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.asset_name
    if not tgz.is_file():
        raise FileNotFoundError(f"Missing Linux runtime archive: {tgz}")
    if _sha256(tgz) != LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.sha256:
        raise RuntimeError("Linux llama.cpp archive SHA-256 mismatch")

    init_code = f"""
import shutil
from pathlib import Path
from app.ai.local_slm_runtime import (
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
    V9_LOCAL_SLM_MODEL_KEY,
    _safe_extract_tar_gz,
    write_active_local_slm_model_key,
)

linux_rt = Path("/opt/axo/storage/runtime/llama.cpp-b12470-ubuntu-x64")
_safe_extract_tar_gz(
    Path("/archives/" + {LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.asset_name!r}),
    linux_rt,
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
)
write_active_local_slm_model_key(
    V9_LOCAL_SLM_MODEL_KEY,
    reason="linux_clean_provision",
    cache_dir="/opt/axo/storage",
)
corr_rt = Path("/opt/axo/fault/corrupt_v9/runtime")
if corr_rt.exists():
    shutil.rmtree(corr_rt)
shutil.copytree("/opt/axo/storage/runtime", corr_rt, symlinks=True)
"""
    _run([
        "docker", "run", "--rm",
        "--name", "wt3-c163-init",
        "--network", "none",
        "-e", "PYTHONPATH=/app",
        "-e", "LOCAL_SLM_MODEL_PATH=",
        "-v", f"{BACKEND_DIR / 'app'}:/app/app:ro",
        "-v", f"{root}:/opt/axo/storage:rw",
        "-v", f"{fault_dir}:/opt/axo/fault:rw",
        "-v", f"{tgz.parent}:/archives:ro",
        DOCKER_IMAGE,
        "python", "-c", init_code,
    ])

    shutil.copy2(MODEL2_SHIPPED_POLICY, manifests_dir / "model2_v3_s1_copy.json")

    return {
        "v9_sha256": _sha256(models_dir / V9_LOCAL_SLM_MODEL_KEY / v9_src.name),
        "v7_sha256": _sha256(models_dir / FINETUNED_LOCAL_SLM_MODEL_KEY / v7_src.name),
        "m2_sha256": _sha256(m2_dir / MODEL2_SHIPPED_POLICY.name),
        "linux_archive_sha256": LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.sha256,
    }


def _docker_py(container: str, code: str, env_map: dict[str, str] | None = None, *, check: bool = True) -> dict[str, Any]:
    env_args: list[str] = []
    for k, v in (env_map or {}).items():
        env_args.extend(["-e", f"{k}={v}"])
    res = _run(["docker", "exec", *env_args, container, "python", "-c", code], timeout=120, check=check)
    out = res.stdout.strip().splitlines()
    for line in reversed(out):
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue
    return {"returncode": res.returncode, "stdout": res.stdout.strip(), "stderr": res.stderr.strip()}


def run_linux_provisioning_suite(*, out_path: Path, cache_dir: str | Path | None = None) -> dict[str, Any]:
    cache = resolve_local_slm_cache_dir(cache_dir)
    cname = "wt3-c163-provision"
    cname_recreate = "wt3-c163-recreate"

    # Cleanup any stale wt3-c163 containers beforehand
    for n in (cname, cname_recreate, "wt3-c163-init"):
        _run(["docker", "rm", "-f", n], check=False)

    prob_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật với AB = 2a, AD = 4a, "
        "SA vuông góc với mặt phẳng (ABCD) và SA = 4a. Tính thể tích khối chóp S.ABCD."
    )
    probe_slm_text = (
        "Cho hình chóp S.ABCD với đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 3a. "
        "Gọi M là trung điểm của SC. Khoảng cách từ điểm M đến mặt phẳng (ABCD) bằng bao nhiêu?"
    )

    with tempfile.TemporaryDirectory(prefix="wt3_linux_storage_") as tmp_str:
        storage = Path(tmp_str) / "storage"
        fault_dir = Path(tmp_str) / "fault_cases"
        logs_dir = Path(tmp_str) / "logs"
        fault_logs_dir = Path(tmp_str) / "fault_logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        fault_logs_dir.mkdir(parents=True, exist_ok=True)
        fault_dir.mkdir(parents=True, exist_ok=True)
        prov_hashes = _provision_linux_storage(storage, fault_dir, cache)

        app_host = str(BACKEND_DIR / "app")
        scripts_host = str(BACKEND_DIR / "scripts")
        storage_host = str(storage)
        fault_host = str(fault_dir)
        logs_host = str(logs_dir)
        fault_logs_host = str(fault_logs_dir)

        # Prepare isolated fault artifacts in fault_dir (originals untouched!)
        # 1. Missing model dir
        (fault_dir / "missing").mkdir(parents=True, exist_ok=True)
        # 2. Corrupted GGUF file (truncated/mutated)
        corr = fault_dir / "corrupt_v9"
        (corr / "models" / V9_LOCAL_SLM_MODEL_KEY / "Qwen3-0.6B-AxoV9-Q4_K_M.gguf").write_bytes(b"CORRUPTED_GGUF_BYTES")
        # 3. Incompatible Model 2 operator contract
        bad_m2_art = json.loads(MODEL2_SHIPPED_POLICY.read_text(encoding="utf-8"))
        bad_m2_art["operator_contract"] = "deadbeef00000000"
        (fault_dir / "bad_contract_m2.json").write_text(json.dumps(bad_m2_art), encoding="utf-8")
        # 4. Bad checksum M2 file (mutated byte on pinned sha) + malformed M2 file
        bad_hash_m2 = fault_dir / "bad_hash_m2.json"
        bad_hash_m2.write_bytes(MODEL2_SHIPPED_POLICY.read_bytes() + b" ")
        malformed_m2 = fault_dir / "malformed_m2.json"
        malformed_m2.write_text("{corrupt_json", encoding="utf-8")

        try:
            def _start_container(name: str) -> None:
                _run([
                    "docker", "run", "-d",
                    "--name", name,
                    "--cpus", "4",
                    "--memory", "4g",
                    "--network", "none",
                    "-e", "ALLOW_LIVE_AI=0",
                    "-e", "PYTHONPATH=/app",
                    "-e", "LOCAL_SLM_MODEL_PATH=",
                    "-e", "LOCAL_SLM_CACHE_DIR=/opt/axo/storage",
                    "-e", "LOCAL_SLM_THREADS=4",
                    "-e", "AXO_DYNAMIC_CONSTRUCTION_MODE=experimental",
                    "-e", "AXO_CONSTRUCTION_SEARCH_ENGINE=optimized",
                    "-e", "AXO_CONSTRUCTION_EXECUTION=process",
                    "-e", "AXO_MODEL2_ADVISOR_MODE=off",
                    "-e", "HOME=/tmp",
                    "-v", f"{storage_host}:/opt/axo/storage:ro",
                    "-v", f"{logs_host}:/opt/axo/storage/logs:rw",
                    "-v", f"{fault_host}:/opt/axo/fault:ro",
                    "-v", f"{fault_logs_host}:/opt/axo/fault/corrupt_v9/logs:rw",
                    "-v", f"{app_host}:/app/app:ro",
                    "-v", f"{scripts_host}:/app/scripts:ro",
                    DOCKER_IMAGE,
                    "sleep", "600",
                ])

            _start_container(cname)

            # 1. Provision status & SHA-256 verification inside container
            verify_cmd = _run([
                "docker", "exec", cname, "python", "scripts/provision_local_slm.py", "--status", "--verify", "--json"
            ])
            status_1 = json.loads(verify_cmd.stdout)
            assert status_1["ok"] is True

            # 2. Model 1 llama.cpp inference + M0 DC inside container + Opt-in Model 2 + Rollback to V7
            code_run_check = f"""
import json, os, sys
from app.ai.adaptive_input_router import route_text_input_local_slm, route_text_input
from app.ai.hybrid_offline import hybrid_offline_policy
from app.ai.local_slm_runtime import ensure_local_slm_provisioned, resolve_llama_cpp_runtime_spec
from app.ai.local_slm_extractor import run_local_slm_extraction
from app.simulation.construction.policy import load_policy_artifact

pol = hybrid_offline_policy({{"HYBRID_ROUTE_D_PREVIEW": "1"}})
# A. Direct Local SLM V9 inference on natural wording bypassing regex shortcuts
slm_res = run_local_slm_extraction({probe_slm_text!r}, model_key="qwen3-0.6b-axo-v9-q4_k_m", closure_mode="v9_closure", normalizer_version="v4", allow_download=False)
# B. Route + Dynamic Construction M0
dc_res = route_text_input({prob_text!r}, allow_live_ai=False, policy=pol)
# C. Opt-in Model 2 v3_s1 load & DC
m2_pol = load_policy_artifact("/opt/axo/storage/models/model2/axo-construction-policy-v3_s1.json", expected_sha256={MODEL2_V3_SHA256!r})
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
os.environ["AXO_MODEL2_POLICY_PATH"] = "/opt/axo/storage/models/model2/axo-construction-policy-v3_s1.json"
os.environ["AXO_MODEL2_POLICY_SHA256"] = {MODEL2_V3_SHA256!r}
dc_m2_res = route_text_input({prob_text!r}, allow_live_ai=False, policy=hybrid_offline_policy({{"HYBRID_ROUTE_D_PREVIEW": "1"}}))
# D. Rollback to V7 verify & shutdown cleanly
prov_v7 = ensure_local_slm_provisioned(model_key="qwen3-0.6b-axo-v7-q4_k_m", allow_download=False, force_rehash=True)
from app.ai.local_slm_runtime import shutdown_global_local_slm_runtimes
from app.simulation.construction import worker_pool
worker_pool.shutdown()
shutdown_global_local_slm_runtimes()
print(json.dumps({{
    "platform": resolve_llama_cpp_runtime_spec().platform_key,
    "slm_v9_ok": slm_res.ok,
    "slm_v9_model_sha": slm_res.model_sha256,
    "dc_m0_status": dc_res.status,
    "dc_m0_answer": dc_res.response.get("route_d", {{}}).get("answers"),
    "dc_m0_attached": dc_res.response.get("route_d", {{}}).get("dynamic_construction", {{}}).get("attached"),
    "dc_m2_status": dc_m2_res.status,
    "dc_m2_answer": dc_m2_res.response.get("route_d", {{}}).get("answers"),
    "m2_model_id": m2_pol.model_id,
    "rollback_v7_sha": prov_v7.model_spec.sha256,
}}, ensure_ascii=False))
"""
            res_before = _docker_py(cname, code_run_check)
            assert res_before["dc_m0_status"] == "SERVED"
            assert res_before["dc_m2_status"] == "SERVED"

            # 3. Container restart + verify persistent model & identical output
            _run(["docker", "restart", cname])
            res_after_restart = _docker_py(cname, code_run_check)
            assert res_after_restart["dc_m0_answer"] == res_before["dc_m0_answer"]
            assert res_after_restart["slm_v9_ok"] == res_before["slm_v9_ok"]

            # 4. Fault / negative checks inside running container
            code_faults = f"""
import json
from app.ai.local_slm_runtime import LocalSlmRuntimeError, ensure_local_slm_provisioned
from app.simulation.construction.policy import PolicyLoadError, load_policy_artifact

out = {{}}
for label, fn in [
    ("missing_m1", lambda: ensure_local_slm_provisioned(model_key="qwen3-0.6b-axo-v9-q4_k_m", cache_dir="/opt/axo/fault/missing", allow_download=False, force_rehash=True)),
    ("corrupt_m1", lambda: ensure_local_slm_provisioned(model_key="qwen3-0.6b-axo-v9-q4_k_m", cache_dir="/opt/axo/fault/corrupt_v9", allow_download=False, force_rehash=True)),
    ("wrong_pin_m2", lambda: load_policy_artifact("/opt/axo/storage/models/model2/axo-construction-policy-v3_s1.json", expected_sha256="0"*64)),
    ("corrupt_m2", lambda: load_policy_artifact("/opt/axo/fault/bad_hash_m2.json", expected_sha256={MODEL2_V3_SHA256!r})),
    ("malformed_m2", lambda: load_policy_artifact("/opt/axo/fault/malformed_m2.json")),
    ("incompatible_m2", lambda: load_policy_artifact("/opt/axo/fault/bad_contract_m2.json")),
]:
    try:
        fn()
        out[label] = "UNEXPECTED_PASS"
    except (LocalSlmRuntimeError, PolicyLoadError) as exc:
        out[label] = getattr(exc, "reason_code", None) or getattr(exc, "code", type(exc).__name__)
print(json.dumps(out))
"""
            faults = _docker_py(cname, code_faults)

            # Check processes before removal (no orphaned llama-server or worker; scan /proc cleanly without procps)
            proc_info = _docker_py(
                cname,
                "import json, pathlib; comms = [p.read_text(errors='ignore').strip() for p in pathlib.Path('/proc').glob('[0-9]*/comm')]; print(json.dumps({'leaked': [c for c in comms if 'llama-server' in c]}))",
            )
            leaked = proc_info.get("leaked", [])

            # 5. Recreate container from scratch with SAME persistent storage mount
            _run(["docker", "rm", "-f", cname])
            _start_container(cname_recreate)
            res_recreated = _docker_py(cname_recreate, code_run_check)
            assert res_recreated["dc_m0_answer"] == res_before["dc_m0_answer"]
            assert res_recreated["slm_v9_model_sha"] == res_before["slm_v9_model_sha"]
            assert res_recreated["m2_model_id"] == res_before["m2_model_id"]

            report = {
                "schema": "axo-linux-model-provisioning-report/1",
                "tested_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "docker_image": DOCKER_IMAGE,
                "resource_profile": {"cpus": 4, "memory": "4g", "LOCAL_SLM_THREADS": 4, "network": "none"},
                "persistent_mount_layout": {
                    "/opt/axo/storage": "host-backed persistent dir mounted read-only (:ro)",
                    "/opt/axo/storage/logs": "writable log submount (:rw)",
                },
                "provisioned_hashes": prov_hashes,
                "initial_run": res_before,
                "after_restart": res_after_restart,
                "after_recreate": res_recreated,
                "output_consistency_after_restart_and_recreate": (
                    res_before == res_after_restart == res_recreated
                ),
                "fault_and_rollback_checks": faults,
                "leaked_processes_before_rm": len(leaked),
                "sibling_containers_untouched": ["polish-backend", "polish-pg"],
                "vps_production_caveat": "Docker acceptance confirms clean container provisioning & persistent mount recovery ONLY; live VPS deployment acceptance remains NOT_DEPLOYED.",
            }
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return report
        finally:
            for n in (cname, cname_recreate, "wt3-c163-init"):
                _run(["docker", "rm", "-f", n], check=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rep = run_linux_provisioning_suite(out_path=Path(args.out))
    print("LINUX_PROVISIONING_OK", rep["output_consistency_after_restart_and_recreate"], rep["fault_and_rollback_checks"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
