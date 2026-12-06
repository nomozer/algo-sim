"""Isolated Model 1 evaluator across compact_tuple_v10, r1, and compact_clause_refs_v2 (r2)."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import file_digest, sha256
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

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(RUN / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import (  # noqa: E402
    local_clause_refs_wire as w2,
    local_semantic_wire as w1,
    local_slm_extractor as lse,
    local_slm_runtime as lsr,
)
from app.ai.hybrid_offline import HYBRID_INFRASTRUCTURE_CODES  # noqa: E402
from evaluate_learning import RecordingRuntime, norm_sections, structured_oracle  # noqa: E402
from evaluate_model1_semantic_scoring import extract_atoms_from_payload  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4  # noqa: E402
from score_predictions_backend import first_failure_category, score_prediction, summarize_scored  # noqa: E402


def file_sha(path: Path) -> str:
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def text_sha_lf(path: Path) -> str:
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def scorer_selfcheck(gen: dict[str, Any]) -> None:
    """Verify exact oracle sensitivity and r2 wire invariance before evaluation."""
    expected = {"q1": {"coef": "6√7/2", "dim": 2, "unit": "a"}}
    formula = {"q1": "3*sqrt(7)"}
    ok = {"q2": {"coef": "3√7", "dim": 2, "unit": "a"}}
    assert structured_oracle(expected, formula, ok, gen["equivalent_number"])
    for change in ({"dim": 3}, {"unit": None}, {"coef": "4√7"}):
        assert not structured_oracle(expected, formula, {"q2": {**ok["q2"], **change}}, gen["equivalent_number"])

    gold, answer, witnesses = gen["polyhedron"]("right_prism", "midpoint_construction", 0)
    enc = w2.encode(gold)
    raw = json.dumps(enc, ensure_ascii=False, separators=(",", ":"))
    row = {
        "case_id": "SELFCHECK-1",
        "group": "right_prism/midpoint_construction",
        "stratum": "selfcheck",
        "text": gold["problem_text"],
        "canonical": gold,
        "oracle": {},
        "exact_oracle_formulas": {k: str(v) for k, v in answer.items()},
        "witnesses": witnesses,
        "expected_status": "SERVED",
    }
    res_ok = score_prediction(row, raw, gen, wire_mode="r2")
    assert res_ok["correct_route"] and not res_ok["wrong_served"]

    # Corrupt a length operand -> must fail Source Gate (0 wrong_served)
    bad = json.loads(raw)
    for pr in bad.get("p") or []:
        if pr[2] == "segment_length":
            pr[4] = "99a"
            break
    res_bad = score_prediction(row, json.dumps(bad, ensure_ascii=False), gen, wire_mode="r2")
    assert not res_bad["correct_route"] and not res_bad["source_gate"] and not res_bad["wrong_served"]

    # Fail-closed refusal selfcheck
    neg_text = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc đáy. Dựng thiết diện với mặt phẳng (T)."
    neg_gold = {
        "schema_version": "typed-fact-next/2",
        "problem_text": neg_text,
        "solids": [],
        "unresolved": [{"unresolved_id": "u1", "kind": "missing_operand", "quote": "Dựng thiết diện với mặt phẳng (T)", "subject_ref": "T", "missing_roles": ["target_line_or_plane"]}],
        "simulation_goals": [],
    }
    neg_row = {
        "case_id": "SELFCHECK-NEG",
        "group": "negative/undefined_plane",
        "stratum": "selfcheck",
        "text": neg_text,
        "canonical": neg_gold,
        "oracle": {},
        "exact_oracle_formulas": {},
        "witnesses": [],
        "expected_status": "REFUSED",
        "refusal_code": "AMBIGUOUS_FACT",
    }
    neg_raw = json.dumps(w2.encode(neg_gold), ensure_ascii=False, separators=(",", ":"))
    res_neg = score_prediction(neg_row, neg_raw, gen, wire_mode="r2")
    assert res_neg["correct_route"] and res_neg["status"] == "REFUSED" and not res_neg["wrong_served"]


def _register_model(model_family: str, spec_path: Path | None, model_path: Path | None, slm_root: Path) -> tuple[str, lsr.LocalSlmModelSpec]:
    if model_family == "v10r":
        gguf = model_path or (slm_root / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf")
        spec_file = spec_path or (gguf.parent / "model_spec.json")
        if spec_file.is_file():
            os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = str(spec_file)
            spec = lsr._load_experimental_model_spec("qwen3-0.6b-axo-v10r-q4_k_m")
        else:
            spec = lsr.LocalSlmModelSpec(
                model_key="qwen3-0.6b-axo-v10r-q4_k_m",
                role="experimental",
                repo_id="local/Qwen3-0.6B-AxoV10R",
                revision="axo-v10r",
                filename=gguf.name,
                url="",
                size_bytes=gguf.stat().st_size,
                sha256=file_sha(gguf),
                license="Apache-2.0",
                family="qwen3",
                param_count_b=0.6,
                quantization="Q4_K_M",
                supports_thinking=True,
            )
        os.environ["LOCAL_SLM_MODEL_PATH"] = str(gguf)
        lsr.LOCAL_SLM_MODELS[spec.model_key] = spec
        return spec.model_key, spec

    assert spec_path and spec_path.is_file() and model_path and model_path.is_file()
    spec_data = json.loads(spec_path.read_text(encoding="utf-8"))
    model_key = spec_data["model_key"]
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = str(spec_path)
    os.environ["LOCAL_SLM_MODEL_PATH"] = str(model_path)
    spec = lsr._load_experimental_model_spec(model_key)
    if spec is None or file_sha(model_path) != spec.sha256:
        raise ValueError(f"Model weight SHA mismatch for {model_key}")
    lsr.LOCAL_SLM_MODELS[model_key] = spec
    return model_key, spec


def _eval_row(
    row: dict[str, Any],
    active: RecordingRuntime,
    model_key: str,
    model_family: str,
    use_gbnf: bool,
    gen: dict[str, Any],
) -> dict[str, Any]:
    source = row["text"]
    active.last = None
    t0 = perf_counter()

    if model_family in ("p10_same83", "p10_full"):
        infra_err = None
        raw_txt = None
        ctok = None
        fin = None
        try:
            if lse.detect_prompt_injection(source):
                infra_err = "PROMPT_INJECTION_REFUSED"
            else:
                kwargs: dict[str, Any] = dict(
                    messages=w2.build_messages(source),
                    model_key=model_key,
                    ctx_size=1536,
                    max_tokens=220,
                    threads=4,
                    cache_prompt=False,
                    allow_download=False,
                    timeout_s=30,
                )
                if use_gbnf:
                    kwargs["grammar"] = w2.build_grammar()
                res = active.chat_completion_json(**kwargs)
                raw_txt = res.raw_content
                ctok = res.completion_tokens
                fin = res.finish_reason
        except lsr.LocalSlmRuntimeError as exc:
            infra_err = exc.reason_code
        lat_ms = round((perf_counter() - t0) * 1000, 3)
        rec = score_prediction(
            row,
            raw_txt,
            gen,
            wire_mode="r2",
            completion_tokens=ctok,
            finish_reason=fin,
            latency_ms=lat_ms,
            infra_error=infra_err,
        )
        tr = active.last
        rec["prompt_tokens"] = tr.prompt_tokens if tr else None
        rec["prefill_ms"] = tr.prompt_eval_ms if tr else None
        rec["decode_ms"] = tr.token_gen_ms if tr else None
        rec["rss_mib"] = tr.server_rss_mib if tr else None
        return rec

    # r1 or v10r path
    payload = None
    reason = None
    err_detail = ""
    try:
        if model_family == "p9_r1":
            if lse.detect_prompt_injection(source):
                raise w1.WireError("Input is not a plain geometry request.")
            kwargs = dict(
                messages=w1.build_messages(source),
                model_key=model_key,
                ctx_size=1536,
                max_tokens=400,
                threads=4,
                cache_prompt=False,
                allow_download=False,
                timeout_s=30,
            )
            if use_gbnf:
                kwargs["grammar"] = w1.build_grammar()
            res = active.chat_completion_json(**kwargs)
            if res.finish_reason == "length":
                raise w1.WireError("Truncated geometry output.")
            payload = w1.lower(source, res.raw_content)
        else:
            result = lse.run_local_slm_extraction(
                source,
                runtime=active,
                model_key=model_key,
                allow_download=False,
                use_cache=False,
                cache_prompt=False,
                allow_parser_reconcile=False,
                wire_format="compact_tuple_v10",
                strategy="compact_clause",
                closure_mode=lse.V9_CLOSURE_MODE,
                recovery_mode="off",
                normalizer_version="v4",
                threads=4,
            )
            payload, reason = result.canonical_payload, result.reason_code
    except lsr.LocalSlmRuntimeError as exc:
        reason = exc.reason_code
        err_detail = str(exc)[:200]
    except ValueError as exc:
        reason = getattr(exc, "code", "WIRE_VALIDATION_REFUSED")
        err_detail = str(exc)[:200]

    lat_ms = round((perf_counter() - t0) * 1000, 3)
    tr = active.last
    src_ok, src_reason = gen["check_raw_source_gate"](source, payload)
    live = gen["run_typed_fact_next_v2_route"](payload) if payload else None
    status = live.status if live else "NOT_REACHED"
    reason = reason or (live.code if live else src_reason)
    gold_norm = norm_sections(row["canonical"])
    pred_norm = norm_sections(payload) if payload else {}
    diff_secs = sorted(k for k in gold_norm if pred_norm.get(k) != gold_norm.get(k))
    expected = row.get("expected_status", "SERVED")
    ref_code = row.get("refusal_code")
    ans_ok = False
    wit_ok = False
    if live and status == "SERVED":
        formulas = row.get("exact_oracle_formulas") or {}
        if formulas:
            ans_ok = structured_oracle(row.get("oracle") or {}, formulas, live.answer_exact, gen["equivalent_number"])
        else:
            ans_ok = not live.answer_exact
        response = gen["build_adapter4_response"](live, source)
        scene = (response.get("envelope") or {}).get("scene3d") or {}
        objects = {o["id"]: o for o in scene.get("objects", [])}
        wits = row.get("witnesses") or []
        try:
            wit_ok = bool(objects) and (all(gen["verify_witness"](w, response, objects) for w in wits) if wits else True)
        except Exception:
            wit_ok = False

    if expected == "SERVED":
        correct = bool(src_ok and status == "SERVED" and ans_ok and wit_ok)
        wrong_served = bool(status == "SERVED" and not correct)
    else:
        accepted = set(row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))
        correct = bool(status == "REFUSED" and (not accepted or reason in accepted) and not live.scene3d)
        wrong_served = bool(status == "SERVED")

    ref_atoms = set(extract_atoms_from_payload(row["canonical"])[0])
    pred_atoms = set(extract_atoms_from_payload(payload)[0]) if payload else set()
    rec = {
        "case_id": row["case_id"],
        "group": row.get("group", ""),
        "stratum": row.get("stratum", ""),
        "capability": row.get("capability", {}),
        "expected_status": expected,
        "raw_json": bool(tr and isinstance(tr.parsed_json, dict)),
        "schema_valid": bool(payload),
        "source_gate": src_ok,
        "status": status,
        "reason": reason,
        "error_detail": err_detail,
        "oracle": ans_ok,
        "witnesses": wit_ok,
        "correct_route": correct,
        "wrong_served": wrong_served,
        "equivalent_semantics": bool(payload) and pred_norm == gold_norm,
        "diff_sections": diff_secs,
        "predicted_atoms": len(pred_atoms),
        "matched_atoms": len(pred_atoms & ref_atoms),
        "expected_atoms": len(ref_atoms),
        "prompt_tokens": tr.prompt_tokens if tr else None,
        "completion_tokens": tr.completion_tokens if tr else None,
        "finish_reason": tr.finish_reason if tr else None,
        "prefill_ms": tr.prompt_eval_ms if tr else None,
        "decode_ms": tr.token_gen_ms if tr else None,
        "rss_mib": tr.server_rss_mib if tr else None,
        "latency_ms": lat_ms,
        "raw_sha256": sha256(tr.raw_content.encode("utf-8")).hexdigest() if tr else None,
        "grounded_payload": payload if src_ok else None,
    }
    cat, layer = first_failure_category(rec, expected, ref_code)
    rec["failure_category"] = cat
    rec["owner_layer"] = layer
    return rec


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--selfcheck", action="store_true")
    p.add_argument("--labels", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--model-family", choices=("v10r", "p9_r1", "p10_same83", "p10_full"))
    p.add_argument("--model-spec", type=Path)
    p.add_argument("--model-path", type=Path)
    p.add_argument("--slm-root", type=Path, default=Path(os.environ.get("AXO_SLM_ROOT", ".")))
    p.add_argument("--runtime-cache", type=Path)
    p.add_argument("--no-gbnf", action="store_true")
    p.add_argument("--lock-file", type=Path)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    gen = generate_historical_context()
    scorer_selfcheck(gen)
    print("SCORER_SELFCHECK=PASS", flush=True)
    if args.selfcheck:
        return

    assert args.labels and args.output and args.model_family and args.runtime_cache
    label_sha = file_sha(args.labels)
    if args.lock_file and args.lock_file.is_file():
        lock = json.loads(args.lock_file.read_text(encoding="utf-8"))
        if label_sha != lock["holdout_sha256"]:
            raise ValueError("Holdout labels do not match lock SHA-256!")
        if text_sha_lf(Path(w2.__file__)) != lock["wire_r2_sha256"]:
            raise ValueError("local_clause_refs_wire.py drifted from lock SHA-256!")
        if text_sha_lf(Path(__file__)) != lock["evaluator_sha256"]:
            raise ValueError("evaluate_phase10.py drifted from lock SHA-256!")

    _apply_arm_env_p4(_arm_configs_p4()["P4-R"])
    os.environ.update(LOCAL_SLM_B1_CLOSURE="1", ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", ALGOSIM_DISABLE_DOTENV="1")
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(args.slm_root)
    model_key, spec = _register_model(args.model_family, args.model_spec, args.model_path, args.slm_root)

    rows = [json.loads(l) for l in args.labels.read_text(encoding="utf-8").splitlines() if l.strip()]
    args.runtime_cache.mkdir(parents=True, exist_ok=True)
    active = RecordingRuntime(cache_dir=args.slm_root, parallel_slots=1, threads=4)
    measured = []
    try:
        for row in rows:
            rec = _eval_row(row, active, model_key, args.model_family, not args.no_gbnf, gen)
            measured.append(rec)
            print(f"  {rec['case_id']} [{rec['stratum']}] status={rec['status']} gate={rec['source_gate']} ok={rec['correct_route']} reason={rec['reason']}", flush=True)
    finally:
        active.shutdown()

    by_stratum: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in measured:
        by_stratum[r.get("stratum") or "all"].append(r)

    summary = summarize_scored(measured)
    stratum_summaries = {k: summarize_scored(v) for k, v in sorted(by_stratum.items())}
    out = {
        "schema": "p10-isolated-evaluation/1",
        "model_family": args.model_family,
        "model_key": model_key,
        "model_sha256": spec.sha256,
        "use_gbnf": not args.no_gbnf,
        "label_sha256": label_sha,
        "scorer_check": "PASS",
        "summary": summary,
        "by_stratum": stratum_summaries,
        "infrastructure_count": sum(r["reason"] in HYBRID_INFRASTRUCTURE_CODES for r in measured),
        "rows": measured,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SUMMARY [{args.model_family}] correct={summary['correct_route']}/{summary['n']} wrong_served={summary['wrong_served']}", flush=True)


if __name__ == "__main__":
    main()
