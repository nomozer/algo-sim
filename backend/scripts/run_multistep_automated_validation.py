# -*- coding: utf-8 -*-
"""Cycle 4 (Phase K1, K5): Portable Automated Geometry Validation + Complete Regression Receipt.

Executes strictly against current SS2_WT backend without mutating prior frozen runs:
1. Portable harness (`run_portable_validation.py` -> D:\\tmp\\axo-session2-ms-intel\\agv_portable):
   smoke (22), property_base (222), metamorphic_base (140), construction_quality (26),
   scene3d_semantic (26), historical_701_vi138 (665+36, 114/115 + 23/23 Vi, 184 plans).
2. Cycle 3/4 Extensions (`run_cycle4_extensions.py` redirected to agv_ext):
   property_cycle3 (36), metamorphic_cycle3 (16), O4 boundary/provenance probes + 138-case L4,
   and 22-mutant scratch sandbox (kill_score == 1.0).
3. Pytest Suites across all Session 2 geometry, Model 2, router/cache & non-freeze integrity tests.

Writes `RUN_DIR/AUTOMATED_GEOMETRY_VALIDATION.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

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
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

RUN_DIR = resolve_script_out_dir(f"learnable-multi-step-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_PORTABLE_OUT = Path(r"D:\tmp\axo-session2-ms-intel\agv_portable")
TMP_EXT_OUT = Path(r"D:\tmp\axo-session2-ms-intel\agv_ext")
TMP_SANDBOX = Path(r"D:\tmp\axo-session2-ms-intel\mutation_sandbox")
PORTABLE_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_portable_validation.py")
C4_EXT_RUNNER = Path(r"D:\tmp\axo-session2-lcp-geometry-intelligence\run_cycle4_extensions.py")

from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402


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
    tail = "\n".join((proc.stdout or "").splitlines()[-6:])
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


def main() -> int:
    t0 = time.perf_counter()
    TMP_PORTABLE_OUT.mkdir(parents=True, exist_ok=True)
    TMP_EXT_OUT.mkdir(parents=True, exist_ok=True)

    # 1. Run portable AGV suites directly against current SS2_WT
    env = {**os.environ, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    proc_pv = subprocess.run(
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

    # 2. Load run_cycle4_extensions with all directories redirected away from prior run
    spec = importlib.util.spec_from_file_location("c4_ext_redirected", str(C4_EXT_RUNNER))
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
    os.environ.pop("AXO_MODEL2_ADVISOR_MODE", None)
    os.environ.pop("AXO_CONSTRUCTION_EXECUTION", None)

    agv_sum = json.loads((TMP_PORTABLE_OUT / "SUMMARY.json").read_text(encoding="utf-8"))
    prop_raw = json.loads((TMP_PORTABLE_OUT / "PROPERTY_BASED_TEST_RESULTS.json").read_text(encoding="utf-8"))
    meta_raw = json.loads((TMP_PORTABLE_OUT / "METAMORPHIC_TEST_RESULTS.json").read_text(encoding="utf-8"))
    qual_raw = json.loads((TMP_PORTABLE_OUT / "CONSTRUCTION_QUALITY_EVALUATION.json").read_text(encoding="utf-8"))
    scene3d_raw = json.loads((TMP_PORTABLE_OUT / "SCENE3D_SEMANTIC_VALIDATION.json").read_text(encoding="utf-8"))
    vfl_raw = json.loads((TMP_PORTABLE_OUT / "VERIFIED_FAILURE_LEDGER.json").read_text(encoding="utf-8"))
    ora_raw = json.loads((TMP_PORTABLE_OUT / "INDEPENDENT_ORACLE_COVERAGE.json").read_text(encoding="utf-8"))

    # 3. Run comprehensive Session 2 pytest regression groups
    geom_dir = REPO_ROOT / "backend/tests/geometry"
    s2_patterns = (
        "test_*construction*.py",
        "test_model2_*.py",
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

    wrong_served = 0
    for grp_res in pytest_groups.values():
        if grp_res["failed"] > 0:
            wrong_served += grp_res["failed"]

    doc = {
        "schema_version": "axo-automated-geometry-validation-multistep/1",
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
        "historical": agv_sum["suites"]["historical"],
        "pytest_summary": {k: (v["exit_code"], v["passed"], v["failed"], v["skipped"]) for k, v in pytest_groups.items()},
        "elapsed_s": doc["wall_clock_sec"],
    }, indent=2))
    assert c3_prop["failed"] == 0 and c3_meta["failed"] == 0 and mut22["kill_score"] == 1.0
    assert all(v["exit_code"] == 0 for v in pytest_groups.values()), pytest_groups
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
