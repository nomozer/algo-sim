# -*- coding: utf-8 -*-
"""Phase K — Model Artifact Readiness, Fault Drills & Container Restart/Recreate Verification.

Reuses `backend/scripts/manage_model_artifacts.py` (`collect_inventory`, `build_unified_manifest`,
`verify_backup_restore`) plus isolated fault-injection (`MISSING_MODEL_ARTIFACT`,
`CHECKSUM_MISMATCH`, `CORRUPTED_WEIGHTS`, `INCOMPATIBLE_FEATURE_SCHEMA`), rollback drills,
and Docker container restart/recreate checks (`wt3-p13-backend:model1`, zero external calls).

Writes sanitized `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/MODEL_ARTIFACT_READINESS_REPORT.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.construction.policy import (  # noqa: E402
    FEATURE_DIM,
    PolicyLoadError,
    load_policy_artifact,
    plan_for_advisor_mode,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import build_initial_frame  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
import manage_model_artifacts as MMA  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
OUT_PATH = RUN_DIR / "MODEL_ARTIFACT_READINESS_REPORT.json"


def _sanitize_obj(obj: Any) -> Any:
    raw = json.dumps(obj, ensure_ascii=False)
    local_app = os.environ.get("LOCALAPPDATA", "")
    user_prof = os.environ.get("USERPROFILE", "")
    # Order longest / specific first
    repls = [
        (str(REPO_ROOT), "."),
        (str(REPO_ROOT).replace("\\", "\\\\"), "."),
        (str(REPO_ROOT).replace("\\", "/"), "."),
    ]
    if local_app:
        repls.extend([
            (local_app, "%LOCALAPPDATA%"),
            (local_app.replace("\\", "\\\\"), "%LOCALAPPDATA%"),
            (local_app.replace("\\", "/"), "%LOCALAPPDATA%"),
        ])
    if user_prof:
        repls.extend([
            (user_prof, "%USERPROFILE%"),
            (user_prof.replace("\\", "\\\\"), "%USERPROFILE%"),
            (user_prof.replace("\\", "/"), "%USERPROFILE%"),
        ])
    for src, dst in repls:
        if src:
            raw = raw.replace(src, dst)
    return json.loads(raw)


def run_fault_and_rollback_drills() -> dict[str, Any]:
    v5_path = MMA.MODEL2_SHIPPED_POLICY
    v5_sha = MMA.sha256_file(v5_path)
    v3_path = MMA.MODEL2_LEGACY_V3_S1_POLICY

    results: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="pk-drills-") as td_str:
        td = Path(td_str)

        # 1. Missing model artifact
        try:
            load_policy_artifact(td / "does_not_exist.json", expected_sha256=v5_sha)
            results["missing_artifact_fail_closed"] = {"passed": False}
        except PolicyLoadError as exc:
            results["missing_artifact_fail_closed"] = {"passed": exc.code == "MISSING_MODEL_ARTIFACT", "code": exc.code}

        # 2. Checksum mismatch & corrupted weights
        v5_obj = json.loads(v5_path.read_text(encoding="utf-8"))
        bad_hash_copy = td / "v5_tampered.json"
        v5_obj_tampered = json.loads(json.dumps(v5_obj))
        v5_obj_tampered["weights"]["b2"] = float(v5_obj_tampered["weights"]["b2"]) + 1.25
        bad_hash_copy.write_text(json.dumps(v5_obj_tampered), encoding="utf-8")

        try:
            load_policy_artifact(bad_hash_copy, expected_sha256=v5_sha)
            results["pin_checksum_mismatch_fail_closed"] = {"passed": False}
        except PolicyLoadError as exc:
            results["pin_checksum_mismatch_fail_closed"] = {"passed": exc.code == "CHECKSUM_MISMATCH", "code": exc.code}

        try:
            load_policy_artifact(bad_hash_copy, expected_sha256=None)
            results["corrupted_weights_sha_fail_closed"] = {"passed": False}
        except PolicyLoadError as exc:
            results["corrupted_weights_sha_fail_closed"] = {"passed": exc.code == "CHECKSUM_MISMATCH", "code": exc.code}

        # 3. Incompatible 69-dim V3_S1 schema
        try:
            load_policy_artifact(v3_path)
            results["incompatible_v3_69dim_fail_closed"] = {"passed": False}
        except PolicyLoadError as exc:
            results["incompatible_v3_69dim_fail_closed"] = {"passed": exc.code == "INCOMPATIBLE_FEATURE_SCHEMA", "code": exc.code}

        # 4. Planner fail-closed to M0 on corrupted pin + M0 rollback drill
        solid = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"], "quote": "Cho hình chóp K.EFGH"}
        prems = [
            {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["E", "F", "G", "H"], "quotes": ["đáy EFGH là hình chữ nhật"]},
            {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "3a", "quotes": ["EF = 3a"]},
            {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "H"], "value": "5a", "quotes": ["EH = 5a"]},
            {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G", "H"], "quotes": ["KE vuông góc (EFGH)"]},
            {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "4a", "quotes": ["KE = 4a"]},
        ]
        fr = build_initial_frame(
            case_id="pk_drill",
            problem_text="Cho hình chóp K.EFGH có đáy EFGH là hình chữ nhật với EF = 3a, EH = 5a, KE vuông góc (EFGH) và KE = 4a.",
            solid_spec=solid,
            chart_premises=prems,
            pending_constructions=(),
            length_unit="a",
        )
        goals = (GoalSpec("distance_point_plane", {"point": "E", "plane": ["K", "F", "G"]}, "a"),)
        dp = DynamicConstructionPlanner(mode="v2")

        old_env = {k: os.environ.get(k) for k in ("AXO_MODEL2_ADVISOR_MODE", "AXO_MODEL2_POLICY_PATH", "AXO_MODEL2_POLICY_SHA256")}
        try:
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
            os.environ["AXO_MODEL2_POLICY_PATH"] = str(bad_hash_copy)
            os.environ["AXO_MODEL2_POLICY_SHA256"] = v5_sha
            r_fault = plan_for_advisor_mode(dp, "trained_policy", frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1))
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
            r_rb = plan_for_advisor_mode(dp, "off", frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1))
        finally:
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        m2_fault = r_fault.telemetry.get("model2_policy") or {}
        results["planner_fault_fallback_and_m0_rollback"] = {
            "passed": bool(
                r_fault.status == "GOAL_VERIFIED"
                and m2_fault.get("loaded") is False
                and m2_fault.get("load_failure") == "CHECKSUM_MISMATCH"
                and r_rb.status == "GOAL_VERIFIED"
                and r_fault.best_plan is not None
                and r_rb.best_plan is not None
                and r_fault.best_plan.answers == r_rb.best_plan.answers
            ),
            "fault_load_failure": m2_fault.get("load_failure"),
            "fault_answer": r_fault.best_plan.answers if r_fault.best_plan else None,
            "m0_rollback_answer": r_rb.best_plan.answers if r_rb.best_plan else None,
        }

    return results


def run_docker_restart_recreate_drill() -> dict[str, Any]:
    """Verify Model 1 AxoV9 & Model 2 V5 remain functional across container restart AND container recreate (--network none)."""
    cname = "wt3-c165-phasek-lifecycle"
    cache_dir = Path(os.environ["LOCALAPPDATA"]) / "axo-slm"
    v9_path = cache_dir / "models" / "qwen3-0.6b-axo-v9-q4_k_m" / "Qwen3-0.6B-AxoV9-Q4_K_M.gguf"
    v5_sha = MMA.sha256_file(MMA.MODEL2_SHIPPED_POLICY)
    check_py = (
        "import hashlib; "
        "from pathlib import Path; "
        "from app.ai.local_slm_runtime import ensure_local_slm_provisioned; "
        "from app.simulation.construction.policy import load_policy_artifact; "
        "prov = ensure_local_slm_provisioned(model_key='qwen3-0.6b-axo-v9-q4_k_m', allow_download=False); "
        "pol = load_policy_artifact('/app/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json', expected_sha256='" + v5_sha + "'); "
        "sc = pol.score([[0.0]*86]); "
        "v9_sha = hashlib.sha256(Path('/mnt/axo/models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf').read_bytes()).hexdigest(); "
        "print('LIFECYCLE_OK', len(sc), prov.server_executable.is_file(), v9_sha == '73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35')"
    )
    if not v9_path.is_file():
        return {"passed": False, "error": "MISSING_AXOV9_HOST_FILE"}

    def _create_and_start() -> None:
        subprocess.run(
            [
                "docker", "run", "-d", "--name", cname,
                "--cpus=2", "--memory=2g", "--network", "none",
                "-v", f"{(BACKEND_DIR / 'app').resolve()}:/app/app:ro",
                "-v", f"{(cache_dir / 'models').resolve()}:/mnt/axo/models:ro",
                "-e", "ALLOW_LIVE_AI=0",
                "-e", "GEMINI_API_KEY=",
                "-e", "PYTHONPATH=/app",
                "-e", "LOCAL_SLM_MODEL_PATH=/mnt/axo/models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
                "wt3-p13-backend:model1",
                "sleep", "120",
            ],
            capture_output=True, text=True, check=True,
        )

    def _exec_check() -> str:
        p = subprocess.run(["docker", "exec", cname, "python", "-c", check_py], capture_output=True, text=True, check=True)
        return p.stdout.strip()

    subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)
    try:
        _create_and_start()
        out_initial = _exec_check()
        subprocess.run(["docker", "restart", cname], capture_output=True, text=True, check=True)
        out_restarted = _exec_check()
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, text=True, check=True)
        _create_and_start()
        out_recreated = _exec_check()
    finally:
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, check=False)

    rem = [n for n in subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, text=True, check=False).stdout.splitlines() if "phasek" in n]
    ok = (
        "LIFECYCLE_OK 1 True True" in out_initial
        and "LIFECYCLE_OK 1 True True" in out_restarted
        and "LIFECYCLE_OK 1 True True" in out_recreated
        and not rem
    )
    return {
        "passed": ok,
        "initial_check": out_initial,
        "after_restart_check": out_restarted,
        "after_recreate_check": out_recreated,
        "leftover_containers": rem,
    }


def main() -> int:
    print("[Phase K] Collecting Model 1 + Model 2 artifact inventory & unified manifest...", flush=True)
    inv = MMA.collect_inventory(verify_hashes=True)
    manifest = MMA.build_unified_manifest(inv)
    print("[Phase K] Running backup/restore + AxoV9/AxoV7 rollback + V5/V3 drills...", flush=True)
    backup_rep = MMA.verify_backup_restore()
    print("[Phase K] Running isolated fault drills...", flush=True)
    fault_drills = run_fault_and_rollback_drills()
    print("[Phase K] Running Docker container restart & recreate drill...", flush=True)
    docker_drill = run_docker_restart_recreate_drill()

    m1_train = inv["model1"]["training_artifacts"]
    missing_prereqs = {
        "base_hf_local_dir": {
            "status": m1_train["base_hf_local_dir"]["status"],
            "impact": (
                "MISSING: Historical Qwen/Qwen3-0.6B HuggingFace base directory is absent locally. "
                "Cannot re-run HF->LoRA training or resume old optimizer run without a separate, explicitly authorized online provisioning step. "
                "Zero impact on local inference or fine-tuned GGUF serving (AxoV9/AxoV7 merged Q4_K_M & F16 GGUF and final LoRA adapter weights are PRESENT)."
            ),
        },
        "v9_trainer_state": {
            "status": m1_train["v9_trainer_state"]["status"],
            "impact": (
                "MISSING: Optimizer/scheduler step state `trainer_state.pt` from the completed AxoV9 LoRA run is absent (not fabricated). "
                "Exact mid-epoch resumption of the historical V9 optimizer run is not possible, while final best LoRA weights (`v9_lora_best`) and merged GGUFs (`v9_f16_gguf`, `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`) remain intact."
            ),
        },
        "synthetic_trainer_state_fabricated": False,
    }

    report = {
        "schema_version": "axo-model-artifact-readiness-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "external_ai_calls": 0,
        "external_backup_status": "EXTERNAL_BACKUP_NOT_CONFIGURED",
        "storage_architecture": manifest["storage_architecture"],
        "backup_restore_operator_instructions": [
            "1. Never upload model weights to unapproved third-party services or copy only within the same failing drive as an external backup.",
            "2. Supply an Owner-approved external object store or offline removable archive target outside the host volume.",
            "3. Export `models/` (AxoV9, AxoV7, base GGUF), `archives/` (win-cpu-x64, ubuntu-x64), `adapters/`, `training/datasets*`, `model2-policy/`, and shipped `backend/app/simulation/construction/policy_artifacts/` together with SHA-256 manifest verification via `manage_model_artifacts.py --verify-backup-restore`.",
        ],
        "missing_training_prerequisites": missing_prereqs,
        "unified_manifest_summary": {
            "model_entries_count": len(manifest["models"]),
            "models": manifest["models"],
        },
        "inventory_snapshot": inv,
        "backup_restore_drill": backup_rep,
        "fault_and_rollback_drills": fault_drills,
        "container_restart_recreate_drill": docker_drill,
        "phase_k_passed": bool(
            backup_rep["local_backup_restore_drill"] == "PASS"
            and all(v.get("passed") for v in fault_drills.values())
            and docker_drill.get("passed")
        ),
    }

    sanitized = _sanitize_obj(report)
    OUT_PATH.write_text(json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "phase_k_passed": sanitized["phase_k_passed"],
        "external_backup_status": sanitized["external_backup_status"],
        "base_hf_local_dir": missing_prereqs["base_hf_local_dir"]["status"],
        "v9_trainer_state": missing_prereqs["v9_trainer_state"]["status"],
        "backup_restore_drill": backup_rep["local_backup_restore_drill"],
        "fault_drills_passed": {k: v["passed"] for k, v in fault_drills.items()},
        "docker_drill_passed": docker_drill["passed"],
    }, indent=2, ensure_ascii=False))
    return 0 if sanitized["phase_k_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
