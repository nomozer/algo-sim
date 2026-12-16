# -*- coding: utf-8 -*-
"""Stage-B Source Identity Lock & Stage-C 1-Shot Qualification Runner for Campaign GACLQ (§15).

Two explicit CLI modes (NEVER run Stage C before Stage B is locked):
  --lock-stage-b : Validates `preregistered/gaclq_locked_evaluation_set.json` via `gaclq_spec_validator`
                   (ZERO `planner.plan()` or presentation calls!) and writes
                   `preregistered/tested_source_identity.json` locking candidate git diff, file hashes,
                   `frontend/dist/index.html`, frozen `Rel98`/weights/operator contract, runtime defaults,
                   and `gaclq_locked_evaluation_set_sha256`.
  --run-stage-c  : Verifies `tested_source_identity.json` exists with zero source/set drift, executes
                   the 1-shot evaluation on `gaclq_locked_evaluation_set.json` (18 cases across 18
                   independent `family_cluster_id`s: 15 positive + 2 fail-closed negative + 1 explicit
                   `UNSUPPORTED_OPERATOR` boundary) alongside all regression/diagnostic/metamorphic/mutation
                   pools, writes `GENERALIZATION_AND_QUALITY_QUALIFICATION.json` (zero host paths), and
                   emits `/api/analyze`-wire-ready envelopes into `<GACLQ_WORK>/envelopes/`.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "generalization-assurance-and-continual-learning-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
SPCSC_DIR = _FIXTURES_RUNS_DIR / "semantic-presentation-contract-and-ss2-closure"
SPCSC_TOOLS = _RUNS_DIR / "semantic-presentation-contract-and-ss2-closure" / "tools"
CPPFV_TOOLS = _RUNS_DIR / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = _RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = _RUNS_DIR / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = _RUNS_DIR / "unified-construction-presentation-final-ss2-qualification" / "tools"

for _p in (str(TOOLS_DIR), str(SPCSC_TOOLS), str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as H  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import gaclq_spec_validator as V  # noqa: E402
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
from app.simulation.construction.operators import (  # noqa: E402
    ALL_GOAL_KINDS,
    RESEARCH_V3_GOAL_KINDS,
    SUPPORTED_GOAL_KINDS,
)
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
from app.simulation.geometry_functions.construction_continuity import (  # noqa: E402
    validate_construction_continuity,
)

GACLQ_BASELINE_COMMIT = "09720a2307698be5920e7f4e20ec5306bee3693e"
GACLQ_LOCKED_SET_EXPECTED_SHA256 = "10f860e26504c639d057fa43dc6650c20899c012b4bbe9e1575aa17054c3b712"

CPPFV_OVERHEAD_BASELINE = {"sample_size": 64, "median": 1.066, "p95": 2.103, "max": 7.149}
SPCSC_OVERHEAD_BASELINE = {"sample_size": 77, "median": 1.351, "p95": 2.441, "max": 3.836}

EDITABLE_GEOM_TYPES = frozenset({"point3", "segment3", "line3", "plane3", "section", "sphere3", "circle3"})
INIT_FORMATION_ROLES = frozenset({
    "CONSTRUCT_BASE",
    "CONSTRUCT_HEIGHT",
    "CONSTRUCT_LATERAL_BOUNDARY",
    "CONSTRUCT_TRANSLATED_FACE",
    "CLOSE_SOLID",
})


def _make_gaclq_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "visual": RUN_DIR / "visual",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _discover_modified_and_new_files() -> list[str]:
    """Discover all modified & untracked source/test files in WT-01 relative to GACLQ_BASELINE_COMMIT + dist/index.html."""
    tracked_out = H.run_git(H.REPO_ROOT, "diff", "--name-only", GACLQ_BASELINE_COMMIT, "--", "backend", "frontend")
    untracked_out = H.run_git(
        H.REPO_ROOT, "ls-files", "--others", "--exclude-standard", "--", "backend", "frontend"
    )
    rels: set[str] = {"frontend/dist/index.html"}
    for raw_line in [*tracked_out.splitlines(), *untracked_out.splitlines()]:
        rel = raw_line.strip().replace("\\", "/")
        if not rel:
            continue
        if any(skip in rel for skip in ("__pycache__/", ".pytest_cache/", "node_modules/", ".pyc")):
            continue
        if (H.REPO_ROOT / rel).is_file():
            rels.add(rel)
    return sorted(rels)


def _compute_app_src_diff_sha256() -> str:
    """Compute SHA-256 of product diff against GACLQ_BASELINE_COMMIT across backend/app and frontend/src (excl. tests)."""
    diff_txt = H.run_git(
        H.REPO_ROOT,
        "diff",
        GACLQ_BASELINE_COMMIT,
        "--",
        "backend/app",
        "frontend/src",
        ":(exclude)*test*",
    )
    return hashlib.sha256(diff_txt.encode("utf-8")).hexdigest()


def _is_non_test_product_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    if norm == "frontend/dist/index.html":
        return True
    if not (norm.startswith("backend/app/") or norm.startswith("frontend/src/")):
        return False
    low = norm.lower()
    return "test" not in Path(low).name and "/tests/" not in low and "/__tests__/" not in low


def lock_stage_b() -> dict[str, Any]:
    """Stage B: Pre-validate locked Stage-C set (ZERO planner execution!) and lock candidate source identity."""
    dirs = _make_gaclq_dirs()
    set_path = dirs["preregistered"] / "gaclq_locked_evaluation_set.json"
    proto_path = dirs["preregistered"] / "gaclq_evaluation_protocol.json"
    assert set_path.is_file(), "Missing preregistered/gaclq_locked_evaluation_set.json"
    assert proto_path.is_file(), "Missing preregistered/gaclq_evaluation_protocol.json"

    set_sha = H.sha256_file(set_path)
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    assert set_sha == GACLQ_LOCKED_SET_EXPECTED_SHA256, f"Locked set SHA drifted! got={set_sha}"
    assert proto.get("locked_evaluation_set_sha256") == set_sha, "Protocol SHA mismatch with locked evaluation set!"

    locked_pkg = json.loads(set_path.read_text(encoding="utf-8"))
    cases = locked_pkg.get("cases") or []
    # Pre-flight validation ONLY (ZERO planner.plan() or presentation compilation!)
    val_summary = V.validate_spec_batch(cases, allow_declared_unsupported_boundary=True)
    assert val_summary["all_valid"] is True, f"Locked set failed pre-flight validation: {val_summary}"

    dist_index = H.FRONTEND_DIST_DIR / "index.html"
    assert dist_index.is_file(), "Missing fresh WT-01 frontend/dist/index.html"

    discovered_paths = _discover_modified_and_new_files()
    file_hashes = {rel: H.sha256_file(H.REPO_ROOT / rel) for rel in discovered_paths}
    diff_sha = _compute_app_src_diff_sha256()
    head_sha = H.run_git(H.REPO_ROOT, "rev-parse", "HEAD").strip()

    rel98_p = H.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_p.read_bytes()
    rel98_sha = hashlib.sha256(rel98_bytes).hexdigest()
    weights_sha = str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256") or "")
    op_hash = P.operator_contract_hash_v2()

    receipt = {
        "schema_version": "gaclq-tested-source-identity/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign_id": "generalization-assurance-and-continual-learning-qualification",
        "base_commit": GACLQ_BASELINE_COMMIT,
        "head_commit_at_lock": head_sha,
        "git_diff_app_src_sha256": diff_sha,
        "gaclq_locked_evaluation_set_sha256": set_sha,
        "gaclq_evaluation_protocol_sha256": H.sha256_file(proto_path),
        "rel98_artifact_sha256": rel98_sha,
        "rel98_weights_sha256": weights_sha,
        "operator_contract_hash_v2": op_hash,
        "rel98_and_contract_match": (
            rel98_sha == H.REL98_SHA256
            and weights_sha == H.REL98_WEIGHTS_SHA256
            and op_hash == H.OPERATOR_CONTRACT_HASH_V2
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
        "capability_scope_summary": {
            "supported_goal_kinds_v2_count": len(SUPPORTED_GOAL_KINDS),
            "research_v3_goal_kinds_count": len(RESEARCH_V3_GOAL_KINDS),
            "all_goal_kinds_count": len(ALL_GOAL_KINDS),
            "angle_plane_plane_0_to_90_deg": "SUPPORTED (with exact 180° - obtuse supplement witness & certified non-obtuse [pa, XY, pb] lowering)",
            "dihedral_angle_general_oriented_0_to_180_deg": "OUT_OF_SCOPE_FAIL_CLOSED_UNSUPPORTED_OPERATOR (never coerced 120° -> 60°)",
        },
        "training_candidate_status": {
            "precondition_gate_verdict": "INSUFFICIENT_ELIGIBLE_FEEDBACK",
            "new_candidate_trained": False,
            "active_model2": "CPSEQ + Rel98 (frozen)",
            "continual_learning_effectiveness": "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED",
        },
        "preflight_locked_set_validation": {
            "validator_schema_version": V.VALIDATOR_SCHEMA_VERSION,
            "total_specs": val_summary["total_specs"],
            "valid_for_declared_outcome": val_summary["valid_specs"],
            "all_valid": val_summary["all_valid"],
            "planner_invoked_before_lock": False,
            "presentation_compiled_before_lock": False,
        },
        "modified_file_sha256": file_hashes,
        "locked_before_stage_c_execution": True,
    }
    assert receipt["rel98_and_contract_match"] is True, "Frozen Rel98/weights/operator contract drifted!"
    assert receipt["runtime_defaults"]["cache_version"] == "166", "CACHE_VERSION drifted from 166!"
    assert receipt["runtime_defaults"]["axo_vacl_mode"] == "off", "AXO_VACL_MODE drifted from off!"
    assert receipt["runtime_defaults"]["student_training_allowed"] is False, "STUDENT_TRAINING_ALLOWED must be False!"

    lock_path = dirs["preregistered"] / "tested_source_identity.json"
    if lock_path.is_file():
        existing = _verify_stage_b_lock_no_drift(dirs)
        print("GACLQ_STAGE_B_ALREADY_LOCKED_VERIFIED", json.dumps({"diff_sha256": existing["git_diff_app_src_sha256"], "set_sha256": set_sha}))
        return existing

    V.write_json_clean(lock_path, receipt)
    print(
        "GACLQ_STAGE_B_LOCKED_OK",
        json.dumps(
            {
                "base_commit": GACLQ_BASELINE_COMMIT,
                "git_diff_app_src_sha256": diff_sha,
                "locked_set_sha256": set_sha,
                "modified_files_locked": len(file_hashes),
            },
            ensure_ascii=False,
        ),
    )
    return receipt


def _verify_stage_b_lock_no_drift(dirs: dict[str, Path]) -> dict[str, Any]:
    lock_path = dirs["preregistered"] / "tested_source_identity.json"
    assert lock_path.is_file(), "Stage-B lock missing! Run --lock-stage-b before --run-stage-c."
    existing = json.loads(lock_path.read_text(encoding="utf-8"))

    set_path = dirs["preregistered"] / "gaclq_locked_evaluation_set.json"
    set_sha = H.sha256_file(set_path)
    assert set_sha == GACLQ_LOCKED_SET_EXPECTED_SHA256, f"Locked set drifted! got={set_sha}"
    assert existing.get("gaclq_locked_evaluation_set_sha256") == set_sha, "Locked set SHA mismatch with receipt!"

    diff_sha = _compute_app_src_diff_sha256()
    assert existing.get("git_diff_app_src_sha256") == diff_sha, (
        f"Product source git_diff_app_src_sha256 drifted after Stage-B lock! "
        f"locked={existing.get('git_diff_app_src_sha256')} current={diff_sha}"
    )

    rel98_p = H.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_p.read_bytes()
    rel98_sha = hashlib.sha256(rel98_bytes).hexdigest()
    weights_sha = str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256") or "")
    assert existing.get("rel98_artifact_sha256") == rel98_sha == H.REL98_SHA256, "Rel98 SHA drifted!"
    assert existing.get("rel98_weights_sha256") == weights_sha == H.REL98_WEIGHTS_SHA256, "Rel98 weights SHA drifted!"
    assert existing.get("operator_contract_hash_v2") == P.operator_contract_hash_v2() == H.OPERATOR_CONTRACT_HASH_V2, (
        "Operator contract hash drifted!"
    )

    locked_files: dict[str, str] = existing.get("modified_file_sha256") or {}
    for rel, exp_hv in locked_files.items():
        if _is_non_test_product_path(rel):
            fp = H.REPO_ROOT / rel
            assert fp.is_file(), f"Locked product file missing: {rel}"
            cur_hv = H.sha256_file(fp)
            assert cur_hv == exp_hv, f"Locked product file drifted after Stage-B lock: {rel}"

    for cur_rel in _discover_modified_and_new_files():
        if _is_non_test_product_path(cur_rel):
            assert cur_rel in locked_files, f"Unregistered product file modified after Stage-B lock: {cur_rel}"
    return existing


def _audit_envelope_presentation_metrics(sc: dict[str, Any]) -> dict[str, Any]:
    steps = list((sc.get("formation") or {}).get("steps") or ())
    objs = list(sc.get("objects") or ())
    active_dih_helpers = sum(
        1
        for o in objs
        if o.get("id") in ("pl_dihedral", "ray_p1", "ray_p2")
        and o.get("visual_role") != "superseded_math_helper"
        and (
            (o.get("visibility_lifecycle") or {}).get("hide_after_step") is None
            or (o.get("visibility_lifecycle") or {}).get("hide_after_step", 0) >= 0
        )
    )
    unretired_circ_helpers = 0
    sph_step = next(
        (int(st.get("step_index") or 0) for st in steps if any(c == "sph_main" for c in (st.get("created_ids") or ()))),
        None,
    )
    if sph_step is not None:
        for o in objs:
            op = str((o.get("source") or {}).get("producing_operation_id") or "")
            if o.get("type") in ("plane3", "line3") and op in (
                "op.line_perp_plane_through_point",
                "op.plane_through_point_perp_line",
            ):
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
        "has_semantic_contract": (sc.get("semantic_presentation_contract") or {}).get("schema_version")
        == "semantic-presentation-contract/1",
    }


def _evaluate_one_compiled_case(
    *,
    case_id: str,
    family_bucket: str,
    family_cluster_id: str,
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
            "family_cluster_id": family_cluster_id,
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
    mp_rep = PA.validate_multiplan_switching(
        frame, pr.plans, compiled_scenes=[p["scene3d"] for p in raw_bundle["plans"]]
    )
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

    sev_counts = dict(val_rep.get("severity_counts") or {"CRITICAL": 0, "MAJOR": 0, "MINOR": 0})
    max_sev = str(val_rep.get("max_severity") or ("NONE" if val_rep["valid"] else "MAJOR"))
    blocking_valid = bool(val_rep.get("blocking_valid", val_rep["valid"]))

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
        and blocking_valid
        and int(sev_counts.get("CRITICAL", 0)) == 0
        and int(sev_counts.get("MAJOR", 0)) == 0
        and val_rep["check_count"] == 19
        and val_rep.get("semantic_check_count") == 7
        and all(sem_checks.values())
        and editability_ok
    )

    record = {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "family_cluster_id": family_cluster_id,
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
        "multiplan_distinct_verified": bool(mp_rep.get("distinct_plans", True)),
        "student_zero_leak": bool(aud["valid"]),
        "student_leakage_violations": list(aud.get("leakage_violations") or ()),
        "student_prohibited_keys_found": list(aud.get("prohibited_keys_found") or ()),
        "validator_valid": bool(val_rep["valid"]),
        "validator_blocking_valid": blocking_valid,
        "validator_check_count": int(val_rep["check_count"]),
        "validator_checks": val_rep["checks"],
        "validator_semantic_check_count": int(val_rep.get("semantic_check_count") or 0),
        "validator_semantic_checks": sem_checks,
        "validator_issues": list(val_rep["issues"]),
        "validator_minor_advisories": list(val_rep.get("minor_advisories") or ()),
        "validator_severity_counts": sev_counts,
        "validator_max_severity": max_sev,
        "validator_overhead_ms": round(val_ms, 3),
        "folded_steps_editable": folded_steps_editable,
        "editability_ok": editability_ok,
        "plan_ms": plan_ms,
        "compile_total_ms": compile_total_ms,
        **pres_metrics,
    }

    safe_scene0 = copy.deepcopy(safe_bundle["plans"][0]["scene3d"])
    safe_steps0 = list((safe_scene0.get("formation") or {}).get("steps") or ())
    seq_steps = [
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
    ]
    view_steps = [
        {"view_index": i, "frame_lo": i, "frame_hi": i, "narration": str(st.get("learner_text") or "")}
        for i, st in enumerate(safe_steps0)
    ]
    frames = [
        {
            "step_index": int(st.get("step_index") or i),
            "narration": str(st.get("learner_text") or ""),
            "objects": [],
            "highlighted_object_ids": list(st.get("focus_ids") or ()),
        }
        for i, st in enumerate(safe_steps0)
    ]
    # `/api/analyze`-wire-ready student envelope
    envelope = {
        "status": "ok",
        "domain": "geometry",
        "simulation_id": "generic.semantic_program",
        "title": title,
        "description": "Lời giải dựng hình không gian từng bước trên hệ tọa độ chuẩn hóa.",
        "visual_mode": "2d",
        "problem_statement": frame.problem_text,
        "answers": {},
        "explanation": "Lời giải dựng hình không gian từng bước trên hệ tọa độ chuẩn hóa.",
        "config": {
            "spec_version": "1.0",
            "title": title,
            "frames": frames,
            "view_steps": view_steps,
            "grouping_level": "step",
            "presentation_overflow": False,
            "execution_truncated": False,
        },
        "construction_sequence": {
            "schema_version": "construction-sequence/1",
            "steps": seq_steps,
            "view_steps": view_steps,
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
        "gaclq_meta": {
            "case_id": case_id,
            "family_bucket": family_bucket,
            "family_cluster_id": family_cluster_id,
            "source_set": source_set,
            "effective_length_unit": eff_u,
            "has_bisector_witness": has_bisector,
            "has_dihedral_ray_witness": has_dihedral_w,
        },
    }
    return record, envelope


def _run_mutation_and_severity_suite(
    clean_pairs: list[tuple[str, dict[str, Any], Any, Any, dict[str, Any]]],
) -> dict[str, Any]:
    fp_count = 0
    clean_blocking_errors = 0
    for _cid, sc, fr, pg, _sb in clean_pairs:
        rep = validate_student_presentation_output(sc, fr, pg)
        sev = rep.get("severity_counts") or {}
        if not (rep["valid"] and rep["check_count"] == 19 and all((rep.get("semantic_checks") or {}).values())):
            fp_count += 1
        if int(sev.get("CRITICAL", 0)) > 0 or int(sev.get("MAJOR", 0)) > 0:
            clean_blocking_errors += 1
    clean_total = len(clean_pairs)

    by_cid = {cid: (sc, fr, pg, sb) for cid, sc, fr, pg, sb in clean_pairs}
    sc08, fr08, pg08, _ = by_cid["CPPFV_IH_08_PYR_RATIO_SEC"]
    sc10, fr10, pg10, _ = by_cid["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]
    sc16, fr16, pg16, sb16 = by_cid["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]
    sc17, fr17, pg17, _ = by_cid["CPPFV_IH_17_CONE_SIMILAR_MG"]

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
        m_results.append({
            "mutation": m_name,
            "detected": detected,
            "max_severity": res.get("max_severity"),
            "severity_counts": res.get("severity_counts"),
            "issues": res["issues"],
        })

    leak_mut_cases = []
    b_init = copy.deepcopy(sb16)
    b_init["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Dựng đáy ABCD (với khoảng cách SH = 4a)."
    r_li = PA.validate_projected_student_bundle(b_init, target_answers=("4a",), given_texts=(fr16.problem_text,))
    leak_mut_cases.append({"mutation": "H_cross_subject_spoof_in_INIT_step0", "detected": not r_li["valid"], "max_severity": "CRITICAL"})

    b_giv = copy.deepcopy(sb16)
    b_giv["plans"][0]["scene3d"]["objects"].append({
        "id": "spoof_q", "type": "quantity", "origin": "given", "label": "khoảng cách d", "value": "4a", "render": "readout"
    })
    r_lg = PA.validate_projected_student_bundle(b_giv, target_answers=("4a",), given_texts=(fr16.problem_text,))
    leak_mut_cases.append({"mutation": "H_spoofed_origin_given_quantity", "detected": not r_lg["valid"], "max_severity": "CRITICAL"})

    all_muts = [*m_results, *leak_mut_cases]
    return {
        "mutation_classes_total": len(all_muts),
        "mutation_classes_detected": sum(1 for x in all_muts if x["detected"]),
        "detection_rate": round(sum(1 for x in all_muts if x["detected"]) / len(all_muts), 4),
        "clean_valid_pool_size": clean_total,
        "false_positive_count": fp_count,
        "clean_blocking_severity_errors": clean_blocking_errors,
        "false_positive_rate": round(fp_count / max(1, clean_total), 6),
        "mutations": all_muts,
    }


def run_stage_c() -> int:
    """Stage C: Assert Stage-B lock integrity first, then execute 1-shot evaluation across all pools & locked set."""
    dirs = _make_gaclq_dirs()
    lock_receipt = _verify_stage_b_lock_no_drift(dirs)

    env_dir = V.GACLQ_WORK_ROOT / "envelopes"
    env_dir.mkdir(parents=True, exist_ok=True)
    stage_a_dir = V.GACLQ_WORK_ROOT / "stage_a"

    planner = H.DynamicConstructionPlanner(mode="v2")
    gf = H.guide_factory(H.REL98_PROFILE)
    bd = H.SearchBudget(**H.BUDGET_COMMON, **P.SEARCH_ENGINES[H.CPSEQ_ENGINE])

    # 1. Pool A: 22 Official Frontend Samples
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
            "official_sample_max_severity": samp_val.get("max_severity", "NONE"),
            "official_sample_severity_counts": samp_val.get("severity_counts", {}),
            "official_sample_issues": list(samp_val["issues"]),
            "rubric_score": int(rub["total_score"]),
            "rubric_max": int(rub["max_score"]),
        })
    (env_dir / "official_22_samples.json").write_text(
        json.dumps({"cases": samples}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 2. Pool B: 33 Renderable Regression + Generalization Cases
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
            family_cluster_id=f"reg:{cid}",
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

    # 3. Pool C1: Demoted Old GCRPQ 16 (Diagnostic)
    old_blind_pkg = json.loads((H.GCRPQ_DIR / "preregistered" / "independent_qualification_set.json").read_text(encoding="utf-8"))
    diag_blind_records: list[dict[str, Any]] = []
    for sp in old_blind_pkg["cases"]:
        cid, fr, gs, _ = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        rec, _ = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            family_cluster_id=f"gcrpq_diag:{cid}",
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

    # 4. Pool C2: Demoted Old CPPFV 20 (Diagnostic)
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
            family_cluster_id=f"cppfv_diag:{cid}",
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

    # 5. Pool C3: Demoted SPCSC 16 (Diagnostic — preserving immutable SPCSC 1-shot record, classifying IQ_05 via pre-flight validator)
    spcsc_pkg = json.loads((SPCSC_DIR / "preregistered" / "spcsc_internal_qualification_set.json").read_text(encoding="utf-8"))
    diag_spcsc_records: list[dict[str, Any]] = []
    diag_spcsc_envelopes: list[dict[str, Any]] = []
    for sp in spcsc_pkg["cases"]:
        preflight = V.validate_test_spec(sp)
        cid, fr, gs, info = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if exp != "GOAL_VERIFIED" and (fr is None or fr_err is not None or not info["bridge_accepted"]):
            diag_spcsc_records.append({
                "case_id": cid,
                "family_bucket": str(sp["family_bucket"]),
                "title": str(sp["title"]),
                "source_set": "DEMOTED_SPCSC_DIAGNOSTIC",
                "expected_outcome": exp,
                "preflight_capability_scope": preflight.capability_scope,
                "renderable": False,
                "planner_status": "NOT_RUN_FAIL_CLOSED_FRAME",
                "failure_code": str(fr_err or info["bridge_code"]),
                "diagnostic_passed": True,
            })
            continue
        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            family_cluster_id=f"spcsc_diag:{cid}",
            title=str(sp["title"]),
            source_set="DEMOTED_SPCSC_DIAGNOSTIC",
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["expected_outcome"] = exp
        rec["preflight_capability_scope"] = preflight.capability_scope
        rec["preflight_attribution"] = preflight.primary_attribution
        if preflight.capability_scope == "OUT_OF_SCOPE_GOAL_KIND":
            # Known IQ_05 out-of-scope dihedral_angle: must deterministically refuse with UNSUPPORTED_OPERATOR
            rec["diagnostic_passed"] = bool(not rec.get("renderable") and rec.get("planner_status") == "UNSUPPORTED_OPERATOR")
        elif exp == "GOAL_VERIFIED":
            rec["diagnostic_passed"] = bool(rec.get("renderable") and rec.get("all_checks_passed"))
        else:
            rec["diagnostic_passed"] = bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        diag_spcsc_records.append(rec)
        if env is not None:
            diag_spcsc_envelopes.append(env)
    (env_dir / "demoted_spcsc_diagnostic_envelopes.json").write_text(
        json.dumps({"cases": diag_spcsc_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 6. Pool D & E: Stage-A Cone Metamorphic Rerun + Dev Variant Matrix + Mutation/Severity Suite
    cone_rerun_doc = json.loads((stage_a_dir / "spcsc_cone_metamorphic_rerun.json").read_text(encoding="utf-8"))
    dev_matrix_doc = json.loads((stage_a_dir / "dev_variant_matrix_audit.json").read_text(encoding="utf-8"))
    mutation_summary = _run_mutation_and_severity_suite(clean_mutation_pairs)

    # 7. Pool F: ONE-SHOT Evaluation of Locked 18-Case GACLQ Stage-C Evaluation Set (ZERO post-run tuning!)
    locked_pkg = json.loads((dirs["preregistered"] / "gaclq_locked_evaluation_set.json").read_text(encoding="utf-8"))
    locked_records: list[dict[str, Any]] = []
    locked_envelopes: list[dict[str, Any]] = []
    for sp in locked_pkg["cases"]:
        preflight = V.validate_test_spec(sp, allow_declared_unsupported_boundary=True)
        assert preflight.valid is True, f"Locked spec failed pre-flight: {preflight.to_dict()}"
        cid, fr, gs, info = H.materialize_case(sp)
        exp = str(sp["expected_outcome"])
        fcl = str(sp["family_cluster_id"])
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if exp == "FAIL_CLOSED_REFUSED" and (fr is None or fr_err is not None or not info["bridge_accepted"]):
            locked_records.append({
                "case_id": cid,
                "family_cluster_id": fcl,
                "family_bucket": str(sp["family_bucket"]),
                "title": str(sp["title"]),
                "source_set": "GACLQ_LOCKED_STAGE_C_1SHOT",
                "spec_kind": sp["spec_kind"],
                "expected_outcome": exp,
                "boundary_category": sp.get("boundary_category"),
                "preflight_capability_scope": preflight.capability_scope,
                "renderable": False,
                "planner_status": "NOT_RUN_FAIL_CLOSED_FRAME",
                "failure_code": str(fr_err or info["bridge_code"]),
                "qualification_case_passed": True,
            })
            continue

        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            family_cluster_id=fcl,
            title=str(sp["title"]),
            source_set="GACLQ_LOCKED_STAGE_C_1SHOT",
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["spec_kind"] = sp["spec_kind"]
        rec["expected_outcome"] = exp
        rec["boundary_category"] = sp.get("boundary_category")
        rec["preflight_capability_scope"] = preflight.capability_scope
        if exp == "GOAL_VERIFIED":
            rec["qualification_case_passed"] = bool(rec.get("renderable") and rec.get("all_checks_passed"))
        elif exp == "UNSUPPORTED_OPERATOR":
            rec["qualification_case_passed"] = bool(
                not rec.get("renderable") and rec.get("planner_status") == "UNSUPPORTED_OPERATOR"
            )
        else:
            rec["qualification_case_passed"] = bool(
                not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED"
            )
        locked_records.append(rec)
        if env is not None:
            locked_envelopes.append(env)
    (env_dir / "gaclq_locked_15_envelopes.json").write_text(
        json.dumps({"cases": locked_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    render_reg = [r for r in reg_records if r.get("renderable")]
    dbl_pos = [r for r in diag_blind_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    dih_pos = [r for r in diag_ih_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    dsp_sup = [r for r in diag_spcsc_records if r["expected_outcome"] == "GOAL_VERIFIED" and r["preflight_capability_scope"] == "SUPPORTED"]
    le_pos = [r for r in locked_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    le_neg = [r for r in locked_records if r["expected_outcome"] == "FAIL_CLOSED_REFUSED"]
    le_unsup = [r for r in locked_records if r["expected_outcome"] == "UNSUPPORTED_OPERATOR"]

    overhead_vals = [
        float(r["validator_overhead_ms"])
        for r in [*render_reg, *dbl_pos, *dih_pos, *dsp_sup, *(r for r in le_pos if r.get("renderable"))]
    ]
    overhead_sorted = sorted(overhead_vals) if overhead_vals else [0.0]
    p95_idx = min(len(overhead_sorted) - 1, max(0, int(0.95 * (len(overhead_sorted) - 1))))

    overhead_summary = {
        "sample_size": len(overhead_vals),
        "median_ms": round(statistics.median(overhead_vals), 3) if overhead_vals else 0.0,
        "p95_ms": round(overhead_sorted[p95_idx], 3),
        "max_ms": round(max(overhead_vals), 3) if overhead_vals else 0.0,
        "cppfv_baseline_19_check_ms": CPPFV_OVERHEAD_BASELINE,
        "spcsc_baseline_19_plus_7_ms": SPCSC_OVERHEAD_BASELINE,
    }

    cone_ok = bool(cone_rerun_doc["supplementary_rerun_summary"]["all_passed"])
    dev_var_ok = bool(dev_matrix_doc["summary"]["all_variants_passed"])
    mut_ok = (
        mutation_summary["mutation_classes_detected"] == mutation_summary["mutation_classes_total"]
        and mutation_summary["false_positive_count"] == 0
    )
    reg_ok = (
        all(r["official_sample_validator_passed"] for r in sample_records)
        and all(r["all_checks_passed"] for r in render_reg)
        and all(r["diagnostic_passed"] for r in diag_blind_records)
        and all(r["diagnostic_passed"] for r in diag_ih_records)
        and all(r["diagnostic_passed"] for r in diag_spcsc_records)
    )
    locked_ok = all(r.get("qualification_case_passed") for r in locked_records)

    qual_verdict = (
        "INTERNAL_QUALIFICATION_PASSED"
        if (locked_ok and reg_ok and cone_ok and dev_var_ok and mut_ok)
        else "INTERNAL_QUALIFICATION_NOT_PASSED"
    )

    out_report = {
        "schema_version": "gaclq-generalization-and-quality-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign": "generalization-assurance-and-continual-learning-qualification",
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
            "demoted_spcsc_qualification_16": {
                "role": "PRESERVED_IMMUTABLE_1SHOT_AND_DIAGNOSTIC_BASELINE",
                "supported_positive_total": len(dsp_sup),
                "supported_positive_passed": sum(1 for r in dsp_sup if r.get("diagnostic_passed")),
                "out_of_scope_iq05_refused_safely": next(
                    (bool(r.get("diagnostic_passed")) for r in diag_spcsc_records if r["case_id"] == "SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL"),
                    False,
                ),
                "negative_total": 2,
                "negative_passed": sum(1 for r in diag_spcsc_records if r["expected_outcome"] != "GOAL_VERIFIED" and r.get("diagnostic_passed")),
                "cases": diag_spcsc_records,
            },
            "gaclq_locked_stage_c_18": {
                "evaluation_scope": "INTERNAL_QUALIFICATION_1SHOT_STAGE_C",
                "not_claimed_as_external_validation": True,
                "locked_evaluation_set_sha256": GACLQ_LOCKED_SET_EXPECTED_SHA256,
                "independent_family_clusters": len({r["family_cluster_id"] for r in locked_records}),
                "positive_total": len(le_pos),
                "positive_passed": sum(1 for r in le_pos if r.get("qualification_case_passed")),
                "positive_critical_issues_sum": sum(int((r.get("validator_severity_counts") or {}).get("CRITICAL", 0)) for r in le_pos),
                "positive_major_issues_sum": sum(int((r.get("validator_severity_counts") or {}).get("MAJOR", 0)) for r in le_pos),
                "positive_minor_advisories_sum": sum(int((r.get("validator_severity_counts") or {}).get("MINOR", 0)) for r in le_pos),
                "negative_fail_closed_total": len(le_neg),
                "negative_fail_closed_passed": sum(1 for r in le_neg if r.get("qualification_case_passed")),
                "unsupported_boundary_total": len(le_unsup),
                "unsupported_boundary_passed": sum(1 for r in le_unsup if r.get("qualification_case_passed")),
                "verdict": qual_verdict,
                "cases": locked_records,
            },
        },
        "spcsc_cone_metamorphic_supplementary_rerun": cone_rerun_doc["supplementary_rerun_summary"],
        "stage_a_dev_variant_matrix": dev_matrix_doc["summary"],
        "mutation_and_severity_suite": mutation_summary,
        "validator_19_plus_7_overhead_ms": overhead_summary,
        "honest_boundaries": {
            "production_deployment_verified": False,
            "independent_h1_validation": "NOT_MEASURED",
            "continual_learning_effectiveness": "NOT_ESTABLISHED",
            "candidate_167_created": False,
        },
    }
    V.write_json_clean(dirs["run"] / "GENERALIZATION_AND_QUALITY_QUALIFICATION.json", out_report)

    print(
        "GACLQ_STAGE_C_EVAL_DONE",
        json.dumps(
            {
                "samples_22": f"{out_report['pools']['official_samples_22']['passed']}/22",
                "reg_33": f"{out_report['pools']['regression_33']['passed_count']}/{out_report['pools']['regression_33']['renderable_count']}",
                "demoted_gcrpq": f"{out_report['pools']['demoted_gcrpq_blind_16']['positive_passed']}+{out_report['pools']['demoted_gcrpq_blind_16']['negative_passed']}/16",
                "demoted_cppfv": f"{out_report['pools']['demoted_cppfv_holdout_20']['positive_passed']}+{out_report['pools']['demoted_cppfv_holdout_20']['negative_passed']}/20",
                "demoted_spcsc": f"{out_report['pools']['demoted_spcsc_qualification_16']['supported_positive_passed']}/13+1_unsup+2/2_neg",
                "cone_rerun": f"{cone_rerun_doc['supplementary_rerun_summary']['passed_variants']}/2",
                "dev_variants": f"{dev_matrix_doc['summary']['passed_variant_executions']}/{dev_matrix_doc['summary']['total_variant_executions']} (9 families)",
                "mutations": f"{mutation_summary['mutation_classes_detected']}/{mutation_summary['mutation_classes_total']} (FP={mutation_summary['false_positive_count']})",
                "locked_pos": f"{out_report['pools']['gaclq_locked_stage_c_18']['positive_passed']}/{len(le_pos)}",
                "locked_neg": f"{out_report['pools']['gaclq_locked_stage_c_18']['negative_fail_closed_passed']}/{len(le_neg)}",
                "locked_unsup": f"{out_report['pools']['gaclq_locked_stage_c_18']['unsupported_boundary_passed']}/{len(le_unsup)}",
                "verdict": qual_verdict,
                "overhead_median_ms": overhead_summary["median_ms"],
            },
            ensure_ascii=False,
        ),
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="GACLQ Stage-B Source Lock & Stage-C 1-Shot Qualification Runner")
    grp = ap.add_mutually_exclusive_group(required=True)
    grp.add_argument("--lock-stage-b", action="store_true", help="Lock Stage-B candidate source identity before Stage-C execution.")
    grp.add_argument("--run-stage-c", action="store_true", help="Run 1-shot Stage-C qualification on locked source identity.")
    args = ap.parse_args()
    if args.lock_stage_b:
        lock_stage_b()
        return 0
    if args.run_stage_c:
        return run_stage_c()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
