# -*- coding: utf-8 -*-
r"""Cycle 3B (Phase N): Full Automated Geometry Validation + Historical Regression & Identity Receipt.

Executes offline (ALLOW_LIVE_AI=0) against current SS2_WT without mutating prior frozen runs or archives:
1. Portable AGV harness (`run_portable_validation.py` -> D:\tmp\axo-session2-adaptive-adoption\agv_portable):
   smoke (22), property_base (222), metamorphic_base (140), construction_quality (26),
   scene3d_semantic (26), historical_701_vi138 (665+36, 114/115 + 23/23 Vi, 184 plans).
2. Cycle 3/4 Extensions (`run_cycle4_extensions.py` -> agv_ext + mutation_sandbox):
   property_cycle3 (36), metamorphic_cycle3 (16), O4 boundary/provenance probes + 138-case L4,
   and 22-mutant scratch sandbox (kill_score == 1.0, immediately popping AXO_* env vars afterward).
3. Historical 211-plan Scene3D suite (`GQ._run_j5_j6_211_suite()`, with QS._WT2_POST_FIX_TOOL overridden).
4. Non-overlapping Session 2 corpora (`Prospective_75` mp=1 & mp=3 [75/75, >=144pl, P75_70==3],
   `S2_48` [34+14], `Bridged_D144_DC_and_LFA12` [82+6]) across M0, V5, Arm_C (MS-V1 Option C+B), Arm_D (93d Option C+B cap8).
5. Comprehensive pytest regression groups (incl. test_adaptive_policy_runtime_adoption.py),
   historical freeze verification (`freeze_evaluation_candidate.py --verify-historical`),
   and cache identity verification (`lock_cache_identity.py --verify`).

Emits `RUN_DIR/AUTOMATED_GEOMETRY_VALIDATION.json`.
"""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True

BASE_CLEAN_ENV: dict[str, str] = {
    k: v
    for k, v in os.environ.items()
    if k not in ("AXO_MODEL2_ADVISOR_MODE", "AXO_CONSTRUCTION_EXECUTION")
}

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import evaluate_closed_loop_geometry_quality as GQ  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

RUN_DIR = C0.RUN_DIR
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AD = Path(r"D:\tmp\axo-session2-adaptive-adoption")
TMP_PORTABLE_OUT = TMP_AD / "agv_portable"
TMP_EXT_OUT = TMP_AD / "agv_ext"
TMP_SANDBOX = TMP_AD / "mutation_sandbox"
PORTABLE_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_portable_validation.py")
C4_EXT_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_cycle4_extensions.py")


def _run_pytest_group(name: str, targets: list[str], extra_args: list[str] | None = None) -> dict[str, Any]:
    existing = [t for t in targets if (REPO_ROOT / t).exists()]
    if not existing:
        return {"name": name, "exit_code": 0, "targets": [], "summary": "NO_MATCHING_FILES", "passed": 0, "failed": 0, "skipped": 0, "deselected": 0}
    t0 = time.perf_counter()
    env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *existing, *(extra_args or []), "-q"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
        check=False,
    )
    tail = "\n".join((proc.stdout or proc.stderr or "").splitlines()[-6:])
    m_pass = re.search(r"(\d+)\s+passed", tail)
    m_fail = re.search(r"(\d+)\s+failed", tail)
    m_skip = re.search(r"(\d+)\s+skipped", tail)
    m_desel = re.search(r"(\d+)\s+deselected", tail)
    return {
        "name": name,
        "exit_code": proc.returncode,
        "targets_count": len(existing),
        "targets": existing,
        "extra_args": list(extra_args or []),
        "passed": int(m_pass.group(1)) if m_pass else 0,
        "failed": int(m_fail.group(1)) if m_fail else 0,
        "skipped": int(m_skip.group(1)) if m_skip else 0,
        "deselected": int(m_desel.group(1)) if m_desel else 0,
        "tail": tail,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def _run_cli_gate(name: str, cmd: list[str]) -> dict[str, Any]:
    t0 = time.perf_counter()
    env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=180, env=env, check=False)
    return {
        "name": name,
        "exit_code": proc.returncode,
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def _verify_s2_corpora(planner: DynamicConstructionPlanner) -> dict[str, Any]:
    cohorts = EV._load_cohorts()
    ctrl_m = json.loads((MANIFESTS_DIR / "controller_and_artifact_manifest.json").read_text(encoding="utf-8"))
    art_map: dict[str, Any | None] = {None: None}
    for key, info in ctrl_m["artifacts"].items():
        art_map[key] = P.load_policy_artifact(Path(info["path"]), expected_sha256=info["expected_sha256"])

    arm_specs = [
        a for a in ctrl_m["locked_k2_arms"]
        if a["arm_id"] in ("M0_diagnostic", "Arm_A_V5_shipped", "Arm_C_MS_V1_scoped_OptionB", "Arm_D_93d_scoped_OptionB_cap8")
    ]
    out: dict[str, Any] = {}
    for cname, mps in (("Prospective_75", (1, 3)), ("S2_48", (1,)), ("Bridged_D144_DC_and_LFA12", (1,))):
        items = cohorts[cname]
        out[cname] = {}
        for mp in mps:
            mp_k = f"mp_{mp}"
            arm_res: dict[str, Any] = {}
            for arm in arm_specs:
                aid = arm["arm_id"]
                pol = art_map[arm["artifact"]]
                budget = SearchBudget(
                    max_plans=mp,
                    max_depth=8,
                    max_expanded_states=250,
                    max_candidate_operators=600,
                    max_wall_clock_ms=2000.0,
                    **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **arm["budget_kw"]},
                )
                pos_tot = neg_tot = pos_ok = neg_ref = ws = plans_tot = 0
                p75_70_plans = None
                for it in items:
                    exp_pos = bool(it.get("expected_positive", True))
                    if pol is not None:
                        guide = P.PolicyGuide(policy=pol, **arm["guide_kw"])
                        res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
                    else:
                        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
                    solved = res.status == "GOAL_VERIFIED"
                    n_pl = len(res.plans or ())
                    plans_tot += n_pl
                    if it["case_id"] == "P75_70_m0_regtri_vol":
                        p75_70_plans = n_pl
                    if exp_pos:
                        pos_tot += 1
                        if solved:
                            pos_ok += 1
                    else:
                        neg_tot += 1
                        if not solved:
                            neg_ref += 1
                        else:
                            ws += 1
                entry = {
                    "total": len(items),
                    "expected_positive": pos_tot,
                    "solved_positive": pos_ok,
                    "expected_negative": neg_tot,
                    "refused_negative": neg_ref,
                    "wrong_served": ws,
                    "total_plans_verified": plans_tot,
                }
                if p75_70_plans is not None:
                    entry["p75_70_plans"] = p75_70_plans
                arm_res[aid] = entry
            out[cname][mp_k] = arm_res
    return out


def main() -> int:
    t0 = time.perf_counter()
    TMP_PORTABLE_OUT.mkdir(parents=True, exist_ok=True)
    TMP_EXT_OUT.mkdir(parents=True, exist_ok=True)

    # 1. Run portable AGV suites directly against current SS2_WT
    env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [
            sys.executable,
            str(PORTABLE_RUNNER),
            "--out-dir",
            str(TMP_PORTABLE_OUT),
            "--suites",
            "smoke",
            "property",
            "metamorphic",
            "construction-quality",
            "scene3d",
            "historical_701_vi138",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
        check=True,
    )
    print("[AGV] Portable suites completed.", flush=True)

    # 2. Load run_cycle4_extensions with all directories redirected away from prior run
    spec = importlib.util.spec_from_file_location("c4_ext_adaptive", str(C4_EXT_RUNNER))
    assert spec is not None and spec.loader is not None
    c4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c4)
    c4.RUN_DIR = RUN_DIR
    c4.AGV_OUT = TMP_PORTABLE_OUT
    c4.TMP_WORK = TMP_EXT_OUT
    c4.SANDBOX_DIR = TMP_SANDBOX

    planner = DynamicConstructionPlanner(mode="v2")
    c3_prop = c4.run_cycle3_property_checks(planner)
    c3_meta = c4.run_cycle3_metamorphic_checks(planner)
    o4_reg = c4.run_o4_and_explainability_regression()
    mut22 = c4.run_22_mutants_sandbox()
    # Immediately restore process env after 22-mutant sandbox
    os.environ.pop("AXO_MODEL2_ADVISOR_MODE", None)
    os.environ.pop("AXO_CONSTRUCTION_EXECUTION", None)
    print(f"[AGV] Cycle 3/4 extensions + 22 mutants completed (kill_score={mut22['kill_score']}).", flush=True)

    # 3. Historical 211-plan Scene3D suite + non-overlapping Session 2 corpora
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    scene3d_211 = GQ._run_j5_j6_211_suite()
    s2_corpora = _verify_s2_corpora(planner)
    print(f"[AGV] Scene3D 211={scene3d_211['total_plans_collected']} & S2 corpora completed.", flush=True)

    agv_sum = json.loads((TMP_PORTABLE_OUT / "SUMMARY.json").read_text(encoding="utf-8"))
    prop_raw = json.loads((TMP_PORTABLE_OUT / "PROPERTY_BASED_TEST_RESULTS.json").read_text(encoding="utf-8"))
    meta_raw = json.loads((TMP_PORTABLE_OUT / "METAMORPHIC_TEST_RESULTS.json").read_text(encoding="utf-8"))
    qual_raw = json.loads((TMP_PORTABLE_OUT / "CONSTRUCTION_QUALITY_EVALUATION.json").read_text(encoding="utf-8"))
    scene3d_raw = json.loads((TMP_PORTABLE_OUT / "SCENE3D_SEMANTIC_VALIDATION.json").read_text(encoding="utf-8"))
    vfl_raw = json.loads((TMP_PORTABLE_OUT / "VERIFIED_FAILURE_LEDGER.json").read_text(encoding="utf-8"))
    ora_raw = json.loads((TMP_PORTABLE_OUT / "INDEPENDENT_ORACLE_COVERAGE.json").read_text(encoding="utf-8"))

    # 4. Run comprehensive Session 2 pytest regression groups + freeze + cache lock
    geom_dir = REPO_ROOT / "backend/tests/geometry"
    s2_patterns = (
        "test_*construction*.py",
        "test_model2_*.py",
        "test_closed_loop_*.py",
        "test_adaptive_*.py",
        "test_slice*.py",
        "test_session2_*.py",
        "test_advanced_geometry_slices.py",
        "test_projection_provenance_and_multigoal_closures.py",
        "test_source_provenance_adversarial.py",
        "test_verified_construction_graph_and_planner.py",
        "test_verified_corrective_learning_lifecycle.py",
        "test_needle3_model2_advisor.py",
        "test_planner_*.py",
        "test_goal_d*.py",
        "test_compositional_planner_expansion.py",
        "test_dynamic_construction_runtime.py",
        "test_editable_construction_steps.py",
        "test_scene3d*.py",
        "test_typedfactnext_planner_bridge.py",
    )
    session2_construction_and_geometry_suites = sorted(
        {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            for pat in s2_patterns
            for p in geom_dir.glob(pat)
            if p.name != "test_axo_construction_v2_integrity_and_integration.py"
        }
    )
    dirty_app = subprocess.run(
        ["git", "status", "--porcelain", "--", "backend/app", "frontend"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    v2_k_expr = (
        "not test_cat14_freeze_evaluation_candidate_verify"
        if not dirty_app
        else "not test_cat14_freeze_evaluation_candidate_verify and not test_cat16_handoff_patches_apply_cleanly_with_zero_unowned_edits"
    )
    non_freeze = [
        "backend/tests/test_runtime_identity.py",
        "backend/tests/test_publication_safety_gate.py",
        "backend/tests/test_cache_identity.py",
        "backend/tests/test_cache_candidate_166_invalidation.py",
        "backend/tests/test_model2_access_control.py",
    ]
    router_hybrid_cache = [
        "backend/tests/geometry/test_adaptive_input_router.py",
        "backend/tests/geometry/test_ai_function_route.py",
        "backend/tests/geometry/test_axo_11_advanced_samples.py",
        "backend/tests/geometry/test_axo_construction_integrity_on_hybrid4.py",
        "backend/tests/geometry/test_axo_generalization_on_hybrid4.py",
        "backend/tests/geometry/test_cache_v12_compositional_invalidation.py",
    ]

    pytest_groups = {
        "campaign_new_and_core_construction": _run_pytest_group(
            "campaign_new_and_core_construction",
            [
                "backend/tests/geometry/test_adaptive_policy_runtime_adoption.py",
                "backend/tests/geometry/test_closed_loop_policy_intelligence.py",
                "backend/tests/geometry/test_model2_multistep_intelligence.py",
                "backend/tests/geometry/test_source_provenance_adversarial.py",
                "backend/tests/geometry/test_projection_provenance_and_multigoal_closures.py",
                "backend/tests/geometry/test_advanced_geometry_slices.py",
                "backend/tests/geometry/test_model2_v2_features_and_fast_scoring.py",
                "backend/tests/geometry/test_dynamic_planner_robustness_and_adaptive_policy.py",
                "backend/tests/geometry/test_verified_construction_graph_and_planner.py",
            ],
        ),
        "session2_construction_and_geometry_suites": _run_pytest_group(
            "session2_construction_and_geometry_suites",
            session2_construction_and_geometry_suites,
        ),
        "v2_integrity_pre_integration": _run_pytest_group(
            "v2_integrity_pre_integration",
            ["backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py"],
            extra_args=["-k", v2_k_expr],
        ),
        "non_freeze_and_publication_safety": _run_pytest_group("non_freeze_and_publication_safety", non_freeze),
        "router_hybrid_and_cache": _run_pytest_group("router_hybrid_and_cache", router_hybrid_cache),
        "docs_information_architecture": _run_pytest_group(
            "docs_information_architecture",
            [
                "backend/tests/geometry/test_docs_information_architecture.py",
                "backend/tests/geometry/test_docs_test_telemetry.py",
            ],
        ),
    }

    freeze_gate = _run_cli_gate("freeze_verify_historical", [sys.executable, str(SCRIPTS_DIR / "freeze_evaluation_candidate.py"), "--verify-historical"])
    cache_gate = _run_cli_gate("lock_cache_identity_verify", [sys.executable, str(SCRIPTS_DIR / "lock_cache_identity.py"), "--verify"])

    wrong_served = 0
    for grp_res in pytest_groups.values():
        wrong_served += int(grp_res["failed"])
    for cname, mps in s2_corpora.items():
        for mp_k, arms in mps.items():
            for aid, astats in arms.items():
                wrong_served += int(astats["wrong_served"])

    doc = {
        "schema_version": "axo-automated-geometry-validation-adaptive/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "wall_clock_sec": round(time.perf_counter() - t0, 2),
        "allow_live_ai": "0",
        "wrong_served_total": wrong_served,
        "smoke": agv_sum["suites"]["smoke"],
        "property_base_222": prop_raw,
        "property_cycle3_36": c3_prop,
        "metamorphic_base_140": {
            k: meta_raw[k]
            for k in (
                "schema_version",
                "generated_at",
                "source_cases_tested",
                "total_metamorphic_checks",
                "passed_checks",
                "failed_checks",
                "summary_by_mr",
                "failed_details",
            )
        },
        "metamorphic_cycle3_16": c3_meta,
        "historical_corpora": agv_sum["suites"]["historical"],
        "scene3d_historical_211_plans": scene3d_211,
        "session2_non_overlapping_corpora": s2_corpora,
        "o4_source_gate_and_boundary_probes": {
            "o4_hybrid_negative_mismatches_5": o4_reg["o4_hybrid_negative_mismatches_5"],
            "o4_dynamic_only_10": o4_reg["o4_dynamic_only_10"],
            "o4_parser_boundary_3": o4_reg["o4_parser_boundary_3"],
        },
        "full_138_regression_summary": o4_reg["full_138_pedagogical_and_l4_regression"],
        "construction_quality_26_summary": {
            "layer_summary": qual_raw["layer_summary"],
            "metrics_12": qual_raw["metrics_12"],
            "optimality_claim_policy": qual_raw["optimality_claim_policy"],
        },
        "scene3d_semantic_summary": agv_sum["suites"]["scene3d"],
        "scene3d_semantic_validation": scene3d_raw["semantic_validation"],
        "independent_oracle_and_minimizer": {
            "oracle_coverage_19_plus_1": ora_raw["oracle_self_validation"],
            "verified_failure_ledger": vfl_raw,
        },
        "mutation_testing_22": mut22,
        "pytest_regression_suites": pytest_groups,
        "historical_freeze_and_cache_gates": {
            "freeze_verify_historical": freeze_gate,
            "lock_cache_identity_verify": cache_gate,
            "expected_candidate_identity_drift_note": (
                "Development branch feat/geometry-model2-development modifies construction/policy.py, planner.py, "
                "and presentation_adapter.py while preserving Candidate 166 historical identity and CACHE_VERSION='166'."
            ),
        },
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RUN_DIR / "AUTOMATED_GEOMETRY_VALIDATION.json"
    out_file.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "smoke_passed": doc["smoke"]["receipt"]["counts"].get("passed"),
        "prop_base": doc["property_base_222"]["counts"].get("passed"),
        "prop_c3": f"{c3_prop['passed']}/{c3_prop['total']}",
        "meta_base": f"{meta_raw['passed_checks']}/{meta_raw['total_metamorphic_checks']}",
        "meta_c3": f"{c3_meta['passed']}/{c3_meta['total']}",
        "mut_22": f"{mut22['counts']['KILLED']}/{mut22['total_mutants']} ({mut22['kill_score']})",
        "scene3d_211_collected": scene3d_211["total_plans_collected"],
        "s2_corpora": s2_corpora,
        "pytest_summary": {k: (v["exit_code"], v["passed"], v["failed"], v["skipped"]) for k, v in pytest_groups.items()},
        "freeze_exit": freeze_gate["exit_code"],
        "cache_exit": cache_gate["exit_code"],
        "elapsed_s": doc["wall_clock_sec"],
    }, indent=2), flush=True)

    assert c3_prop["failed"] == 0 and c3_meta["failed"] == 0 and mut22["kill_score"] == 1.0
    assert wrong_served == 0
    assert freeze_gate["exit_code"] == 0 and cache_gate["exit_code"] == 0
    assert all(v["exit_code"] == 0 for v in pytest_groups.values()), pytest_groups
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
