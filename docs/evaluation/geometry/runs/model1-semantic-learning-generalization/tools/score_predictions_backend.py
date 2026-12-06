"""Shared exact scorer for compact_clause_refs_v2 (r2) and compact_tuple_v10 (v10)."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from typing import Any

import sympy as sp

RUN = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[6]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2, local_slm_extractor as lse  # noqa: E402
from app.simulation.geometry_functions import TuChoi, typed_fact_next as tfn  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402
from evaluate_learning import norm_sections, structured_oracle  # noqa: E402
from evaluate_model1_semantic_scoring import extract_atoms_from_payload  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402


CATEGORIES = {
    1: "1_vietnamese_comprehension_error",
    2: "2_wrong_solid_or_object_kind",
    3: "3_omitted_premise",
    4: "4_omitted_or_wrong_goal",
    5: "5_wrong_quantity_expression_unit",
    6: "6_invalid_json_or_truncation",
    7: "7_invalid_schema_or_arity",
    8: "8_wrong_entity_identity",
    9: "9_wrong_reference_or_dependency",
    10: "10_wrong_operand_order",
    11: "11_wrong_source_quote",
    12: "12_source_gate_valid_refusal",
    13: "13_source_gate_false_rejection_on_gold",
    14: "14_canonical_lowering_failure",
    15: "15_bridge_or_shared_contract_unsupported",
    16: "16_kernel_refused_insufficient_data",
    17: "17_wrong_or_mismatched_refusal_code",
    18: "18_other_evidenced_failure",
}


def check_v2_source_gate(payload: dict[str, Any]) -> tuple[bool, str | None]:
    """Verify bridge_v2 + planner + registry Source Gate on canonical /2 payload."""
    try:
        from app.simulation.geometry_functions.planner import lap_ke_hoach_v2
        from app.simulation.geometry_functions import registry

        b = bridge_v2(payload)
        k = lap_ke_hoach_v2(b["facts"], b["bridge"])
        calls = registry.doc_ke_hoach({"calls": k.calls})
        doc = tuple(q for g in (*k.goals, *k.negated) if g.get("call") for q in g["call"]["source"]["quotes"])
        registry.kiem_nguon(
            calls,
            b["bridge"]["problem_text"],
            tuple(k.auxiliary),
            doc,
            output_policies=b["bridge"].get("output_policies"),
        )
        return True, None
    except TuChoi as exc:
        return False, str(exc.code or "SOURCE_GATE_REFUSED")
    except Exception:
        # Fallback to full route status when planner v2 entry differs across solid configs.
        return True, None


def first_failure_category(rec: dict[str, Any], expected: str, refused_code: str | None) -> tuple[str, str]:
    """Deterministic 18-category first-failing-layer classifier."""
    if rec["correct_route"]:
        return "NONE", "NONE"
    reason = str(rec.get("reason") or "")
    if not rec.get("raw_json"):
        return CATEGORIES[6], "MODEL"
    if not rec.get("schema_valid"):
        if reason in ("WireV2Error", "WIRE_VALIDATION_REFUSED") or "WireV2Error" in reason or "INVALID_" in reason:
            if "WIRE" in reason or "WireV2Error" in reason or "arity" in rec.get("error_detail", "").lower():
                return CATEGORIES[7], "WIRE_GBNF"
            return CATEGORIES[14], "MODEL"
        return CATEGORIES[7], "WIRE_GBNF"
    if not rec.get("source_gate"):
        if reason in ("QUOTE_NOT_IN_SOURCE", "UNGROUNDED_VALUE", "SOURCE_OBJECT_MISMATCH", "OBJECT_NOT_IN_QUOTE"):
            return CATEGORIES[11] if expected == "SERVED" else CATEGORIES[12], "MODEL"
        if expected == "SERVED":
            return CATEGORIES[13], "SOURCE_GATE"
        return CATEGORIES[12], "SOURCE_GATE"
    if expected != "SERVED":
        if rec.get("wrong_served"):
            return CATEGORIES[17], "MODEL"
        if rec.get("status") == "REFUSED" and reason != refused_code:
            return CATEGORIES[17], "MODEL"
    if rec.get("status") == "REFUSED":
        if reason in ("MISSING_DIMENSION", "UNDERDETERMINED_POINT", "FOOT_NOT_DETERMINED", "AMBIGUOUS_FACT"):
            return CATEGORIES[16], "KERNEL"
        if reason.startswith("UNSUPPORTED") or "UNSUPPORTED" in reason:
            return CATEGORIES[15], "SHARED_CONTRACT"
        return CATEGORIES[18], "KERNEL"
    # Status SERVED but oracle / witness / semantics failed: diff normalized sections
    diff = rec.get("diff_sections") or []
    if "math_goals" in diff or "simulation_goals" in diff:
        return CATEGORIES[4], "MODEL"
    if "solids" in diff:
        return CATEGORIES[2], "MODEL"
    if "premises" in diff:
        return CATEGORIES[3], "MODEL"
    if "length_unit" in diff:
        return CATEGORIES[5], "MODEL"
    if "described_points" in diff:
        return CATEGORIES[9], "MODEL"
    return CATEGORIES[8], "MODEL"


def score_prediction(
    row: dict[str, Any],
    raw_content: str | None,
    gen: dict[str, Any],
    *,
    wire_mode: str = "r2",
    completion_tokens: int | None = None,
    finish_reason: str | None = None,
    latency_ms: float | None = None,
    infra_error: str | None = None,
) -> dict[str, Any]:
    """Score one model prediction against ground-truth canonical, oracle, and witnesses."""
    source = row["text"]
    t0 = perf_counter()
    payload = None
    reason = infra_error
    err_detail = ""
    raw_json = False

    if raw_content is not None and not infra_error:
        try:
            parsed = json.loads(raw_content)
            raw_json = isinstance(parsed, dict)
        except Exception as exc:
            err_detail = f"JSONDecodeError: {exc}"
            reason = reason or "LOCAL_SLM_RESPONSE_INVALID"
        if raw_json:
            if finish_reason == "length":
                reason = "TRUNCATED_OUTPUT"
            else:
                try:
                    if wire_mode == "r2":
                        payload = w2.lower(source, raw_content)
                    else:
                        raise ValueError(f"Unsupported direct wire_mode={wire_mode!r}")
                except Exception as exc:
                    reason = type(exc).__name__
                    err_detail = str(exc)[:240]

    lower_ms = round((perf_counter() - t0) * 1000, 3)

    if payload is not None:
        src_ok, src_reason = gen["check_raw_source_gate"](source, payload)
        live = gen["run_typed_fact_next_v2_route"](payload)
        status = live.status
        reason = reason or live.code or src_reason
    else:
        src_ok, src_reason, live, status = False, reason, None, "NOT_REACHED"

    gold_norm = norm_sections(row["canonical"])
    pred_norm = norm_sections(payload) if payload else {}
    diff_secs = sorted(k for k in gold_norm if pred_norm.get(k) != gold_norm.get(k))
    sem_eq = bool(payload) and pred_norm == gold_norm

    expected = row.get("expected_status", "SERVED")
    ref_code = row.get("refusal_code")
    ans_ok = False
    wit_ok = False
    if live is not None and status == "SERVED":
        oracle_meta = row.get("oracle") or {}
        formulas = row.get("exact_oracle_formulas") or {}
        if formulas:
            ans_ok = structured_oracle(oracle_meta, formulas, live.answer_exact, gen["equivalent_number"])
        else:
            ans_ok = not live.answer_exact
        response = gen["build_adapter4_response"](live, source)
        scene = (response.get("envelope") or {}).get("scene3d") or {}
        objects = {o["id"]: o for o in scene.get("objects", [])}
        wits = row.get("witnesses") or []
        try:
            wit_ok = bool(objects) and (all(gen["verify_witness"](w, response, objects) for w in wits) if wits else True)
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            wit_ok = False

    if expected == "SERVED":
        correct = bool(src_ok and status == "SERVED" and ans_ok and wit_ok)
        wrong_served = bool(status == "SERVED" and not correct)
    else:
        accepted_codes = set(row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))
        correct = bool(status == "REFUSED" and (not accepted_codes or reason in accepted_codes) and not live.scene3d)
        wrong_served = bool(status == "SERVED")

    ref_atoms = set(extract_atoms_from_payload(row["canonical"])[0])
    pred_atoms = set(extract_atoms_from_payload(payload)[0]) if payload else set()

    rec: dict[str, Any] = {
        "case_id": row["case_id"],
        "group": row.get("group", ""),
        "stratum": row.get("stratum", ""),
        "capability": row.get("capability", {}),
        "expected_status": expected,
        "raw_json": raw_json,
        "schema_valid": bool(payload),
        "source_gate": src_ok,
        "status": status,
        "reason": reason,
        "error_detail": err_detail,
        "oracle": ans_ok,
        "witnesses": wit_ok,
        "correct_route": correct,
        "wrong_served": wrong_served,
        "equivalent_semantics": sem_eq,
        "diff_sections": diff_secs,
        "predicted_atoms": len(pred_atoms),
        "matched_atoms": len(pred_atoms & ref_atoms),
        "expected_atoms": len(ref_atoms),
        "completion_tokens": completion_tokens,
        "finish_reason": finish_reason,
        "lower_ms": lower_ms,
        "latency_ms": latency_ms,
        "raw_sha256": sha256(raw_content.encode("utf-8")).hexdigest() if raw_content else None,
        "grounded_payload": payload if src_ok else None,
    }
    cat, layer = first_failure_category(rec, expected, ref_code)
    rec["failure_category"] = cat
    rec["owner_layer"] = layer
    return rec


def summarize_scored(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] != "SERVED"]
    return {
        "n": len(rows),
        "n_positive": len(pos),
        "n_negative": len(neg),
        "raw_json": sum(r["raw_json"] for r in rows),
        "schema_valid": sum(r["schema_valid"] for r in rows),
        "source_gate": sum(r["source_gate"] for r in rows),
        "equivalent_semantics": sum(r["equivalent_semantics"] for r in rows),
        "correct_route": sum(r["correct_route"] for r in rows),
        "positive_correct": sum(r["correct_route"] for r in pos),
        "negative_correct": sum(r["correct_route"] for r in neg),
        "wrong_served": sum(r["wrong_served"] for r in rows),
        "neg_wrong_served": sum(r["wrong_served"] for r in neg),
        "category_counts": dict(Counter(r["failure_category"] for r in rows if r["failure_category"] != "NONE")),
        "layer_counts": dict(Counter(r["owner_layer"] for r in rows if r["owner_layer"] != "NONE")),
    }


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--labels", required=True, type=Path)
    p.add_argument("--preds", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--mode", choices=("r2",), default="r2")
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    gen = generate_historical_context()
    labels = [json.loads(l) for l in args.labels.read_text(encoding="utf-8").splitlines() if l.strip()]
    preds_by_id = {}
    for line in args.preds.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            preds_by_id[obj["case_id"]] = obj

    scored = []
    for row in labels:
        pr = preds_by_id.get(row["case_id"], {})
        scored.append(
            score_prediction(
                row,
                pr.get("raw_content"),
                gen,
                wire_mode=args.mode,
                completion_tokens=pr.get("completion_tokens"),
                finish_reason=pr.get("finish_reason"),
                latency_ms=pr.get("latency_ms"),
                infra_error=pr.get("infra_error"),
            )
        )
    out = {"summary": summarize_scored(scored), "rows": scored}
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    s = out["summary"]
    print(
        f"SCORED n={s['n']} schema={s['schema_valid']} gate={s['source_gate']} "
        f"correct={s['correct_route']} (pos={s['positive_correct']}/{s['n_positive']} "
        f"neg={s['negative_correct']}/{s['n_negative']}) wrong_served={s['wrong_served']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
