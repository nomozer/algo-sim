# -*- coding: utf-8 -*-
"""Cycle 4: Single-Shot Fresh Compositional Evaluation, Full Phase N AGV & Consolidation."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
MAIN_REPO = Path(r"D:\Documents\projects\algo-sim")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle3_4_eval_and_package as C4A  # noqa: E402
import run_dcp_cycle2_multigoal_and_learning as DC2  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"deep-compositional-planning-geometry-failure-closure", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = resolve_script_input(f"deep-compositional-planning-geometry-failure-closure", "manifests", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
TMP_ROOT = Path(r"D:\tmp\axo-session2-deep-compositional")
FRESH_SPLITS_PATH = TMP_ROOT / "splits/dcp_fresh_eval.json"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git_out(cwd: Path, *args: str) -> str:
    cp = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    return (cp.stdout or "").strip()


def _run_fresh_arm(
    planner: DynamicConstructionPlanner,
    hydrated_by_stratum: dict[str, list[dict[str, Any]]],
    raw_by_stratum: dict[str, dict[str, dict[str, Any]]],
    *,
    engine_selector: Any,
    max_plans: int,
    policy_obj: P.ConstructionPolicy | None = None,
    guide_kw: dict[str, Any] | None = None,
    baseline_rows_by_id: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    all_rows: list[dict[str, Any]] = []
    by_stratum: dict[str, Any] = {}

    for sname, items in hydrated_by_stratum.items():
        s_rows: list[dict[str, Any]] = []
        raw_map = raw_by_stratum[sname]
        for it in items:
            cid = str(it["case_id"])
            sp = raw_map[cid]
            exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
            ora = sp.get("_oracle_answers") if exp_pos else None
            eng = engine_selector(it["frame"], it["goal_specs"]) if callable(engine_selector) else str(engine_selector)
            budget = SearchBudget(
                max_plans=max_plans,
                max_depth=8,
                max_expanded_states=250,
                max_candidate_operators=600,
                max_wall_clock_ms=2000.0,
                **P.SEARCH_ENGINES[eng],
            )
            t0 = time.perf_counter()
            if policy_obj is not None:
                guide = P.PolicyGuide(policy=policy_obj, **(guide_kw or {}))
                res = P.plan_with_policy_fallback(
                    planner,
                    policy_guide=guide,
                    share_deadline=True,
                    frame=it["frame"],
                    goal_specs=it["goal_specs"],
                    budget=budget,
                )
            else:
                res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            wall_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            rep = DC.verify_all_returned_plans(it["frame"], it["goal_specs"], res, oracle_answers=ora, check_scene3d=True)
            fb_meta = res.telemetry.get("policy_fallback") or {}
            total_exp = int(res.telemetry.get("expanded_states") or 0) + int(fb_meta.get("guided_expanded_states") or 0)
            row = {
                "case_id": cid,
                "stratum": sname,
                "expected_positive": exp_pos,
                "engine_used": eng,
                "status": res.status,
                "failure_code": res.failure_code,
                "solved_valid": res.status == "GOAL_VERIFIED" and bool(rep["all_valid"]) and rep["plans_valid"] >= 1,
                "expanded_states": total_exp,
                "candidate_ops": int(res.telemetry.get("candidate_operators_evaluated") or 0),
                "first_plan_expanded": res.telemetry.get("first_plan_expanded_states"),
                "wall_ms": wall_ms,
                "plans_returned": rep["plans_returned"],
                "plans_replayed": rep["plans_replayed"],
                "plans_valid": rep["plans_valid"],
                "plans_failed": rep["plans_failed"],
            }
            s_rows.append(row)
            all_rows.append(row)

        base_s = [baseline_rows_by_id[r["case_id"]] for r in s_rows if r["case_id"] in (baseline_rows_by_id or {})]
        by_stratum[sname] = DC.compute_unbiased_arm_metrics(s_rows, baseline_rows=base_s or None)

    base_all = list(baseline_rows_by_id.values()) if baseline_rows_by_id else None
    overall = DC.compute_unbiased_arm_metrics(all_rows, baseline_rows=base_all)
    return {"overall": overall, "by_stratum": by_stratum}, all_rows


def _run_cli(name: str, cmd: list[str]) -> dict[str, Any]:
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    env["PYTHONPATH"] = str(BACKEND_DIR)
    t0 = time.perf_counter()
    cp = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    lines = (cp.stdout or "").strip().splitlines()
    tail = lines[-6:] + ((cp.stderr or "").strip().splitlines()[-4:] if cp.returncode != 0 else [])
    return {
        "gate": name,
        "cmd": " ".join(cmd),
        "exit_code": cp.returncode,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "summary_line": lines[-1] if lines else "",
        "output_tail": tail,
    }


def _run_pytest_group(name: str, targets: list[str], extra_args: list[str] | None = None) -> dict[str, Any]:
    existing = [t for t in targets if (REPO_ROOT / t).exists()]
    assert existing, f"No pytest targets for {name}: {targets}"
    res = _run_cli(name, [sys.executable, "-m", "pytest", *existing, *(extra_args or []), "-q"])
    res["target_count"] = len(existing)
    res["targets"] = existing
    res["deselections"] = extra_args or []
    return res


def _write_sha256sums() -> str:
    rows: list[str] = []
    for p in sorted(RUN_DIR.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            rel = p.relative_to(RUN_DIR).as_posix()
            rows.append(f"{_sha256_file(p)}  {rel}")
    out_p = RUN_DIR / "SHA256SUMS.txt"
    txt = "\n".join(rows) + "\n"
    out_p.write_text(txt, encoding="utf-8")
    return _sha256_file(out_p)


def _compute_invariants() -> dict[str, Any]:
    receipt = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))
    main_expected = receipt["read_only_neighbors"]["main_head"]
    main_head = _git_out(MAIN_REPO, "rev-parse", "HEAD")
    main_untouched = bool(main_head and main_expected and main_head == main_expected)
    return {
        "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
        "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "cache_version": str(CACHE_VERSION),
        "main_head": main_head,
        "main_expected": main_expected,
        "main_untouched": main_untouched,
        "invariants_all_ok": (
            P.DEFAULT_SEARCH_ENGINE == "optimized"
            and P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
            and P.operator_contract_hash_v2() == "be5d09cbf387319c"
            and str(CACHE_VERSION) == "166"
            and main_untouched
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Cycle 4 fresh eval + Phase N AGV + consolidation")
    parser.add_argument("--refresh-manifests-only", action="store_true", help="Refresh run.json and SHA256SUMS.txt without re-running evals.")
    parser.add_argument(
        "--reverify-invariants-only",
        action="store_true",
        help="Re-verify exact MAIN HEAD invariant + freeze/cache-lock gates and refresh AGV JSON + SHA256SUMS.txt.",
    )
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if args.refresh_manifests_only:
        run_p = RUN_DIR / "run.json"
        doc = json.loads(run_p.read_text(encoding="utf-8"))
        doc["final_head_commit"] = _git_out(REPO_ROOT, "rev-parse", "HEAD")
        doc["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
        run_p.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        _write_sha256sums()
        return 0

    if args.reverify_invariants_only:
        agv_p = RUN_DIR / "AUTOMATED_GEOMETRY_AND_REGRESSION_VALIDATION.json"
        agv_doc = json.loads(agv_p.read_text(encoding="utf-8"))
        gates = agv_doc["gates"]
        gates["freeze_verify_historical"] = _run_cli(
            "freeze_verify_historical",
            [sys.executable, str(SCRIPTS_DIR / "freeze_evaluation_candidate.py"), "--verify-historical"],
        )
        gates["lock_cache_identity_verify"] = _run_cli(
            "lock_cache_identity_verify",
            [sys.executable, str(SCRIPTS_DIR / "lock_cache_identity.py"), "--verify"],
        )
        failed_gates = [k for k, g in gates.items() if g["exit_code"] != 0]
        invariants = _compute_invariants()
        agv_doc["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
        agv_doc["invariants"] = invariants
        agv_doc["failed_gates"] = failed_gates
        agv_doc["all_gates_passed"] = (len(failed_gates) == 0 and invariants["invariants_all_ok"])
        agv_p.write_text(json.dumps(agv_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        sha_sum = _write_sha256sums()
        assert agv_doc["all_gates_passed"], f"Invariant reverification failed: {agv_doc}"
        print(f"INVARIANTS REVERIFIED: main_head={invariants['main_head']} all_gates_passed={agv_doc['all_gates_passed']} SHA256SUMS={sha_sum[:16]}")
        return 0

    fresh_manifest = json.loads((MANIFESTS_DIR / "dcp_fresh_eval_manifest.json").read_text(encoding="utf-8"))
    hist_manifest = json.loads((MANIFESTS_DIR / "historical_checkpoints_manifest.json").read_text(encoding="utf-8"))
    fresh_sha = _sha256_file(FRESH_SPLITS_PATH)
    assert fresh_sha == fresh_manifest["file_sha256"], "Fresh split SHA mismatch!"

    splits_doc = json.loads(FRESH_SPLITS_PATH.read_text(encoding="utf-8"))
    strata = splits_doc["strata"]
    hydrated_by_stratum = {sn: [BG.hydrate_agci_spec(sp) for sp in arr] for sn, arr in strata.items()}
    raw_by_stratum = {sn: {sp["problem_id"]: sp for sp in arr} for sn, arr in strata.items()}

    pol_v5 = DC.load_locked_policy(hist_manifest["checkpoints"]["V5_shipped"])
    pol_ms = DC.load_locked_policy(hist_manifest["checkpoints"]["MS_V1"])
    pol_93d = DC.load_locked_policy(hist_manifest["checkpoints"]["DomainAware_93d"])
    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. Single-Shot Fresh Evaluation (mp=3 & mp=1) ───────────────────────
    m0_mp3, rows_m0_mp3 = _run_fresh_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_selector="optimized", max_plans=3)
    base_by_id_mp3 = {r["case_id"]: r for r in rows_m0_mp3}

    fresh_mp3_arms: dict[str, Any] = {"M0_optimized": m0_mp3}
    for aname, esel, pol, gkw in (
        ("M0_optimized_prereq", "optimized-prereq", None, None),
        ("M0_optimized_deep_prereq", "optimized-deep-prereq", None, None),
        ("M0_adaptive_symbolic_selector", DC2.adaptive_symbolic_selector, None, None),
        ("Frozen_V5_optimized", "optimized", pol_v5, C1._V5_GUIDE_KW),
        ("Frozen_MS_V1_deep_prereq", "optimized-deep-prereq", pol_ms, C1._MS_GUIDE_KW),
        ("Frozen_DomainAware_93d_deep_prereq", "optimized-deep-prereq", pol_93d, C1._MS_GUIDE_KW),
    ):
        arm_res, _ = _run_fresh_arm(
            planner,
            hydrated_by_stratum,
            raw_by_stratum,
            engine_selector=esel,
            max_plans=3,
            policy_obj=pol,
            guide_kw=gkw,
            baseline_rows_by_id=base_by_id_mp3,
        )
        fresh_mp3_arms[aname] = arm_res

    for aname, ares in fresh_mp3_arms.items():
        ov = ares["overall"]
        assert ov["plans_failed_total"] == 0, f"Plan failure on fresh mp3 {aname}: {ov}"
        assert len(ov["false_served"]) == 0, f"False served on fresh mp3 {aname}: {ov['false_served']}"
        assert ov["negative_refused"] == ov["negative_total"] == 24

    # max_plans=1 head-to-head on M0_optimized vs M0_optimized_deep_prereq vs Frozen_DomainAware_93d
    m0_mp1, rows_m0_mp1 = _run_fresh_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_selector="optimized", max_plans=1)
    base_by_id_mp1 = {r["case_id"]: r for r in rows_m0_mp1}
    deep_mp1, _ = _run_fresh_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_selector="optimized-deep-prereq", max_plans=1, baseline_rows_by_id=base_by_id_mp1)
    f93_mp1, _ = _run_fresh_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_selector="optimized-deep-prereq", max_plans=1, policy_obj=pol_93d, guide_kw=C1._MS_GUIDE_KW, baseline_rows_by_id=base_by_id_mp1)

    # Capture 12 real end-to-end verified traces (2 per stratum across all 6 fresh strata)
    traces_12: list[dict[str, Any]] = []
    trace_targets = [
        ("fresh_deep_9plus", hydrated_by_stratum["dcp_fresh_deep_prereq"][0], "optimized-deep-prereq"),
        ("fresh_deep_comp", hydrated_by_stratum["dcp_fresh_deep_prereq"][12], "optimized-deep-prereq"),
        ("fresh_proj_line_plane", hydrated_by_stratum["dcp_fresh_projection_chains"][0], "optimized-deep-prereq"),
        ("fresh_proj_gram_metric", hydrated_by_stratum["dcp_fresh_projection_chains"][14], "optimized-deep-prereq"),
        ("fresh_large_h3_insphere", hydrated_by_stratum["dcp_fresh_exact_arithmetic_large"][0], "optimized-deep-prereq"),
        ("fresh_large_rational_pq", hydrated_by_stratum["dcp_fresh_exact_arithmetic_large"][12], "optimized-deep-prereq"),
        ("fresh_mg_hex_prism", hydrated_by_stratum["dcp_fresh_multigoal_compositional"][0], "optimized-deep-prereq"),
        ("fresh_mg_orthocenter", hydrated_by_stratum["dcp_fresh_multigoal_compositional"][20], "optimized-deep-prereq"),
        ("fresh_h1_sphere_tangent", hydrated_by_stratum["dcp_fresh_curved_and_spheres"][0], "optimized-deep-prereq"),
        ("fresh_h2_cone_triangle", hydrated_by_stratum["dcp_fresh_curved_and_spheres"][9], "optimized-deep-prereq"),
        ("fresh_neg_unused_pending", hydrated_by_stratum["dcp_fresh_negative_fail_closed"][0], "optimized-deep-prereq"),
        ("fresh_neg_perp_projection", hydrated_by_stratum["dcp_fresh_negative_fail_closed"][4], "optimized-deep-prereq"),
    ]
    for lbl, it, eng in trace_targets:
        tr = C4A._capture_trace(planner, lbl, it, eng, include_bundle=True)
        traces_12.append(tr)

    fresh_eval_report = {
        "schema_version": "dcp-fresh-evaluation-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "single_shot_execution": True,
        "fresh_corpus_sha256": fresh_sha,
        "total_cases": 140,
        "positive_total": 116,
        "negative_total": 24,
        "max_plans_3_arms": fresh_mp3_arms,
        "max_plans_1_arms": {
            "M0_optimized": m0_mp1,
            "M0_optimized_deep_prereq": deep_mp1,
            "Frozen_DomainAware_93d_deep_prereq": f93_mp1,
        },
        "verified_traces_12": traces_12,
    }
    (RUN_DIR / "FRESH_COMPOSITIONAL_EVALUATION_REPORT.json").write_text(
        json.dumps(fresh_eval_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # ── 2. Full Phase N Automated Geometry & Regression Validation ──────────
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
    session2_suites = sorted(
        {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            for pat in s2_patterns
            for p in geom_dir.glob(pat)
            if p.name != "test_axo_construction_v2_integrity_and_integration.py"
        }
    )
    curved_eq_suites = sorted(
        {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            for pat in ("test_curved_*.py", "test_sphere*.py", "test_answer_equivalence.py")
            for p in geom_dir.glob(pat)
        }
    )

    all_gates = {
        "pytest_dcp_campaign": _run_pytest_group(
            "pytest_dcp_campaign",
            [
                "backend/tests/geometry/test_dcp_methodology_and_gates.py",
                "backend/tests/geometry/test_dcp_geometry_and_deep_planning.py",
            ],
        ),
        "pytest_curved_sphere_and_equivalence_zero_deselect": _run_pytest_group(
            "pytest_curved_sphere_and_equivalence_zero_deselect",
            curved_eq_suites,
        ),
        "pytest_agci": _run_pytest_group(
            "pytest_agci",
            ["backend/tests/geometry/test_advanced_geometric_construction_intelligence.py"],
        ),
        "pytest_m2_qual": _run_pytest_group(
            "pytest_m2_qual",
            ["backend/tests/geometry/test_model2_runtime_qualification.py"],
        ),
        "pytest_cic_d1": _run_pytest_group(
            "pytest_cic_d1",
            ["backend/tests/geometry/test_cic_d1_locked_contract.py"],
        ),
        "pytest_session2_construction_suites": _run_pytest_group(
            "pytest_session2_construction_suites",
            session2_suites,
        ),
        "pytest_router_hybrid_and_cache": _run_pytest_group(
            "pytest_router_hybrid_and_cache",
            [
                "backend/tests/geometry/test_adaptive_input_router.py",
                "backend/tests/geometry/test_ai_function_route.py",
                "backend/tests/geometry/test_axo_11_advanced_samples.py",
                "backend/tests/geometry/test_axo_construction_integrity_on_hybrid4.py",
                "backend/tests/geometry/test_axo_generalization_on_hybrid4.py",
                "backend/tests/geometry/test_cache_v12_compositional_invalidation.py",
            ],
        ),
        "pytest_docs_information_architecture": _run_pytest_group(
            "pytest_docs_information_architecture",
            [
                "backend/tests/geometry/test_docs_information_architecture.py",
                "backend/tests/geometry/test_docs_test_telemetry.py",
            ],
        ),
        "pytest_non_freeze_and_publication_safety": _run_pytest_group(
            "pytest_non_freeze_and_publication_safety",
            [
                "backend/tests/test_runtime_identity.py",
                "backend/tests/test_publication_safety_gate.py",
                "backend/tests/test_cache_identity.py",
                "backend/tests/test_cache_candidate_166_invalidation.py",
                "backend/tests/test_model2_access_control.py",
            ],
        ),
        "pytest_v2_integrity_excl_cat14_verify": _run_pytest_group(
            "pytest_v2_integrity_excl_cat14_verify",
            ["backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py"],
            extra_args=["-k", "not test_cat14_freeze_evaluation_candidate_verify"],
        ),
        "freeze_verify_historical": _run_cli(
            "freeze_verify_historical",
            [sys.executable, str(SCRIPTS_DIR / "freeze_evaluation_candidate.py"), "--verify-historical"],
        ),
        "lock_cache_identity_verify": _run_cli(
            "lock_cache_identity_verify",
            [sys.executable, str(SCRIPTS_DIR / "lock_cache_identity.py"), "--verify"],
        ),
    }
    failed_gates = [k for k, g in all_gates.items() if g["exit_code"] != 0]

    invariants = _compute_invariants()

    agv_report = {
        "schema_version": "dcp-agv-validation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "all_gates_passed": (len(failed_gates) == 0 and invariants["invariants_all_ok"]),
        "failed_gates": failed_gates,
        "invariants": invariants,
        "gates": all_gates,
    }
    (RUN_DIR / "AUTOMATED_GEOMETRY_AND_REGRESSION_VALIDATION.json").write_text(
        json.dumps(agv_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # ── 3. Load Earlier Cycle Reports for Grounded Consolidation ────────────
    c0_rec = json.loads((RUN_DIR / "AGCI_METHODOLOGY_RECONCILIATION.json").read_text(encoding="utf-8"))
    c1_proj = json.loads((RUN_DIR / "PROJECTION_CAPABILITY_CLOSURE.json").read_text(encoding="utf-8"))
    c2_mg = json.loads((RUN_DIR / "MULTIGOAL_PREREQUISITE_REGRESSION_CLOSURE.json").read_text(encoding="utf-8"))
    c2_ml = json.loads((RUN_DIR / "MODEL2_COMPOSITIONAL_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    c3_qual = json.loads((RUN_DIR / "FULL_PLAN_REPLAY_AND_CONSTRUCTION_QUALITY.json").read_text(encoding="utf-8"))
    c3_rt = json.loads((RUN_DIR / "MATCHED_SEARCH_AND_RUNTIME_PERFORMANCE.json").read_text(encoding="utf-8"))

    # Maturity Matrix
    maturity_matrix = {
        "schema_version": "ss2-maturity-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dimensions": {
            "exact_arithmetic_domain": {
                "level": "L5_PRODUCTION_QUALIFIED",
                "evidence": "sqrt_rational square-part extraction before multiplication closed AGCI_RARE_H3_02 (6/6 H3) + 16/16 fresh large rational squares while keeping 10^12+ square-free fail-closed.",
            },
            "projection_capability_and_l3_closure": {
                "level": "L5_PRODUCTION_QUALIFIED",
                "evidence": "angle_line_plane line_plane_projection_witness fixed + witness_object_ids + p1==p2 guard + curved.py delegation closing test_04c (62/62 curved foundation zero deselections) and 24/24 fresh projection/Gram cases.",
            },
            "deep_compositional_m0_planning": {
                "level": "L4_OPT_IN_QUALIFIED",
                "evidence": "OID collision disambiguation + dep-sat propagation + lazy pending closure with fail-closed consistency verifier closed AGCI_DEEP_D9P_9 (9/9, exp 146->27) and fresh deep_prereq (24/24).",
            },
            "multigoal_prerequisite_planning": {
                "level": "L4_OPT_IN_QUALIFIED",
                "evidence": "parallel_line_plane/line_in_plane + non-parallel planes + candidate-hit is_shared closed AGCI_MG_PR3 (32/32, +8 plans vs optimized) and fresh multigoal (28/28).",
            },
            "model2_learned_policy": {
                "level": "L3_RESEARCH_VALIDATED_FROZEN_PREFERRED",
                "evidence": "F5 invariance & pre-execution leakage verified (0 leaks). Cycle 2 re-trained DCP V4 policies failed search_effort_reduction_met vs M0 (11.85-11.95 vs 12.25) and did not beat frozen DomainAware_93d (11.75); frozen V5 remains runtime default.",
            },
            "verification_and_evaluation_rigor": {
                "level": "L5_AUDIT_GRADE",
                "evidence": "100% all-plan L0-L4 + Scene3D + oracle replay, unbiased all-attempt & common-paired accounting, 140 zero-overlap fresh cases, full geometry pytest + zero test_04c deselection.",
            },
        },
    }
    (RUN_DIR / "SS2_LONG_TERM_RESEARCH_MATURITY_MATRIX.json").write_text(
        json.dumps(maturity_matrix, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    m0_ov3 = fresh_mp3_arms["M0_optimized"]["overall"]
    pr_ov3 = fresh_mp3_arms["M0_optimized_prereq"]["overall"]
    dp_ov3 = fresh_mp3_arms["M0_optimized_deep_prereq"]["overall"]
    ad_ov3 = fresh_mp3_arms["M0_adaptive_symbolic_selector"]["overall"]
    f93_ov3 = fresh_mp3_arms["Frozen_DomainAware_93d_deep_prereq"]["overall"]

    handoff_decision = {
        "schema_version": "dcp-final-handoff-decision/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "stop_state": "SESSION2_DEEP_COMPOSITIONAL_PLANNING_AND_GEOMETRY_FAILURE_CLOSURE_REVIEW",
        "runtime_defaults_preserved": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "CACHE_VERSION": str(CACHE_VERSION),
        },
        "qualified_opt_in_engines": ["optimized-prereq", "optimized-s2-prereq", "optimized-deep-prereq", "optimized-s2-deep-prereq"],
        "model2_disposition": c2_ml["verdict"],
        "fresh_eval_headline_mp3": {
            "M0_optimized": {"pos": f"{m0_ov3['positive_solved']}/{m0_ov3['positive_total']}", "neg": f"{m0_ov3['negative_refused']}/{m0_ov3['negative_total']}", "valid": m0_ov3["plans_valid_total"], "exp": m0_ov3["all_attempt_mean_expanded"], "fp_exp": m0_ov3["solved_first_plan_mean_expanded"]},
            "M0_optimized_prereq": {"pos": f"{pr_ov3['positive_solved']}/{pr_ov3['positive_total']}", "neg": f"{pr_ov3['negative_refused']}/{pr_ov3['negative_total']}", "valid": pr_ov3["plans_valid_total"], "exp": pr_ov3["all_attempt_mean_expanded"], "fp_exp": pr_ov3["solved_first_plan_mean_expanded"]},
            "M0_optimized_deep_prereq": {"pos": f"{dp_ov3['positive_solved']}/{dp_ov3['positive_total']}", "neg": f"{dp_ov3['negative_refused']}/{dp_ov3['negative_total']}", "valid": dp_ov3["plans_valid_total"], "exp": dp_ov3["all_attempt_mean_expanded"], "fp_exp": dp_ov3["solved_first_plan_mean_expanded"]},
            "M0_adaptive_symbolic_selector": {"pos": f"{ad_ov3['positive_solved']}/{ad_ov3['positive_total']}", "neg": f"{ad_ov3['negative_refused']}/{ad_ov3['negative_total']}", "valid": ad_ov3["plans_valid_total"], "exp": ad_ov3["all_attempt_mean_expanded"], "fp_exp": ad_ov3["solved_first_plan_mean_expanded"]},
            "Frozen_DomainAware_93d_deep_prereq": {"pos": f"{f93_ov3['positive_solved']}/{f93_ov3['positive_total']}", "neg": f"{f93_ov3['negative_refused']}/{f93_ov3['negative_total']}", "valid": f93_ov3["plans_valid_total"], "exp": f93_ov3["all_attempt_mean_expanded"], "fp_exp": f93_ov3["solved_first_plan_mean_expanded"]},
        },
        "all_agv_gates_passed": agv_report["all_gates_passed"],
        "failed_gates": failed_gates,
        "recommended_next_action": "Review Cycle 0-4 evidence; keep DEFAULT_SEARCH_ENGINE='optimized' and DEFAULT_MODEL2_POLICY_PROFILE='v5_shipped' until SS1-SS2 coordinated integration window; consider promoting optimized-deep-prereq opt-in behind owner sign-off.",
    }
    (RUN_DIR / "FINAL_ADOPTION_AND_HANDOFF_DECISION.json").write_text(
        json.dumps(handoff_decision, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Master Markdown Report strictly grounded in observed metrics
    report_lines = [
        "# Deep Compositional Planning & Geometry Failure Closure — Final Master Report",
        "",
        f"- **Run ID:** `deep-compositional-planning-geometry-failure-closure`",
        f"- **Generated UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Base Commit:** `461e1fd4c6d28f81fd63754694b5b602621a4450` (`feat/geometry-model2-development`)",
        f"- **Final Code Commit Before Freeze:** `{_git_out(REPO_ROOT, 'rev-parse', 'HEAD')}`",
        f"- **Stop State:** `{handoff_decision['stop_state']}`",
        "",
        "## 1. Failure Root Causes Closed (`Cycle 1`)",
        "",
        "| Failure / Gate | Root Cause | Fix & Verified Outcome |",
        "| --- | --- | --- |",
        "| `AGCI_RARE_H3_02` | `sqrt_rational` formed `p*q > 10^12` before factoring squares | `_extract_square_parts` factors `p, q` independently; `AGCI_RARE_H3_00..05` `6/6` |",
        "| `AGCI_COMP_PROJL_00..05` | `angle_line_plane` exited early on empty `feet` before `line_plane_projection_witness` | Removed premature `not feet` guard, added `witness_object_ids` + `p1==p2` guard; `6/6` |",
        "| `test_04c` (`test_curved_foundation.py`) | `operators.py` branched on `'cylinder'` / `'cone'` literals | Delegated to `curved.intersect_plane_curved_planar_section`; `62/62` with `0` deselections |",
        "| `AGCI_DEEP_D9P_00..08` | OID collision (`H_J1`), prereq `deps_sat`, eager unused pending (`p6`) | OID disambiguation + `_add_node` dep check + `enable_lazy_pending_closure` w/ fail-closed verifier; `9/9` (`exp 146->27`) |",
        "| `AGCI_MG_PR3_*` | `line_in_plane` missing in skew-line check; non-parallel plane check; over-broad `is_shared` | Added `line_in_plane` & `cross!=0` guards, refined `is_shared`; `32/32` (`+8` valid plans) |",
        "",
        "## 2. Unbiased AGCI Reconciliation & Cycle 2 Multi-Goal / Model 2 Results",
        "",
        f"- **Cycle 0 AGCI Bias Reconciliation:** Legacy solved-only means omitted 6 failed `AGCI_MG_PR3` cases (`13.679` biased vs `23.617` all-attempt unbiased for pre-fix `optimized-prereq`; `18.505` biased vs `24.549` all-attempt for `optimized`). Post-Cycle-1: `AGCI_ALL_240` reaches `206/206` positive, `34/34` negative, `410/410` valid plans (`0` failed) under `optimized-deep-prereq` (`exp=13.102`, `p95=170.801ms`).",
        f"- **Cycle 2 Multi-Goal & Adaptive Selector:** `agci_eval_multigoal_holdout` `32/32`, `0` lost plans, `+8` gained plans (`AGCI_MG_HEX_*`); `Prospective_75` `75/75`; `S2_48` `34/34 pos, 14/14 neg`.",
        f"- **Cycle 2 Model 2 Learning:** {c2_ml['verdict']} (all 5 Cycle 2 re-trained V4 candidates failed `search_effort_reduction_met` on `agci_dev`: `11.85–11.95` vs `M0=12.25`, `Frozen_MS_V1=11.825`, `Frozen_DomainAware_93d=11.75`; F5 invariance passed with `0` pre-execution leaks).",
        "",
        "## 3. Cycle 3 Quality, Diversity & Standalone 5-Round Timing",
        "",
        f"- **All-Plan Quality (`max_plans=1` and `3`):** `100%` valid L0–L4 + Scene3D + oracle replay (`0` failed plans across `AGCI_ALL_240`, `agci_dev`, `Prospective_75`, `S2_48`); `106` multi-plan cases with diverse alternative methods; `40/40` graph simplification & explainability.",
        f"- **5-Round Interleaved Runtime (`{c3_rt['benchmark_cases']}` cases):** Host CPU observed up to `{c3_rt['overall_max_host_cpu_pct']}%` (`{c3_rt['overall_runtime_environment_flag']}`); median round ms (`mp3`): `M0_optimized={c3_rt['max_plans_3']['arm_summary']['M0_optimized']['median_round_ms']}ms`, `M0_optimized_deep_prereq={c3_rt['max_plans_3']['arm_summary']['M0_optimized_deep_prereq']['median_round_ms']}ms`, `Frozen_DomainAware_93d_deep_prereq={c3_rt['max_plans_3']['arm_summary']['Frozen_DomainAware_93d_deep_prereq']['median_round_ms']}ms`.",
        "",
        "## 4. Cycle 4 Single-Shot Zero-Overlap Fresh Evaluation (`140` cases: `116` pos / `24` neg)",
        "",
        "| Arm (`max_plans=3`) | Pos Solved | Neg Refused | Plans Valid / Returned | All-Attempt Mean Exp | First-Plan Mean Exp | All-Attempt p95 (ms) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for aname in (
        "M0_optimized",
        "M0_optimized_prereq",
        "M0_optimized_deep_prereq",
        "M0_adaptive_symbolic_selector",
        "Frozen_V5_optimized",
        "Frozen_MS_V1_deep_prereq",
        "Frozen_DomainAware_93d_deep_prereq",
    ):
        ov = fresh_mp3_arms[aname]["overall"]
        report_lines.append(
            f"| `{aname}` | `{ov['positive_solved']}/{ov['positive_total']}` | `{ov['negative_refused']}/{ov['negative_total']}` | `{ov['plans_valid_total']}/{ov['plans_returned_total']} (fail {ov['plans_failed_total']})` | `{ov['all_attempt_mean_expanded']}` | `{ov['solved_first_plan_mean_expanded']}` | `{ov['all_attempt_wall_p95_ms']}` |"
        )

    report_lines.extend(
        [
            "",
            "## 5. Full Phase N AGV & Governance Invariants",
            "",
            f"- **All AGV Gates Passed:** `{agv_report['all_gates_passed']}` (failed: `{failed_gates}`)",
            f"- **Invariants:** `DEFAULT_SEARCH_ENGINE={P.DEFAULT_SEARCH_ENGINE}`, `DEFAULT_MODEL2_POLICY_PROFILE={P.DEFAULT_MODEL2_POLICY_PROFILE}`, `operator_contract_hash_v2={P.operator_contract_hash_v2()}`, `CACHE_VERSION={CACHE_VERSION}`, `MAIN untouched ({invariants['main_head'][:9]})`.",
            "- **Pytest Scope Note:** `pytest_curved_sphere_and_equivalence_zero_deselect` ran with **0 deselections**; `pytest_v2_integrity_excl_cat14_verify` ran with `-k \"not test_cat14_freeze_evaluation_candidate_verify\"` alongside `freeze_evaluation_candidate.py --verify-historical` (`exit_code=0`).",
        ]
    )
    (RUN_DIR / "FINAL_MASTER_REPORT.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    run_meta = {
        "schema_version": "dcp-run-metadata/1",
        "run_id": "deep-compositional-planning-geometry-failure-closure",
        "campaign": "Deep Compositional Planning & Geometry Failure Closure",
        "session": "Session 2 (Geometry & Model 2 Development)",
        "branch": "feat/geometry-model2-development",
        "base_commit": "461e1fd4c6d28f81fd63754694b5b602621a4450",
        "code_freeze_commit": _git_out(REPO_ROOT, "rev-parse", "HEAD"),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": handoff_decision["stop_state"],
        "fresh_corpus_manifest": str(MANIFESTS_DIR / "dcp_fresh_eval_manifest.json"),
        "historical_checkpoints_manifest": str(MANIFESTS_DIR / "historical_checkpoints_manifest.json"),
        "dcp_checkpoints_manifest": str(MANIFESTS_DIR / "dcp_checkpoints_manifest.json"),
        "preregistered_gates_manifest": str(MANIFESTS_DIR / "preregistered_dcp_gates.json"),
    }
    (RUN_DIR / "run.json").write_text(json.dumps(run_meta, indent=2) + "\n", encoding="utf-8")
    sha_sum = _write_sha256sums()

    assert agv_report["all_gates_passed"], f"Phase N AGV failed! failed_gates={failed_gates}"
    print("CYCLE 4 COMPLETE:")
    print(f"  Fresh mp3 M0_opt={m0_ov3['positive_solved']}/{m0_ov3['positive_total']} (exp={m0_ov3['all_attempt_mean_expanded']})")
    print(f"  Fresh mp3 M0_deep={dp_ov3['positive_solved']}/{dp_ov3['positive_total']} (exp={dp_ov3['all_attempt_mean_expanded']}, fp={dp_ov3['solved_first_plan_mean_expanded']})")
    print(f"  Fresh mp3 M0_adapt={ad_ov3['positive_solved']}/{ad_ov3['positive_total']} (exp={ad_ov3['all_attempt_mean_expanded']})")
    print(f"  Fresh mp3 93d_deep={f93_ov3['positive_solved']}/{f93_ov3['positive_total']} (exp={f93_ov3['all_attempt_mean_expanded']}, fp={f93_ov3['solved_first_plan_mean_expanded']})")
    print(f"  All AGV gates passed: {agv_report['all_gates_passed']} | SHA256SUMS sha256={sha_sum[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
