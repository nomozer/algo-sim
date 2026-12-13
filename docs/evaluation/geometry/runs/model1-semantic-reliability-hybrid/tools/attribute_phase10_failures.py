"""Workstream C: Re-compute exact error attribution on P10 holdout (69) and val40 (FP32 vs Q4)."""
from __future__ import annotations

from collections import Counter
import json
import os
from pathlib import Path
import sys
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P10_RUN = RUN.parent / "model1-semantic-learning-generalization"
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = P10_RUN / "tools"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
P10_STUDY = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402


def _inspect_raw_wire(raw_txt: str | None) -> dict[str, Any]:
    if not raw_txt:
        return {"parsed": False}
    try:
        doc = json.loads(raw_txt)
    except Exception as exc:
        return {"parsed": False, "json_err": str(exc)}
    if not isinstance(doc, dict):
        return {"parsed": False}
    bad_patterns: list[str] = []
    for key in ("s", "p", "d", "x", "r", "g", "m", "u"):
        for row in doc.get(key) or ():
            if key in ("p", "x") and isinstance(row, list) and len(row) >= 2 and row[1] == "axial_section":
                bad_patterns.append(f"{key}:solid_id=='axial_section'")
            txt = json.dumps(row, ensure_ascii=False)
            if "@@" in txt:
                bad_patterns.append(f"{key}:double_at_ref")
            if "target_line" in txt:
                bad_patterns.append(f"{key}:literal_target_line")
    return {"parsed": True, "bad_patterns": sorted(set(bad_patterns))}


def main() -> None:
    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    gen = generate_historical_context()

    hold_gold = {
        json.loads(l)["case_id"]: json.loads(l)
        for l in (P10_STUDY / "dataset/holdout.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    }
    hold_raw_eval = json.loads((P10_STUDY / "p10-r2-full-eval/holdout_p10_full.json").read_text(encoding="utf-8"))
    val_gold = {
        json.loads(l)["case_id"]: json.loads(l)
        for l in (P10_STUDY / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    }
    val_fp32 = {r["case_id"]: r for r in json.loads((P10_STUDY / "p10-r2-full/val_epochs/post_merge_fp32_scored.json").read_text(encoding="utf-8"))["rows"]}
    val_nogbnf = {r["case_id"]: r for r in json.loads((P10_STUDY / "p10-r2-full-eval/val40_q4_nogbnf.json").read_text(encoding="utf-8"))["rows"]}
    val_gbnf = {r["case_id"]: r for r in json.loads((P10_STUDY / "p10-r2-full-eval/val40_q4_gbnf.json").read_text(encoding="utf-8"))["rows"]}

    holdout_failures: list[dict[str, Any]] = []
    cat_recount = Counter()
    root_cause_counts = Counter()
    gold_sg_failures: list[str] = []

    for r in hold_raw_eval["rows"]:
        cid = r["case_id"]
        g = hold_gold[cid]
        # Verify gold payload itself against Source Gate on SERVED cases
        if g.get("expected_status") == "SERVED":
            sg_ok, sg_reason = gen["check_raw_source_gate"](g["text"], g["canonical"])
            if not sg_ok:
                gold_sg_failures.append(f"{cid}:{sg_reason}")

        if r["correct_route"]:
            continue
        cat = r["failure_category"]
        cat_recount[cat] += 1
        err = r.get("error_detail") or ""
        reason = r.get("reason") or ""
        if cat == "7_invalid_schema_or_arity":
            if any(k in err for k in ("UNKNOWN_SOLID_ID", "missing_roles", "target_line", "Expected", "@m1@@m2", "Label", "described_ref")):
                rc = "1_grammar_allows_invalid_structure"
            elif "goal_id" in err or "declared" in err or "INVALID_TYPED_FACT_NEXT" in reason:
                rc = "2_model_semantic_or_id_violation"
            else:
                rc = "1_grammar_allows_invalid_structure"
        elif cat == "11_wrong_source_quote":
            if ("cone" in cid or "cylinder" in cid) and "UNGROUNDED_VALUE" in reason:
                rc = "curved_height_before_radius_swap"
            else:
                rc = "clause_grounding_or_order"
        elif cat == "12_source_gate_valid_refusal":
            rc = "ungrounded_value_on_negative_instead_of_explicit_unresolved"
        else:
            rc = cat
        root_cause_counts[rc] += 1
        holdout_failures.append({
            "case_id": cid,
            "stratum": r.get("stratum"),
            "expected_status": r.get("expected_status"),
            "refusal_code": g.get("refusal_code"),
            "failure_category": cat,
            "owner_layer": r.get("owner_layer"),
            "reason": reason,
            "error_detail": err[:200],
            "root_cause": rc,
        })

    # Val40 quantization drop attribution
    val40_drops: list[dict[str, Any]] = []
    for cid, rf in val_fp32.items():
        rn = val_nogbnf[cid]
        rg = val_gbnf[cid]
        if not (rf["correct_route"] and rn["correct_route"] and rg["correct_route"]):
            val40_drops.append({
                "case_id": cid,
                "expected_status": val_gold[cid].get("expected_status"),
                "fp32": {"correct": rf["correct_route"], "reason": rf["reason"], "detail": (rf.get("error_detail") or "")[:160]},
                "q4_no_gbnf": {"correct": rn["correct_route"], "reason": rn["reason"], "detail": (rn.get("error_detail") or "")[:160]},
                "q4_old_gbnf": {"correct": rg["correct_route"], "reason": rg["reason"], "detail": (rg.get("error_detail") or "")[:160]},
            })

    out = {
        "schema": "p11-semantic-failure-attribution/1",
        "exposed_p10_holdout_status": "EXPOSED_DIAGNOSTIC_DEVELOPMENT",
        "holdout_n": len(hold_raw_eval["rows"]),
        "holdout_failed": len(holdout_failures),
        "gold_source_gate_failures_on_served": gold_sg_failures,
        "recounted_categories": dict(cat_recount),
        "root_cause_breakdown": dict(root_cause_counts),
        "holdout_failures": holdout_failures,
        "val40_non_passing_cases": val40_drops,
    }
    out_path = RUN / "SEMANTIC_FAILURE_ATTRIBUTION.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {out_path} failed={len(holdout_failures)}/69 gold_sg_fails={len(gold_sg_failures)} cats={dict(cat_recount)}")


if __name__ == "__main__":
    main()
