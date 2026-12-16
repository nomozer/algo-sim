# -*- coding: utf-8 -*-
"""Generate CRPF backend provenance, reasoning, pedagogical quality, multiplan, and 22-sample audit reports."""
from __future__ import annotations

import json
from typing import Any

import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app.simulation.construction import bridge as B, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import (  # noqa: E402
    validate_construction_continuity,
)


def _trace_row(cid: str, label: str, source_set: str, steps: list[dict[str, Any]], sc: dict[str, Any], ans: dict[str, str], extras: dict[str, Any]) -> dict[str, Any]:
    return {
        "case_id": cid,
        "label": label,
        "source_set": source_set,
        "step_count": len(steps),
        "answers": ans,
        "steps": [
            {
                "step_index": st.get("step_index"),
                "created_ids": list(st.get("created_ids") or ()),
                "visible_ids": list(st.get("visible_ids") or ()),
                "learner_text": str(st.get("learner_text") or ""),
                "pedagogical_subtitle": st.get("pedagogical_subtitle"),
                "justification_text": st.get("justification_text"),
            }
            for st in steps
        ],
        **extras,
    }


def main() -> int:
    C.make_run_dirs()
    planner = C.DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    bd = C.SearchBudget(**C.BUDGET_COMMON, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE])

    before_path = C.CRPF_WORK_ROOT / "before_snapshots" / "before_21_traces.json"
    before_data = json.loads(before_path.read_text(encoding="utf-8")) if before_path.exists() else {}
    before_by_id = (
        {r["case_id"]: r for r in before_data["cases"]}
        if isinstance(before_data, dict) and "cases" in before_data
        else (before_data if isinstance(before_data, dict) else {})
    )

    provenance_rows: list[dict[str, Any]] = []
    pedagogical_rows: list[dict[str, Any]] = []
    multiplan_rows: list[dict[str, Any]] = []
    before_after_diffs: list[dict[str, Any]] = []

    all_specs = [
        *[{**sp, "source_set": "ucpfsq_22"} for sp in CR.build_22_acceptance_cases()],
        *[{"case_id": sp["case_id"], "family_bucket": sp["family_bucket"], "label": sp["label"], "kind": "workload", "item": {"frame": sp["frame"], "goal_specs": sp["goal_specs"]}, "problem_text": sp["frame"].problem_text, "source_set": "crpf_generalization_12"} for sp in CR.build_12_generalization_cases()],
    ]

    for sp in all_specs:
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
                provenance_rows.append({"case_id": cid, "source_set": sp["source_set"], "renderable": False, "status": "BRIDGE_REFUSED", "bridge_code": str(br.source_gate_code)})
                pedagogical_rows.append({"case_id": cid, "source_set": sp["source_set"], "renderable": False, "status": "BRIDGE_REFUSED", "bridge_code": str(br.source_gate_code), "total_score": None})
                continue
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]

        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"{cid} failed: {pr.status}"
        raw_bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        raw0 = raw_bundle["plans"][0]["scene3d"]
        vr = verify_full_proof_and_scene(pr.best_plan.proof_graph, fr.chart_metric, scene3d=raw0, strict_node_replay=True)
        cont = validate_construction_continuity(raw0)
        mp_val = PA.validate_multiplan_switching(fr, pr.plans)
        target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))
        ctx = build_edit_context_from_plan_result(
            problem_id=cid,
            problem_text=pt,
            structural_family=str(sp.get("family_bucket") or "geometry"),
            frame=fr,
            goal_specs=gs,
            plan_result=pr,
        )
        first_sid = str(ctx.presentation_graph.steps[0].step_id) if getattr(ctx.presentation_graph, "steps", None) else "pstep_0"
        edit_ok = inspect_step_editability(ctx, first_sid) is not None

        q = CR.score_scene_crpf_quality(
            case_id=cid,
            problem_text=pt,
            frame=fr,
            scene3d=raw0,
            student_zero_leak=bool(aud["valid"]),
            multiplan_valid=bool(mp_val["valid"]),
            editability_ok=edit_ok,
        )
        steps = list((raw0.get("formation") or {}).get("steps") or ())
        crpf_chk = q["crpf_checks"]

        provenance_rows.append({
            "case_id": cid,
            "source_set": sp["source_set"],
            "renderable": True,
            "l4_passed": bool(vr.passed),
            "continuity_issue_count": len(cont),
            "provenance_valid": crpf_chk["provenance_valid"],
            "point_count": crpf_chk["point_count"],
            "free_representative_points": crpf_chk["free_representative_points"],
            "uniquely_determined_points": crpf_chk["uniquely_determined_points"],
            "point_provenance_table": [
                {
                    "id": o["id"],
                    "notation": o.get("notation"),
                    **(o.get("point_provenance") or {}),
                }
                for o in raw0.get("objects", ())
                if o.get("type") == "point3"
            ],
        })
        pedagogical_rows.append({
            "source_set": sp["source_set"],
            "family_bucket": sp.get("family_bucket"),
            "label": sp.get("label"),
            "renderable": True,
            "l4_passed": bool(vr.passed),
            "student_zero_leak": bool(aud["valid"]),
            "editability_ok": edit_ok,
            "plans_count": len(pr.plans),
            **q,
        })

        if len(pr.plans) > 1:
            multiplan_rows.append({
                "case_id": cid,
                "source_set": sp["source_set"],
                "plans_count": len(pr.plans),
                "multiplan_valid": bool(mp_val["valid"]),
                "unique_answer": mp_val.get("unique_answer"),
                "answer_parity_verified": bool(mp_val.get("answer_parity_verified")),
                "plans": [
                    {
                        "plan_rank": i + 1,
                        "method_label": pb.get("method_label"),
                        "alternative_method_classification": pb.get("alternative_method_classification"),
                        "step_count": pb.get("step_count"),
                        "auxiliary_count": pb.get("auxiliary_count"),
                        "answer": pb.get("answer"),
                    }
                    for i, pb in enumerate(raw_bundle["plans"])
                ],
            })

        if cid in before_by_id:
            b_row = before_by_id[cid]
            b_steps = [str(s.get("learner_text") or s.get("text") or "") for s in (b_row.get("steps") or ())]
            a_steps = [str(s.get("learner_text") or "") for s in steps]
            b_created = [list(s.get("created_ids") or ()) for s in (b_row.get("steps") or ())]
            a_created = [list(s.get("created_ids") or ()) for s in steps]
            if b_steps != a_steps or b_created != a_created:
                before_after_diffs.append({
                    "case_id": cid,
                    "before_step_count": len(b_steps),
                    "after_step_count": len(a_steps),
                    "before_created": b_created,
                    "after_created": a_created,
                    "before_texts": b_steps,
                    "after_texts": a_steps,
                })

    # Audit 22 official frontend samples
    sample_envs = CR.build_22_sample_envelopes()
    sample_audit_rows: list[dict[str, Any]] = []
    for senv in sample_envs:
        sid = str(senv["ucp_meta"]["case_id"])
        sc = senv["scene3d"]
        steps = list((sc.get("formation") or {}).get("steps") or ())
        events = list(sc.get("events") or ())
        prose = [
            *[str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")],
            *[str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")],
        ]
        boiler_hits = [p for p in prose if p and UR._BOILERPLATE_RE.search(p)]
        banned_hits = [p for p in prose if p and CR._BANNED_CRPF_RE.search(p)]
        mono_ok, mono_issues = UR.ER._check_monotonic_and_no_future(sc)
        aux_objs = [o["id"] for o in sc.get("objects", ()) if o.get("auxiliary") or o.get("is_auxiliary") or ("auxiliary" in (o.get("display_group") or ()))]
        sample_audit_rows.append({
            "sample_id": sid,
            "source_file": senv["ucp_meta"]["source_file"],
            "step_count": len(steps),
            "monotonic_ok": mono_ok,
            "mono_issues": mono_issues,
            "boilerplate_hits": len(boiler_hits),
            "banned_phrase_hits": len(banned_hits),
            "auxiliary_object_count": len(aux_objs),
            "auxiliary_object_ids": aux_objs,
        })

    rend_prov = [r for r in provenance_rows if r.get("renderable")]
    rend_ped = [r for r in pedagogical_rows if r.get("renderable")]

    rep_prov = {
        "schema_version": "crpf-point-provenance-reasoning/1",
        "ucpfsq_renderable_count": sum(1 for r in rend_prov if r["source_set"] == "ucpfsq_22"),
        "generalization_count": sum(1 for r in rend_prov if r["source_set"] == "crpf_generalization_12"),
        "boundary_preserved_count": sum(1 for r in provenance_rows if not r.get("renderable")),
        "all_provenance_valid": all(r["provenance_valid"] for r in rend_prov),
        "all_l4_passed": all(r["l4_passed"] for r in rend_prov),
        "all_continuity_zero": all(r["continuity_issue_count"] == 0 for r in rend_prov),
        "multiplan_cases_count": len(multiplan_rows),
        "all_multiplan_valid": all(r["multiplan_valid"] and r["answer_parity_verified"] for r in multiplan_rows),
        "before_after_prose_diff_count": len(before_after_diffs),
        "before_after_diffs": before_after_diffs,
        "cases": provenance_rows,
        "multiplan_audit": multiplan_rows,
    }
    rep_ped = {
        "schema_version": "crpf-pedagogical-quality-generalization/1",
        "total_evaluated_entries": len(pedagogical_rows) + len(sample_audit_rows),
        "renderable_generated_count": len(rend_ped),
        "official_samples_count": len(sample_audit_rows),
        "all_generated_20_of_20": all(r["total_score"] == 20 for r in rend_ped),
        "all_zero_student_leak": all(r["student_zero_leak"] for r in rend_ped),
        "all_zero_banned_phrases": all(len(r["crpf_checks"]["banned_phrase_hits"]) == 0 for r in rend_ped),
        "all_samples_clean": all(s["monotonic_ok"] and s["boilerplate_hits"] == 0 and s["banned_phrase_hits"] == 0 for s in sample_audit_rows),
        "generated_cases": pedagogical_rows,
        "official_samples": sample_audit_rows,
    }
    C.write_json_clean(C.RUN_DIR / "POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json", rep_prov)
    C.write_json_clean(C.RUN_DIR / "PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json", rep_ped)
    print(
        json.dumps(
            {
                "rend_prov": len(rend_prov),
                "all_provenance_valid": rep_prov["all_provenance_valid"],
                "all_multiplan_valid": rep_prov["all_multiplan_valid"],
                "all_generated_20_of_20": rep_ped["all_generated_20_of_20"],
                "all_samples_clean": rep_ped["all_samples_clean"],
                "before_after_diffs": len(before_after_diffs),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
