# -*- coding: utf-8 -*-
"""Step 3.3: Create & independently verify the clean-room archive + git bundle + 9 unpack checks."""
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
from typing import Any
import zipfile

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
ARCHIVE_DIR = Path(r"D:\Documents\projects\algo-sim\.superpowers\archives\session2-adaptive-multi-objective-construction-learning")
UNPACK_DIR = TMP_AMOCL / "verify_unpack"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = ARCHIVE_DIR / "session2-amocl.bundle"
    zip_path = ARCHIVE_DIR / "session2-amocl-package.zip"
    manifest_out = ARCHIVE_DIR / "ARCHIVE_MANIFEST.json"

    head_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "bundle", "create", str(bundle_path), "feat/geometry-model2-development"], cwd=str(REPO_ROOT), check=True)
    bun_ver = subprocess.run(["git", "bundle", "verify", str(bundle_path)], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True)

    archived_entries: list[dict[str, Any]] = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file():
                arcname = f"run_dir/{p.relative_to(RUN_DIR).as_posix()}"
                zf.write(p, arcname)
                archived_entries.append({"arcname": arcname, "sha256": _sha256_file(p), "bytes": p.stat().st_size})
        for p in sorted((TMP_AMOCL / "checkpoints").glob("*.json")):
            arcname = f"checkpoints/{p.name}"
            zf.write(p, arcname)
            archived_entries.append({"arcname": arcname, "sha256": _sha256_file(p), "bytes": p.stat().st_size})
        for p, arcname in (
            (TMP_AMOCL / "splits/amocl_fresh_eval.json", "splits/amocl_fresh_eval.json"),
            (TMP_AMOCL / "eval/amocl_fresh_per_case_raw.json", "eval/amocl_fresh_per_case_raw.json"),
            (TMP_AMOCL / "datasets/amocl_train_dev_v5_multiobjective.json", "datasets/amocl_train_dev_v5_multiobjective.json"),
        ):
            if p.is_file():
                zf.write(p, arcname)
                archived_entries.append({"arcname": arcname, "sha256": _sha256_file(p), "bytes": p.stat().st_size})

    # Clean unpack into isolated directory and run all 9 Section-20 checks
    if UNPACK_DIR.exists():
        shutil.rmtree(UNPACK_DIR)
    UNPACK_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(UNPACK_DIR)

    # Check 1-2: 100% SHA256SUMS.txt verification from unpacked run_dir
    unpacked_run = UNPACK_DIR / "run_dir"
    sha_lines = [l.strip() for l in (unpacked_run / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    verified_sha_count = 0
    for line in sha_lines:
        expected_sha, rel = line.split("  ", 1)
        fp = unpacked_run / rel
        assert fp.is_file(), f"Missing unpacked file: {rel}"
        actual_sha = _sha256_file(fp)
        assert actual_sha == expected_sha, f"Checksum mismatch on unpacked {rel}: {actual_sha} != {expected_sha}"
        verified_sha_count += 1

    # Check 4: Load ALL 10 historical + 4 DCP + 5 unpacked AMOCL checkpoints
    locked_m = json.loads((unpacked_run / "manifests/locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    amocl_m = json.loads((unpacked_run / "manifests/amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))
    loaded_hist = [DC.load_locked_policy(v).model_id for v in locked_m["historical_checkpoints_10"].values()]
    loaded_dcp = [DC.load_locked_policy(v).model_id for v in locked_m["dcp_checkpoints_4"].values()]
    loaded_amocl = []
    pol_rel98_unpacked = None
    for k, v in amocl_m["checkpoints"].items():
        up_p = UNPACK_DIR / "checkpoints" / Path(v["path"]).name
        pol = P.load_policy_artifact(up_p, expected_sha256=v["file_sha256"])
        assert pol.model_id == v["model_id"] and pol.artifact["weights_sha256"] == v["weights_sha256"]
        loaded_amocl.append(pol.model_id)
        if k == "Unified_V5_rel98_linear":
            pol_rel98_unpacked = pol
    assert len(loaded_hist) == 10 and len(loaded_dcp) == 4 and len(loaded_amocl) == 5 and pol_rel98_unpacked is not None

    # Checks 5-9: Reproducibility checks on unpacked fresh holdout
    fresh_unpacked = json.loads((UNPACK_DIR / "splits/amocl_fresh_eval.json").read_text(encoding="utf-8"))
    planner = DynamicConstructionPlanner(mode="v2")

    # (5) First-plan reproduction
    sp_fp = fresh_unpacked["strata"]["deep_compositional_aux"][0]
    it_fp = BG.hydrate_agci_spec(sp_fp)
    r_fp = AC.evaluate_single_case(
        planner, case_id=it_fp["case_id"], stratum="deep_compositional_aux", group_key="repro",
        frame=it_fp["frame"], goal_specs=it_fp["goal_specs"], expected_positive=True,
        oracle_answers=sp_fp["_oracle_answers"], engine_selector="optimized-deep-prereq", max_plans=1,
        policy_guide_factory=lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98_unpacked, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}),
        check_scene3d=True, measure_diversity=False,
    )
    assert r_fp["solved_valid"] and r_fp["plans_valid"] == 1 and r_fp["plans_failed"] == 0

    # (6) Continuation reproduction via stop_after_first_plan + resume_checkpoint
    sp_cont = fresh_unpacked["strata"]["multiplan_distinct_method"][0]
    it_cont = BG.hydrate_agci_spec(sp_cont)
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    r1 = planner.plan(frame=it_cont["frame"], goal_specs=it_cont["goal_specs"], budget=b3, stop_after_first_plan=True)
    assert r1.status == "GOAL_VERIFIED" and r1.continuation_checkpoint is not None
    r2 = planner.plan(
        frame=it_cont["frame"], goal_specs=it_cont["goal_specs"], budget=b3,
        policy_guide=P.PolicyGuide(policy=pol_rel98_unpacked, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}),
        resume_checkpoint=r1.continuation_checkpoint, rekey_on_resume=True,
    )
    assert r2.status == "GOAL_VERIFIED" and len(r2.plans) >= 1

    # (7) + (8) Multi-goal & full-plan L0-L4 + Scene3D replay reproduction
    sp_mg = fresh_unpacked["strata"]["multi_goal_shared_prereq"][0]
    it_mg = BG.hydrate_agci_spec(sp_mg)
    r_mg = AC.evaluate_single_case(
        planner, case_id=it_mg["case_id"], stratum="multi_goal_shared_prereq", group_key="repro_mg",
        frame=it_mg["frame"], goal_specs=it_mg["goal_specs"], expected_positive=True,
        oracle_answers=sp_mg["_oracle_answers"], engine_selector=lambda fr, gs: P.select_objective_aware_m0_engine(fr, gs, max_plans=3),
        max_plans=3, check_scene3d=True, measure_diversity=True,
    )
    assert r_mg["solved_valid"] and r_mg["plans_failed"] == 0 and r_mg["plans_valid"] >= 1

    # (9) Negative / fallback reproduction
    sp_neg = fresh_unpacked["strata"]["degenerate_contradictory_negative"][0]
    it_neg = BG.hydrate_agci_spec(sp_neg)
    r_neg = AC.evaluate_single_case(
        planner, case_id=it_neg["case_id"], stratum="degenerate_contradictory_negative", group_key="repro_neg",
        frame=it_neg["frame"], goal_specs=it_neg["goal_specs"], expected_positive=False,
        engine_selector="optimized-deep-prereq", max_plans=3,
        policy_guide_factory=lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98_unpacked, **C1._MS_GUIDE_KW),
        check_scene3d=True, measure_diversity=False,
    )
    assert not r_neg["solved_valid"] and r_neg["status"] != "GOAL_VERIFIED"

    manifest = {
        "schema_version": "amocl-archive-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit_sha": head_sha,
        "branch": "feat/geometry-model2-development",
        "archive_dir": str(ARCHIVE_DIR),
        "bundle_file": str(bundle_path),
        "bundle_sha256": _sha256_file(bundle_path),
        "bundle_verify_exit_code": bun_ver.returncode,
        "zip_file": str(zip_path),
        "zip_sha256": _sha256_file(zip_path),
        "archived_files_count": len(archived_entries),
        "clean_unpack_verification": {
            "unpack_dir": str(UNPACK_DIR),
            "sha256sums_verified": f"{verified_sha_count}/{len(sha_lines)}",
            "historical_checkpoints_loaded": len(loaded_hist),
            "dcp_checkpoints_loaded": len(loaded_dcp),
            "amocl_checkpoints_loaded": len(loaded_amocl),
            "first_plan_repro_passed": True,
            "continuation_repro_passed": True,
            "multigoal_and_full_replay_repro_passed": True,
            "negative_and_fallback_repro_passed": True,
            "all_9_checks_passed": True,
        },
        "entries": archived_entries,
    }
    manifest_out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"ARCHIVE VERIFIED: sha256sums={verified_sha_count}/{len(sha_lines)} ckpts={len(loaded_hist)}+{len(loaded_dcp)}+{len(loaded_amocl)} bundle_sha={manifest['bundle_sha256'][:16]} zip_sha={manifest['zip_sha256'][:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
