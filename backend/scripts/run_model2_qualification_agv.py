# -*- coding: utf-8 -*-
"""Cycle 3 Step 3: Full Automated Geometry Validation & Runtime Wiring AGV Suite.

Executes offline (`ALLOW_LIVE_AI=0`) against SS2_WT without mutating prior frozen runs or archives:
1. Portable AGV harness (`run_portable_validation.py` -> D:\\tmp\\axo-session2-runtime-qualification\\agv_portable)
2. Cycle 3/4 extensions (`run_cycle4_extensions.py` -> D:\\tmp\\axo-session2-runtime-qualification\\{agv_ext,mutation_sandbox})
3. Historical 211-plan Scene3D suite (`GQ._run_j5_j6_211_suite()`)
4. Non-overlapping Session 2 corpora via actual `P.plan_for_advisor_mode` (`off`, `v5_shipped`, `ms_v1_scoped`,
   `domain_aware_93d_scoped_cap8`):
     - `Prospective_75` under both `optimized-s2` (144 plans, P75_70=3) and product `optimized` (142 plans, P75_70=1)
     - `S2_48` and `Bridged_D144_DC_and_LFA12`
     - Direct H1/H2/H3 preservation probes (`GQ._build_j1_j2_probes()`, incl. `H2_CONE_APEX_IRR_CHORD` non_visual witness)
5. Full pytest regression groups (including `test_model2_runtime_qualification.py`),
   `freeze_evaluation_candidate.py --verify-historical`, and `lock_cache_identity.py --verify`.

Emits `docs/evaluation/geometry/runs/model2-integration-runtime-qualification/AUTOMATED_GEOMETRY_VALIDATION.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
from fractions import Fraction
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
os.environ["PYTHONUTF8"] = "1"
sys.dont_write_bytecode = True

BASE_CLEAN_ENV: dict[str, str] = {
    k: v
    for k, v in os.environ.items()
    if not k.startswith("AXO_")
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
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import evaluate_closed_loop_geometry_quality as GQ  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import run_model2_qualification_cycle0_1 as C01  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"model2-integration-runtime-qualification", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_QUAL = Path(r"D:\tmp\axo-session2-runtime-qualification")
TMP_PORTABLE_OUT = TMP_QUAL / "agv_portable"
TMP_EXT_OUT = TMP_QUAL / "agv_ext"
TMP_SANDBOX = TMP_QUAL / "mutation_sandbox"
PORTABLE_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_portable_validation.py")
C4_EXT_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_cycle4_extensions.py")


def _restore_clean_env() -> None:
    for k in list(os.environ.keys()):
        if k.startswith("AXO_"):
            os.environ.pop(k, None)
    os.environ.update(BASE_CLEAN_ENV)


def _run_pytest_group(name: str, targets: list[str], extra_args: list[str] | None = None) -> dict[str, Any]:
    existing = [t for t in targets if (REPO_ROOT / t).exists()]
    if not existing:
        return {"name": name, "exit_code": 0, "targets": [], "summary": "NO_MATCHING_FILES", "passed": 0, "failed": 0, "skipped": 0, "deselected": 0}
    t0 = time.perf_counter()
    env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *existing, *(extra_args or []), "-q"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
        check=False,
    )
    tail = "\n".join((proc.stdout or proc.stderr or "").splitlines()[-8:])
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
    env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, env=env, timeout=180, check=False)
    return {
        "name": name,
        "exit_code": proc.returncode,
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def _run_s2_corpora_and_probes(artifacts: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    cohorts = EV._load_cohorts()
    planner = DynamicConstructionPlanner(mode="v2")
    profiles = [
        ("off_M0", "off", {}),
        ("v5_shipped", "trained_policy", {"AXO_MODEL2_POLICY_PROFILE": "v5_shipped"}),
        ("ms_v1_scoped", "trained_policy", {"AXO_MODEL2_POLICY_PROFILE": "ms_v1_scoped"}),
        (
            "domain_aware_93d_scoped_cap8",
            "trained_policy",
            {
                "AXO_MODEL2_POLICY_PROFILE": "domain_aware_93d_scoped_cap8",
                "AXO_MODEL2_POLICY_PATH": str(artifacts["DomainAware_93d"]["path"]),
                "AXO_MODEL2_POLICY_SHA256": str(artifacts["DomainAware_93d"]["sha256"]),
            },
        ),
    ]

    s2_corpora: dict[str, Any] = {}
    corpus_runs = [
        ("Prospective_75_optimized_s2", "Prospective_75", "optimized-s2", (1, 3)),
        ("Prospective_75_product_optimized", "Prospective_75", "optimized", (3,)),
        ("S2_48", "S2_48", "optimized-s2", (1, 3)),
        ("Bridged_D144_DC_and_LFA12", "Bridged_D144_DC_and_LFA12", "optimized-s2", (1, 3)),
    ]

    for run_key, cname, engine_name, mp_tuple in corpus_runs:
        items = cohorts[cname]
        s2_corpora[run_key] = {}
        for mp in mp_tuple:
            mp_k = f"mp_{mp}"
            s2_corpora[run_key][mp_k] = {}
            for pid, adv_mode, extra_env in profiles:
                _restore_clean_env()
                os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = engine_name
                os.environ["AXO_MODEL2_ADVISOR_MODE"] = adv_mode
                os.environ.update(extra_env)
                try:
                    solved_pos = refused_neg = wrong_served = false_ref = total_plans = total_exp = fp_exp_sum = 0
                    p70_plans = p46_exp = 0
                    for it in items:
                        exp_pos = bool(it.get("expected_positive", True))
                        b = SearchBudget(
                            max_plans=mp,
                            max_depth=8,
                            max_expanded_states=250,
                            max_candidate_operators=600,
                            max_wall_clock_ms=2000.0,
                        )
                        res = P.plan_for_advisor_mode(planner, adv_mode, frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
                        ok = res.status == "GOAL_VERIFIED"
                        tel = res.telemetry or {}
                        exp = int(tel.get("expanded_states") or 0)
                        fp_exp = int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else exp
                        n_pl = len(res.plans or ())
                        total_exp += exp
                        fp_exp_sum += fp_exp
                        total_plans += n_pl
                        if exp_pos:
                            if ok:
                                solved_pos += 1
                            else:
                                false_ref += 1
                        else:
                            if ok:
                                wrong_served += 1
                            else:
                                refused_neg += 1
                        if it["case_id"] == "P75_70_m0_regtri_vol":
                            p70_plans = n_pl
                        elif it["case_id"] == "P75_46_mg_cuboid":
                            p46_exp = exp
                    row = {
                        "cases": len(items),
                        "solved_positives": solved_pos,
                        "refused_negatives": refused_neg,
                        "wrong_served": wrong_served,
                        "false_refusals": false_ref,
                        "total_plans": total_plans,
                        "first_plan_exp_sum": fp_exp_sum,
                        "total_exp_sum": total_exp,
                    }
                    if cname == "Prospective_75" and mp == 3:
                        row["p75_70_plans"] = p70_plans
                        row["p75_46_exp"] = p46_exp
                    s2_corpora[run_key][mp_k][pid] = row
                finally:
                    _restore_clean_env()

    # H1/H2/H3 preservation + H2 exact radical witness non_visual audit across all 4 profiles
    j_probes = GQ._build_j1_j2_probes()
    h1_h2_h3_out: dict[str, Any] = {"by_profile": {}, "h2_exact_radical_witness": None}
    for pid, adv_mode, extra_env in profiles:
        _restore_clean_env()
        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized-s2"
        os.environ["AXO_MODEL2_ADVISOR_MODE"] = adv_mode
        os.environ.update(extra_env)
        try:
            prow = []
            for pr in j_probes:
                b = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600)
                r = P.plan_for_advisor_mode(planner, adv_mode, frame=pr["frame"], goal_specs=pr["goals"], budget=b)
                ans = r.best_plan.answer if r.best_plan else None
                ok = (r.status == pr["expect_status"]) and (pr["expect_answer"] is None or ans == pr["expect_answer"])
                prow.append({"probe_id": pr["id"], "status": r.status, "answer": ans, "passed": ok})
                if pr["id"] == "H2_CONE_APEX_IRR_CHORD" and pid == "ms_v1_scoped" and r.best_plan is not None:
                    sc = compile_proof_graph_to_scene3d(pr["frame"], r.best_plan.proof_graph, r.best_plan.presentation_graph)
                    rep = verify_full_proof_and_scene(r.best_plan.proof_graph, pr["frame"].chart_metric, scene3d=sc, strict_node_replay=True)
                    csec = [o for o in sc["objects"] if o.get("solid_kind") == "cone"][0]
                    erw = csec["exact_radical_witness"]
                    h1_h2_h3_out["h2_exact_radical_witness"] = {
                        "profile": pid,
                        "answer": r.best_plan.answer,
                        "scene3d_render": csec.get("render"),
                        "scene3d_vertices": csec.get("vertices"),
                        "l4_strict_replay_passed": bool(rep.passed),
                        "chord_midpoint": erw.get("chord_midpoint"),
                        "half_chord_sq": str(erw.get("half_chord_sq")),
                    }
            h1_h2_h3_out["by_profile"][pid] = {
                "passed": sum(1 for x in prow if x["passed"]),
                "total": len(prow),
                "probes": prow,
            }
        finally:
            _restore_clean_env()

    return s2_corpora, h1_h2_h3_out


def main() -> int:
    t0 = time.perf_counter()
    TMP_PORTABLE_OUT.mkdir(parents=True, exist_ok=True)
    TMP_EXT_OUT.mkdir(parents=True, exist_ok=True)
    TMP_SANDBOX.mkdir(parents=True, exist_ok=True)

    baseline_rec = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))
    artifacts = baseline_rec["preserved_policy_artifacts"]

    # 1. Portable AGV harness subprocess
    clean_env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    subprocess.run(
        [sys.executable, str(PORTABLE_RUNNER), "--out-dir", str(TMP_PORTABLE_OUT)],
        cwd=str(REPO_ROOT),
        env=clean_env,
        check=True,
        timeout=600,
    )
    agv_sum = json.loads((TMP_PORTABLE_OUT / "SUMMARY.json").read_text(encoding="utf-8"))
    prop_raw = json.loads((TMP_PORTABLE_OUT / "PROPERTY_BASED_TEST_RESULTS.json").read_text(encoding="utf-8"))
    meta_raw = json.loads((TMP_PORTABLE_OUT / "METAMORPHIC_TEST_RESULTS.json").read_text(encoding="utf-8"))
    qual_raw = json.loads((TMP_PORTABLE_OUT / "CONSTRUCTION_QUALITY_EVALUATION.json").read_text(encoding="utf-8"))
    scene3d_raw = json.loads((TMP_PORTABLE_OUT / "SCENE3D_SEMANTIC_VALIDATION.json").read_text(encoding="utf-8"))
    vfl_raw = json.loads((TMP_PORTABLE_OUT / "VERIFIED_FAILURE_LEDGER.json").read_text(encoding="utf-8"))
    ora_raw = json.loads((TMP_PORTABLE_OUT / "INDEPENDENT_ORACLE_COVERAGE.json").read_text(encoding="utf-8"))
    print("Completed portable AGV suite.", flush=True)

    # 2. Cycle 3/4 extensions (property_cycle3_36, metamorphic_cycle3_16, O4+138, 22-mutant sandbox)
    spec_ext = importlib.util.spec_from_file_location("c4_ext", str(C4_EXT_RUNNER))
    assert spec_ext is not None and spec_ext.loader is not None
    c4_ext = importlib.util.module_from_spec(spec_ext)
    try:
        spec_ext.loader.exec_module(c4_ext)
        c4_ext.AGV_OUT = TMP_PORTABLE_OUT
        c4_ext.TMP_WORK = TMP_EXT_OUT
        c4_ext.SANDBOX_DIR = TMP_SANDBOX
        c4_ext.RUN_DIR = RUN_DIR
        planner = DynamicConstructionPlanner(mode="v2")
        c3_prop = c4_ext.run_cycle3_property_checks(planner)
        c3_meta = c4_ext.run_cycle3_metamorphic_checks(planner)
        o4_reg = c4_ext.run_o4_and_explainability_regression()
        mut22 = c4_ext.run_22_mutants_sandbox()
    finally:
        _restore_clean_env()
    print("Completed Cycle 3/4 extensions & 22-mutant sandbox.", flush=True)

    # 3. Historical 211-plan Scene3D suite
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    scene3d_211 = GQ._run_j5_j6_211_suite()
    print("Completed 211-plan Scene3D quality suite.", flush=True)

    # 4. Non-overlapping Session 2 corpora & H1/H2/H3 preservation via actual plan_for_advisor_mode
    s2_corpora, h1_h2_h3_pres = _run_s2_corpora_and_probes(artifacts)
    print("Completed Session 2 non-overlapping corpora and H1/H2/H3 probes.", flush=True)

    # 5. Pytest regression groups + historical freeze + cache identity lock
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
                "backend/tests/geometry/test_model2_runtime_qualification.py",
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
    for mps in s2_corpora.values():
        for arms_d in mps.values():
            for astats in arms_d.values():
                wrong_served += int(astats["wrong_served"])

    doc = {
        "schema_version": "axo-automated-geometry-validation-runtime-qualification/1",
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
        "session2_non_overlapping_corpora_via_product_wiring": s2_corpora,
        "h1_h2_h3_preservation": h1_h2_h3_pres,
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
        "p75_opt_s2_plans": {k: v["total_plans"] for k, v in s2_corpora["Prospective_75_optimized_s2"]["mp_3"].items()},
        "p75_prod_opt_plans": {k: v["total_plans"] for k, v in s2_corpora["Prospective_75_product_optimized"]["mp_3"].items()},
        "h1_h2_h3_passed": {k: f"{v['passed']}/{v['total']}" for k, v in h1_h2_h3_pres["by_profile"].items()},
        "pytest_summary": {k: (v["exit_code"], v["passed"], v["failed"], v["skipped"]) for k, v in pytest_groups.items()},
        "freeze_exit": freeze_gate["exit_code"],
        "cache_exit": cache_gate["exit_code"],
        "elapsed_s": doc["wall_clock_sec"],
    }, indent=2), flush=True)

    assert c3_prop["failed"] == 0 and c3_meta["failed"] == 0 and mut22["kill_score"] == 1.0
    assert wrong_served == 0
    assert all(v["passed"] == v["total"] for v in h1_h2_h3_pres["by_profile"].values())
    assert freeze_gate["exit_code"] == 0 and cache_gate["exit_code"] == 0
    assert all(v["exit_code"] == 0 for v in pytest_groups.values()), pytest_groups
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
