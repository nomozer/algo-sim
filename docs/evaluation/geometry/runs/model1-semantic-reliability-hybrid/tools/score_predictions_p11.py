"""Phase 11 shared exact scorer for compact_clause_refs_v2 (r2) and r1 (Same-83 ablation)."""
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

RUN = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[6]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2, local_semantic_wire as w1  # noqa: E402
from evaluate_learning import norm_sections, structured_oracle  # noqa: E402
from evaluate_model1_semantic_scoring import extract_atoms_from_payload  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from score_predictions_backend import first_failure_category, summarize_scored  # noqa: E402


def score_prediction_p11(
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
    """Score one Model 1 prediction against canonical oracle, Source Gate, and witnesses."""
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
                    elif wire_mode == "r1":
                        payload = w1.lower(source, raw_content)
                    else:
                        raise ValueError(f"Unsupported wire_mode={wire_mode!r}")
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
        accepted_codes = {str(c).upper() for c in (row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))}
        reason_norm = str(reason or "").upper()
        correct = bool(status == "REFUSED" and (not accepted_codes or reason_norm in accepted_codes) and not (live and live.scene3d))
        wrong_served = bool(status == "SERVED")

    ref_atoms = set(extract_atoms_from_payload(row["canonical"])[0])
    pred_atoms = set(extract_atoms_from_payload(payload)[0]) if payload else set()
    matched_atoms = pred_atoms & ref_atoms
    prec = round(len(matched_atoms) / len(pred_atoms), 4) if pred_atoms else (1.0 if not ref_atoms else 0.0)
    reca = round(len(matched_atoms) / len(ref_atoms), 4) if ref_atoms else (1.0 if not pred_atoms else 0.0)

    # Component accuracy indicators for G1 reporting
    obj_acc = bool(payload) and pred_norm.get("solids") == gold_norm.get("solids")
    prem_acc = bool(payload) and pred_norm.get("premises") == gold_norm.get("premises")
    goal_acc = bool(payload) and (
        pred_norm.get("math_goals") == gold_norm.get("math_goals")
        and pred_norm.get("simulation_goals") == gold_norm.get("simulation_goals")
    )
    dep_acc = bool(payload) and (
        pred_norm.get("described_points") == gold_norm.get("described_points")
        and pred_norm.get("relations") == gold_norm.get("relations")
        and pred_norm.get("derived_sections") == gold_norm.get("derived_sections")
    )

    rec: dict[str, Any] = {
        "case_id": row["case_id"],
        "group": row.get("group", ""),
        "stratum": row.get("stratum", ""),
        "capability": row.get("capability", {}),
        "expected_status": expected,
        "refusal_code": ref_code,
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
        "object_match": obj_acc,
        "premise_match": prem_acc,
        "goal_match": goal_acc,
        "dependency_match": dep_acc,
        "diff_sections": diff_secs,
        "predicted_atoms": len(pred_atoms),
        "matched_atoms": len(matched_atoms),
        "expected_atoms": len(ref_atoms),
        "atom_precision": prec,
        "atom_recall": reca,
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


def summarize_scored_p11(rows: list[dict[str, Any]]) -> dict[str, Any]:
    base = summarize_scored(rows)
    tot_pred = sum(r["predicted_atoms"] for r in rows)
    tot_match = sum(r["matched_atoms"] for r in rows)
    tot_exp = sum(r["expected_atoms"] for r in rows)
    micro_p = round(tot_match / tot_pred, 4) if tot_pred else 0.0
    micro_r = round(tot_match / tot_exp, 4) if tot_exp else 0.0
    micro_f1 = round(2 * micro_p * micro_r / (micro_p + micro_r), 4) if (micro_p + micro_r) else 0.0
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] != "SERVED"]
    base.update({
        "object_match": sum(r["object_match"] for r in rows),
        "premise_match": sum(r["premise_match"] for r in rows),
        "goal_match": sum(r["goal_match"] for r in rows),
        "dependency_match": sum(r["dependency_match"] for r in rows),
        "witness_verified_positive": sum(r["witnesses"] for r in pos),
        "neg_refused_any_reason": sum(r["status"] == "REFUSED" for r in neg),
        "atom_micro_precision": micro_p,
        "atom_micro_recall": micro_r,
        "atom_micro_f1": micro_f1,
        "refusal_reason_counts": dict(Counter(r["reason"] for r in neg)),
    })
    return base


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--labels", required=True, type=Path)
    p.add_argument("--preds", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--mode", choices=("r1", "r2"), default="r2")
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    gen = generate_historical_context()
    labels = [json.loads(l) for l in args.labels.read_text(encoding="utf-8").splitlines() if l.strip()]
    preds_by_id = {}
    for line in args.preds.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            preds_by_id[obj["case_id"]] = obj

    scored = [
        score_prediction_p11(
            row,
            preds_by_id.get(row["case_id"], {}).get("raw_content"),
            gen,
            wire_mode=args.mode,
            completion_tokens=preds_by_id.get(row["case_id"], {}).get("completion_tokens"),
            finish_reason=preds_by_id.get(row["case_id"], {}).get("finish_reason"),
            latency_ms=preds_by_id.get(row["case_id"], {}).get("latency_ms"),
            infra_error=preds_by_id.get(row["case_id"], {}).get("infra_error"),
        )
        for row in labels
    ]
    out = {"summary": summarize_scored_p11(scored), "rows": scored}
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    s = out["summary"]
    print(
        f"SCORED({args.mode}) n={s['n']} schema={s['schema_valid']} gate={s['source_gate']} "
        f"correct={s['correct_route']} (pos={s['positive_correct']}/{s['n_positive']} "
        f"neg={s['negative_correct']}/{s['n_negative']}) wrong_served={s['wrong_served']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
