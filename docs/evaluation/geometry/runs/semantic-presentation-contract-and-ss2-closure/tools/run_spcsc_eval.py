# -*- coding: utf-8 -*-
"""SPCSC Evaluation: Lock Source Identity FIRST -> 1-Shot Audit Across Samples, Regression, Demoted Pools, Metamorphic, Mutation & Locked 16-Case Qualification."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import time
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
RUN_DIR = TOOLS_DIR.parent
_RUNS_DIR = RUN_DIR.parent
CPPFV_TOOLS = _RUNS_DIR / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = _RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = _RUNS_DIR / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = _RUNS_DIR / "unified-construction-presentation-final-ss2-qualification" / "tools"

for _p in (str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as H  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    policy as P,
    presentation_adapter as PA,
)
from app.simulation.construction.educational_presentation import (  # noqa: E402
    resolve_effective_display_length_unit,
    validate_official_sample_scene_presentation,
    validate_student_presentation_output,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as S  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

SPCSC_BASELINE_COMMIT = "b5264a06d2025daea6de729a692cb099381152b2"
SPCSC_QUAL_SHA256 = "111829488f18f1d9bf9b7c6edfce11a7c579a83f77e26c25f510168b879b3705"
SPCSC_WORK_ROOT = Path(
    os.environ.get("AXO_SPCSC_WORK_ROOT") or str(H.STORAGE_ROOT / "research" / "SS2" / "spcsc-working")
)

MODIFIED_SOURCE_PATHS = (
    "backend/app/simulation/construction/educational_presentation.py",
    "backend/app/simulation/construction/graph.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/tests/test_spcsc_semantic_contract.py",
    "frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts",
    "frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts",
    "frontend/src/simulations/domains/geometry/scene3d-view.tsx",
    "frontend/src/simulations/domains/geometry/spcsc-contract-and-visibility.test.ts",
    "frontend/src/state/construction-step-edits.ts",
    "frontend/src/state/construction-step-edits.test.ts",
    "frontend/dist/index.html",
)

CPPFV_OVERHEAD_BASELINE = {"sample_size": 64, "median": 1.066, "p95": 2.103, "max": 7.149}

EDITABLE_GEOM_TYPES = frozenset({"point3", "segment3", "line3", "plane3", "section", "sphere3", "circle3"})
INIT_FORMATION_ROLES = frozenset({
    "CONSTRUCT_BASE",
    "CONSTRUCT_HEIGHT",
    "CONSTRUCT_LATERAL_BOUNDARY",
    "CONSTRUCT_TRANSLATED_FACE",
    "CLOSE_SOLID",
})


def _make_spcsc_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "visual": RUN_DIR / "visual",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _lock_tested_source_identity(dirs: dict[str, Path]) -> dict[str, Any]:
    qual_path = dirs["preregistered"] / "spcsc_internal_qualification_set.json"
    qual_sha = H.sha256_file(qual_path)
    assert qual_sha == SPCSC_QUAL_SHA256, f"Locked SPCSC IQ set drifted before eval! got={qual_sha}"

    dist_index = H.FRONTEND_DIST_DIR / "index.html"
    assert dist_index.is_file(), "Missing fresh WT-01 frontend dist/index.html"

    file_hashes = {
        rel: (H.sha256_file(H.G.REPO_ROOT / rel) if (H.G.REPO_ROOT / rel).is_file() else None)
        for rel in MODIFIED_SOURCE_PATHS
    }
    for rel, hv in file_hashes.items():
        assert hv is not None, f"Missing expected modified/built file: {rel}"

    diff_txt = H.run_git(
        H.G.REPO_ROOT,
        "diff",
        SPCSC_BASELINE_COMMIT,
        "--",
        "backend/app",
        "frontend/src",
        ":(exclude)frontend/src/simulations/domains/geometry/spcsc-contract-and-visibility.test.ts",
        ":(exclude)frontend/src/state/construction-step-edits.test.ts",
    )
    diff_sha = hashlib.sha256(diff_txt.encode("utf-8")).hexdigest()
    head_sha = H.run_git(H.G.REPO_ROOT, "rev-parse", "HEAD").strip()

    rel98_p = H.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_p.read_bytes()
    rel98_sha = hashlib.sha256(rel98_bytes).hexdigest()
    weights_sha = str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256") or "")

    receipt = {
        "schema_version": "spcsc-tested-source-identity/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_commit": SPCSC_BASELINE_COMMIT,
        "head_commit_at_lock": head_sha,
        "git_diff_app_src_sha256": diff_sha,
        "spcsc_qualification_set_sha256": qual_sha,
        "rel98_artifact_sha256": rel98_sha,
        "rel98_weights_sha256": weights_sha,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "rel98_and_contract_match": (
            rel98_sha == H.REL98_SHA256
            and weights_sha == H.REL98_WEIGHTS_SHA256
            and P.operator_contract_hash_v2() == H.OPERATOR_CONTRACT_HASH_V2
        ),
        "runtime_defaults": {
            "cache_version": str(app_main.CACHE_VERSION),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "axo_vacl_mode": resolve_vacl_mode(None),
            "default_vacl_mode": DEFAULT_VACL_MODE,
            "student_training_allowed": STUDENT_TRAINING_ALLOWED,
            "authorized_training_roles": sorted(AUTHORIZED_TRAINING_ROLES),
        },
        "modified_file_sha256": file_hashes,
        "locked_before_qualification_execution": True,
    }
    assert receipt["rel98_and_contract_match"] is True, "Frozen Rel98/weights/operator contract drifted!"
    lock_path = dirs["preregistered"] / "tested_source_identity.json"
    if lock_path.is_file():
        existing = json.loads(lock_path.read_text(encoding="utf-8"))
        assert existing.get("git_diff_app_src_sha256") == diff_sha, "Candidate git_diff_app_src_sha256 drifted!"
        assert existing.get("spcsc_qualification_set_sha256") == qual_sha, "Candidate qualification SHA drifted!"
        assert existing.get("rel98_artifact_sha256") == rel98_sha, "Rel98 SHA drifted!"
        assert existing.get("rel98_weights_sha256") == weights_sha, "Rel98 weights SHA drifted!"
        assert existing.get("operator_contract_hash_v2") == P.operator_contract_hash_v2(), "Operator contract drifted!"
        assert existing.get("modified_file_sha256") == file_hashes, "Candidate file hashes drifted!"
        return existing
    H.write_json_clean(lock_path, receipt)
    return receipt


def _audit_envelope_presentation_metrics(sc: dict[str, Any]) -> dict[str, Any]:
    steps = list((sc.get("formation") or {}).get("steps") or ())
    objs = list(sc.get("objects") or ())
    active_dih_helpers = sum(
        1
        for o in objs
        if o.get("id") in ("pl_dihedral", "ray_p1", "ray_p2")
        and o.get("visual_role") != "superseded_math_helper"
        and ((o.get("visibility_lifecycle") or {}).get("hide_after_step") is None or (o.get("visibility_lifecycle") or {}).get("hide_after_step", 0) >= 0)
    )
    unretired_circ_helpers = 0
    sph_step = next(
        (int(st.get("step_index") or 0) for st in steps if any(c == "sph_main" for c in (st.get("created_ids") or ()))),
        None,
    )
    if sph_step is not None:
        for o in objs:
            op = str((o.get("source") or {}).get("producing_operation_id") or "")
            if o.get("type") in ("plane3", "line3") and op in ("op.line_perp_plane_through_point", "op.plane_through_point_perp_line"):
                ha = (o.get("visibility_lifecycle") or {}).get("hide_after_step")
                if ha is None or (isinstance(ha, int) and ha > sph_step):
                    unretired_circ_helpers += 1
    superseded_focus_leaks = sum(
        1
        for st in steps
        for x in (set(st.get("focus_ids") or ()) | set(st.get("highlighted_ids") or ()))
        if next((o for o in objs if o.get("id") == x), {}).get("visual_role") == "superseded_math_helper"
    )
    missing_retired_entries = 0
    for o in objs:
        ha = (o.get("visibility_lifecycle") or {}).get("hide_after_step")
        reappear = set(int(x) for x in ((o.get("visibility_lifecycle") or {}).get("reappear_steps") or ()))
        if isinstance(ha, int) and ha >= 0 and ha + 1 < len(steps) and (ha + 1) not in reappear:
            if o.get("id") not in (steps[ha + 1].get("retired_ids") or ()):
                missing_retired_entries += 1
    return {
        "step_count": len(steps),
        "object_count": len(objs),
        "active_dihedral_helper_count": active_dih_helpers,
        "unretired_circumsphere_helper_count": unretired_circ_helpers,
        "superseded_focus_leaks": superseded_focus_leaks,
        "missing_retired_entries": missing_retired_entries,
        "has_semantic_contract": (sc.get("semantic_presentation_contract") or {}).get("schema_version") == "semantic-presentation-contract/1",
    }


def _evaluate_one_compiled_case(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
    source_set: str,
    frame: Any,
    goal_specs: tuple[Any, ...],
    planner: Any,
    bd: Any,
    gf: Any,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    t0 = time.perf_counter()
    pr = planner.plan(frame=frame, goal_specs=goal_specs, budget=bd, policy_guide=gf())
    plan_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    if pr.status != "GOAL_VERIFIED" or pr.best_plan is None:
        return {
            "case_id": case_id,
            "family_bucket": family_bucket,
            "title": title,
            "source_set": source_set,
            "planner_status": str(pr.status),
            "failure_code": str(getattr(pr, "failure_code", "") or ""),
            "renderable": False,
            "plan_ms": plan_ms,
        }, None

    t_comp0 = time.perf_counter()
    raw_bundle = PA.compile_multiplan_scene3d_bundle(frame, pr.plans)
    safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
    compile_total_ms = round((time.perf_counter() - t_comp0) * 1000.0, 3)

    raw0 = raw_bundle["plans"][0]["scene3d"]
    pg0 = pr.best_plan.proof_graph

    vr = verify_full_proof_and_scene(pg0, frame.chart_metric, scene3d=raw0, strict_node_replay=True)
    cont_err = validate_construction_continuity(raw0)
    prov_rep = PA.validate_point_provenance_and_visibility(raw0)
    mp_rep = PA.validate_multiplan_switching(frame, pr.plans, compiled_scenes=[p["scene3d"] for p in raw_bundle["plans"]])
    target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
    aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(frame.problem_text,))
    val_rep = validate_student_presentation_output(raw0, frame, pg0)

    ctx = build_edit_context_from_plan_result(
        problem_id=case_id,
        problem_text=frame.problem_text,
        structural_family=family_bucket,
        frame=frame,
        goal_specs=goal_specs,
        plan_result=pr,
    )
    steps = list((raw0.get("formation") or {}).get("steps") or ())
    by_id = {o["id"]: o for o in (raw0.get("objects") or ()) if o.get("id")}
    editable_steps = [st["step_id"] for st in steps if inspect_step_editability(ctx, str(st["step_id"])).editable]
    folded_steps_editable = True
    for st in steps:
        info = inspect_step_editability(ctx, str(st["step_id"]))
        if info is None:
            folded_steps_editable = False
            break
        if st.get("readout_ids") and st.get("presentation_role") == "CONSTRUCTION":
            f_roles = {str(r) for r in (st.get("formation_roles") or ())}
            has_non_given_geom = (
                st.get("step_id") not in ("step_0", "pstep_0")
                and not (f_roles & INIT_FORMATION_ROLES)
                and any(
                    by_id[t].get("type") in EDITABLE_GEOM_TYPES and by_id[t].get("origin") != "given"
                    for t in (st.get("created_ids") or ())
                    if t in by_id
                )
            )
            if has_non_given_geom:
                if not info.editable:
                    folded_steps_editable = False
            else:
                if info.reason_code not in ("READOUT_STEP_NOT_EDITABLE", "INITIAL_STEP_NOT_EDITABLE"):
                    folded_steps_editable = False
    editability_ok = bool(editable_steps is not None and folded_steps_editable)

    eff_u, _ = resolve_effective_display_length_unit(frame)
    diag = raw0.get("diagnostics") or {}
    val_ms = float(val_rep.get("overhead_ms") or diag.get("validator_overhead_ms") or 0.0)
    pres_metrics = _audit_envelope_presentation_metrics(raw0)

    has_conclusion_word = any(
        "Kết luận mục tiêu" in str(st.get(k) or "") or st.get("pedagogical_category") == "conclusion"
        for st in steps
        for k in ("learner_text", "pedagogical_subtitle", "justification_text")
    )
    has_bisector = any(isinstance(o.get("bisector_witness"), dict) for o in raw0["objects"])
    has_dihedral_w = any(isinstance(o.get("dihedral_ray_witness"), dict) for o in raw0["objects"])

    hard_math_ok = bool(
        vr.passed
        and cont_err == []
        and prov_rep["valid"]
        and mp_rep["valid"]
        and aud["valid"]
        and not has_conclusion_word
    )
    sem_checks = val_rep.get("semantic_checks") or {}
    all_passed = bool(
        hard_math_ok
        and val_rep["valid"]
        and val_rep["check_count"] == 19
        and val_rep.get("semantic_check_count") == 7
        and all(sem_checks.values())
        and editability_ok
    )

    record = {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "source_set": source_set,
        "planner_status": str(pr.status),
        "renderable": True,
        "hard_math_and_safety_passed": hard_math_ok,
        "all_checks_passed": all_passed,
        "plans_count": len(pr.plans),
        "length_unit_effective": eff_u,
        "omitted_unnecessary_points": list(diag.get("omitted_unnecessary_points") or ()),
        "has_bisector_witness": has_bisector,
        "has_dihedral_ray_witness": has_dihedral_w,
        "has_conclusion_word_or_category": has_conclusion_word,
        "l4_passed": bool(vr.passed),
        "continuity_passed": cont_err == [],
        "provenance_passed": bool(prov_rep["valid"]),
        "multiplan_passed": bool(mp_rep["valid"]),
        "student_zero_leak": bool(aud["valid"]),
        "student_leakage_violations": list(aud.get("leakage_violations") or ()),
        "student_prohibited_keys_found": list(aud.get("prohibited_keys_found") or ()),
        "validator_valid": bool(val_rep["valid"]),
        "validator_check_count": int(val_rep["check_count"]),
        "validator_checks": val_rep["checks"],
        "validator_semantic_check_count": int(val_rep.get("semantic_check_count") or 0),
        "validator_semantic_checks": sem_checks,
        "validator_issues": list(val_rep["issues"]),
        "validator_overhead_ms": round(val_ms, 3),
        "folded_steps_editable": folded_steps_editable,
        "editability_ok": editability_ok,
        "plan_ms": plan_ms,
        "compile_total_ms": compile_total_ms,
        **pres_metrics,
    }

    safe_scene0 = copy.deepcopy(safe_bundle["plans"][0]["scene3d"])
    safe_steps0 = list((safe_scene0.get("formation") or {}).get("steps") or ())
    envelope = {
        "status": "SERVED",
        "domain": "geometry",
        "simulation_id": "generic.semantic_program",
        "title": title,
        "problem_statement": frame.problem_text,
        "answers": {},
        "explanation": "Lời giải dựng hình không gian từng bước trên hệ tọa độ chuẩn hóa.",
        "construction_sequence": {
            "schema_version": "construction-sequence/1",
            "steps": [
                {
                    "step_index": int(st.get("step_index") or 0),
                    "step_id": str(st.get("step_id") or f"step_{i}"),
                    "learner_text": str(st.get("learner_text") or ""),
                    "pedagogical_subtitle": st.get("pedagogical_subtitle"),
                    "justification_text": st.get("justification_text"),
                    "created_ids": list(st.get("created_ids") or ()),
                    "focus_ids": list(st.get("focus_ids") or ()),
                    "readout_ids": list(st.get("readout_ids") or ()),
                    "retired_ids": list(st.get("retired_ids") or ()),
                }
                for i, st in enumerate(safe_steps0)
            ],
            "view_steps": [
                {"view_index": i, "frame_lo": i, "frame_hi": i, "narration": str(st.get("learner_text") or "")}
                for i, st in enumerate(safe_steps0)
            ],
            "grouping_level": "step",
            "presentation_overflow": False,
            "execution_truncated": False,
        },
        "scene3d": safe_scene0,
        "alternative_plans": safe_bundle["plans"],
        "ucp_meta": {
            "case_id": case_id,
            "family_bucket": family_bucket,
            "is_reference_sample": False,
            "forbidden_target_tokens": sorted(set(str(v) for v in target_ans.values() if len(str(v)) >= 2)),
        },
        "spcsc_meta": {
            "case_id": case_id,
            "family_bucket": family_bucket,
            "source_set": source_set,
            "effective_length_unit": eff_u,
            "has_bisector_witness": has_bisector,
            "has_dihedral_ray_witness": has_dihedral_w,
        },
    }
    return record, envelope


def _run_metamorphic_suite(planner: Any, bd: Any, gf: Any) -> dict[str, Any]:
    g_rhom = (
        (Fraction(1), Fraction(-1, 2), Fraction(0)),
        (Fraction(-1, 2), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    )
    variants = []
    for tag, (a, b, c, d, s), scale, z_sign in (
        ("meta_base_ABCD_S", ("A", "B", "C", "D", "S"), 1, 1),
        ("meta_relabel_PQRT_K_scale2", ("P", "Q", "R", "T", "K"), 2, 1),
        ("meta_reflect_z_EFGH_M", ("E", "F", "G", "H", "M"), 1, -1),
    ):
        k = Fraction(scale)
        h = Fraction(5 * scale * z_sign)
        pts = {
            a: E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            b: E.Vec3(Fraction(4) * k, Fraction(0), Fraction(0)),
            c: E.Vec3(Fraction(4) * k, Fraction(4) * k, Fraction(0)),
            d: E.Vec3(Fraction(0), Fraction(4) * k, Fraction(0)),
            s: E.Vec3(Fraction(0), Fraction(0), h),
        }
        poly = S.Polyhedron(
            vertices=(pts[a], pts[b], pts[c], pts[d], pts[s]),
            faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
        )
        fr_m = InitialGeometryFrame(
            case_id=tag,
            problem_text=(
                f"Cho hình chóp {s}.{a}{b}{c}{d} có đáy {a}{b}{c}{d} là hình thoi cạnh {4 * scale}a, "
                f"góc {b}{a}{d} bằng 120°, {s}{a} vuông góc đáy, {s}{a} = {5 * scale}a. "
                f"Tính góc giữa hai mặt phẳng ({s}{a}{b}) và ({s}{d}{a})."
            ),
            length_unit="a",
            chart_metric=M.Metric(g_rhom),
            chart_metric_strs=(("1", "-1/2", "0"), ("-1/2", "1", "0"), ("0", "0", "1")),
            points=pts,
            lines={},
            segments={},
            planes={},
            polyhedron=poly,
            given_relations=(),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
        )
        gs_m = (GoalSpec(goal_kind="angle_plane_plane", operands={"plane1": (s, a, b), "plane2": (s, d, a)}),)
        rec_m, _ = _evaluate_one_compiled_case(
            case_id=tag,
            family_bucket="metamorphic_obtuse_dihedral",
            title=tag,
            source_set="metamorphic_suite",
            frame=fr_m,
            goal_specs=gs_m,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        variants.append(rec_m)

    # Also test cone circumsphere unit/scale invariance (10 -> cm vs a)
    for tag, unit_str, r_v, h_v in (
        ("meta_cone_unit_a", "a", 8, 15),
        ("meta_cone_unit_cm_scaled2", "cm", 16, 30),
    ):
        sp_c = {
            "case_id": tag,
            "family_bucket": "metamorphic_cone",
            "title": tag,
            "expected_outcome": "GOAL_VERIFIED",
            "spec_kind": "curved_frame_v1",
            "problem_text": f"Cho hình nón đỉnh K, tâm đáy M, bán kính đáy {r_v}{unit_str}, chiều cao KM = {h_v}{unit_str}. Mặt phẳng (γ) song song đáy qua trung điểm I của KM. Tính diện tích thiết diện cắt bởi (γ).",
            "curved_config": {
                "solid_kind": "cone",
                "center": "M",
                "apex": "K",
                "radius": r_v,
                "height": h_v,
                "length_unit": unit_str,
                "cut_plane": {"plane_id": "pl_gamma", "z_ratio": [1, 2], "symbol": "γ"},
                "goals": [{"goal_kind": "curved_solid_section_area", "target": "csec_1"}],
            },
        }
        try:
            cid_c, fr_c, gs_c, _ = H.materialize_case(sp_c)
            rec_c, _ = _evaluate_one_compiled_case(
                case_id=cid_c,
                family_bucket="metamorphic_cone",
                title=tag,
                source_set="metamorphic_suite",
                frame=fr_c,
                goal_specs=gs_c,
                planner=planner,
                bd=bd,
                gf=gf,
            )
            variants.append(rec_c)
        except Exception as exc:
            variants.append({"case_id": tag, "renderable": False, "all_checks_passed": False, "error": str(exc)[:200]})

    return {
        "total_variants": len(variants),
        "passed_variants": sum(1 for v in variants if v.get("all_checks_passed")),
        "all_passed": all(v.get("all_checks_passed") for v in variants),
        "variants": variants,
    }


def _run_mutation_and_fp_suite(
    clean_pairs: list[tuple[str, dict[str, Any], Any, Any, dict[str, Any]]],
    planner: Any,
    bd: Any,
    gf: Any,
) -> dict[str, Any]:
    fp_count = 0
    for cid, sc, fr, pg, safe_bundle in clean_pairs:
        rep = validate_student_presentation_output(sc, fr, pg)
        if not (rep["valid"] and rep["check_count"] == 19 and all((rep.get("semantic_checks") or {}).values())):
            fp_count += 1
    clean_total = len(clean_pairs)

    by_cid = {cid: (sc, fr, pg, sb) for cid, sc, fr, pg, sb in clean_pairs}
    sc08, fr08, pg08, _ = by_cid["CPPFV_IH_08_PYR_RATIO_SEC"]
    sc10, fr10, pg10, _ = by_cid["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]
    sc16, fr16, pg16, sb16 = by_cid["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]
    sc17, fr17, pg17, _ = by_cid["CPPFV_IH_17_CONE_SIMILAR_MG"]

    # Build 11 independent mutation classes covering presentation validator G1-G7 AND answer-leak Workstream H
    pres_mutations: list[tuple[str, dict[str, Any], Any, Any]] = []

    m1 = copy.deepcopy(sc08)
    for o in m1["objects"]:
        if o["id"] == "pl_sec":
            o["display_label"] = "(P)"
            o["notation"] = "(P)"
    pres_mutations.append(("G3_renamed_source_plane_beta_to_P", m1, fr08, pg08))

    m2 = copy.deepcopy(sc10)
    for st in m2["formation"]["steps"]:
        if "csec_1" in (st.get("created_ids") or ()):
            st["learner_text"] = "Mặt phẳng (Q) cắt hình nón theo đường tròn thiết diện qua H, E, F."
    pres_mutations.append(("G2_circle_center_listed_on_rim", m2, fr10, pg10))

    m3 = copy.deepcopy(sc10)
    for o in m3["objects"]:
        if o["id"] == "H":
            o["geometric_role"] = "circle_boundary_point"
    pres_mutations.append(("G2_center_mislabeled_boundary_role", m3, fr10, pg10))

    m4 = copy.deepcopy(sc16)
    m4["formation"]["steps"][-1]["pedagogical_subtitle"] = "Xét góc nhị diện trong (BAC); góc nhọn kề bù 180° − ∠BAD."
    pres_mutations.append(("G4_fabricated_plane_alias_BAC", m4, fr16, pg16))

    m5 = copy.deepcopy(sc16)
    for st in m5["formation"]["steps"]:
        st.pop("pedagogical_subtitle", None)
        st.pop("justification_text", None)
    pres_mutations.append(("G4_obtuse_angle_missing_supplement", m5, fr16, pg16))

    m6 = copy.deepcopy(sc17)
    m6["formation"]["steps"][1]["pedagogical_subtitle"] = "Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."
    pres_mutations.append(("G5_continuity_filler_subtitle", m6, fr17, pg17))

    m7 = copy.deepcopy(sc17)
    for st in m7["formation"]["steps"]:
        st["retired_ids"] = []
    pres_mutations.append(("G6_wiped_retired_ids", m7, fr17, pg17))

    m8 = copy.deepcopy(sc16)
    m8["formation"]["steps"][-1]["highlighted_ids"].append("solid_main")
    pres_mutations.append(("G7_whole_solid_over_highlight", m8, fr16, pg16))

    m9 = copy.deepcopy(sc08)
    m9.pop("semantic_presentation_contract", None)
    pres_mutations.append(("G1_missing_semantic_contract", m9, fr08, pg08))

    m10 = copy.deepcopy(sc16)
    for st in m10["formation"]["steps"]:
        st.pop("angle_witness_meta", None)
    for o in m10["objects"]:
        if o.get("producer") == "dihedral_linear_angle_witness":
            o["producer"] = "legacy"
        if isinstance(o.get("perpendicular_witness"), dict) and o["perpendicular_witness"].get("relation") == "line_perp_line":
            o.pop("perpendicular_witness", None)
    pres_mutations.append(("G4_missing_two_ray_angle_witness", m10, fr16, pg16))

    m_results = []
    for m_name, msc, mfr, mpg in pres_mutations:
        res = validate_student_presentation_output(msc, mfr, mpg)
        detected = res["valid"] is False and res["check_count"] == 19
        m_results.append({"mutation": m_name, "detected": detected, "issues": res["issues"]})

    # Answer-leak Workstream H mutations (STEP[0]/INIT spoofing + origin="given" spoofing + cross-subject collision)
    leak_mut_cases = []
    b_init = copy.deepcopy(sb16)
    b_init["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Dựng đáy ABCD (với khoảng cách SH = 4a)."
    r_li = PA.validate_projected_student_bundle(b_init, target_answers=("4a",), given_texts=(fr16.problem_text,))
    leak_mut_cases.append({"mutation": "H_cross_subject_spoof_in_INIT_step0", "detected": not r_li["valid"]})

    b_giv = copy.deepcopy(sb16)
    b_giv["plans"][0]["scene3d"]["objects"].append({
        "id": "spoof_q", "type": "quantity", "origin": "given", "label": "khoảng cách d", "value": "4a", "render": "readout"
    })
    r_lg = PA.validate_projected_student_bundle(b_giv, target_answers=("4a",), given_texts=(fr16.problem_text,))
    leak_mut_cases.append({"mutation": "H_spoofed_origin_given_quantity", "detected": not r_lg["valid"]})

    all_muts = [*m_results, *leak_mut_cases]
    return {
        "mutation_classes_total": len(all_muts),
        "mutation_classes_detected": sum(1 for x in all_muts if x["detected"]),
        "detection_rate": round(sum(1 for x in all_muts if x["detected"]) / len(all_muts), 4),
        "clean_valid_pool_size": clean_total,
        "false_positive_count": fp_count,
        "false_positive_rate": round(fp_count / max(1, clean_total), 6),
        "mutations": all_muts,
    }


def main() -> int:
    dirs = _make_spcsc_dirs()
    env_dir = SPCSC_WORK_ROOT / "envelopes"
    env_dir.mkdir(parents=True, exist_ok=True)

    # 1. LOCK CANDIDATE SOURCE IDENTITY FIRST (before running 1-shot eval on locked 16-case qualification set!)
    lock_receipt = _lock_tested_source_identity(dirs)

    planner = H.DynamicConstructionPlanner(mode="v2")
    gf = H.guide_factory(H.REL98_PROFILE)
    bd = H.SearchBudget(**H.BUDGET_COMMON, **P.SEARCH_ENGINES[H.CPSEQ_ENGINE])

    # 2. Pool A: 22 Official Frontend Samples
    samples = CR.build_22_sample_envelopes()
    sample_records: list[dict[str, Any]] = []
    for s in samples:
        cid = str(s["ucp_meta"]["case_id"])
        sc = s["scene3d"]
        steps = list((sc.get("formation") or {}).get("steps") or ())
        cont_err = validate_construction_continuity(sc)
        prov = PA.validate_point_provenance_and_visibility(sc)
        samp_val = validate_official_sample_scene_presentation(sc)
        rub = UR.score_scene_ucp_quality(
            case_id=cid,
            problem_text=s["problem_statement"],
            frame=None,
            scene3d=sc,
            student_zero_leak=True,
            multiplan_valid=True,
            editability_ok=True,
        )
        sample_records.append({
            "case_id": cid,
            "title": s["title"],
            "step_count": len(steps),
            "object_count": len(sc.get("objects") or ()),
            "continuity_passed": cont_err == [],
            "provenance_passed": bool(prov["valid"]),
            "official_sample_validator_passed": bool(samp_val["valid"]),
            "official_sample_issues": list(samp_val["issues"]),
            "rubric_score": int(rub["total_score"]),
            "rubric_max": int(rub["max_score"]),
        })
    (env_dir / "official_22_samples.json").write_text(
        json.dumps({"cases": samples}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 3. Pool B: 33 Renderable Regression + Generalization Cases
    reg_specs = [
        *[{**sp, "source_set": "ucpfsq_22"} for sp in CR.build_22_acceptance_cases()],
        *[
            {
                "case_id": sp["case_id"],
                "family_bucket": sp["family_bucket"],
                "label": sp["label"],
                "kind": "workload",
                "item": {"frame": sp["frame"], "goal_specs": sp["goal_specs"]},
                "problem_text": sp["frame"].problem_text,
                "source_set": "crpf_generalization_12",
            }
            for sp in CR.build_12_generalization_cases()
        ],
    ]
    reg_records: list[dict[str, Any]] = []
    reg_envelopes: list[dict[str, Any]] = []
    for sp in reg_specs:
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
                reg_records.append({
                    "case_id": cid,
                    "source_set": sp["source_set"],
                    "renderable": False,
                    "bridge_code": str(br.source_gate_code),
                    "expected_boundary": True,
                })
                continue
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp.get("family_bucket") or "geometry"),
            title=str(sp.get("label") or cid),
            source_set=str(sp["source_set"]),
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        reg_records.append(rec)
        if env is not None:
            reg_envelopes.append(env)
    (env_dir / "regression_33_envelopes.json").write_text(
        json.dumps({"cases": reg_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 4. Pool C1: Demoted Old GCRPQ Blind (14/2 — DEMOTED_TO_DIAGNOSTIC_REGRESSION)
    old_blind_pkg = json.loads((H.GCRPQ_DIR / "preregistered" / "independent_qualification_set.json").read_text(encoding="utf-8"))
    diag_blind_records: list[dict[str, Any]] = []
    for sp in old_blind_pkg["cases"]:
        cid, fr, gs, _ = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        rec, _ = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            title=str(sp["title"]),
            source_set="DEMOTED_GCRPQ_BLIND_DIAGNOSTIC",
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["expected_outcome"] = exp
        rec["diagnostic_passed"] = (
            bool(rec.get("renderable") and rec.get("all_checks_passed"))
            if exp == "GOAL_VERIFIED"
            else bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        )
        diag_blind_records.append(rec)

    # 5. Pool C2: Demoted Old CPPFV 20-Case Holdout (17/3 — DEMOTED_TO_DIAGNOSTIC_REGRESSION; explicitly verify IH_08, IH_09, IH_10, IH_16, IH_17)
    old_ih_pkg = json.loads((H.RUN_DIR / "preregistered" / "internal_holdout_set.json").read_text(encoding="utf-8"))
    diag_ih_records: list[dict[str, Any]] = []
    diag_ih_envelopes: list[dict[str, Any]] = []
    clean_mutation_pairs: list[tuple[str, dict[str, Any], Any, Any, dict[str, Any]]] = []
    for sp in old_ih_pkg["cases"]:
        cid, fr, gs, info = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if exp != "GOAL_VERIFIED" and (fr is None or fr_err is not None or not info["bridge_accepted"]):
            diag_ih_records.append({
                "case_id": cid,
                "family_bucket": str(sp["family_bucket"]),
                "title": str(sp["title"]),
                "source_set": "DEMOTED_CPPFV_HOLDOUT_DIAGNOSTIC",
                "expected_outcome": exp,
                "renderable": False,
                "planner_status": "NOT_RUN_FAIL_CLOSED_FRAME",
                "failure_code": str(fr_err or info["bridge_code"]),
                "diagnostic_passed": True,
            })
            continue
        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            title=str(sp["title"]),
            source_set="DEMOTED_CPPFV_HOLDOUT_DIAGNOSTIC",
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["expected_outcome"] = exp
        rec["diagnostic_passed"] = (
            bool(rec.get("renderable") and rec.get("all_checks_passed"))
            if exp == "GOAL_VERIFIED"
            else bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        )
        diag_ih_records.append(rec)
        if env is not None:
            diag_ih_envelopes.append(env)
            if cid in (
                "CPPFV_IH_08_PYR_RATIO_SEC",
                "CPPFV_IH_09_SKEW_MULTIPLAN",
                "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
                "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
                "CPPFV_IH_17_CONE_SIMILAR_MG",
            ):
                pr_tmp = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
                bun_tmp = PA.compile_multiplan_scene3d_bundle(fr, pr_tmp.plans)
                sb_tmp = PA.project_student_facing_construction_bundle(bun_tmp)
                clean_mutation_pairs.append((cid, bun_tmp["plans"][0]["scene3d"], fr, pr_tmp.best_plan.proof_graph, sb_tmp))
    (env_dir / "demoted_cppfv_holdout_envelopes.json").write_text(
        json.dumps({"cases": diag_ih_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 6. Pool D & E: Metamorphic Suite + >= 10 Mutation Classes & Empirical False-Positive Rate
    meta_summary = _run_metamorphic_suite(planner, bd, gf)
    mutation_summary = _run_mutation_and_fp_suite(clean_mutation_pairs, planner, bd, gf)

    # 7. Pool F: 1-SHOT Evaluation of Locked 16-Case SPCSC Internal Qualification Set (ZERO tuning after!)
    iq_pkg = json.loads((dirs["preregistered"] / "spcsc_internal_qualification_set.json").read_text(encoding="utf-8"))
    iq_records: list[dict[str, Any]] = []
    iq_envelopes: list[dict[str, Any]] = []
    for sp in iq_pkg["cases"]:
        cid, fr, gs, info = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if exp != "GOAL_VERIFIED" and (fr is None or fr_err is not None or not info["bridge_accepted"]):
            iq_records.append({
                "case_id": cid,
                "family_bucket": str(sp["family_bucket"]),
                "title": str(sp["title"]),
                "source_set": "SPCSC_INTERNAL_QUALIFICATION_1SHOT",
                "expected_outcome": exp,
                "spec_kind": sp["spec_kind"],
                "renderable": False,
                "planner_status": "NOT_RUN_FAIL_CLOSED_FRAME",
                "failure_code": str(fr_err or info["bridge_code"]),
                "qualification_case_passed": True,
            })
            continue
        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            title=str(sp["title"]),
            source_set="SPCSC_INTERNAL_QUALIFICATION_1SHOT",
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["spec_kind"] = sp["spec_kind"]
        rec["expected_outcome"] = exp
        if exp == "GOAL_VERIFIED":
            rec["qualification_case_passed"] = bool(rec.get("renderable") and rec.get("all_checks_passed"))
        else:
            rec["qualification_case_passed"] = bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        iq_records.append(rec)
        if env is not None:
            iq_envelopes.append(env)
    (env_dir / "spcsc_qualification_16_envelopes.json").write_text(
        json.dumps({"cases": iq_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    render_reg = [r for r in reg_records if r.get("renderable")]
    dbl_pos = [r for r in diag_blind_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    dih_pos = [r for r in diag_ih_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    iq_pos = [r for r in iq_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    iq_neg = [r for r in iq_records if r["expected_outcome"] != "GOAL_VERIFIED"]

    overhead_vals = [
        float(r["validator_overhead_ms"])
        for r in [*render_reg, *dbl_pos, *dih_pos, *(r for r in iq_pos if r.get("renderable"))]
    ]
    overhead_sorted = sorted(overhead_vals) if overhead_vals else [0.0]
    p95_idx = min(len(overhead_sorted) - 1, max(0, int(0.95 * (len(overhead_sorted) - 1))))

    overhead_summary = {
        "sample_size": len(overhead_vals),
        "median_ms": round(statistics.median(overhead_vals), 3) if overhead_vals else 0.0,
        "p95_ms": round(overhead_sorted[p95_idx], 3),
        "max_ms": round(max(overhead_vals), 3) if overhead_vals else 0.0,
        "cppfv_baseline_19_check_ms": CPPFV_OVERHEAD_BASELINE,
    }

    qual_verdict = (
        "INTERNAL_QUALIFICATION_PASSED"
        if (all(r.get("qualification_case_passed") for r in iq_records) and meta_summary["all_passed"] and mutation_summary["mutation_classes_detected"] >= 10)
        else "INTERNAL_QUALIFICATION_NOT_PASSED"
    )

    contract_report = {
        "schema_version": "spcsc-semantic-presentation-contract-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign": "semantic-presentation-contract-and-ss2-closure",
        "tested_source_identity": lock_receipt,
        "contract_schema_version": "semantic-presentation-contract/1",
        "demoted_cppfv_holdout_key_cases": {
            r["case_id"]: {
                "renderable": r.get("renderable"),
                "validator_valid": r.get("validator_valid"),
                "validator_check_count": r.get("validator_check_count"),
                "validator_semantic_checks": r.get("validator_semantic_checks"),
                "student_zero_leak": r.get("student_zero_leak"),
                "missing_retired_entries": r.get("missing_retired_entries"),
                "diagnostic_passed": r.get("diagnostic_passed"),
            }
            for r in diag_ih_records
            if r["case_id"] in (
                "CPPFV_IH_08_PYR_RATIO_SEC",
                "CPPFV_IH_09_SKEW_MULTIPLAN",
                "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
                "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
                "CPPFV_IH_17_CONE_SIMILAR_MG",
            )
        },
        "qualification_16_contract_summary": {
            "positive_total": len(iq_pos),
            "positive_all_passed": sum(1 for r in iq_pos if r.get("qualification_case_passed")),
            "negative_total": len(iq_neg),
            "negative_fail_closed_passed": sum(1 for r in iq_neg if r.get("qualification_case_passed")),
            "semantic_contract_present_count": sum(1 for r in iq_pos if r.get("has_semantic_contract")),
            "missing_retired_entries_sum": sum(int(r.get("missing_retired_entries") or 0) for r in iq_pos),
            "student_zero_leak_count": sum(1 for r in iq_pos if r.get("student_zero_leak")),
        },
    }
    H.write_json_clean(dirs["run"] / "SEMANTIC_PRESENTATION_CONTRACT_REPORT.json", contract_report)

    gen_qual = {
        "schema_version": "spcsc-generalization-and-validator-qualification/1",
        "generated_at_utc": contract_report["generated_at_utc"],
        "campaign": "semantic-presentation-contract-and-ss2-closure",
        "tested_source_identity": lock_receipt,
        "pools": {
            "official_samples_22": {
                "count": len(sample_records),
                "passed": sum(1 for r in sample_records if r["official_sample_validator_passed"]),
                "cases": sample_records,
            },
            "regression_33": {
                "total_specs": len(reg_records),
                "renderable_count": len(render_reg),
                "passed_count": sum(1 for r in render_reg if r["all_checks_passed"]),
                "all_renderable_passed": all(r["all_checks_passed"] for r in render_reg),
                "cases": reg_records,
            },
            "demoted_gcrpq_blind_16": {
                "role": "DEMOTED_TO_DIAGNOSTIC_REGRESSION",
                "positive_total": len(dbl_pos),
                "positive_passed": sum(1 for r in dbl_pos if r.get("diagnostic_passed")),
                "negative_total": len(diag_blind_records) - len(dbl_pos),
                "negative_passed": sum(1 for r in diag_blind_records if r["expected_outcome"] != "GOAL_VERIFIED" and r.get("diagnostic_passed")),
                "cases": diag_blind_records,
            },
            "demoted_cppfv_holdout_20": {
                "role": "DEMOTED_TO_DIAGNOSTIC_REGRESSION",
                "positive_total": len(dih_pos),
                "positive_passed": sum(1 for r in dih_pos if r.get("diagnostic_passed")),
                "negative_total": len(diag_ih_records) - len(dih_pos),
                "negative_passed": sum(1 for r in diag_ih_records if r["expected_outcome"] != "GOAL_VERIFIED" and r.get("diagnostic_passed")),
                "cases": diag_ih_records,
            },
            "spcsc_internal_qualification_16": {
                "evaluation_scope": "INTERNAL_QUALIFICATION_1SHOT",
                "not_claimed_as_external_validation": True,
                "qualification_sha256": SPCSC_QUAL_SHA256,
                "positive_total": len(iq_pos),
                "positive_passed": sum(1 for r in iq_pos if r.get("qualification_case_passed")),
                "negative_total": len(iq_neg),
                "negative_passed": sum(1 for r in iq_neg if r.get("qualification_case_passed")),
                "verdict": qual_verdict,
                "cases": iq_records,
            },
        },
        "metamorphic_invariance_suite": meta_summary,
        "mutation_and_false_positive_suite": mutation_summary,
        "validator_19_plus_7_overhead_ms": overhead_summary,
        "honest_boundaries": {
            "stop_state": "SESSION2_SEMANTIC_PRESENTATION_CONTRACT_AND_CLOSURE_REVIEW",
            "production_deployment_verified": False,
            "independent_h1_validation": "NOT_MEASURED",
            "continual_learning_effectiveness": "NOT_ESTABLISHED",
        },
    }
    H.write_json_clean(dirs["run"] / "GENERALIZATION_AND_VALIDATOR_QUALIFICATION.json", gen_qual)

    print(
        "SPCSC_EVAL_DONE",
        json.dumps(
            {
                "samples_22": f"{gen_qual['pools']['official_samples_22']['passed']}/22",
                "reg_33": f"{gen_qual['pools']['regression_33']['passed_count']}/{gen_qual['pools']['regression_33']['renderable_count']}",
                "demoted_gcrpq": f"{gen_qual['pools']['demoted_gcrpq_blind_16']['positive_passed']}+{gen_qual['pools']['demoted_gcrpq_blind_16']['negative_passed']}/16",
                "demoted_cppfv": f"{gen_qual['pools']['demoted_cppfv_holdout_20']['positive_passed']}+{gen_qual['pools']['demoted_cppfv_holdout_20']['negative_passed']}/20",
                "metamorphic": f"{meta_summary['passed_variants']}/{meta_summary['total_variants']}",
                "mutations": f"{mutation_summary['mutation_classes_detected']}/{mutation_summary['mutation_classes_total']} (FP={mutation_summary['false_positive_count']})",
                "iq_pos": f"{len([r for r in iq_pos if r.get('qualification_case_passed')])}/{len(iq_pos)}",
                "iq_neg": f"{len([r for r in iq_neg if r.get('qualification_case_passed')])}/{len(iq_neg)}",
                "verdict": qual_verdict,
                "overhead_median_ms": overhead_summary["median_ms"],
            },
            ensure_ascii=False,
        ),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
