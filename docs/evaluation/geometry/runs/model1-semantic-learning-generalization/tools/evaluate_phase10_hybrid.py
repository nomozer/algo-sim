"""Level-2 Full Hybrid evaluator comparing incumbent P8-S (AxoV10-R hybrid) vs P10-Hybrid (r2 + bounded recovery)."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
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

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(RUN / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import (  # noqa: E402
    local_clause_refs_wire as w2,
    local_slm_extractor as lse,
    local_slm_runtime as lsr,
)
from app.ai.adaptive_input_router import route_text_input_local_slm  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from evaluate_learning import RecordingRuntime, norm_sections, structured_oracle  # noqa: E402
from evaluate_phase10 import _register_model, scorer_selfcheck  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4  # noqa: E402
from score_predictions_backend import score_prediction, summarize_scored  # noqa: E402


def _eval_p8s_hybrid(row: dict[str, Any], active: RecordingRuntime, v10r_key: str, gen: dict[str, Any]) -> dict[str, Any]:
    source = row["text"]
    t0 = perf_counter()
    active.last = None
    # P8-S runs adaptive router + bounded recovery + parser reconciliation via existing production path
    outcome = route_text_input_local_slm(
        source,
        model_key=v10r_key,
        runtime=active,
        strategy="compact_clause",
        closure_mode=lse.V9_CLOSURE_MODE,
        normalizer_version="v4",
        allow_download=False,
        recovery_mode="same_model_bounded",
        use_cache=False,
        cache_prompt=False,
        threads=4,
        timeout_seconds=45.0,
    )
    lat_ms = round((perf_counter() - t0) * 1000, 3)
    resp = outcome.response
    route_d = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    status = outcome.status or resp.get("status", "REFUSED")
    reason = (route_d.get("refusal") or {}).get("code") or env.get("reason_code") or resp.get("error_code")
    slm_env = route_d.get("slm_grounding_envelope") or {}

    expected = row.get("expected_status", "SERVED")
    ref_code = row.get("refusal_code")
    ans_ok = False
    wit_ok = False
    if status == "SERVED":
        formulas = row.get("exact_oracle_formulas") or {}
        ans_exact = env.get("answer_exact") or route_d.get("answer_exact") or {}
        if formulas:
            ans_ok = structured_oracle(row.get("oracle") or {}, formulas, ans_exact, gen["equivalent_number"])
        else:
            ans_ok = not ans_exact
        scene = env.get("scene3d") or route_d.get("scene3d") or {}
        objs = {o["id"]: o for o in scene.get("objects", [])}
        wits = row.get("witnesses") or []
        try:
            wit_ok = bool(objs) and (all(gen["verify_witness"](w, resp, objs) for w in wits) if wits else True)
        except Exception:
            wit_ok = False

    if expected == "SERVED":
        correct = bool(status == "SERVED" and ans_ok and wit_ok)
        wrong_served = bool(status == "SERVED" and not correct)
    else:
        accepted = set(row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))
        scene = env.get("scene3d") or route_d.get("scene3d") or {}
        correct = bool(status == "REFUSED" and (not accepted or reason in accepted) and not scene.get("objects"))
        wrong_served = bool(status == "SERVED")

    chosen_route = getattr(outcome.telemetry, "chosen_route", "")
    rec_used = bool(
        slm_env.get("recovery_used")
        or slm_env.get("recovery_attempted")
        or slm_env.get("parser_reconcile_used")
    )
    if expected != "SERVED" and correct:
        attrib = "clean_refusal"
    elif wrong_served:
        attrib = "wrong_served"
    elif not correct:
        attrib = "failed"
    elif chosen_route != "LOCAL_SLM_FALLBACK" and active.last is None:
        attrib = "parser_only"
    elif rec_used:
        attrib = "reconcile_or_recovery"
    else:
        attrib = "model1_only"

    tr = active.last
    return {
        "case_id": row["case_id"],
        "group": row.get("group", ""),
        "stratum": row.get("stratum", ""),
        "expected_status": expected,
        "status": status,
        "reason": reason,
        "oracle": ans_ok,
        "witnesses": wit_ok,
        "correct_route": correct,
        "wrong_served": wrong_served,
        "attribution": attrib,
        "latency_ms": lat_ms,
        "completion_tokens": tr.completion_tokens if tr else None,
        "grounded_payload": slm_env.get("canonical_payload") or env.get("typed_facts"),
    }


def _eval_p10_hybrid(row: dict[str, Any], active: RecordingRuntime, p10_key: str, gen: dict[str, Any]) -> dict[str, Any]:
    source = row["text"]
    t0 = perf_counter()
    active.last = None

    # First try Model 1 r2
    raw_txt, ctok, fin, infra_err = None, None, None, None
    try:
        if not lse.detect_prompt_injection(source):
            res = active.chat_completion_json(
                messages=w2.build_messages(source),
                grammar=w2.build_grammar(),
                model_key=p10_key,
                ctx_size=1536,
                max_tokens=220,
                threads=4,
                cache_prompt=False,
                allow_download=False,
                timeout_s=30,
            )
            raw_txt, ctok, fin = res.raw_content, res.completion_tokens, res.finish_reason
        else:
            infra_err = "PROMPT_INJECTION_REFUSED"
    except lsr.LocalSlmRuntimeError as exc:
        infra_err = exc.reason_code

    scored = score_prediction(row, raw_txt, gen, wire_mode="r2", completion_tokens=ctok, finish_reason=fin, infra_error=infra_err)
    used_parser_recovery = False

    # Bounded parser fallback ONLY when Model 1 failed schema/source-gate/truncated (never override valid Model 1 SERVED/REFUSED or prompt-injection refusal)
    if not scored["source_gate"] and infra_err != "PROMPT_INJECTION_REFUSED":
        parsed = parse_geometry_problem_locally(source, use_cache=False)
        if parsed.payload is not None:
            p_src_ok, p_src_reason = gen["check_raw_source_gate"](source, parsed.payload)
            if p_src_ok:
                live = gen["run_typed_fact_next_v2_route"](parsed.payload)
                used_parser_recovery = True
                expected = row.get("expected_status", "SERVED")
                ref_code = row.get("refusal_code")
                ans_ok, wit_ok = False, False
                if live.status == "SERVED":
                    formulas = row.get("exact_oracle_formulas") or {}
                    ans_ok = structured_oracle(row.get("oracle") or {}, formulas, live.answer_exact, gen["equivalent_number"]) if formulas else (not live.answer_exact)
                    resp = gen["build_adapter4_response"](live, source)
                    objs = {o["id"]: o for o in ((resp.get("envelope") or {}).get("scene3d") or {}).get("objects", [])}
                    wits = row.get("witnesses") or []
                    try:
                        wit_ok = bool(objs) and (all(gen["verify_witness"](w, resp, objs) for w in wits) if wits else True)
                    except Exception:
                        wit_ok = False
                if expected == "SERVED":
                    correct = bool(live.status == "SERVED" and ans_ok and wit_ok)
                    wrong_served = bool(live.status == "SERVED" and not correct)
                else:
                    accepted = set(row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))
                    correct = bool(live.status == "REFUSED" and (not accepted or live.code in accepted) and not live.scene3d)
                    wrong_served = bool(live.status == "SERVED")
                scored.update({
                    "status": live.status, "reason": live.code, "source_gate": True, "schema_valid": True,
                    "oracle": ans_ok, "witnesses": wit_ok, "correct_route": correct, "wrong_served": wrong_served,
                    "grounded_payload": parsed.payload,
                })

    lat_ms = round((perf_counter() - t0) * 1000, 3)
    expected = row.get("expected_status", "SERVED")
    if scored["wrong_served"]:
        attrib = "wrong_served"
    elif not scored["correct_route"]:
        attrib = "failed"
    elif used_parser_recovery:
        attrib = "reconcile_or_recovery"
    elif expected != "SERVED":
        attrib = "clean_refusal"
    else:
        attrib = "model1_only"

    return {
        "case_id": row["case_id"],
        "group": row.get("group", ""),
        "stratum": row.get("stratum", ""),
        "expected_status": expected,
        "status": scored["status"],
        "reason": scored["reason"],
        "oracle": scored["oracle"],
        "witnesses": scored["witnesses"],
        "correct_route": scored["correct_route"],
        "wrong_served": scored["wrong_served"],
        "attribution": attrib,
        "latency_ms": lat_ms,
        "completion_tokens": ctok,
        "grounded_payload": scored.get("grounded_payload"),
    }


def _summarize_hybrid(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] != "SERVED"]
    return {
        "n": len(rows),
        "correct_route": sum(r["correct_route"] for r in rows),
        "positive_correct": sum(r["correct_route"] for r in pos),
        "n_positive": len(pos),
        "negative_correct": sum(r["correct_route"] for r in neg),
        "n_negative": len(neg),
        "wrong_served": sum(r["wrong_served"] for r in rows),
        "attribution_counts": dict(Counter(r["attribution"] for r in rows)),
    }


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--labels", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--arm", choices=("p8s", "p10_hybrid"), required=True)
    p.add_argument("--model-spec", type=Path)
    p.add_argument("--model-path", type=Path)
    p.add_argument("--slm-root", type=Path, default=Path(os.environ.get("AXO_SLM_ROOT", ".")))
    p.add_argument("--runtime-cache", required=True, type=Path)
    p.add_argument("--lock-file", type=Path)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    gen = generate_historical_context()
    scorer_selfcheck(gen)

    if args.lock_file and args.lock_file.is_file():
        lock = json.loads(args.lock_file.read_text(encoding="utf-8"))
        with args.labels.open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != lock["holdout_sha256"]:
                raise ValueError("Holdout lock SHA mismatch.")

    _apply_arm_env_p4(_arm_configs_p4()["P4-R"])
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(args.slm_root)
    fam = "v10r" if args.arm == "p8s" else "p10_full"
    model_key, spec = _register_model(fam, args.model_spec, args.model_path, args.slm_root)

    rows = [json.loads(l) for l in args.labels.read_text(encoding="utf-8").splitlines() if l.strip()]
    args.runtime_cache.mkdir(parents=True, exist_ok=True)
    active = RecordingRuntime(cache_dir=args.slm_root, parallel_slots=1, threads=4)
    measured = []
    try:
        for row in rows:
            rec = _eval_p8s_hybrid(row, active, model_key, gen) if args.arm == "p8s" else _eval_p10_hybrid(row, active, model_key, gen)
            measured.append(rec)
            print(f"  [{args.arm}] {rec['case_id']} ok={rec['correct_route']} attrib={rec['attribution']} reason={rec['reason']}", flush=True)
    finally:
        active.shutdown()

    by_stratum: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in measured:
        by_stratum[r.get("stratum") or "all"].append(r)

    out = {
        "schema": "p10-hybrid-evaluation/1",
        "arm": args.arm,
        "model_key": model_key,
        "model_sha256": spec.sha256,
        "summary": _summarize_hybrid(measured),
        "by_stratum": {k: _summarize_hybrid(v) for k, v in sorted(by_stratum.items())},
        "rows": measured,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"HYBRID [{args.arm}] summary:", out["summary"], flush=True)


if __name__ == "__main__":
    main()
