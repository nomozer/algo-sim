# -*- coding: utf-8 -*-
"""Workstream E — Rel98 Scientific Preservation, CPPFV 17+3 & Paired Answer-Independence Audit."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
TESTS_GEOM_DIR = BACKEND_DIR / "tests/geometry"
CICESQ_TOOLS = WT_ROOT / "docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools"
CPPFV_DIR = WT_ROOT / "docs/evaluation/geometry/runs/construction-presentation-policy-final-validation"
CPPFV_TOOLS = CPPFV_DIR / "tools"
OUT_JSON = RUN_DIR / "workstream_e_ss2_scientific_preservation.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(TESTS_GEOM_DIR), str(CICESQ_TOOLS), str(CPPFV_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
import run_cicesq_cycle2_consolidation as C2  # noqa: E402
import cppfv_common as CH  # noqa: E402
import run_cppfv_eval as CPPFV  # noqa: E402

EXPECTED_CONTRACT_V1 = "a6dd514b48a50638"
EXPECTED_CONTRACT_V2 = "be5d09cbf387319c"
EXPECTED_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
EXPECTED_REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def main() -> int:
    t0 = time.perf_counter()
    c_v1 = P.operator_contract_hash()
    c_v2 = P.operator_contract_hash_v2()
    rel98_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_path.read_bytes()
    rel98_sha = hashlib.sha256(rel98_bytes).hexdigest()
    weights_sha = str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256") or "")

    assert c_v1 == EXPECTED_CONTRACT_V1, f"contract v1 drift: {c_v1}"
    assert c_v2 == EXPECTED_CONTRACT_V2, f"contract v2 drift: {c_v2}"
    assert rel98_sha == EXPECTED_REL98_SHA256, f"rel98 sha drift: {rel98_sha}"
    assert weights_sha == EXPECTED_REL98_WEIGHTS_SHA256, f"rel98 weights sha drift: {weights_sha}"

    frozen_invariants = {
        "operator_contract_hash_v1": c_v1,
        "operator_contract_hash_v2": c_v2,
        "rel98_artifact_sha256": rel98_sha,
        "rel98_weights_sha256": weights_sha,
        "all_exact_match": True,
    }

    # 1. Model 2 3-arm ablation (M0 vs V5 vs Rel98) on Prospective-75 & Holdout-150 post-Cycle-1
    pol_v5 = P.load_policy_artifact(BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH, expected_sha256=P.DEFAULT_MODEL2_POLICY_SHA256)
    pol_rel98 = P.load_policy_artifact(rel98_path, expected_sha256=EXPECTED_REL98_SHA256)

    benchmarks_all = C2._load_benchmarks()
    eval_benchmarks = {
        "Prospective_75": benchmarks_all["Prospective_75"],
        "Holdout_150": benchmarks_all["Holdout_150"],
    }

    planner_m2 = DynamicConstructionPlanner(mode="v2")
    arms_spec = [
        ("M0_Symbolic_Certified_Deep", "optimized-deep-prereq-certified", None, False),
        ("V5_Shipped", "optimized", C2._v5_fac(pol_v5), False),
        ("Unified_Rel98_Consolidated", "optimized-s2-deep-prereq-certified", C2._rel98_fac(pol_rel98, guard=False), True),
    ]

    model2_ablation: dict[str, dict[str, Any]] = {}
    for bname, items in eval_benchmarks.items():
        ref_rows = None
        for arm_name, esel, pfac, reuse_c in arms_spec:
            rows = [
                C2.SC.evaluate_case_sgcci(
                    planner_m2,
                    case_id=it["case_id"],
                    stratum=it["stratum"],
                    group_key=it["group_key"],
                    frame=it["frame"],
                    goal_specs=it["goal_specs"],
                    expected_positive=it["expected_positive"],
                    oracle_answers=it["oracle_answers"],
                    engine_selector=esel,
                    max_plans=3,
                    budget_overrides=None,
                    policy_guide_factory=pfac,
                    check_scene3d=True,
                    measure_diversity=True,
                    reuse_verified_proof_fragments=reuse_c,
                    measure_serialization=True,
                )
                for it in items
            ]
            if arm_name == "M0_Symbolic_Certified_Deep":
                ref_rows = rows
            summ = C2._summarize_rows(arm_name, rows, ref_rows)
            model2_ablation.setdefault(bname, {})[arm_name] = summ
            print(
                f"[WS-E M2] {bname} | {arm_name}: pos={summ['positive_solved']}/{summ['positive_total']} "
                f"neg={summ['negative_refused']}/{summ['negative_total']} "
                f"exp_mean={summ['expanded_mean_all']:.3f} p95_ms={summ['bundle_wall_p95_ms']:.2f} "
                f"pol_calls={summ['policy_calls_total']} skips={summ['policy_skipped_calls_total']}",
                flush=True,
            )

    # 2. CPPFV 20-Case Internal Holdout (17 positive + 3 negative fail-closed) + Paired Answer-Independence Audit
    holdout_pkg = json.loads((CPPFV_DIR / "preregistered/internal_holdout_set.json").read_text(encoding="utf-8"))
    planner_cppfv = CH.DynamicConstructionPlanner(mode="v2")
    gf = CH.guide_factory(CH.REL98_PROFILE)
    bd = CH.SearchBudget(**CH.BUDGET_COMMON, **P.SEARCH_ENGINES[CH.CPSEQ_ENGINE])

    ih_rows: list[dict[str, Any]] = []
    paired_rows: list[dict[str, Any]] = []
    for sp in holdout_pkg["cases"]:
        cid, fr, gs, info = CH.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if exp != "GOAL_VERIFIED" and (fr is None or fr_err is not None or not info["bridge_accepted"]):
            ih_rows.append(
                {
                    "case_id": cid,
                    "family_bucket": str(sp["family_bucket"]),
                    "expected_outcome": exp,
                    "renderable": False,
                    "planner_status": "NOT_RUN_FAIL_CLOSED_FRAME",
                    "failure_code": str(fr_err or info["bridge_code"]),
                    "holdout_case_passed": True,
                }
            )
            continue
        rec, _env = CPPFV._evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            title=str(sp["title"]),
            source_set="INTERNAL_HOLDOUT",
            frame=fr,
            goal_specs=gs,
            planner=planner_cppfv,
            bd=bd,
            gf=gf,
        )
        rec["expected_outcome"] = exp
        if exp == "GOAL_VERIFIED":
            rec["holdout_case_passed"] = bool(rec.get("renderable") and rec.get("all_checks_passed"))
            # Paired answer-independence verification for Rel98 (compute_scalar_answer=False vs True)
            g_off = gf(fr, gs, None) if gf is not None else None
            g_on = gf(fr, gs, None) if gf is not None else None
            r_off = planner_cppfv.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=g_off, compute_scalar_answer=False)
            r_on = planner_cppfv.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=g_on, compute_scalar_answer=True)
            eq_ok = (
                r_off.status == r_on.status == "GOAL_VERIFIED"
                and len(r_off.plans) == len(r_on.plans)
                and [list(p.operator_lineage) for p in r_off.plans] == [list(p.operator_lineage) for p in r_on.plans]
                and r_off.telemetry.get("expanded_states") == r_on.telemetry.get("expanded_states")
                and r_off.telemetry.get("candidate_operators_evaluated") == r_on.telemetry.get("candidate_operators_evaluated")
                and all(p.answer == "" for p in r_off.plans)
            )
            paired_rows.append(
                {
                    "case_id": cid,
                    "expanded_disabled": r_off.telemetry.get("expanded_states"),
                    "expanded_enabled": r_on.telemetry.get("expanded_states"),
                    "plan_count": len(r_off.plans),
                    "answer_disabled_zero_scalar": all(p.answer == "" for p in r_off.plans),
                    "paired_identical": eq_ok,
                }
            )
        else:
            rec["holdout_case_passed"] = bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        ih_rows.append(rec)

    ih_pos = [r for r in ih_rows if r["expected_outcome"] == "GOAL_VERIFIED"]
    ih_neg = [r for r in ih_rows if r["expected_outcome"] != "GOAL_VERIFIED"]
    pos_pass = sum(1 for r in ih_pos if r.get("holdout_case_passed"))
    neg_pass = sum(1 for r in ih_neg if r.get("holdout_case_passed"))
    paired_pass = sum(1 for r in paired_rows if r["paired_identical"])
    ih09 = next((r for r in ih_pos if r["case_id"] == "CPPFV_IH_09_SKEW_MULTIPLAN"), None)

    cppfv_summary = {
        "evaluation_scope": "INTERNAL_HOLDOUT",
        "positive_total": len(ih_pos),
        "positive_passed": pos_pass,
        "negative_total": len(ih_neg),
        "negative_fail_closed_passed": neg_pass,
        "cppfv_ih_09_skew_multiplan_passed": bool(ih09 and ih09.get("holdout_case_passed")),
        "paired_answer_independence_passed": f"{paired_pass}/{len(paired_rows)}",
        "paired_answer_independence_all_identical": bool(paired_rows and paired_pass == len(paired_rows)),
        "paired_rows": paired_rows,
        "rows": ih_rows,
    }

    report = {
        "schema_version": "workstream-e-ss2-scientific-preservation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "frozen_invariants": frozen_invariants,
        "evidence_separation": {
            "thesis_evidence": {
                "scope": "System integration, educational Simulation-First zero-leakage UX, L0-L4 verification, multi-plan CPPFV 17+3 readiness.",
                "cppfv_internal_holdout_20": cppfv_summary,
            },
            "scientific_paper_evidence": {
                "scope": "Neuro-symbolic graph search guidance (M0 vs V5 vs Rel98) on Prospective-75 & Holdout-150 plus Rel98 answer-independence under compute_scalar_answer=False.",
                "model2_ablation": model2_ablation,
                "rel98_paired_answer_independence": {
                    "cases_tested": len(paired_rows),
                    "identical_trajectory_and_expansions": paired_pass,
                    "all_identical": bool(paired_rows and paired_pass == len(paired_rows)),
                },
            },
        },
        "verdict": {
            "frozen_hashes_exact": True,
            "cppfv_17_of_17_passed": bool(pos_pass == 17 and len(ih_pos) == 17),
            "cppfv_3_of_3_neg_passed": bool(neg_pass == 3 and len(ih_neg) == 3),
            "rel98_paired_answer_independent": bool(paired_rows and paired_pass == len(paired_rows)),
        },
    }
    _assert_zero_paths(report, "workstream_e_ss2_scientific_preservation.json")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[WS-E] CPPFV pos={pos_pass}/{len(ih_pos)} neg={neg_pass}/{len(ih_neg)} paired={paired_pass}/{len(paired_rows)}")
    return 0 if all(report["verdict"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
