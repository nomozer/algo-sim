# -*- coding: utf-8 -*-
"""Cycle 1 — Educational Construction Quality, 8-Class Auxiliary Audit & Student Output Closure (CICESQ).

Usage:
  python run_cicesq_cycle1_quality_and_output.py --stage before
  python run_cicesq_cycle1_quality_and_output.py --stage after
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
WORKTREES_DIR = REPO_ROOT.parent
SS1_REPO = WORKTREES_DIR / "model1-development-optimization"
SS1_PHASE4_COMMIT = "e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee"

BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = REPO_ROOT / "backend/scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import run_gce_cycle0_intake_and_audit as c0  # noqa: E402
import run_gce_cycle3_search_quality_and_runtime as c3  # noqa: E402
from app.simulation.construction import planner as PL, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    canonical_method_signature_v2,
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_student_facing_no_answer_leakage,
)
try:
    from app.simulation.construction.presentation_adapter import validate_projected_student_bundle
except ImportError:
    validate_projected_student_bundle = None
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

FORBIDDEN_PATH_TOKENS = (
    "D:\\Documents",
    "D:/Documents",
    "C:\\Users",
    "C:/Users",
    "D:\\tmp",
    "D:/tmp",
)


def _check_zero_paths(obj: Any, where: str = "root") -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _build_quality_pool() -> list[tuple[str, str, str, Any, tuple[Any, ...], bool]]:
    """Rebuild the exact 147-case GCE Cycle 3 quality pool (`45` SS1 probes + `27` SS1 compat + `75` Prospective-75)."""
    with tempfile.TemporaryDirectory(prefix="cicesq_ss1_p4_") as td:
        ss1_tmp = Path(td)
        arch_proc = subprocess.run(
            [
                "git", "-C", str(SS1_REPO), "archive", "--format=zip",
                SS1_PHASE4_COMMIT, "backend/app", "backend/config", "backend/scripts", "backend/cache_identity.lock.json",
            ],
            capture_output=True,
            check=True,
        )
        with zipfile.ZipFile(io.BytesIO(arch_proc.stdout), "r") as zf:
            zf.extractall(ss1_tmp)
        ss1_extracted = c0._extract_ss1_readonly_intake(ss1_tmp)

    pool: list[tuple[str, str, str, Any, tuple[Any, ...], bool]] = []
    for pr in ss1_extracted["probes"]:
        if pr["chosen_eval"]["kernel"] == "SERVED":
            br = bridge_verified_facts_to_construction_input(
                case_id=pr["cap_id"],
                problem_text=pr["problem_text"],
                raw_facts_payload=pr["verified_typed_facts"],
            )
            if br.accepted and br.frame is not None:
                is_scalar = str(pr.get("family") or "").startswith("scalar") or (len(pr.get("verified_typed_facts", {}).get("facts") or ()) <= 2 and pr["cap_id"] in {"ENT_CYLINDER_NAMED", "ENT_CONE_NAMED", "ENT_SPHERE_NAMED", "P4_C3_CYLINDER_MEAS", "P4_C3_CONE_MEAS"})
                pool.append((pr["cap_id"], "ss1_probe", pr["problem_text"], br.frame, br.goal_specs, is_scalar))
    for cm in ss1_extracted["compat"]:
        br = bridge_verified_facts_to_construction_input(
            case_id=cm["case_id"],
            problem_text=cm["problem_text"],
            raw_facts_payload=cm["verified_typed_facts"],
        )
        if br.accepted and br.frame is not None:
            pool.append((cm["case_id"], "ss1_compat", cm["problem_text"], br.frame, br.goal_specs, False))
    for it in c3.EV.PF._load_p75_items():
        pool.append((it["case_id"], "prospective_75", it["frame"].problem_text, it["frame"], it["goal_specs"], False))
    return pool


def _classify_aux_object_strict(pg: Any, oid: str, used_inputs: set[str], nd_map: dict[str, Any]) -> dict[str, Any]:
    """8-class Phase B2 classification of a proof-graph `AUXILIARY_CONSTRUCTION` object."""
    obj = pg.objects[oid]
    src = nd_map.get(obj.supporting_node_id)
    op = src.producing_operation_id if src else ""
    out_objs = list(src.output_objects) if src else []
    sib_used = any(s != oid and s in used_inputs for s in out_objs)

    # Check indirect DAG consumers (dependency_ids / object_refs / GOAL witnesses)
    goal_witness_ids = set()
    ref_consumers = []
    dep_consumers = []
    for nd in pg.nodes:
        if nd.node_type == "GOAL":
            goal_witness_ids.update((nd.geometry_context or {}).get("witness_object_ids") or ())
        if oid in nd.input_object_ids and nd.node_type != "GIVEN":
            dep_consumers.append(nd.node_id)
        elif oid in nd.object_refs and nd.node_id != obj.supporting_node_id and nd.node_type != "GIVEN":
            ref_consumers.append(nd.node_id)

    sib_seg = [s for s in out_objs if s != oid and s in pg.objects and pg.objects[s].object_kind == "segment3"]
    sib_pts = [s for s in out_objs if s != oid and s in pg.objects and pg.objects[s].object_kind == "point3"]

    in_input_ids = oid in used_inputs
    if in_input_ids:
        # Check if object flows into a GOAL or intermediate CONSTRUCTION
        adj: dict[str, list[str]] = {}
        for nd in pg.nodes:
            for d in nd.dependency_ids:
                adj.setdefault(d, []).append(nd.node_id)
        cls_name = "1_ESSENTIAL_MATH_PREREQUISITE" if src and any(nd_map[c].node_type in ("CONSTRUCTION", "GOAL") for c in adj.get(src.node_id, ())) else "2_REQUIRED_CONSTRUCTION_DEPENDENCY"
        rationale = "Directly consumed as input_object_id by downstream construction, relation, or goal node."
        safe_suppress = False
    elif oid in goal_witness_ids:
        cls_name = "1_ESSENTIAL_MATH_PREREQUISITE"
        rationale = "Referenced directly in GOAL witness_object_ids."
        safe_suppress = False
    elif op in ("op.project_point_to_plane", "op.project_point_to_line", "op.common_perpendicular_skew_lines") and obj.object_kind == "line3" and sib_seg:
        cls_name = "5_EQUIVALENT_DUPLICATE"
        rationale = (
            f"Infinite helper line3 co-emitted by {op} alongside already-rendered finite segment3 {sib_seg[0]} "
            "with zero downstream input_object_ids or goal-witness consumers; collinear duplicate clutter in Scene3D."
        )
        safe_suppress = True
    elif op == "op.line_through_points" and obj.object_kind == "line3" and ref_consumers:
        # e.g., P75_57_deep_ratio_dpl: line constructed to prove collinearity for downstream foot projection `seg_I_H`
        cls_name = "2_REQUIRED_CONSTRUCTION_DEPENDENCY"
        rationale = (
            f"Auxiliary line dependency referenced by downstream node(s) {ref_consumers} via dependency_ids/object_refs; "
            "missed by naive input_object_ids check."
        )
        safe_suppress = False
    elif op == "op.plane_through_three_points" and obj.object_kind == "plane3" and ref_consumers:
        cls_name = "2_REQUIRED_CONSTRUCTION_DEPENDENCY"
        rationale = (
            f"Auxiliary orthogonal plane referenced by downstream dihedral construction node(s) {ref_consumers} "
            "via dependency_ids/object_refs; missed by naive input_object_ids check."
        )
        safe_suppress = False
    elif obj.object_kind in ("segment3", "point3") and (sib_used or ref_consumers):
        cls_name = "3_REQUIRED_VISUAL_CONTEXT"
        rationale = (
            f"Visible {'perpendicular drop segment' if obj.object_kind == 'segment3' else 'projection/common-perp foot point'} "
            "essential for student spatial perception of the construction."
        )
        safe_suppress = False
    elif op == "op.construct_dihedral_linear_angle" and obj.object_kind == "plane3" and sib_used:
        cls_name = "4_PEDAGOGICALLY_USEFUL_AUXILIARY"
        rationale = "Dihedral cutting plane clarifying why the two linear-angle rays lie perpendicular to the dihedral edge."
        safe_suppress = False
    elif not dep_consumers and not ref_consumers and not sib_used:
        cls_name = "6_IRRELEVANT_AUXILIARY"
        rationale = "Zero direct, sibling, or reference consumers in construction or goal witness."
        safe_suppress = True
    else:
        cls_name = "8_UNCERTAIN_PEDAGOGICAL_VALUE"
        rationale = f"Unclassified auxiliary pattern ({op}, {obj.object_kind}); preserved fail-safe."
        safe_suppress = False

    return {
        "object_id": oid,
        "object_kind": obj.object_kind,
        "producing_operation_id": op,
        "used_as_input_object_id": in_input_ids,
        "sibling_used": sib_used,
        "sibling_segment_ids": sib_seg,
        "sibling_point_ids": sib_pts,
        "ref_consumer_nodes": ref_consumers,
        "in_goal_witness": oid in goal_witness_ids,
        "classification_8": cls_name,
        "safe_to_suppress_in_presentation": safe_suppress,
        "rationale": rationale,
    }


def _run_pool_snapshot(pool: list[tuple[str, str, str, Any, tuple[Any, ...], bool]]) -> dict[str, Any]:
    dp = PL.DynamicConstructionPlanner(mode="v2")
    bd_unc = PL.SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        reuse_verified_proof_fragments=False,
        **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
    )

    total_plans = 0
    total_replayed_ok = 0
    total_leak_clean = 0
    total_proj_clean = 0
    scalar_fake_aux_count = 0
    scalar_cases_checked = 0
    aux_proof_total = 0
    unused_reported_gce_criterion = 0
    scene_objects_total = 0
    scene_aux_objects_total = 0
    presentation_steps_total = 0
    render_events_total = 0
    continuity_issues_total = 0
    suppressed_total = 0
    unused_8_class_counts: Counter[str] = Counter()
    all_aux_8_class_counts: Counter[str] = Counter()
    unused_by_op_kind: Counter[str] = Counter()
    unused_records: list[dict[str, Any]] = []
    before_after_samples: dict[str, Any] = {}
    sample_targets = {
        "ENT_OBLIQUE_PRISM": 2,
        "GOAL_ANGLE_TRIG_COS": 1,
        "P75_06_skew_cuboid": 1,
        "P75_18_dih_regtri_prism": 3,
        "P75_33_proj_rtri_foot": 3,
        "P75_57_deep_ratio_dpl": 3,
        "ENT_CYLINDER_NAMED": 1,
    }

    for cid, stratum, pt_text, fr, gs, is_scalar in pool:
        res = dp.plan(frame=fr, goal_specs=gs, budget=bd_unc)
        assert res.plans, f"Expected plans for {cid}"
        bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
        safe_bundle = project_student_facing_construction_bundle(bundle)

        if is_scalar:
            scalar_cases_checked += 1
            for pl in res.plans:
                sc0 = bundle["plans"][pl.rank - 1]["scene3d"]
                scalar_fake_aux_count += sum(
                    1 for o in sc0.get("objects") or () if "auxiliary" in (o.get("display_group") or [])
                )

        for idx_p, pl in enumerate(res.plans):
            total_plans += 1
            pg = pl.proof_graph
            pres = pl.presentation_graph
            sc = bundle["plans"][idx_p]["scene3d"]
            rep = verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
            if rep.passed:
                total_replayed_ok += 1
            if not rep.levels["L4"].evidence.get("issues", []):
                pass
            continuity_issues_total += len((rep.levels["L4"].evidence or {}).get("issues") or [])

            gnodes = [n for n in pg.nodes if n.node_type == "GOAL"]
            ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
            leak = validate_student_facing_no_answer_leakage(
                pg,
                pres,
                sc,
                target_answers=ans_toks,
                method_label=bundle["plans"][idx_p].get("method_label"),
                given_texts=(pt_text,),
            )
            if leak["valid"] and leak["issue_count"] == 0:
                total_leak_clean += 1

            proj_pl = safe_bundle["plans"][idx_p]
            proj_ok = (
                "answer" not in proj_pl
                and "answers" not in proj_pl
                and "unique_answer" not in (safe_bundle.get("multiplan_validation") or {})
            )
            if validate_projected_student_bundle is not None:
                sub_proj = {
                    "student_projection_version": safe_bundle.get("student_projection_version"),
                    "audience": safe_bundle.get("audience"),
                    "multiplan_validation": safe_bundle.get("multiplan_validation"),
                    "plans": [proj_pl],
                }
                vproj = validate_projected_student_bundle(
                    sub_proj,
                    target_answers=ans_toks,
                    given_texts=(pt_text,),
                )
                proj_ok = proj_ok and bool(vproj["valid"])
            if proj_ok:
                total_proj_clean += 1

            sup_ids = tuple(getattr(pres, "suppressed_redundant_auxiliary_ids", ()) or ())
            suppressed_total += len(sup_ids)
            presentation_steps_total += len(pres.steps)
            render_events_total += len(sc.get("events") or ())
            sc_objs = sc.get("objects") or []
            scene_objects_total += len(sc_objs)
            scene_aux_objects_total += sum(1 for o in sc_objs if "auxiliary" in (o.get("display_group") or []))

            used_inputs = {oid for nd in pg.nodes if nd.node_type != "GIVEN" for oid in nd.input_object_ids}
            nd_map = pg.node_map()
            for oid, obj in sorted(pg.objects.items()):
                if obj.origin != "AUXILIARY_CONSTRUCTION":
                    continue
                aux_proof_total += 1
                cls_info = _classify_aux_object_strict(pg, oid, used_inputs, nd_map)
                all_aux_8_class_counts[cls_info["classification_8"]] += 1
                if not cls_info["used_as_input_object_id"]:
                    unused_reported_gce_criterion += 1
                    unused_8_class_counts[cls_info["classification_8"]] += 1
                    unused_by_op_kind[f"{cls_info['producing_operation_id']}|{cls_info['object_kind']}|sib={cls_info['sibling_used']}"] += 1
                    unused_records.append({
                        "case_id": cid,
                        "stratum": stratum,
                        "plan_rank": pl.rank,
                        **cls_info,
                    })

            if cid in sample_targets and pl.rank == sample_targets[cid]:
                before_after_samples[f"{cid}__plan{pl.rank}"] = {
                    "case_id": cid,
                    "stratum": stratum,
                    "plan_rank": pl.rank,
                    "method_label": bundle["plans"][idx_p].get("method_label"),
                    "proof_aux_ids": sorted(o_id for o_id, o in pg.objects.items() if o.origin == "AUXILIARY_CONSTRUCTION"),
                    "suppressed_redundant_auxiliary_ids": list(sup_ids),
                    "scene_object_ids": [o["id"] for o in sc_objs],
                    "scene_aux_object_ids": [o["id"] for o in sc_objs if "auxiliary" in (o.get("display_group") or [])],
                    "presentation_steps_count": len(pres.steps),
                    "render_events_count": len(sc.get("events") or ()),
                    "learner_texts": [st.learner_text for st in pres.steps],
                    "goal_answers_count_internal": len(ans_toks),
                    "student_leak_count": leak["issue_count"],
                }

    return {
        "cases_evaluated": len(pool),
        "plans_total": total_plans,
        "plans_replayed_uncached_l0_l4_ok": total_replayed_ok,
        "student_leak_clean_plans": total_leak_clean,
        "student_proj_clean_plans": total_proj_clean,
        "scalar_cases_checked": scalar_cases_checked,
        "scalar_only_fake_aux_count": scalar_fake_aux_count,
        "proof_auxiliaries_total": aux_proof_total,
        "gce_criterion_unused_aux_total": unused_reported_gce_criterion,
        "suppressed_redundant_aux_total": suppressed_total,
        "scene_objects_total": scene_objects_total,
        "scene_auxiliary_objects_total": scene_aux_objects_total,
        "presentation_steps_total": presentation_steps_total,
        "render_events_total": render_events_total,
        "continuity_issues_total": continuity_issues_total,
        "all_aux_8_class_counts": dict(sorted(all_aux_8_class_counts.items())),
        "unused_164_8_class_counts": dict(sorted(unused_8_class_counts.items())),
        "unused_by_op_kind": dict(sorted(unused_by_op_kind.items(), key=lambda kv: (-kv[1], kv[0]))),
        "unused_records": unused_records,
        "samples": before_after_samples,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("before", "after"), required=True)
    args = ap.parse_args(argv)

    (RUN_DIR / "artifacts").mkdir(parents=True, exist_ok=True)
    pool = _build_quality_pool()
    snap = _run_pool_snapshot(pool)

    out_path = RUN_DIR / "artifacts" / f"cycle1_quality_snapshot_{args.stage}.json"
    _check_zero_paths(snap, out_path.name)
    out_path.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {k: v for k, v in snap.items() if k not in ("unused_records", "samples")}
    print(json.dumps({"stage": args.stage, **summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
