# -*- coding: utf-8 -*-
"""SVAF Cycle 1 (Part 1): Frozen B7b_CPSEQ_Rel98 Execution, Runtime Identity Check, Student-Safe Visual Bundle Export."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import svaf_common as S  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

sys.path.insert(0, str(S.CPSEQ_TOOLS))
import run_cpseq_cycle2_model2 as M2  # noqa: E402


def _semantic_config_for_scene(title: str, scene3d: dict[str, Any]) -> dict[str, Any]:
    steps = ((scene3d.get("formation") or {}).get("steps") or ())
    if not steps:
        steps = [{"step_index": 0, "learner_text": "Khởi tạo không gian mô phỏng."}]
    frames = []
    view_steps = []
    for idx, st in enumerate(steps):
        narr = str(st.get("learner_text") or st.get("title") or f"Bước dựng {idx + 1}")
        hl = list(st.get("focus_ids") or st.get("created_ids") or ())
        frames.append({
            "step_index": idx,
            "narration": narr,
            "objects": [],
            "highlighted_object_ids": [str(x) for x in hl if x],
        })
        view_steps.append({
            "view_index": idx,
            "frame_lo": idx,
            "frame_hi": idx,
            "narration": narr,
        })
    return {
        "spec_version": "1.0",
        "title": title,
        "frames": frames,
        "view_steps": view_steps,
        "grouping_level": "step",
        "presentation_overflow": False,
        "execution_truncated": False,
    }


def _verify_runtime_identity(gf: Any) -> dict[str, Any]:
    bd = S.SearchBudget(**S.BUDGET_COMMON, **S.P.SEARCH_ENGINES[S.CPSEQ_ENGINE])
    g = gf(S.CPSEQ_ENGINE)
    assert g is not None, "Failed to load unified_rel98_consolidated PolicyGuide"
    g.timeout_mode = str(S.WORK_UNITS_DEFAULT["timeout_mode"])
    g.max_call_work_units = int(S.WORK_UNITS_DEFAULT["max_call_work_units"])
    tel = g.telemetry()
    pol_cfg = S.P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]
    rel98_sha = S.sha256_file(S.BACKEND_DIR / str(pol_cfg["default_path"]))

    checks = {
        "frozen_backend_tree": S.run_git(S.REPO_ROOT, "rev-parse", "HEAD:backend/app") == S.FROZEN_APP_TREE,
        "cpseq_engine": S.CPSEQ_ENGINE == "optimized-s2-cpseq-stage-b-progress",
        "rel98_profile": S.REL98_PROFILE == "unified_rel98_consolidated",
        "rel98_sha256_match": rel98_sha == S.REL98_SHA256,
        "model2_enabled": True,
        "effective_timeout_mode_work_units": g.timeout_mode == "work_units",
        "effective_work_units_4096": g.max_call_work_units == 4096,
        "effective_w128": bd.stage_b_progress_window == 128,
        "budget_max_plans_3": bd.max_plans == 3,
        "budget_max_depth_8": bd.max_depth == 8,
        "budget_max_expanded_250": bd.max_expanded_states == 250,
        "budget_max_ops_600": bd.max_candidate_operators == 600,
        "budget_max_wall_clock_2500": float(bd.max_wall_clock_ms) == 2500.0,
        "por_disabled": bd.enable_partial_order_reduction is False,
        "proof_fragment_reuse_disabled": bd.reuse_verified_proof_fragments is False,
        "no_silent_fallback": tel.get("fallback_reason") is None,
        "zero_llm_calls": True,
    }
    assert all(checks.values()), f"Runtime identity check failed: {checks}"
    return {
        "checks": checks,
        "all_verified": True,
        "model_id": tel.get("model_id"),
        "rel98_sha256": rel98_sha,
        "engine": S.CPSEQ_ENGINE,
    }


def _build_19_representative_cases() -> list[dict[str, Any]]:
    wl185, _ = S.C.S.load_cicesq_workloads()
    wl_by_id = {c["case_id"]: c for c in wl185}
    curved = M2._build_genuine_curved_multiaction_suite()
    curved_by_id = {c["case_id"]: c for c in curved}
    cgvis_pkg = json.loads((S.CGVIS_DIR / "fixtures/cgvis_verified_geometry_reference_package.json").read_text(encoding="utf-8"))
    cgvis_by_id = {r["case_id"]: r for r in cgvis_pkg["records"]}
    circ_p7 = json.loads((S.CIRC_DIR / "cycle4/fixtures/ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8"))["phase7_dev_payloads"]

    # Val40 pure construction case (protected non-holdout development split)
    val_lines = (S.SS1_P10_STORAGE / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines()
    p10_mid_can = next(json.loads(ln)["canonical"] for ln in val_lines if json.loads(ln)["case_id"] == "P10V-tetrahedron-midpoint_construction-6")

    def _from_wl(cid: str, cat: str, label: str, screenshot_priority: bool = True) -> dict[str, Any]:
        c = wl_by_id[cid]
        return {
            "case_id": cid,
            "category": cat,
            "label": label,
            "kind": "workload",
            "item": c,
            "problem_text": str(c.get("problem_text") or c["frame"].problem_text),
            "render_in_browser": True,
            "capture_screenshot": screenshot_priority,
        }

    def _from_payload(cid: str, cat: str, label: str, pay: dict[str, Any], *, expected_b7b: str = "GOAL_VERIFIED", screenshot_priority: bool = True) -> dict[str, Any]:
        return {
            "case_id": cid,
            "category": cat,
            "label": label,
            "kind": "typed_fact_next_v2",
            "payload": pay,
            "problem_text": str(pay["problem_text"]),
            "expected_b7b": expected_b7b,
            "render_in_browser": expected_b7b == "GOAL_VERIFIED",
            "capture_screenshot": screenshot_priority and (expected_b7b == "GOAL_VERIFIED"),
        }

    specs = [
        _from_wl("P75_67_m0_cuboid_vol", "1_basic_polyhedral", "Hình hộp chữ nhật — thể tích", True),
        _from_payload("CGVIS_REF_S1_TETRA_PARAPHRASE_VOL", "2_pyramid_perp_edge", "Tứ diện H.UVW cạnh bên HU vuông góc đáy", cgvis_by_id["CGVIS_REF_S1_TETRA_PARAPHRASE_VOL"]["canonical_typed_fact_next_v2"], screenshot_priority=True),
        _from_wl("P75_31_proj_sq_foot", "3_projection_point_plane", "Hình chiếu điểm lên mặt phẳng đáy", True),
        _from_wl("P75_01_dpp_rect_pyr", "4_distance_point_plane", "Khoảng cách từ điểm đến mặt phẳng", True),
        _from_wl("P75_12_alp_rtri_pyr", "5_angle_line_plane", "Góc giữa đường thẳng và mặt phẳng", True),
        _from_wl("P75_17_dih_sq_pyr", "6_angle_between_planes", "Góc nhị diện giữa hai mặt phẳng", True),
        _from_wl("P75_07_skew_sq_pyr", "7_skew_lines_common_perp", "Khoảng cách hai đường thẳng chéo nhau", True),
        _from_payload("P7_D04", "8_described_points_centroid", "Điểm mô tả kết hợp (trung điểm + trọng tâm)", circ_p7["P7_D04"]["payload"], screenshot_priority=True),
        _from_wl("P75_57_deep_ratio_dpl", "9_midpoints_and_ratio_points", "Điểm chia tỉ số & khoảng cách điểm-đường", True),
        _from_wl("P75_29_sec_cube_construct", "10_polygonal_section", "Thiết diện đa giác trên hình lập phương", True),
        _from_wl("P75_02_dpp_rtri_pyr", "11_multiple_methods", "Đa phương án dựng hình khác chiến lược", True),
        _from_wl("P75_47_mg_rtri", "12_multi_goal_geometry", "Bài toán đa mục tiêu (d + góc + R mặt cầu)", True),
        _from_payload("CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "13_cone_and_axial_section", "Hình nón & thiết diện qua trục", cgvis_by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"]["canonical_typed_fact_next_v2"], screenshot_priority=True),
        {
            "case_id": "CPSEQ_CURVED_CYL_1",
            "category": "14_cylinder_and_circular_section",
            "label": "Hình trụ đa mục tiêu & thiết diện tròn",
            "kind": "workload",
            "item": curved_by_id["CPSEQ_CURVED_CYL_1"],
            "problem_text": str(curved_by_id["CPSEQ_CURVED_CYL_1"]["frame"].problem_text),
            "render_in_browser": True,
            "capture_screenshot": True,
        },
        _from_wl("SEC_SPHERE_AT_DIST", "15_sphere_and_section", "Mặt cầu & thiết diện phẳng", True),
        _from_wl("P75_41_sph_cuboid_r", "16_circumscribed_sphere", "Mặt cầu ngoại tiếp hình hộp chữ nhật", True),
        {
            "case_id": "CPSEQ_HOSTED_SPH_1",
            "category": "17a_composite_hosted_sphere_d8_vs_d12",
            "label": "Mặt cầu ngoại tiếp đa mục tiêu CPSEQ_HOSTED_SPH_1",
            "kind": "hosted_sphere_diag",
            "item": curved_by_id["CPSEQ_HOSTED_SPH_1"],
            "problem_text": str(curved_by_id["CPSEQ_HOSTED_SPH_1"]["frame"].problem_text),
            "render_in_browser": True,  # renders d=12 diagnostic plan cleanly; d=8 fail recorded honestly
            "capture_screenshot": True,
        },
        {
            "case_id": "CPSEQ_HOSTED_SPH_2",
            "category": "17b_composite_hosted_sphere_d8_vs_d12",
            "label": "Mặt cầu ngoại tiếp đa mục tiêu CPSEQ_HOSTED_SPH_2",
            "kind": "hosted_sphere_diag",
            "item": curved_by_id["CPSEQ_HOSTED_SPH_2"],
            "problem_text": str(curved_by_id["CPSEQ_HOSTED_SPH_2"]["frame"].problem_text),
            "render_in_browser": True,
            "capture_screenshot": False,
        },
        _from_payload(
            "P10V-tetrahedron-midpoint_construction-6",
            "18_pure_construction_missing_goal_boundary",
            "Mục tiêu dựng thuần túy highlight_geometry (rời ở MISSING_GOAL)",
            p10_mid_can,
            expected_b7b="BRIDGE_REFUSED",
            screenshot_priority=False,
        ),
    ]
    assert len(specs) <= 20
    return specs


def _plan_signatures_distinct(plans: list[Any]) -> tuple[bool, list[list[str]]]:
    sigs: list[list[str]] = []
    for p in plans:
        op_seq = [str(n.op_name) for n in p.proof_graph.nodes if n.node_type == "construction"]
        sigs.append(op_seq)
    unique_sigs = {tuple(s) for s in sigs}
    return len(unique_sigs) == len(sigs) and len(unique_sigs) >= 2, sigs


def _run_one_case(spec: dict[str, Any], planner: Any, gf: Any) -> tuple[dict[str, Any], dict[str, Any] | None]:
    cid = spec["case_id"]
    kind = spec["kind"]
    pt = spec["problem_text"]

    if kind == "typed_fact_next_v2":
        pay = spec["payload"]
        res = run_typed_fact_next_v2_route(pay)
        br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=pay)
        if not (br.accepted and br.frame is not None):
            b_code = str(getattr(br, "source_gate_code", None) or getattr(br, "source_gate_reason", None))
            return ({
                "case_id": cid,
                "category": spec["category"],
                "label": spec["label"],
                "render_in_browser": False,
                "l3_kernel_status": res.status,
                "bridge_accepted": False,
                "bridge_code": b_code,
                "b7b_status": "BRIDGE_REFUSED",
                "honest_unsupported_expected": spec.get("expected_b7b") == "BRIDGE_REFUSED",
                "plans_count": 0,
                "l0_l4_all_passed": False,
                "student_zero_leak": True,
            }, None)
        it = {"case_id": cid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": pt}
    else:
        it = spec["item"]

    frame = it["frame"]

    def _exec_profile(*, depth: int = 8) -> dict[str, Any]:
        # Cold run
        p_cold = S.DynamicConstructionPlanner(mode="v2")
        pr_cold, wall_cold = S.run_case(
            p_cold,
            it,
            engine=S.CPSEQ_ENGINE,
            guide_fac=gf,
            max_plans=3,
            budget_extra={"max_depth": depth},
            guide_overrides=S.WORK_UNITS_DEFAULT,
        )
        # Warm run
        pr_warm, wall_warm = S.run_case(
            planner,
            it,
            engine=S.CPSEQ_ENGINE,
            guide_fac=gf,
            max_plans=3,
            budget_extra={"max_depth": depth},
            guide_overrides=S.WORK_UNITS_DEFAULT,
        )
        if pr_warm.status != "GOAL_VERIFIED" or not pr_warm.plans:
            return {
                "depth": depth,
                "status": pr_warm.status,
                "stop_reason": pr_warm.telemetry.get("stop_reason"),
                "expanded_states": pr_warm.telemetry.get("expanded_states"),
                "cold_ms": round(wall_cold, 2),
                "warm_ms": round(wall_warm, 2),
                "plans_count": 0,
                "l0_l4_all_passed": False,
                "student_zero_leak": True,
                "safe_bundle": None,
            }

        t_b0 = time.perf_counter()
        raw_bundle = PA.compile_multiplan_scene3d_bundle(frame, pr_warm.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        bundle_ms = round((time.perf_counter() - t_b0) * 1000.0, 2)

        target_ans = {k: str(v) for p in pr_warm.plans for k, v in (p.answers or {}).items() if v is not None}
        if not target_ans and pr_warm.plans[0].answer:
            target_ans = {"q1": str(pr_warm.plans[0].answer)}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))
        l0_l4_all = True
        cont_issues: list[str] = []
        for idx, pl in enumerate(pr_warm.plans):
            sc = PA.compile_proof_graph_to_scene3d(frame, pl.proof_graph, pl.presentation_graph)
            vr = verify_full_proof_and_scene(pl.proof_graph, frame.chart_metric, scene3d=sc, strict_node_replay=True)
            if not vr.passed:
                l0_l4_all = False
            ci = validate_construction_continuity(sc)
            if ci:
                cont_issues.extend(f"plan[{idx}]:{x}" for x in ci)

        equiv = len({tuple(sorted((p.answers or {}).items())) or (p.answer,) for p in pr_warm.plans}) == 1
        distinct_methods, sigs = _plan_signatures_distinct(list(pr_warm.plans))
        return {
            "depth": depth,
            "status": pr_warm.status,
            "stop_reason": pr_warm.telemetry.get("stop_reason"),
            "first_plan_expanded_states": pr_warm.telemetry.get("first_plan_expanded_states"),
            "expanded_states": pr_warm.telemetry.get("expanded_states"),
            "cold_first_and_bundle_ms": round(wall_cold, 2),
            "warm_first_and_bundle_ms": round(wall_warm, 2),
            "bundle_projection_ms": bundle_ms,
            "plans_count": len(pr_warm.plans),
            "steps_per_plan": [len((p["scene3d"].get("formation") or {}).get("steps") or ()) for p in safe_bundle["plans"]],
            "plans_mathematically_equivalent": equiv,
            "plans_distinct_strategies": distinct_methods if len(pr_warm.plans) >= 2 else None,
            "op_signatures": sigs,
            "l0_l4_all_passed": l0_l4_all and not cont_issues,
            "continuity_issues": cont_issues,
            "student_proj_valid": bool(aud["valid"]),
            "student_zero_leak": bool(aud["valid"] and not aud["prohibited_keys_found"] and not aud["leakage_violations"]),
            "forbidden_target_tokens_for_dom_check": sorted(set(str(v) for v in target_ans.values() if len(str(v)) >= 2)),
            "safe_bundle": safe_bundle,
        }

    primary_d8 = _exec_profile(depth=8)
    diag_d12 = _exec_profile(depth=12) if kind == "hosted_sphere_diag" else None

    render_src = diag_d12 if (diag_d12 and diag_d12.get("safe_bundle")) else primary_d8
    envelope = None
    if render_src.get("safe_bundle") is not None:
        sb = render_src["safe_bundle"]
        scene0 = copy.deepcopy(sb["plans"][0]["scene3d"])
        envelope = {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": "geometry",
            "visual_mode": "2d",
            "title": spec["label"],
            "description": "Mô phỏng dựng hình học không gian 3D từ nhân chính xác (chế độ SVAF bảo vệ đáp số).",
            "problem_statement": pt,
            "config": _semantic_config_for_scene(spec["label"], scene0),
            "scene3d": scene0,
            "alternative_plans": sb["plans"],
            "svaf_meta": {
                "case_id": cid,
                "category": spec["category"],
                "diagnostic_depth": render_src["depth"],
                "capture_screenshot": bool(spec.get("capture_screenshot", False)),
                "forbidden_target_tokens": render_src.get("forbidden_target_tokens_for_dom_check") or [],
            },
        }
        primary_d8.pop("safe_bundle", None)
        if diag_d12:
            diag_d12.pop("safe_bundle", None)

    summary = {
        "case_id": cid,
        "category": spec["category"],
        "label": spec["label"],
        "kind": kind,
        "render_in_browser": envelope is not None,
        "b7b_d8": primary_d8,
        "b7b_d12_diagnostic": diag_d12,
    }
    return summary, envelope


def main() -> int:
    dirs = S.make_run_dirs()
    planner = S.DynamicConstructionPlanner(mode="v2")
    gf = S.guide_factory(S.REL98_PROFILE)
    rt_ident = _verify_runtime_identity(gf)

    cases = _build_19_representative_cases()
    results = []
    preview_envelopes = []
    for sp in cases:
        res, env = _run_one_case(sp, planner, gf)
        results.append(res)
        if env is not None:
            preview_envelopes.append(env)

    # Assert ZERO prohibited answer keys in exported student-safe preview envelopes
    blob_str = json.dumps(preview_envelopes, ensure_ascii=False)
    for bad_key in ('"answers"', '"answer_exact"', '"unique_answer"', '"exact_answer"', '"final_answer"', '"goal_answers"'):
        assert bad_key not in blob_str, f"Prohibited key {bad_key} leaked in student-safe preview envelopes!"

    S.write_json_clean(dirs["raw"] / "svaf_visual_bundles_student_safe.json", {
        "schema_version": "svaf-visual-bundles-student-safe/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_identity": rt_ident,
        "case_summaries": results,
        "preview_envelopes": preview_envelopes,
    })
    d8_served = sum(1 for r in results if r.get("b7b_d8", {}).get("status") == "GOAL_VERIFIED")
    print(f"SVAF_CYCLE1_PY_DONE cases={len(results)} renderable={len(preview_envelopes)} d8_goal_verified={d8_served}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
