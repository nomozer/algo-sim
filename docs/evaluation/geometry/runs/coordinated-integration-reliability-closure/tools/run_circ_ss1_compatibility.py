# -*- coding: utf-8 -*-
"""CIRC Cycle 4 — SS1 Phase 7 compatibility reproduction and failure attribution (D02/D03/D04 + 4 raw-text refusals).

Provenance chain per record (no LLM / SLM call anywhere):
  raw text  --git show SS1 record commit-->  SS1 deterministic parser (git-archive export of the SS1 semantic candidate,
  `parse_geometry_problem_locally`)  -->  TypedFactNext /2 payload  (sha256 compared with the SS1 matrix record)
  -->  SS2 worktree: Exact Kernel route (`adapter4_route.run_typed_fact_next_v2_route`, read-only use of shared code)
  -->  SS2 bridge (`bridge_verified_facts_to_construction_input`) --> planner (product + selected configs)
  -->  `integration.verified_construction_for_served_result` hook (answer-equivalence comparator).
Each stage records its status/code so the first failing layer is attributed (SS1 parser / shared Source Gate or kernel /
SS2 bridge / SS2 planner / SS2 comparator). Records whose SS1 route needed the SLM fallback are marked NOT_REPRODUCED
for that stage (the deterministic parser result is still recorded).

Usage: python run_circ_ss1_compatibility.py --label <label> [--ss1-app-root <export>/backend]
Output: cycle4/ss1_compatibility.<label>.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
from app.ai import adapter4_route as A4  # noqa: E402
from app.simulation.construction import integration as I  # noqa: E402
from app.simulation.construction.answer_equivalence import compare_answers  # noqa: E402,F401
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402

AP = argparse.ArgumentParser()
AP.add_argument("--label", required=True)
AP.add_argument("--ss1-app-root", default=str(C.REPO_ROOT / ".superpowers/circ_ss1_app/backend"))
ARGS = AP.parse_args()

SS1_REV = C.SS1_RECORD_HEAD
MATRIX_REL = "docs/evaluation/geometry/runs/model1-compositional-semantics/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"
DEV_IDS = ["P7_D01", "P7_D02", "P7_D03", "P7_D04", "P7_D05", "P7_D06", "P7_D07", "P7_D08"]
REFUSAL_SOURCES = {
    "P75_70_m0_regtri_vol": ("docs/evaluation/geometry/runs/model1-capability-sync/inputs/compatibility.json", "SOURCE_OBJECT_MISMATCH", "LOCAL_SLM_FALLBACK"),
    "FH_56": ("docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json", "CONDITIONAL_CLAUSE", None),
    "P6_INLINE_SECTION": ("docs/evaluation/geometry/runs/model1-construction-semantics/inputs/compatibility.json", "UNGROUNDED_VALUE", None),
    "SYNC_H04": ("docs/evaluation/geometry/runs/model1-construction-semantics/inputs/compatibility.json", "SOURCE_OBJECT_MISMATCH", "LOCAL_DETERMINISTIC_HYBRID"),
}


def git_show(rel: str) -> str:
    return subprocess.run(["git", "show", f"{SS1_REV}:{rel}"], cwd=str(C.REPO_ROOT), capture_output=True, check=True).stdout.decode("utf-8")


def _find_text(doc: Any, cid: str) -> str | None:
    if isinstance(doc, dict):
        if (doc.get("case_id") or doc.get("id") or doc.get("problem_id")) == cid and isinstance(doc.get("problem_text"), str):
            return doc["problem_text"]
        for v in doc.values():
            t = _find_text(v, cid)
            if t:
                return t
    elif isinstance(doc, list):
        for v in doc:
            t = _find_text(v, cid)
            if t:
                return t
    return None


def ss1_parse(case_ids: list[str], extra: dict[str, str]) -> dict[str, Any]:
    tmp = C.RUN_DIR / "cycle4" / "_extra_texts.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(extra, ensure_ascii=False), encoding="utf-8")
    try:
        out = subprocess.run([sys.executable, str(C.TOOLS_DIR / "extract_ss1_payloads.py"), "--app-root", ARGS.ss1_app_root, "--rev", SS1_REV,
                              "--case-ids", ",".join(case_ids), "--extra-texts-json", str(tmp)],
                             cwd=str(C.REPO_ROOT), capture_output=True, check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout.decode("utf-8")
    finally:
        tmp.unlink(missing_ok=True)
    return {r["case_id"]: r for r in json.loads(out)}


def plan_summary(br: Any, engine: str, profile: str | None) -> dict[str, Any]:
    fac = C.guide_factory(profile) if profile else None
    item = {"frame": br.frame, "goal_specs": tuple(br.goal_specs)}
    res, _ms = C.run_case(C.DynamicConstructionPlanner(mode="v2"), item, engine=engine, guide_fac=fac, max_plans=3)
    return {"status": res.status, "failure_code": res.failure_code, "plans": len(res.plans), "answers": sorted({json.dumps({k: str(v) for k, v in (p.answers or {}).items()}, ensure_ascii=False, sort_keys=True) for p in res.plans})}


def ss2_chain(cid: str, pt: str, payload: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    kq = A4.run_typed_fact_next_v2_route(payload)
    out["kernel"] = {"status": kq.status, "code": getattr(kq, "code", None), "answers": {k: str(v) for k, v in (getattr(kq, "answers", None) or {}).items()}}
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=payload)
    out["bridge"] = {"accepted": br.accepted, "source_gate_code": getattr(br, "source_gate_code", None), "reason_code": getattr(br, "reason_code", None),
                     "goal_kinds": [g.goal_kind for g in (br.goal_specs or ())],
                     "goal_specs": [{"goal_kind": g.goal_kind, "operands": g.operands} for g in (br.goal_specs or ())],
                     "unsupported_goals": list(getattr(br, "unsupported_goals", None) or ()),
                     "pending": [{"req_id": p.req_id, "operator_id": p.operator_id, "output_label": p.output_label, "input_refs": p.input_refs} for p in (getattr(br.frame, "pending_constructions", None) or ())] if br.frame is not None else None}
    if br.accepted and br.frame is not None and not out["bridge"]["unsupported_goals"]:
        out["planner_product_m0"] = plan_summary(br, C.PRODUCT_ENGINE, None)
        out["planner_product_v5"] = plan_summary(br, C.PRODUCT_ENGINE, C.PRODUCT_PROFILE)
        out["planner_selected_rel98"] = plan_summary(br, C.SELECTED_ENGINE, C.SELECTED_PROFILE)
    if kq.status == "SERVED":
        hook = I.verified_construction_for_served_result(raw_facts_payload=payload, problem_text=pt, authority=kq, case_id=cid, mode="experimental")
        out["hook"] = {k: hook.get(k) for k in ("status", "reason_code", "comparator_reason", "plans_count", "answer_agreement", "search_engine") if k in hook}
        out["hook_keys"] = sorted(hook.keys())
        cmp = hook.get("answer_equivalence") or hook.get("comparison") or {}
        if isinstance(cmp, dict):
            out["hook"]["comparator"] = {k: cmp.get(k) for k in ("verdict", "reason") if k in cmp}
    return out


def attribute(rec: dict[str, Any]) -> str:
    p = rec.get("ss1_parser") or {}
    if not p.get("payload"):
        return "SS1_PARSER_OR_ROUTER (no deterministic payload)"
    ch = rec.get("ss2_chain") or {}
    if ch.get("kernel", {}).get("status") != "SERVED":
        return f"SHARED_SOURCE_GATE_OR_KERNEL ({ch.get('kernel', {}).get('code')})"
    b = ch.get("bridge", {})
    if not b.get("accepted"):
        return f"SS2_BRIDGE_REFUSAL ({b.get('reason_code') or b.get('source_gate_code')})"
    if b.get("unsupported_goals"):
        return "SS2_BRIDGE_GOAL_LOWERING_GAP"
    pl = ch.get("planner_product_m0") or {}
    if pl.get("status") != "GOAL_VERIFIED":
        return f"SS2_PLANNER ({pl.get('status')})"
    h = ch.get("hook") or {}
    if h.get("status") != "ATTACHED":
        return f"SS2_HOOK_OR_COMPARATOR ({h.get('reason_code') or h.get('comparator_reason')})"
    return "NONE (attached)"


def main() -> int:
    matrix = json.loads(git_show(MATRIX_REL))
    mrec = {r["case_id"]: r for r in matrix["paired_replays"]["P7-S"]["records"]}
    extra: dict[str, str] = {}
    for cid, (rel, _code, _route) in REFUSAL_SOURCES.items():
        t = _find_text(json.loads(git_show(rel)), cid)
        if t:
            extra[cid] = t
    parsed = ss1_parse(DEV_IDS + list(extra), extra)
    records = []
    for cid in DEV_IDS + list(REFUSAL_SOURCES):
        rec: dict[str, Any] = {"case_id": cid, "kind": "phase7_development" if cid in DEV_IDS else "raw_text_refusal_probe"}
        p = parsed.get(cid)
        if p is None:
            rec["ss1_parser"] = {"status": "TEXT_NOT_FOUND"}
            records.append(rec)
            continue
        m = mrec.get(cid)
        rec["provenance"] = {"ss1_record_commit": SS1_REV, "ss1_parser_commit": C.SS1_SEMANTIC_CANDIDATE, "raw_text_sha256": p["raw_text_sha256"],
                             "matrix_raw_text_sha256": (m or {}).get("raw_text_sha256"), "raw_text_matches_matrix": (m or {}).get("raw_text_sha256") in (None, p["raw_text_sha256"]),
                             "payload_sha256": p["payload_sha256_default"], "matrix_payload_sha256": (m or {}).get("ss1_payload_sha256"),
                             "payload_matches_matrix": bool(m) and p["payload_sha256_default"] == (m or {}).get("ss1_payload_sha256")}
        rec["ss1_parser"] = {"status": p["parser_status"], "reason": p["parser_reason"], "payload": p["payload"]}
        if m:
            rec["ss1_matrix_record"] = {"ss1_routed_status": m.get("ss1_routed_status"), "ss1_chosen_route": m.get("ss1_chosen_route"), "ss1_kernel_answers": m.get("ss1_kernel_answers"),
                                        "ss2_at_b289d6b10": {k: (m.get("ss2") or {}).get(k) for k in ("dc_status", "dc_hook_status", "dc_reason_code", "dc_comparator_reason", "bridge_goal_kinds", "bridge_unsupported_goals")}}
        if cid in REFUSAL_SOURCES:
            rel, code, route = REFUSAL_SOURCES[cid]
            rec["ss1_recorded_refusal"] = {"code": code, "route": route, "text_source": rel}
        if p["payload"]:
            rec["ss2_chain"] = ss2_chain(cid, p["problem_text"], p["payload"])
        rec["first_failing_layer"] = attribute(rec)
        records.append(rec)
        print(f"{cid:<24} parser={p['parser_status']:<24} payload_match={rec['provenance']['payload_matches_matrix']!s:<6} -> {rec['first_failing_layer']}", flush=True)
    doc = {"schema": "circ-ss1-compatibility-reproduction/1", "label": ARGS.label, "ss1_record_commit": SS1_REV, "ss1_parser_commit": C.SS1_SEMANTIC_CANDIDATE,
           "llm_or_slm_calls": 0, "records": records}
    C.write_json(C.RUN_DIR / "cycle4" / f"ss1_compatibility.{ARGS.label}.json", doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
