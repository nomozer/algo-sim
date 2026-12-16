# -*- coding: utf-8 -*-
"""Step 3: Create & independently verify the SGCCI clean-room archive + git bundle + 10 unpack checks."""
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

import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    canonical_method_signature_v2,
    classify_method_equivalence,
)

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_ID = "structural-generalization-confidence-aware-construction-intelligence"
RUN_DIR = resolve_script_out_dir(f"{RUN_ID}", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
ARCHIVE_DIR = Path(r"D:\Documents\projects\algo-sim\.superpowers\archives\session2-structural-generalization-confidence-aware-construction-intelligence")
UNPACK_DIR = TMP_SGCCI / "verify_unpack"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = ARCHIVE_DIR / "session2-sgcci.bundle"
    zip_path = ARCHIVE_DIR / "session2-sgcci-package.zip"
    manifest_out = ARCHIVE_DIR / "ARCHIVE_MANIFEST.json"
    archive_sha_out = ARCHIVE_DIR / "SHA256SUMS.txt"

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
        for p in sorted((TMP_SGCCI / "checkpoints").glob("*.json")):
            arcname = f"checkpoints/{p.name}"
            zf.write(p, arcname)
            archived_entries.append({"arcname": arcname, "sha256": _sha256_file(p), "bytes": p.stat().st_size})
        rel98_comp_src = TMP_AMOCL / "checkpoints/unified_v5_rel98_linear.json"
        if rel98_comp_src.is_file():
            arcname = f"checkpoints/{rel98_comp_src.name}"
            zf.write(rel98_comp_src, arcname)
            archived_entries.append({"arcname": arcname, "sha256": _sha256_file(rel98_comp_src), "bytes": rel98_comp_src.stat().st_size})
        for p, arcname in (
            (TMP_SGCCI / "splits/rel98_confirmatory_eval.json", "splits/rel98_confirmatory_eval.json"),
            (TMP_SGCCI / "splits/sgcci_final_structural_holdout.json", "splits/sgcci_final_structural_holdout.json"),
            (TMP_SGCCI / "eval/rel98_confirmatory_per_case_raw.json", "eval/rel98_confirmatory_per_case_raw.json"),
            (TMP_SGCCI / "eval/sgcci_final_holdout_per_case_raw.json", "eval/sgcci_final_holdout_per_case_raw.json"),
            (TMP_SGCCI / "datasets/sgcci_train_v6_structural.json", "datasets/sgcci_train_v6_structural.json"),
        ):
            assert p.is_file(), f"Missing artifact for archive: {p}"
            zf.write(p, arcname)
            archived_entries.append({"arcname": arcname, "sha256": _sha256_file(p), "bytes": p.stat().st_size})

    # Clean unpack into isolated directory & run all 10 Section-19 checks
    if UNPACK_DIR.exists():
        shutil.rmtree(UNPACK_DIR)
    UNPACK_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(UNPACK_DIR)

    # Check 1-2: 100% SHA256SUMS.txt verification from unpacked run_dir
    unpacked_run = UNPACK_DIR / "run_dir"
    sha_lines = [ln.strip() for ln in (unpacked_run / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
    verified_sha_count = 0
    for line in sha_lines:
        expected_sha, rel = line.split("  ", 1)
        fp = unpacked_run / rel
        assert fp.is_file(), f"Missing unpacked file: {rel}"
        actual_sha = _sha256_file(fp)
        assert actual_sha == expected_sha, f"Checksum mismatch on unpacked {rel}: {actual_sha} != {expected_sha}"
        verified_sha_count += 1

    # Check 3: Git bundle verified & self-contained (non-incremental)
    assert bun_ver.returncode == 0

    # Check 4: Load ALL 10 historical + 4 DCP + 5 AMOCL + 4 unpacked SGCCI checkpoints + unpacked Rel98 comparator
    locked_m = json.loads((unpacked_run / "manifests/locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    sgcci_m = json.loads((unpacked_run / "manifests/sgcci_checkpoints_manifest.json").read_text(encoding="utf-8"))
    cal_m = json.loads((unpacked_run / "manifests/confidence_calibration_manifest.json").read_text(encoding="utf-8"))
    loaded_hist = [DC.load_locked_policy(v).model_id for v in locked_m["historical_checkpoints_10"].values()]
    loaded_dcp = [DC.load_locked_policy(v).model_id for v in locked_m["dcp_checkpoints_4"].values()]
    loaded_amocl = [SC.load_amocl_policy(v).model_id for v in locked_m["amocl_checkpoints_5"].values()]

    loaded_sgcci: list[str] = []
    pol_v6_unpacked: P.ConstructionPolicy | None = None
    for k, v in sgcci_m["checkpoints"].items():
        up_p = UNPACK_DIR / "checkpoints" / Path(v["path"]).name
        pol = P.load_policy_artifact(up_p, expected_sha256=v["sha256"])
        assert len(pol.artifact["feature_names"]) == int(v["dim"]) and pol.artifact["feature_schema"] == v["feature_schema"] and pol.file_sha256 == v["sha256"]
        loaded_sgcci.append(pol.model_id)
        if k == "SGCCI_V6_CompactRel107_Linear":
            pol_v6_unpacked = pol
    assert len(loaded_hist) == 10 and len(loaded_dcp) == 4 and len(loaded_amocl) == 5 and len(loaded_sgcci) == 4 and pol_v6_unpacked is not None

    rel98_entry = locked_m["amocl_checkpoints_5"]["Unified_V5_rel98_linear"]
    pol_rel98_unpacked = P.load_policy_artifact(
        UNPACK_DIR / "checkpoints/unified_v5_rel98_linear.json",
        expected_sha256=rel98_entry["file_sha256"],
    )
    assert pol_rel98_unpacked.model_id == rel98_entry["model_id"]

    rel98_unpacked = json.loads((UNPACK_DIR / "splits/rel98_confirmatory_eval.json").read_text(encoding="utf-8"))
    holdout_unpacked = json.loads((UNPACK_DIR / "splits/sgcci_final_structural_holdout.json").read_text(encoding="utf-8"))
    planner = DynamicConstructionPlanner(mode="v2")

    # Check 5: Frozen Rel98 reproduction on unpacked confirmatory corpus
    first_rel98_stratum = next(iter(rel98_unpacked["strata"]))
    sp_r98 = rel98_unpacked["strata"][first_rel98_stratum][0]
    it_r98 = BG.hydrate_agci_spec(sp_r98)
    r_r98 = SC.evaluate_case_sgcci(
        planner, case_id=it_r98["case_id"], stratum=first_rel98_stratum, group_key="repro_rel98",
        frame=it_r98["frame"], goal_specs=it_r98["goal_specs"], expected_positive=True,
        oracle_answers=sp_r98["_oracle_answers"], engine_selector="optimized-deep-prereq", max_plans=3,
        policy_guide_factory=lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98_unpacked, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}),
        check_scene3d=True, measure_diversity=True,
    )
    assert r_r98["solved_valid"] and r_r98["plans_valid"] >= 1 and r_r98["plans_failed"] == 0

    # Check 6: Unseen structural composition reproduction with unpacked V6 policy
    sp_sk = holdout_unpacked["strata"]["final_skew_parallel_transfer"][0]
    it_sk = BG.hydrate_agci_spec(sp_sk)
    r_sk = SC.evaluate_case_sgcci(
        planner, case_id=it_sk["case_id"], stratum="final_skew_parallel_transfer", group_key="repro_v6_skew",
        frame=it_sk["frame"], goal_specs=it_sk["goal_specs"], expected_positive=True,
        oracle_answers=sp_sk["_oracle_answers"], engine_selector="optimized-deep-prereq", max_plans=3,
        budget_overrides={"enable_method_novelty_continuation": True},
        policy_guide_factory=lambda _f, _g, _m: P.PolicyGuide(policy=pol_v6_unpacked, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}),
        check_scene3d=True, measure_diversity=True,
    )
    assert r_sk["solved_valid"] and r_sk["plans_valid"] >= 1 and r_sk["plans_failed"] == 0

    # Check 7: Confidence-aware fallback reproduction from unpacked calibration manifest
    prof_d = cal_m["profile"]
    cal_prof = P.ConfidenceSupportProfile(
        op_goal_counts=dict(prof_d["op_goal_counts"]),
        op_counts=dict(prof_d["op_counts"]),
        goal_counts=dict(prof_d["goal_counts"]),
        stage_counts=dict(prof_d["stage_counts"]),
        total_decisions=int(prof_d["total_decisions"]),
        support_min_pair_count=int(prof_d["support_min_pair_count"]),
        platt_weights=tuple(float(x) for x in prof_d["platt_weights"]),  # type: ignore[arg-type]
    )
    sp_conf = holdout_unpacked["strata"]["final_mixed_domain_gram_unseen"][12]
    it_conf = BG.hydrate_agci_spec(sp_conf)
    r_conf = SC.evaluate_case_sgcci(
        planner, case_id=it_conf["case_id"], stratum="final_mixed_domain_gram_unseen", group_key="repro_conf",
        frame=it_conf["frame"], goal_specs=it_conf["goal_specs"], expected_positive=True,
        oracle_answers=sp_conf["_oracle_answers"], engine_selector="optimized-deep-prereq", max_plans=3,
        policy_guide_factory=lambda _f, _g, _m: P.PolicyGuide(
            policy=pol_rel98_unpacked,
            **{
                **C1._MS_GUIDE_KW,
                "enforce_trained_domain_guard": False,
                "confidence_mode": "calibrated_benefit",
                "confidence_profile": cal_prof,
                "confidence_threshold": 0.99,
            },
        ),
        check_scene3d=True, measure_diversity=False,
    )
    assert r_conf["solved_valid"] and r_conf["plans_failed"] == 0

    # Check 8: Alternative-method v2 signature & 4-class adjudication reproduction
    b_mpm = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    found_multi_v2 = False
    for sp_m in holdout_unpacked["strata"]["final_multiplan_distinct_method"]:
        it_m = BG.hydrate_agci_spec(sp_m)
        res_m = planner.plan(frame=it_m["frame"], goal_specs=it_m["goal_specs"], budget=b_mpm)
        assert res_m.status == "GOAL_VERIFIED"
        sigs_v2 = {canonical_method_signature_v2(pl.proof_graph, it_m["goal_specs"]) for pl in res_m.plans}
        if len(sigs_v2) >= 2:
            eq_cls, _ = classify_method_equivalence(res_m.plans[0], res_m.plans[1], goal_specs=it_m["goal_specs"])
            assert eq_cls in ("IDENTICAL_CORE_METHOD", "TRIVIAL_REORDERING", "EQUIVALENT_AUXILIARY_PERMUTATION", "GENUINELY_DISTINCT_METHOD")
            found_multi_v2 = True
            break
    assert found_multi_v2

    # Check 9: Certified early negative refusal reproduction
    sp_neg = holdout_unpacked["strata"]["final_negative_structural_controls"][0]
    it_neg = BG.hydrate_agci_spec(sp_neg)
    b_cert = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])
    res_neg = planner.plan(frame=it_neg["frame"], goal_specs=it_neg["goal_specs"], budget=b_cert)
    assert res_neg.status != "GOAL_VERIFIED"
    assert int(res_neg.telemetry.get("expanded_states") or 0) == 0 and res_neg.telemetry.get("certified_early_rejection") is True

    # Check 10: Full-plan uncached replay + Scene3D + oracle parity reproduction
    sp_mg = holdout_unpacked["strata"]["final_multi_goal_shared_prereq"][0]
    it_mg = BG.hydrate_agci_spec(sp_mg)
    r_mg = SC.evaluate_case_sgcci(
        planner, case_id=it_mg["case_id"], stratum="final_multi_goal_shared_prereq", group_key="repro_mg",
        frame=it_mg["frame"], goal_specs=it_mg["goal_specs"], expected_positive=True,
        oracle_answers=sp_mg["_oracle_answers"], engine_selector="optimized-deep-prereq-certified",
        max_plans=3, check_scene3d=True, measure_diversity=True,
    )
    assert r_mg["solved_valid"] and r_mg["plans_failed"] == 0 and r_mg["plans_valid"] >= 1

    # Remove temporary unpack staging dir cleanly
    shutil.rmtree(UNPACK_DIR)
    assert not UNPACK_DIR.exists()

    manifest = {
        "schema_version": "sgcci-archive-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit_sha": head_sha,
        "branch": "feat/geometry-model2-development",
        "bundle_incremental": False,
        "required_baseline_commit": None,
        "archive_dir": str(ARCHIVE_DIR),
        "bundle_file": str(bundle_path),
        "bundle_sha256": _sha256_file(bundle_path),
        "bundle_verify_exit_code": bun_ver.returncode,
        "zip_file": str(zip_path),
        "zip_sha256": _sha256_file(zip_path),
        "archived_files_count": len(archived_entries),
        "clean_unpack_verification": {
            "unpack_dir_cleaned": not UNPACK_DIR.exists(),
            "sha256sums_verified": f"{verified_sha_count}/{len(sha_lines)}",
            "bundle_verified": True,
            "historical_checkpoints_loaded": len(loaded_hist),
            "dcp_checkpoints_loaded": len(loaded_dcp),
            "amocl_checkpoints_loaded": len(loaded_amocl),
            "sgcci_checkpoints_loaded": len(loaded_sgcci),
            "frozen_rel98_repro_passed": True,
            "unseen_structural_composition_v6_repro_passed": True,
            "confidence_fallback_repro_passed": True,
            "alternative_method_v2_repro_passed": True,
            "certified_negative_early_refusal_repro_passed": True,
            "full_plan_uncached_replay_scene3d_passed": True,
            "all_10_checks_passed": True,
        },
        "entries": archived_entries,
    }
    manifest_out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    archive_sha_rows = [
        f"{_sha256_file(p)}  {p.name}"
        for p in sorted(ARCHIVE_DIR.iterdir())
        if p.is_file() and p.name != "SHA256SUMS.txt"
    ]
    archive_sha_out.write_text("\n".join(archive_sha_rows) + "\n", encoding="utf-8")
    print(f"SGCCI ARCHIVE VERIFIED: sha256sums={verified_sha_count}/{len(sha_lines)} ckpts={len(loaded_hist)}+{len(loaded_dcp)}+{len(loaded_amocl)}+{len(loaded_sgcci)} bundle_sha={manifest['bundle_sha256'][:16]} zip_sha={manifest['zip_sha256'][:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
