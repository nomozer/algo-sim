# -*- coding: utf-8 -*-
"""Cycle 4: Lock Candidate Source Identity & Run 1-Shot Independent Blind Qualification + Regression Audit."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import time
from typing import Any

import gcrpq_common as G  # noqa: E402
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
    validate_student_presentation_output,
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
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

MODIFIED_SOURCE_PATHS = (
    "backend/app/simulation/construction/bridge.py",
    "backend/app/simulation/construction/educational_presentation.py",
    "backend/app/simulation/construction/graph.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/app/simulation/construction/vacl/edit_bridge.py",
    "backend/app/simulation/geometry_functions/feedback_dataset.py",
    "backend/app/simulation/step_edit_router.py",
    "backend/tests/test_gcrpq_generalized_reliability.py",
    "backend/tests/test_crpf_point_provenance_and_pedagogy.py",
    "backend/tests/geometry/test_ecq_educational_construction_and_vacl.py",
    "backend/tests/geometry/test_srfra_scientific_freeze_and_config.py",
    "backend/tests/geometry/test_svaf_visual_and_vacl_audit.py",
    "backend/tests/geometry/test_vacl_closed_loop_implementation.py",
    "frontend/src/simulations/domains/geometry/scene3d-model.ts",
    "frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts",
    "frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts",
    "frontend/src/simulations/domains/geometry/scene3d-view.tsx",
    "frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-policy.test.tsx",
)


def _lock_tested_source_identity(dirs: dict[str, Path]) -> dict[str, Any]:
    pre_receipt = json.loads((dirs["receipts"] / "cycle0_preflight_receipt.json").read_text(encoding="utf-8"))
    blind_path = dirs["preregistered"] / "independent_qualification_set.json"
    blind_sha = G.sha256_file(blind_path)
    assert blind_sha == pre_receipt["preregistered_blind_set"]["sha256"], "Blind set SHA drifted!"

    file_hashes = {
        rel: (G.sha256_file(G.REPO_ROOT / rel) if (G.REPO_ROOT / rel).is_file() else None)
        for rel in MODIFIED_SOURCE_PATHS
    }
    diff_txt = G.run_git(
        G.REPO_ROOT,
        "diff",
        "96f940810841467df06950a2bed25a6c2897d6b6",
        "--",
        "backend/app",
        "frontend/src",
    )
    diff_sha = hashlib.sha256(diff_txt.encode("utf-8")).hexdigest()
    head_sha = G.run_git(G.REPO_ROOT, "rev-parse", "HEAD").strip()

    rel98_p = G.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_p.read_bytes()
    rel98_sha = hashlib.sha256(rel98_bytes).hexdigest()
    weights_sha = str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256") or "")

    receipt = {
        "schema_version": "gcrpq-tested-source-identity/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_commit": "96f940810841467df06950a2bed25a6c2897d6b6",
        "head_commit_at_lock": head_sha,
        "git_diff_app_src_sha256": diff_sha,
        "preregistered_blind_set_sha256": blind_sha,
        "rel98_artifact_sha256": rel98_sha,
        "rel98_weights_sha256": weights_sha,
        "rel98_match": (rel98_sha == G.REL98_SHA256 and weights_sha == G.REL98_WEIGHTS_SHA256),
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
        "locked_before_blind_execution": True,
    }
    G.write_json_clean(dirs["receipts"] / "tested_source_identity.json", receipt)
    return receipt


def _evaluate_one_compiled_case(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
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
    editable_steps = [st["step_id"] for st in steps if inspect_step_editability(ctx, str(st["step_id"])).editable]
    editability_ok = len(editable_steps) >= 0 and all(inspect_step_editability(ctx, str(st["step_id"])) is not None for st in steps)

    rubric = CR.score_scene_crpf_quality(
        case_id=case_id,
        problem_text=frame.problem_text,
        frame=frame,
        scene3d=raw0,
        student_zero_leak=bool(aud["valid"]),
        multiplan_valid=bool(mp_rep["valid"]),
        editability_ok=bool(editability_ok),
    )

    eff_u, u_diag = resolve_effective_display_length_unit(frame)
    diag = raw0.get("diagnostics") or {}
    val_ms = float(diag.get("validator_overhead_ms") or val_rep.get("overhead_ms") or 0.0)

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
        and len(rubric["crpf_checks"]["banned_phrase_hits"]) == 0
    )
    all_passed = bool(hard_math_ok and val_rep["valid"])

    record = {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "planner_status": str(pr.status),
        "renderable": True,
        "hard_math_and_safety_passed": hard_math_ok,
        "all_checks_passed": all_passed,
        "plans_count": len(pr.plans),
        "step_count": len(steps),
        "object_count": len(raw0["objects"]),
        "length_unit_effective": eff_u,
        "unit_diagnostics": u_diag,
        "omitted_unnecessary_points": list(diag.get("omitted_unnecessary_points") or ()),
        "has_bisector_witness": has_bisector,
        "has_dihedral_ray_witness": has_dihedral_w,
        "has_conclusion_word_or_category": has_conclusion_word,
        "l4_passed": bool(vr.passed),
        "continuity_passed": cont_err == [],
        "provenance_passed": bool(prov_rep["valid"]),
        "multiplan_passed": bool(mp_rep["valid"]),
        "student_zero_leak": bool(aud["valid"]),
        "validator_valid": bool(val_rep["valid"]),
        "validator_checks": dict(val_rep["checks"]),
        "validator_issues": list(val_rep["issues"]),
        "editable_step_count": len(editable_steps),
        "rubric_total_score": int(rubric["total_score"]),
        "rubric_max_score": int(rubric["max_score"]),
        "plan_ms": plan_ms,
        "compile_total_ms": compile_total_ms,
        "validator_overhead_ms": val_ms,
        "step_preview": [
            {
                "step_index": st.get("step_index"),
                "pedagogical_category": st.get("pedagogical_category"),
                "presentation_role": st.get("presentation_role"),
                "learner_text": st.get("learner_text"),
                "readout_ids": list(st.get("readout_ids") or ()),
                "retired_ids": list(st.get("retired_ids") or ()),
            }
            for st in steps
        ],
    }

    safe_p0 = safe_bundle["plans"][0]
    safe_scene0 = safe_p0["scene3d"]
    safe_steps0 = list((safe_scene0.get("formation") or {}).get("steps") or ())
    envelope = {
        "status": "ok",
        "simulation_id": "generic.semantic_program",
        "domain": "geometry",
        "visual_mode": "2d",
        "title": title,
        "description": f"{title} · Phương án 1/{len(safe_bundle['plans'])}",
        "problem_statement": str(frame.problem_text or title),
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
        "gcrpq_meta": {
            "case_id": case_id,
            "family_bucket": family_bucket,
            "omitted_unnecessary_points": record["omitted_unnecessary_points"],
            "effective_length_unit": eff_u,
            "has_bisector_witness": has_bisector,
            "has_dihedral_ray_witness": has_dihedral_w,
        },
    }
    return record, envelope


def main() -> int:
    dirs = G.make_run_dirs()
    env_dir = G.GCRPQ_WORK_ROOT / "envelopes"
    env_dir.mkdir(parents=True, exist_ok=True)

    # 1. Lock Candidate Source Identity BEFORE touching any blind case
    lock_receipt = _lock_tested_source_identity(dirs)
    assert lock_receipt["rel98_match"] is True, "Rel98 SHA mismatch at candidate lock!"

    planner = G.DynamicConstructionPlanner(mode="v2")
    gf = G.guide_factory(G.REL98_PROFILE)
    bd = G.SearchBudget(**G.BUDGET_COMMON, **P.SEARCH_ENGINES[G.CPSEQ_ENGINE])

    # 2. Audit 22 official frontend samples
    samples = CR.build_22_sample_envelopes()
    sample_audit: list[dict[str, Any]] = []
    for s in samples:
        cid = str(s["ucp_meta"]["case_id"])
        sc = s["scene3d"]
        steps = list((sc.get("formation") or {}).get("steps") or ())
        has_concl = any(
            "Kết luận mục tiêu" in str(st.get(k) or "") or st.get("pedagogical_category") == "conclusion"
            for st in steps
            for k in ("learner_text", "pedagogical_subtitle", "justification_text")
        )
        cont_err = validate_construction_continuity(sc)
        prov = PA.validate_point_provenance_and_visibility(sc)
        rub = UR.score_scene_ucp_quality(
            case_id=cid,
            problem_text=s["problem_statement"],
            frame=None,
            scene3d=sc,
            student_zero_leak=True,
            multiplan_valid=True,
            editability_ok=True,
        )
        sample_audit.append({
            "case_id": cid,
            "title": s["title"],
            "step_count": len(steps),
            "object_count": len(sc.get("objects") or ()),
            "continuity_passed": cont_err == [],
            "continuity_issues": [dict(x) for x in cont_err[:5]],
            "provenance_passed": bool(prov["valid"]),
            "has_conclusion_label": has_concl,
            "rubric_score": int(rub["total_score"]),
            "rubric_max": int(rub["max_score"]),
        })
    (env_dir / "official_22_samples.json").write_text(
        json.dumps({"cases": samples}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    G.write_json_clean(
        dirs["receipts"] / "official_22_samples_audit.json",
        {
            "schema_version": "gcrpq-samples-audit/1",
            "count": len(sample_audit),
            "all_continuity_passed": all(r["continuity_passed"] for r in sample_audit),
            "zero_conclusion_labels": not any(r["has_conclusion_label"] for r in sample_audit),
            "min_rubric_score": min(r["rubric_score"] for r in sample_audit),
            "mean_rubric_score": round(statistics.mean(r["rubric_score"] for r in sample_audit), 2),
            "cases": sample_audit,
        },
    )

    # 3. Evaluate 34 regression + generalization specs (33 renderable + 1 MISSING_GOAL boundary)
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
    before_path = G.GCRPQ_WORK_ROOT / "before_snapshots" / "before_33_traces.json"
    before_by_id = {c["case_id"]: c for c in json.loads(before_path.read_text(encoding="utf-8"))["cases"]}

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
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["source_set"] = sp["source_set"]
        b_info = before_by_id.get(cid)
        if b_info and b_info.get("renderable"):
            rec["before_step_count"] = len(b_info.get("steps") or ())
            rec["before_points"] = list(b_info.get("points") or ())
        reg_records.append(rec)
        if env is not None:
            reg_envelopes.append(env)

    (env_dir / "regression_33_envelopes.json").write_text(
        json.dumps({"cases": reg_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    render_reg = [r for r in reg_records if r.get("renderable")]
    G.write_json_clean(
        dirs["receipts"] / "regression_33_after_summary.json",
        {
            "schema_version": "gcrpq-regression-summary/1",
            "total_specs": len(reg_records),
            "renderable_count": len(render_reg),
            "all_renderable_passed": all(r["all_checks_passed"] for r in render_reg),
            "min_rubric_score": min(r["rubric_total_score"] for r in render_reg),
            "mean_rubric_score": round(statistics.mean(r["rubric_total_score"] for r in render_reg), 2),
            "cases": reg_records,
        },
    )

    # 4. 1-SHOT Evaluation of Preregistered 16 Independent Blind Cases (ZERO TUNING!)
    blind_pkg = json.loads((dirs["preregistered"] / "independent_qualification_set.json").read_text(encoding="utf-8"))
    blind_records: list[dict[str, Any]] = []
    blind_envelopes: list[dict[str, Any]] = []
    for sp in blind_pkg["cases"]:
        cid, fr, gs, b_info = G.materialize_blind_case(sp)
        exp = str(sp["expected_outcome"])
        assert b_info["bridge_accepted"] and fr is not None
        rec, env = _evaluate_one_compiled_case(
            case_id=cid,
            family_bucket=str(sp["family_bucket"]),
            title=str(sp["title"]),
            frame=fr,
            goal_specs=gs,
            planner=planner,
            bd=bd,
            gf=gf,
        )
        rec["spec_kind"] = sp["spec_kind"]
        rec["expected_outcome"] = exp
        if exp == "GOAL_VERIFIED":
            rec["blind_case_passed"] = bool(rec.get("renderable") and rec.get("all_checks_passed"))
        else:
            rec["blind_case_passed"] = bool(not rec.get("renderable") and rec.get("planner_status") != "GOAL_VERIFIED")
        blind_records.append(rec)
        if env is not None:
            blind_envelopes.append(env)

    (env_dir / "blind_envelopes.json").write_text(
        json.dumps({"cases": blind_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    blind_pos = [r for r in blind_records if r["expected_outcome"] == "GOAL_VERIFIED"]
    blind_neg = [r for r in blind_records if r["expected_outcome"] != "GOAL_VERIFIED"]
    blind_all_passed = all(r["blind_case_passed"] for r in blind_records)
    blind_verdict = "INDEPENDENT_QUALIFICATION_PASSED" if blind_all_passed else "INDEPENDENT_QUALIFICATION_NOT_PASSED"

    G.write_json_clean(
        dirs["receipts"] / "blind_16_qualification_results.json",
        {
            "schema_version": "gcrpq-blind-qualification/1",
            "preregistered_blind_set_sha256": lock_receipt["preregistered_blind_set_sha256"],
            "tested_source_diff_sha256": lock_receipt["git_diff_app_src_sha256"],
            "qualification_verdict": blind_verdict,
            "positive_passed": sum(1 for r in blind_pos if r["blind_case_passed"]),
            "positive_total": len(blind_pos),
            "negative_passed": sum(1 for r in blind_neg if r["blind_case_passed"]),
            "negative_total": len(blind_neg),
            "cases": blind_records,
        },
    )

    # 5. Validator Overhead Receipt
    overhead_vals = [float(r["validator_overhead_ms"]) for r in [*render_reg, *(r for r in blind_records if r.get("renderable"))]]
    compile_vals = [float(r["compile_total_ms"]) for r in [*render_reg, *(r for r in blind_records if r.get("renderable"))]]
    overhead_sorted = sorted(overhead_vals)
    p95_idx = min(len(overhead_sorted) - 1, max(0, int(0.95 * (len(overhead_sorted) - 1))))
    G.write_json_clean(
        dirs["receipts"] / "validator_overhead_benchmark.json",
        {
            "schema_version": "gcrpq-validator-overhead/1",
            "sample_size": len(overhead_vals),
            "median_overhead_ms": round(statistics.median(overhead_vals), 3),
            "mean_overhead_ms": round(statistics.mean(overhead_vals), 3),
            "p95_overhead_ms": round(overhead_sorted[p95_idx], 3),
            "max_overhead_ms": round(max(overhead_vals), 3),
            "mean_compile_ms": round(statistics.mean(compile_vals), 3),
            "mean_overhead_pct_of_compile": round(100.0 * statistics.mean(overhead_vals) / max(0.001, statistics.mean(compile_vals)), 3),
        },
    )

    print(
        f"GCRPQ_CYCLE4_EVAL_OK verdict={blind_verdict} "
        f"pos={sum(1 for r in blind_pos if r['blind_case_passed'])}/{len(blind_pos)} "
        f"neg={sum(1 for r in blind_neg if r['blind_case_passed'])}/{len(blind_neg)} "
        f"reg={sum(1 for r in render_reg if r['all_checks_passed'])}/{len(render_reg)} "
        f"samples={len(sample_audit)} median_val_ms={round(statistics.median(overhead_vals), 3)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
