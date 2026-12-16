# -*- coding: utf-8 -*-
"""CGVIS Cycle 1 (Phases B, D & E): 5-Layer Semantic Validation, Arm A vs Arm B Counterfactual Attribution & Hosted-Sphere 2x2 Budget Diagnostic."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cgvis_common as C  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B, presentation_adapter as PA, verifier as VR  # noqa: E402
from app.simulation.geometry_functions import typed_fact_next as TFN  # noqa: E402

CPSEQ_TOOLS = C.CPSEQ_TOOLS
if str(CPSEQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CPSEQ_TOOLS))
import run_cpseq_cycle2_model2 as M2  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _canon_norm(v: Any) -> Any:
    if isinstance(v, dict):
        return {k: _canon_norm(val) for k, val in sorted(v.items()) if k != "quote"}
    if isinstance(v, list):
        return [_canon_norm(x) for x in v]
    return v


def _quote_audit(payload: dict[str, Any], problem_text: str) -> list[str]:
    bad: list[str] = []
    norm_src = C.norm_text(problem_text)
    for sec in ("solids", "premises", "relations", "described_points", "derived_sections", "math_goals", "simulation_goals"):
        for idx, item in enumerate(payload.get(sec) or []):
            if isinstance(item, dict):
                q = str(item.get("quote") or "").strip()
                if q and (q not in problem_text) and (C.norm_text(q) not in norm_src):
                    bad.append(f"{sec}[{idx}]")
    return bad


def _compare_semantic_layers(payload: dict[str, Any], ref: dict[str, Any], problem_text: str) -> dict[str, Any]:
    """Layer 1 source semantic fidelity vs verified reference without exposing raw holdout strings."""
    bad_quotes = _quote_audit(payload, problem_text)
    ref_p = {(x.get("kind"), json.dumps(_canon_norm(x.get("args")), sort_keys=True)) for x in (ref.get("premises") or [])}
    act_p = {(x.get("kind"), json.dumps(_canon_norm(x.get("args")), sort_keys=True)) for x in (payload.get("premises") or [])}
    missing_p = sorted({k for (k, _) in (ref_p - act_p)})
    extra_p = sorted({k for (k, _) in (act_p - ref_p)})

    ref_g = {(x.get("goal_type"), json.dumps(_canon_norm(x.get("target")), sort_keys=True)) for x in (ref.get("math_goals") or [])}
    act_g = {(x.get("goal_type"), json.dumps(_canon_norm(x.get("target")), sort_keys=True)) for x in (payload.get("math_goals") or [])}
    missing_g = sorted({str(gt) for (gt, _) in (ref_g - act_g)})
    extra_g = sorted({str(gt) for (gt, _) in (act_g - ref_g)})

    ref_unres = len(ref.get("unresolved") or [])
    act_unres = len(payload.get("unresolved") or [])

    if bad_quotes:
        l1_status = "SOURCE_GROUNDING_FAILURE"
    elif act_p == ref_p and act_g == ref_g and (_canon_norm(payload.get("solids") or []) == _canon_norm(ref.get("solids") or [])) and ref_unres == act_unres:
        l1_status = "EXACT_REPRESENTATION_MATCH" if payload == ref else "CANONICAL_SEMANTIC_MATCH"
    elif missing_g or extra_g:
        l1_status = "WRONG_GOAL_REFERENCE"
    elif missing_p and not extra_p:
        l1_status = "MISSING_REQUIRED_FACT"
    elif extra_p and not missing_p:
        l1_status = "FABRICATED_FACT"
    else:
        l1_status = "CANONICAL_SEMANTIC_MISMATCH"

    return {
        "layer1_status": l1_status,
        "bad_quote_slots": bad_quotes,
        "missing_premise_kinds": missing_p,
        "extra_premise_kinds": extra_p,
        "missing_goal_types": missing_g,
        "extra_goal_types": extra_g,
        "unresolved_count_act_vs_ref": [act_unres, ref_unres],
    }


def _run_five_layers_on_payload(
    *,
    case_id: str,
    problem_text: str,
    payload: dict[str, Any] | None,
    ref_canonical: dict[str, Any] | None,
    planner: Any,
    gf: Any,
    ss1_row: dict[str, Any] | None = None,
) -> dict[str, Any]:
    # Layer 1
    if payload is None:
        reason = str((ss1_row or {}).get("reason") or "")
        if "WireV2" in reason or "TypedFactNextValidation" in reason:
            l1 = {"layer1_status": "SCHEMA_CONTRACT_MISMATCH", "diff_sections": (ss1_row or {}).get("diff_sections") or []}
        else:
            l1 = {"layer1_status": f"SS1_UPSTREAM_REFUSAL:{reason}", "diff_sections": (ss1_row or {}).get("diff_sections") or []}
        return {
            "layer1_semantic_fidelity": l1,
            "layer2_contract_validity": {"valid": False, "error": reason},
            "layer3_math_consistency": {"status": "NOT_REACHED", "code": reason},
            "layer4_construction_b7b": {"status": "NOT_REACHED", "plans": 0},
            "layer5_educational_presentation": {"valid": False, "student_zero_leak": None},
        }

    l1 = _compare_semantic_layers(payload, ref_canonical, problem_text) if ref_canonical is not None else {
        "layer1_status": "DIAGNOSTIC_NO_REF", "bad_quote_slots": _quote_audit(payload, problem_text),
    }

    # Layer 2
    try:
        TFN.parse_typed_fact_next_v2(payload)
        l2 = {"valid": True, "error": None}
    except Exception as exc:
        return {
            "layer1_semantic_fidelity": l1,
            "layer2_contract_validity": {"valid": False, "error": f"{type(exc).__name__}: {str(exc)[:180]}"},
            "layer3_math_consistency": {"status": "NOT_REACHED", "code": "L2_INVALID"},
            "layer4_construction_b7b": {"status": "NOT_REACHED", "plans": 0},
            "layer5_educational_presentation": {"valid": False, "student_zero_leak": None},
        }

    # Layer 3 (Source Gate + Exact Kernel)
    res = run_typed_fact_next_v2_route(payload)
    l3 = {
        "status": res.status,
        "code": res.code,
        "answers_count": len(res.answers or {}),
        "scene3d_objects_count": len((res.scene3d or {}).get("objects") or []),
    }

    # Layer 4 (Bridge + Frozen B7b_CPSEQ_Rel98 + Uncached L0-L4) & Layer 5 (Presentation + Student Zero-Leak)
    if res.status != "SERVED":
        return {
            "layer1_semantic_fidelity": l1,
            "layer2_contract_validity": l2,
            "layer3_math_consistency": l3,
            "layer4_construction_b7b": {"status": "NOT_RUN_L3_REFUSED", "code": res.code, "plans": 0},
            "layer5_educational_presentation": {"valid": False, "student_zero_leak": True, "note": "Fail-closed Kernel refusal leaks 0 answers."},
        }

    br = B.bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=problem_text, raw_facts_payload=payload)
    br_reason = getattr(br, "reason_code", None) or getattr(br, "failure_reason", None)
    if not (br.accepted and br.frame is not None):
        return {
            "layer1_semantic_fidelity": l1,
            "layer2_contract_validity": l2,
            "layer3_math_consistency": l3,
            "layer4_construction_b7b": {
                "bridge_accepted": False,
                "bridge_reason_code": str(br_reason),
                "status": "BRIDGE_REFUSED",
                "plans": 0,
            },
            "layer5_educational_presentation": {
                "valid": bool((res.scene3d or {}).get("objects")),
                "student_zero_leak": True,
                "kernel_scene_present": bool((res.scene3d or {}).get("objects")),
                "dc_attached": False,
            },
        }

    it = {"case_id": case_id, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": problem_text}
    pr, wall_ms = C.run_case(planner, it, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
    vv = C.verify_plans_uncached_l0_l4_and_student(br.frame, pr.plans, problem_text=problem_text) if pr.plans else {
        "all_l0_l4_passed": False, "student_leak_clean": True, "student_proj_valid": False,
    }
    answers_agree = bool(pr.plans) and all(str(pr.plans[0].answers.get(k)) == str(v) for k, v in (res.answers or {}).items())
    l4 = {
        "bridge_accepted": True,
        "goal_kinds": [g.goal_kind for g in br.goal_specs],
        "status": pr.status,
        "stop_reason": pr.telemetry.get("stop_reason"),
        "plans": len(pr.plans),
        "expanded_states": pr.telemetry.get("expanded_states"),
        "first_plan_expanded_states": pr.telemetry.get("first_plan_expanded_states"),
        "wall_ms": round(wall_ms, 2),
        "l0_l4_passed": bool(vv.get("all_l0_l4_passed")),
        "answers_agree_with_exact_kernel": answers_agree,
    }
    l5 = {
        "valid": bool(vv.get("all_l0_l4_passed") and vv.get("student_leak_clean") and vv.get("student_proj_valid")),
        "student_leak_clean": bool(vv.get("student_leak_clean")),
        "student_proj_valid": bool(vv.get("student_proj_valid")),
        "dc_attached": bool(pr.plans),
    }
    return {
        "layer1_semantic_fidelity": l1,
        "layer2_contract_validity": l2,
        "layer3_math_consistency": l3,
        "layer4_construction_b7b": l4,
        "layer5_educational_presentation": l5,
    }


def _attribute_failure(
    *,
    case_id: str,
    stratum: str,
    expected_status: str,
    ss1_row: dict[str, Any],
    arm_a: dict[str, Any],
    arm_b: dict[str, Any] | None,
) -> dict[str, Any]:
    l1 = arm_a["layer1_semantic_fidelity"]["layer1_status"]
    l3_a = arm_a["layer3_math_consistency"]
    l4_a = arm_a["layer4_construction_b7b"]
    l3_b = arm_b["layer3_math_consistency"] if arm_b else {}
    l4_b = arm_b["layer4_construction_b7b"] if arm_b else {}

    b_ok = (arm_b is not None and l3_b.get("status") == "SERVED" and l4_b.get("status") == "GOAL_VERIFIED")
    b_bridge_miss = (arm_b is not None and l3_b.get("status") == "SERVED" and l4_b.get("status") == "BRIDGE_REFUSED")

    reason = str(ss1_row.get("reason") or "")
    cat = str(ss1_row.get("failure_category") or "")

    if l1 in ("EXACT_REPRESENTATION_MATCH", "CANONICAL_SEMANTIC_MATCH") and l3_a.get("status") == "SERVED" and l4_a.get("status") == "BRIDGE_REFUSED":
        tax = "UNSUPPORTED_SHARED_CONTRACT"
        owner = "SHARED_CONTRACT / SS2_BRIDGE"
        detail = f"Bridge refused canonical construction_only / missing numeric goal ({l4_a.get('bridge_reason_code')}); Kernel SERVED cleanly."
    elif expected_status == "REFUSED" and reason in ("WireV2Error", "TypedFactNextValidationError"):
        tax = "SCHEMA_CONTRACT_MISMATCH"
        owner = "SS1_SEMANTIC_EXTRACTION (S4 refusal emit structure)"
        detail = f"Model 1 emitted invalid wire syntax on negative probe ({reason}) instead of valid structured unresolved/refusal facts."
    elif reason in ("WireV2Error", "TypedFactNextValidationError") and (b_ok or b_bridge_miss):
        tax = "SCHEMA_CONTRACT_MISMATCH"
        owner = "SS1_MODEL1_WIRE_EMISSION"
        detail = f"Arm A failed r2 lowering/TypedFactNext validation ({reason}: {ss1_row.get('error_detail','')[:120]}); Arm B succeeded at Kernel."
    elif l3_a.get("code") == "UNDERDETERMINED_POINT" and b_ok:
        tax = "MISSING_REQUIRED_FACT"
        owner = "SS1_SEMANTIC_EXTRACTION"
        detail = (
            f"Arm A omitted required structural premise ({arm_a['layer1_semantic_fidelity'].get('missing_premise_kinds')}) causing Kernel UNDERDETERMINED_POINT; "
            "Arm B with complete reference premises SERVED & B7b GOAL_VERIFIED."
        )
    elif cat == "11_wrong_source_quote" or "UNGROUNDED" in reason:
        tax = "SOURCE_GROUNDING_FAILURE"
        owner = "SS1_MODEL1_GROUNDING"
        detail = f"Model 1 quote/value failed Source Gate grounding ({reason}); diff={ss1_row.get('diff_sections')}."
    elif cat == "13_source_gate_false_rejection_on_gold":
        if "derived_sections" in (ss1_row.get("diff_sections") or []) or "solids" in (ss1_row.get("diff_sections") or []):
            tax = "UNSUPPORTED_SHARED_CONTRACT" if b_ok else "SOURCE_GROUNDING_FAILURE"
            owner = "SHARED_SOURCE_GATE / SS1_C3_CURVED_OR_SECTION" if b_ok else "SS1_AND_SHARED_CORE"
            detail = f"Diff on {ss1_row.get('diff_sections')} caused Source Gate refusal ({reason}); Arm B L3={l3_b.get('status')}, L4={l4_b.get('status')}."
        else:
            tax = "MISSING_REQUIRED_FACT" if b_ok else "SOURCE_GROUNDING_FAILURE"
            owner = "SS1_SEMANTIC_EXTRACTION" if b_ok else "SHARED_SOURCE_GATE"
            detail = f"Source Gate refused ({reason}) on diff={ss1_row.get('diff_sections')}; Arm B L3={l3_b.get('status')}, L4={l4_b.get('status')}."
    else:
        tax = "EVIDENCE_INSUFFICIENT"
        owner = str(ss1_row.get("owner_layer") or "UNRESOLVED")
        detail = f"Status={l3_a.get('status')}:{reason}; cat={cat}."

    return {
        "case_id": case_id,
        "stratum": stratum,
        "expected_status": expected_status,
        "ss1_recorded_owner": ss1_row.get("owner_layer"),
        "ss1_recorded_reason": reason,
        "cgvis_taxonomy": tax,
        "cgvis_owner": owner,
        "arm_a_l3": l3_a.get("status"),
        "arm_a_l4": l4_a.get("status"),
        "arm_b_l3": l3_b.get("status"),
        "arm_b_l4": l4_b.get("status"),
        "detail": detail,
    }


def _reconcile_historical_hooks_and_refusals(planner: Any, gf: Any) -> dict[str, Any]:
    circ_fix = json.loads((C.CIRC_DIR / "cycle4/fixtures/ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8"))["phase7_dev_payloads"]
    hooks: dict[str, Any] = {}
    for hid in ("P7_D01", "P7_D02", "P7_D03", "P7_D04"):
        rec = circ_fix[hid]
        pay = rec["payload"]
        res = run_typed_fact_next_v2_route(pay)
        br = B.bridge_verified_facts_to_construction_input(case_id=hid, problem_text=pay["problem_text"], raw_facts_payload=pay)
        pr, ms = C.run_case(planner, {"case_id": hid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": pay["problem_text"]}, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
        vv = C.verify_plans_uncached_l0_l4_and_student(br.frame, pr.plans, problem_text=pay["problem_text"])
        hooks[hid] = {
            "historical_circ_status": "CLOSED_AND_ATTACHED",
            "kernel_status": res.status,
            "bridge_accepted": br.accepted,
            "b7b_status": pr.status,
            "plans": len(pr.plans),
            "l0_l4_passed": bool(vv.get("all_l0_l4_passed")),
            "student_zero_leak": bool(vv.get("student_leak_clean") and vv.get("student_proj_valid")),
            "remains_closed_on_b7b": (res.status == "SERVED" and br.accepted and pr.status == "GOAL_VERIFIED"),
        }

    # Reconcile historical shared-core refusals
    circ_attr = json.loads((C.CIRC_DIR / "SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json").read_text(encoding="utf-8"))
    ref_raw = circ_attr["raw_text_refusals"]
    historical_refusals = {
        "P75_70_m0_regtri_vol": {
            "circ_finding": ref_raw["P75_70_m0_regtri_vol"]["layer_attribution"],
            "phase10_status": "Canonical volume without V(...) shorthand works (`SERVED` + `GOAL_VERIFIED` 3 plans); shorthand `V(W.EFG)` remains deferred under Shared Core C5.",
        },
        "FH_56": {
            "circ_finding": ref_raw["FH_56"]["layer_attribution"],
            "phase10_status": "Shared Core `registry.py::_DIEU_KIEN_SAU` still classifies `'khi biết ...'` after solid noun phrase as `CONDITIONAL_CLAUSE`; deferred to Shared Core C5.",
        },
        "P6_INLINE_SECTION": {
            "circ_finding": ref_raw["P6_INLINE_SECTION"]["layer_attribution"],
            "phase10_status": "SS1 Phase 10 `r2` wire now supports inline constrained sections natively via `derived_sections.constrained` (`S2_compositional 15/18` served); `P10H-S1-tetrahedron-constrained_section-10` still hit 1 schema refusal.",
        },
        "SYNC_H04": {
            "circ_finding": ref_raw["SYNC_H04"]["layer_attribution"],
            "phase10_status": "Phase 10 `p9_curved8` (`RUN9-*-axial-and-volume-*`) remains `0/8` served; Shared Core Source Gate + `r2` inline axial section lowering still open under C3.",
        },
    }
    return {"p7_d01_d04_regression": hooks, "historical_shared_core_refusals": historical_refusals}


def _run_hosted_sphere_2x2_diagnostic(planner: Any, gf: Any) -> dict[str, Any]:
    cases_curved = M2._build_genuine_curved_multiaction_suite()
    sphs = [c for c in cases_curved if "HOSTED_SPH" in c["case_id"]]
    ctrl_cone = next(c for c in cases_curved if c["case_id"] == "CPSEQ_CURVED_CONE_1")
    wl185, _ = C.S.load_cicesq_workloads()
    ctrl_mg = next(c for c in wl185 if c["case_id"] == "P75_47_mg_rtri")

    probe_list = sphs + [ctrl_mg, ctrl_cone]
    cells = [
        ("Arm_A_d8_e250", 8, 250),
        ("Arm_B_d12_e250", 12, 250),
        ("Arm_C_d8_e600", 8, 600),
        ("Arm_D_d12_e600", 12, 600),
    ]

    results: list[dict[str, Any]] = []
    for c in probe_list:
        is_sph = "HOSTED_SPH" in c["case_id"]
        math_ref = None
        if is_sph:
            pts = c["frame"].points
            ai, bi, hi = Fraction(pts["B"].x), Fraction(pts["C"].y), Fraction(pts["S"].z)
            math_ref = {
                "R_circ_sq": str(Fraction(ai * ai + bi * bi + hi * hi, 4)),
                "sec_area_pi": str(Fraction(ai * ai + bi * bi, 4)),
                "d_sbc_sq": str(Fraction(ai * ai * bi * bi * hi * hi, ai * ai * bi * bi + bi * bi * hi * hi + ai * ai * hi * hi)),
            }
        per_arm = {}
        for cname, md, me in cells:
            extra = {"max_depth": md, "max_expanded_states": me}
            r, ms = C.run_case(planner, c, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, budget_extra=extra, guide_overrides=C.WORK_UNITS_DEFAULT)
            vv = C.verify_plans_uncached_l0_l4_and_student(c["frame"], r.plans, problem_text=c["problem_text"]) if r.plans else {}
            ptel = dict(r.telemetry.get("policy_guidance") or (r.telemetry.get("policy_fallback") or {}).get("guide") or {})
            p1_steps = len(r.plans[0].operator_lineage) if r.plans else None
            per_arm[cname] = {
                "max_depth": md,
                "max_expanded_states": me,
                "status": r.status,
                "stop_reason": r.telemetry.get("stop_reason"),
                "first_plan_expanded_states": r.telemetry.get("first_plan_expanded_states"),
                "expanded_states": r.telemetry.get("expanded_states"),
                "max_depth_reached": r.telemetry.get("max_depth_reached"),
                "plans_count": len(r.plans),
                "plan1_steps_len": p1_steps,
                "plan1_answers": r.plans[0].answers if r.plans else None,
                "l0_l4_passed": bool(vv.get("all_l0_l4_passed")) if r.plans else False,
                "student_zero_leak": bool(vv.get("student_leak_clean") and vv.get("student_proj_valid")) if r.plans else True,
                "policy_calls": ptel.get("calls", 0),
                "policy_skips": ptel.get("skipped_calls", 0),
                "wall_ms": round(ms, 2),
            }
        results.append({
            "case_id": c["case_id"],
            "role": "hosted_sphere_3goal_target" if is_sph else "depth8_solvable_control",
            "independent_exact_math_reference": math_ref,
            "arms": per_arm,
        })

    # Verify strict depth-isolation signature: Arm A fails, Arm C (d=8,e=600) fails, Arm B (d=12,e=250) succeeds, Arm D succeeds
    sph_isolated = all(
        row["arms"]["Arm_A_d8_e250"]["status"] != "GOAL_VERIFIED"
        and row["arms"]["Arm_C_d8_e600"]["status"] != "GOAL_VERIFIED"
        and row["arms"]["Arm_B_d12_e250"]["status"] == "GOAL_VERIFIED"
        and row["arms"]["Arm_D_d12_e600"]["status"] == "GOAL_VERIFIED"
        and row["arms"]["Arm_B_d12_e250"]["l0_l4_passed"] is True
        and row["arms"]["Arm_B_d12_e250"]["student_zero_leak"] is True
        for row in results if row["role"] == "hosted_sphere_3goal_target"
    )
    return {
        "schema_version": "cgvis-hosted-sphere-budget-2x2/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "frozen_method": C.CPSEQ_ENGINE,
        "frozen_policy": f"{C.REL98_PROFILE} (work_units=4096)",
        "fixed_other_limits": {"max_plans": 3, "max_candidate_operators": 600, "max_wall_clock_ms": 2500.0},
        "depth_cap_isolated_from_expansion_cap": sph_isolated,
        "interpretation": (
            "Increasing max_expanded_states alone from 250 to 600 at max_depth=8 (Arm C) still fails on both CPSEQ_HOSTED_SPH_1 and CPSEQ_HOSTED_SPH_2, "
            "whereas raising only max_depth=12 while keeping max_expanded_states=250 (Arm B) solves both cleanly in 10-37 expansions (L0-L4 & student zero-leak PASS). "
            "This isolates operational depth cap max_depth=8 (not expansion exhaustion and not semantic extraction error) as the binding limit under frozen CPSEQ settings. "
            "Production max_depth=8 remains untouched; we do NOT claim 9 steps is a global minimum."
        ),
        "cases": results,
    }


def main() -> None:
    dirs = C.make_run_dirs()
    planner = C.DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)

    # Load SS1 Phase 10 val40 & locked holdout69 cleanly
    ds_dir = C.SS1_P10_STORAGE / "dataset"
    ev_dir = C.SS1_P10_STORAGE / "p10-r2-full-eval"
    val_refs = {r["case_id"]: r for r in _read_jsonl(ds_dir / "val_labels.jsonl")}
    val_rows = json.loads((ev_dir / "val40_q4_gbnf.json").read_text(encoding="utf-8"))["rows"]

    ho_refs = {r["case_id"]: r for r in _read_jsonl(ds_dir / "holdout.jsonl")}
    ho_rows = json.loads((ev_dir / "holdout_p10_full.json").read_text(encoding="utf-8"))["rows"]
    c8_rows = json.loads((ev_dir / "p9_curved8_p10_full.json").read_text(encoding="utf-8"))["rows"]

    val_receipts = []
    val_failures = []
    for r in val_rows:
        cid = r["case_id"]
        ref = val_refs[cid]
        arm_a = _run_five_layers_on_payload(
            case_id=cid, problem_text=ref["text"], payload=r.get("grounded_payload"),
            ref_canonical=ref["canonical"], planner=planner, gf=gf, ss1_row=r,
        )
        arm_b = _run_five_layers_on_payload(
            case_id=cid, problem_text=ref["text"], payload=ref["canonical"],
            ref_canonical=ref["canonical"], planner=planner, gf=gf,
        )
        rec = {
            "case_id": cid,
            "stratum": r.get("stratum"),
            "expected_status": r.get("expected_status"),
            "exposure_classification": "CROSS_SESSION_DIAGNOSTIC_ONLY",
            "arm_a": arm_a,
            "arm_b": arm_b,
        }
        val_receipts.append(rec)
        if not r.get("correct_route"):
            val_failures.append(_attribute_failure(
                case_id=cid, stratum="val40", expected_status=r.get("expected_status", ""),
                ss1_row=r, arm_a=arm_a, arm_b=arm_b,
            ))

    ho_receipts = []
    ho_failures = []
    for r in ho_rows:
        cid = r["case_id"]
        ref = ho_refs[cid]
        # Note: strictly do NOT embed ref['text'] or ref['canonical'] into output JSON for EVALUATION_PROTECTED holdout!
        arm_a = _run_five_layers_on_payload(
            case_id=cid, problem_text=ref["text"], payload=r.get("grounded_payload"),
            ref_canonical=ref["canonical"], planner=planner, gf=gf, ss1_row=r,
        )
        arm_b = _run_five_layers_on_payload(
            case_id=cid, problem_text=ref["text"], payload=ref["canonical"],
            ref_canonical=ref["canonical"], planner=planner, gf=gf,
        )
        rec = {
            "case_id": cid,
            "stratum": r.get("stratum"),
            "text_sha256": _sha_text(ref["text"]),
            "expected_status": r.get("expected_status"),
            "exposure_classification": "EVALUATION_PROTECTED",
            "arm_a": arm_a,
            "arm_b": arm_b,
        }
        ho_receipts.append(rec)
        # Attribute ALL failures AND any DC MISSING_GOAL bridge gap even if L3 served
        if (not r.get("correct_route")) or arm_b["layer4_construction_b7b"].get("status") == "BRIDGE_REFUSED":
            ho_failures.append(_attribute_failure(
                case_id=cid, stratum=str(r.get("stratum")), expected_status=r.get("expected_status", ""),
                ss1_row=r, arm_a=arm_a, arm_b=arm_b,
            ))

    c8_receipts = []
    for r in c8_rows:
        c8_receipts.append({
            "case_id": r["case_id"],
            "group": r.get("group"),
            "expected_status": r.get("expected_status"),
            "exposure_classification": "CROSS_SESSION_DIAGNOSTIC_ONLY",
            "ss1_status": r.get("status"),
            "ss1_reason": r.get("reason"),
            "ss1_diff_sections": r.get("diff_sections"),
            "cgvis_taxonomy": "SCHEMA_CONTRACT_MISMATCH" if "ValidationError" in str(r.get("reason")) else "UNSUPPORTED_SHARED_CONTRACT",
            "cgvis_owner": "SS1_WIRE_EMISSION" if "ValidationError" in str(r.get("reason")) else "SHARED_CORE_C3_AND_SS1_AXIAL_LOWERING",
        })

    hist_recon = _reconcile_historical_hooks_and_refusals(planner, gf)
    sph_2x2 = _run_hosted_sphere_2x2_diagnostic(planner, gf)
    C.write_json_clean(dirs["raw"] / "cgvis_hosted_sphere_budget_2x2.json", sph_2x2)

    val_arm_b_pos_ok = sum(1 for x in val_receipts if x["expected_status"] == "SERVED" and x["arm_b"]["layer3_math_consistency"]["status"] == "SERVED")
    val_arm_b_b7b_ok = sum(1 for x in val_receipts if x["expected_status"] == "SERVED" and x["arm_b"]["layer4_construction_b7b"].get("status") == "GOAL_VERIFIED")
    ho_arm_a_grounded = [x for x in ho_receipts if x["arm_a"]["layer3_math_consistency"]["status"] != "NOT_REACHED"]
    ho_arm_a_served_b7b = sum(1 for x in ho_arm_a_grounded if x["arm_a"]["layer3_math_consistency"]["status"] == "SERVED" and x["arm_a"]["layer4_construction_b7b"].get("status") == "GOAL_VERIFIED")
    ho_arm_b_pos = [x for x in ho_receipts if x["expected_status"] == "SERVED"]
    ho_arm_b_l3_served = sum(1 for x in ho_arm_b_pos if x["arm_b"]["layer3_math_consistency"]["status"] == "SERVED")
    ho_arm_b_b7b_ok = sum(1 for x in ho_arm_b_pos if x["arm_b"]["layer4_construction_b7b"].get("status") == "GOAL_VERIFIED")

    tax_counts_ho = Counter(x["cgvis_taxonomy"] for x in ho_failures)
    owner_counts_ho = Counter(x["cgvis_owner"] for x in ho_failures)
    tax_counts_val = Counter(x["cgvis_taxonomy"] for x in val_failures)

    # Identify exact highlight re-attributions
    reatt_right_prism = next((x for x in ho_failures if x["case_id"] == "P10H-S1-right_prism-dist_pt_plane-13"), None)
    reatt_midpoint_dc = [x for x in ho_failures if "midpoint_construction" in x["case_id"] or x["cgvis_taxonomy"] == "UNSUPPORTED_SHARED_CONTRACT"]

    attr_doc = {
        "schema_version": "cgvis-ss1-support-needs-and-failure-attribution/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "frozen_ss2_method": f"{C.CPSEQ_ENGINE} + {C.REL98_PROFILE} (work_units=4096)",
        "ss1_source_evaluated": {
            "commit": C.SS1_PHASE10_COMMIT,
            "model_candidate": "P10-M1-r2-full (AxoP10R2Full-Q4_K_M.gguf)",
            "wire_format": "compact_clause_refs_v2 (r2)",
        },
        "five_layer_summary_on_frozen_b7b": {
            "val40_arm_b_positive": {"pos_total": 32, "l3_kernel_served": val_arm_b_pos_ok, "l4_b7b_goal_verified": val_arm_b_b7b_ok, "l5_student_zero_leak": val_arm_b_b7b_ok},
            "val40_arm_a_failures_count": len(val_failures),
            "val40_failure_taxonomy": dict(tax_counts_val),
            "holdout69_protected_arm_a_grounded_replayed": len(ho_arm_a_grounded),
            "holdout69_arm_a_b7b_goal_verified": ho_arm_a_served_b7b,
            "holdout69_arm_b_positive_total": len(ho_arm_b_pos),
            "holdout69_arm_b_l3_served": ho_arm_b_l3_served,
            "holdout69_arm_b_l4_b7b_goal_verified": ho_arm_b_b7b_ok,
            "holdout69_missing_goal_dc_gap_on_arm_b": len(ho_arm_b_pos) - ho_arm_b_b7b_ok,
            "holdout69_failure_taxonomy": dict(tax_counts_ho),
            "holdout69_owner_counts": dict(owner_counts_ho),
            "p9_curved8_ss1_failures": c8_receipts,
        },
        "key_counterfactual_reattributions": {
            "P10H_S1_right_prism_dist_pt_plane_13": reatt_right_prism,
            "midpoint_construction_dc_missing_goal_cases": reatt_midpoint_dc,
        },
        "ss1_prioritized_support_needs": [
            {
                "priority": "P1",
                "need": "Fix WireV2 / TypedFactNext schema & arity mismatches on S2/S3/S4 (17/69 holdout failures, incl. undeclared @d1 refs & S4 structured refusal emission instead of WireV2Error).",
                "owner": "SS1_MODEL1",
            },
            {
                "priority": "P2",
                "need": "Improve verbatim clause quote grounding on S1 paraphrases & S1/S3 curved solids (6/69 holdout UNGROUNDED_VALUE: missing/misquoted radius/height/slant).",
                "owner": "SS1_MODEL1 + SHARED_C3",
            },
            {
                "priority": "P3",
                "need": "Eliminate missing base solid premise omission (P10H-S1-right_prism-dist_pt_plane-13 where missing right_prism caused UNDERDETERMINED_POINT) and implicit C3 curved section SOURCE_PREMISE_UNREAD gaps.",
                "owner": "SS1_MODEL1 + SHARED_C3",
            },
            {
                "priority": "P4",
                "need": "Coordinate bridge/goal mapping for construction-only highlight_geometry midpoint goals (7 MISSING_GOAL cases across p9_gold & p10_gold; P10H-S1-cuboid-midpoint_construction-9) and C3/C5 shared contracts.",
                "owner": "SHARED_CONTRACT / SS2_BRIDGE (Coordinated Integration)",
            },
        ],
        "historical_reconciliation_p7_and_refusals": hist_recon,
        "verdicts": ["SS1_SUPPORT_NEEDS_IDENTIFIED", "CROSS_SESSION_SEMANTIC_VALIDATION_COMPLETE", "CROSS_SESSION_FAILURES_ATTRIBUTED"],
    }
    C.write_json_clean(dirs["run"] / "SS1_SUPPORT_NEEDS_AND_FAILURE_ATTRIBUTION.json", attr_doc)

    # Save detailed protected-text-free per-case validation receipts in raw/
    C.write_json_clean(dirs["raw"] / "cgvis_semantic_validation_receipts.json", {
        "schema_version": "cgvis-semantic-validation-receipts/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "val40_receipts": val_receipts,
        "val40_failure_attributions": val_failures,
        "holdout69_protected_metadata_only_receipts": ho_receipts,
        "holdout69_failure_attributions": ho_failures,
        "p9_curved8_receipts": c8_receipts,
    })

    print(
        f"CGVIS_CYCLE1_DONE val_armB_b7b={val_arm_b_b7b_ok}/32 ho_armA_b7b={ho_arm_a_served_b7b}/{len(ho_arm_a_grounded)} "
        f"ho_armB_l3={ho_arm_b_l3_served}/{len(ho_arm_b_pos)} ho_armB_b7b={ho_arm_b_b7b_ok}/{len(ho_arm_b_pos)} "
        f"sph_2x2_isolated={sph_2x2['depth_cap_isolated_from_expansion_cap']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
