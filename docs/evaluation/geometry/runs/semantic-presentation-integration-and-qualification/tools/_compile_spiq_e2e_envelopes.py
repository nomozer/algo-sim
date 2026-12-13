# -*- coding: utf-8 -*-
"""Compile live WT-SFI SPIQ envelopes and official sample fixtures for headless Chromium verification."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
from typing import Any

RUN_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = RUN_DIR.parents[4]
BACKEND_DIR = REPO_ROOT / "backend"
CPPFV_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"

for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.educational_presentation import validate_student_presentation_output  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402


TARGET_CASE_IDS = (
    "SPIQ_GQ_02_PYR_SQ_RATIO_ALP_TFN2",
    "SPIQ_GQ_05_PRISM_RIGHT_DIHEDRAL",
    "SPIQ_GQ_08_CUBE_MIDPOINT_SECTION_RETIRE",
    "SPIQ_GQ_10_PYR_RATIO_SECTION",
    "SPIQ_GQ_11_PYR_CIRCUMSPHERE_RETIRE",
    "SPIQ_GQ_13_PYR_3GOAL_ISOLATION",
    "SPIQ_GQ_17_CYL_CHORD_SECTION_2GOAL",
)


def _wrap_simulation_envelope(
    title: str,
    problem_statement: str,
    safe_scene0: dict[str, Any],
    *,
    alternative_plans: list[dict[str, Any]] | None = None,
    plans_count: int = 1,
) -> dict[str, Any]:
    steps = list((safe_scene0.get("formation") or {}).get("steps") or ())
    env: dict[str, Any] = {
        "status": "ok",
        "simulation_id": "generic.semantic_program",
        "domain": "geometry",
        "visual_mode": "2d",
        "title": title,
        "description": f"{title} · Phương án 1/{plans_count}",
        "problem_statement": problem_statement,
        "config": {
            "spec_version": "1.0",
            "title": title,
            "frames": [
                {
                    "step_index": i,
                    "narration": str(st.get("learner_text") or f"Bước {i + 1}"),
                    "objects": [],
                    "highlighted_object_ids": list(st.get("focus_ids") or st.get("created_ids") or ()),
                }
                for i, st in enumerate(steps)
            ],
            "view_steps": [
                {"view_index": i, "frame_lo": i, "frame_hi": i, "narration": str(st.get("learner_text") or "")}
                for i, st in enumerate(steps)
            ],
            "grouping_level": "step",
            "presentation_overflow": False,
            "execution_truncated": False,
        },
        "scene3d": safe_scene0,
    }
    if alternative_plans is not None:
        env["alternative_plans"] = alternative_plans
    return env


def _build_multi_interval_fixture(
    planner: DynamicConstructionPlanner,
    gf: Any,
    budget: SearchBudget,
    c11: dict[str, Any],
) -> dict[str, Any]:
    """Derive a validator-clean multi-interval reactivation fixture [[3, 4], [6, 7]] from SPIQ_GQ_11."""
    _, fr, gs, _ = CP.materialize_case(c11)
    pr = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=gf())
    mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    sc = copy.deepcopy(mb["plans"][0]["scene3d"])
    o_obj = next(o for o in sc["objects"] if o["id"] == "O_base")
    o_obj["visibility_lifecycle"]["active_windows"] = [[3, 4], [6, 7]]
    o_obj["visibility_lifecycle"]["active_steps"] = [3, 4, 6, 7]
    o_obj["visibility_lifecycle"]["hide_after_step"] = 4
    o_obj["visibility_lifecycle"]["reappear_steps"] = [6, 7]
    o_obj["visibility_lifecycle"]["lifecycle_reason"] = "multi_window_reactivated"
    steps = sc["formation"]["steps"]
    steps[5].setdefault("retired_ids", [])
    if "O_base" not in steps[5]["retired_ids"]:
        steps[5]["retired_ids"].append("O_base")
    steps[6].setdefault("reappear_ids", [])
    if "O_base" not in steps[6]["reappear_ids"]:
        steps[6]["reappear_ids"].append("O_base")
    steps[6].setdefault("focus_ids", [])
    if "O_base" not in steps[6]["focus_ids"]:
        steps[6]["focus_ids"].append("O_base")
    val = validate_student_presentation_output(sc, fr, proof_graph=pr.plans[0].proof_graph)
    assert val.get("blocking_valid"), f"multi_interval fixture failed validator: {val}"
    mb["plans"][0]["scene3d"] = sc
    safe_bundle = PA.project_student_facing_construction_bundle(mb)
    return _wrap_simulation_envelope(
        "SPIQ_E2E_MULTI_INTERVAL",
        str(c11["problem_text"]),
        copy.deepcopy(safe_bundle["plans"][0]["scene3d"]),
    )


def main() -> int:
    out_path = Path(sys.argv[1])
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    budget = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])

    specs = json.loads((RUN_DIR / "fixtures" / "spiq_locked_24_specs.json").read_text(encoding="utf-8"))["cases"]
    by_id = {c["case_id"]: c for c in specs}

    compiled: dict[str, Any] = {
        "cases": {},
        "multi_interval": _build_multi_interval_fixture(planner, gf, budget, by_id["SPIQ_GQ_11_PYR_CIRCUMSPHERE_RETIRE"]),
        "samples": {},
    }

    for cid in TARGET_CASE_IDS:
        c = by_id[cid]
        _, fr, gs, _ = CP.materialize_case(c)
        pr = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.plans, f"{cid} failed to plan"
        mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        sc0 = mb["plans"][0]["scene3d"]
        val = validate_student_presentation_output(sc0, fr, proof_graph=pr.plans[0].proof_graph)
        assert val.get("blocking_valid"), f"{cid} failed presentation validator: {val}"

        safe_bundle = PA.project_student_facing_construction_bundle(mb)
        safe_scene0 = copy.deepcopy(safe_bundle["plans"][0]["scene3d"])
        student_env = _wrap_simulation_envelope(
            cid,
            str(c["problem_text"]),
            safe_scene0,
            alternative_plans=safe_bundle["plans"],
            plans_count=mb["plans_count"],
        )
        compiled["cases"][cid] = {
            "case_id": cid,
            "problem_text": c["problem_text"],
            "target_answers": [str(p.answer) for p in pr.plans if p.answer],
            "plans_count": mb["plans_count"],
            "student_env": student_env,
        }

    for s in CR.build_22_sample_envelopes():
        sid = str((s.get("ucp_meta") or {}).get("case_id") or s.get("id") or "")
        if sid in ("chop-thiet-dien-ba-diem", "chop-mat-cau-ngoai-tiep", "goc-nhi-dien-hai-mat-phang"):
            compiled["samples"][sid] = s
    assert "chop-thiet-dien-ba-diem" in compiled["samples"], "Missing chop-thiet-dien-ba-diem sample"

    out_path.write_text(json.dumps(compiled, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
