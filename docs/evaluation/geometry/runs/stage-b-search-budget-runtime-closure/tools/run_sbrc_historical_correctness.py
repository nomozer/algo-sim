# -*- coding: utf-8 -*-
"""SBRC — development + historical correctness/preservation pass (frozen CICESQ RC vs locked Stage-B candidate).

Pools: CICESQ dev-185, SGCCI Holdout-150, CICESQ Fresh-64 (exposed; regression role only).
For every case and both arms: plan, compile the multiplan Scene3D bundle, replay EVERY plan uncached through L0-L4
(`strict_node_replay=True, replay_cache=None`), validate the `student-construction-bundle/1` projection against all plan answers,
and compare the candidate to the frozen RC: Stage-A identity (first-plan expansions + first-plan footprint), plan loss,
method-signature loss, and exact-answer agreement for identical plan footprints. Guide timing is made deterministic
(max_call_ms=60000) on both arms so that differences can only come from the Stage-B controller.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

from app.simulation.construction.planner import _plan_footprint  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _method_theorem_family, canonical_method_signature_v2, compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle, validate_projected_student_bundle,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

OUT = C.RUN_DIR / "raw/historical_correctness_pass.json"


def _ans(p: Any) -> str:
    return json.dumps({"a": {k: str(v) for k, v in (p.answers or {}).items()}, "x": str(getattr(p, "answers_exact", None) or getattr(p, "answer_exact", None))}, sort_keys=True, ensure_ascii=False)


def evaluate(planner: Any, it: dict[str, Any], engine: str, fac: Any) -> dict[str, Any]:
    res, ms = C.run_case(planner, it, engine=engine, guide_fac=fac, max_plans=3, guide_overrides={"max_call_ms": 60000.0} if fac else None)
    tel = res.telemetry or {}
    row: dict[str, Any] = {"status": res.status, "plans": len(res.plans), "first_plan_expanded": tel.get("first_plan_expanded_states"),
                           "stop_reason": tel.get("stop_reason"), "replayed": 0, "replay_valid": 0, "continuity_issues": 0, "student_checked": 0, "student_invalid": 0,
                           "footprints": [], "answers": [], "method_sigs": [], "families": []}
    if res.status != "GOAL_VERIFIED" or not res.plans:
        return row
    bun = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
    for i, p in enumerate(res.plans):
        sc = bun["plans"][i]["scene3d"]
        row["replayed"] += 1
        row["replay_valid"] += int(verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None).passed)
        row["continuity_issues"] += len(validate_construction_continuity(sc) or ())
        row["footprints"].append(C.hashlib.sha256(_plan_footprint(p.proof_graph).encode()).hexdigest()[:16])
        row["answers"].append(_ans(p))
        row["method_sigs"].append(canonical_method_signature_v2(p.proof_graph, it["goal_specs"]))
        row["families"].append(_method_theorem_family(p.proof_graph))
    sb = project_student_facing_construction_bundle(bun)
    toks = list(dict.fromkeys(str(v) for p in res.plans for v in (p.answers or {}).values() if v is not None))
    chk = validate_projected_student_bundle(sb, target_answers=toks, given_texts=[str(it.get("problem_text") or "")])
    row["student_checked"], row["student_invalid"] = 1, int(not chk["valid"])
    return row


def main() -> int:
    lock = json.loads((C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    cand_engine = lock["selected_candidate"]["search_engine"]
    import run_sbrc_cycle12_ablation as A12
    wl185, _ = C.load_cicesq_workloads()
    pools = {"development_185": wl185, **A12.load_regression()}
    rel = C.guide_factory("unified_rel98_consolidated")
    planner = C.DynamicConstructionPlanner(mode="v2")
    out: dict[str, Any] = {}
    for pname, items in pools.items():
        rows = []
        for it in items:
            rc = evaluate(planner, it, "optimized-s2-deep-prereq-certified", rel)
            cd = evaluate(planner, it, cand_engine, rel)
            rc_ans = dict(zip(rc["footprints"], rc["answers"]))
            rows.append({
                "uid": it["uid"], "case_id": it["case_id"], "rc": {k: rc[k] for k in ("status", "plans", "first_plan_expanded", "stop_reason", "footprints", "method_sigs", "families")},
                "candidate": {k: cd[k] for k in ("status", "plans", "first_plan_expanded", "stop_reason", "footprints", "method_sigs", "families", "replayed", "replay_valid", "continuity_issues", "student_checked", "student_invalid")},
                "stage_a_identical": rc["first_plan_expanded"] == cd["first_plan_expanded"] and rc["footprints"][:1] == cd["footprints"][:1],
                "plan_loss": cd["plans"] < rc["plans"],
                "method_loss": sorted(set(rc["method_sigs"]) - set(cd["method_sigs"])),
                "answer_mismatch_same_footprint": sum(1 for f, a in zip(cd["footprints"], cd["answers"]) if f in rc_ans and rc_ans[f] != a),
                "new_footprints_not_in_rc": sum(1 for f in cd["footprints"] if f not in rc_ans),
                "status_changed": rc["status"] != cd["status"],
            })
        cands = [r["candidate"] for r in rows]
        out[pname] = {
            "cases": len(rows),
            "candidate_goal_verified": sum(1 for c in cands if c["status"] == "GOAL_VERIFIED"),
            "candidate_plans": sum(c["plans"] for c in cands), "rc_plans": sum(r["rc"]["plans"] for r in rows),
            "candidate_plans_replayed": sum(c["replayed"] for c in cands), "candidate_plans_replay_valid": sum(c["replay_valid"] for c in cands),
            "candidate_continuity_issues": sum(c["continuity_issues"] for c in cands),
            "candidate_student_bundles_checked": sum(c["student_checked"] for c in cands), "candidate_student_bundles_invalid": sum(c["student_invalid"] for c in cands),
            "stage_a_mismatches": [r["uid"] for r in rows if not r["stage_a_identical"]],
            "plan_losses": [r["uid"] for r in rows if r["plan_loss"]],
            "method_losses": [{"uid": r["uid"], "missing": r["method_loss"]} for r in rows if r["method_loss"]],
            "answer_mismatches_same_footprint": sum(r["answer_mismatch_same_footprint"] for r in rows),
            "candidate_new_footprints_not_in_rc": sum(r["new_footprints_not_in_rc"] for r in rows),
            "status_changes": [r["uid"] for r in rows if r["status_changed"]],
            "candidate_stop_reasons": dict(Counter(str(c["stop_reason"]) for c in cands)),
            "rows": rows,
        }
        s = out[pname]
        print(f"[{pname}] n={s['cases']} verified={s['candidate_goal_verified']} plans {s['candidate_plans']}/{s['rc_plans']} replay {s['candidate_plans_replay_valid']}/{s['candidate_plans_replayed']} "
              f"stageA_mis={len(s['stage_a_mismatches'])} loss={len(s['plan_losses'])} mloss={len(s['method_losses'])} ans_mis={s['answer_mismatches_same_footprint']} sb_invalid={s['candidate_student_bundles_invalid']}", flush=True)
    p70 = next(r for r in out["development_185"]["rows"] if r["case_id"].startswith("P75_70"))
    doc = {"schema_version": "sbrc-historical-correctness-pass/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "candidate_engine": cand_engine,
           "guide_timing": "deterministic (max_call_ms=60000) on both arms", "pools": out,
           "p75_70": {"uid": p70["uid"], "rc_plans": p70["rc"]["plans"], "candidate_plans": p70["candidate"]["plans"], "candidate_families": sorted(set(p70["candidate"]["families"])),
                      "rc_families": sorted(set(p70["rc"]["families"]))}}
    C.write_json(OUT, doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
