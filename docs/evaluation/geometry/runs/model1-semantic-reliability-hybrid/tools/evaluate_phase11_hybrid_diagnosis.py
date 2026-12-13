"""Workstream B/C paired diagnosis on 69 exposed P10 cases & val40 quantization/GBNF delta."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import types
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SLM_ROOT = Path(os.environ.get("AXO_SLM_ROOT", r"C:\tmp\axo-slm"))
P10_STUDY = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS), str(RUN / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2, local_slm_extractor as lse, local_slm_runtime as lsr  # noqa: E402
from app.ai.adaptive_input_router import (  # noqa: E402
    _NORMALIZER_RECOVERABLE_GATE_CODES,
    _should_escalate_to_compact_slm,
    normalize_problem_text,
    route_text_input,
    route_text_input_local_slm,
    strip_trailing_multiple_choice_options,
)
from app.ai.hybrid_offline import hybrid_offline_policy  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from evaluate_learning import RecordingRuntime, structured_oracle  # noqa: E402
from evaluate_phase10 import _register_model  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4  # noqa: E402
from score_predictions_p11 import score_prediction_p11, summarize_scored_p11  # noqa: E402


class _TracingRuntime(RecordingRuntime):
    def __init__(self, *args: Any, grammar_override: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.call_count = 0
        self.grammar_override = grammar_override

    def chat_completion_json(self, **kwargs: Any) -> Any:
        self.call_count += 1
        if self.grammar_override is not None and "grammar" in kwargs:
            kwargs = {**kwargs, "grammar": self.grammar_override}
        return super().chat_completion_json(**kwargs)


def _load_pre_tighten_grammar() -> str:
    src = subprocess.check_output(
        ["git", "-C", str(REPO), "show", "1d2fed64134657784fe10b980df32b023d7f654a:backend/app/ai/local_clause_refs_wire.py"],
        text=True,
        encoding="utf-8",
    )
    mod = types.ModuleType("_pre_tighten_w2")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(src, "<git:1d2fed64:local_clause_refs_wire.py>", "exec"), mod.__dict__)
        return str(mod.build_grammar())
    finally:
        sys.modules.pop(mod.__name__, None)


def _run_local_parser_arm(
    rows: list[dict[str, Any]],
    *,
    model_key: str,
    gen: dict[str, Any],
    policy: Any,
) -> dict[str, Any]:
    class _ParserOnlyRuntime:
        def chat_completion_json(self, **kw: Any) -> Any:
            raise lsr.LocalSlmRuntimeError("LOCAL_SLM_DISABLED", "parser-only arm")

    rt_dummy = _TracingRuntime(cache_dir=SLM_ROOT, parallel_slots=1, threads=4)
    out_rows: list[dict[str, Any]] = []
    for row in rows:
        t0 = perf_counter()
        outcome = route_text_input_local_slm(
            row["text"],
            model_key=model_key,
            wire_format="compact_clause_refs_v2",
            runtime=_ParserOnlyRuntime(),
            strategy="compact_clause",
            closure_mode=lse.V9_CLOSURE_MODE,
            normalizer_version="v4",
            allow_download=False,
            recovery_mode="off",
            use_cache=False,
            cache_prompt=False,
            threads=4,
            timeout_seconds=15.0,
            policy=policy,
        )
        lat_ms = (perf_counter() - t0) * 1000.0
        out_rows.append(_score_outcome(row, outcome, rt_dummy, 0, lat_ms, gen))
    by_stratum = {}
    for st in sorted({r["stratum"] for r in out_rows}):
        by_stratum[st] = _summarize([r for r in out_rows if r["stratum"] == st])
    return {"arm": "local_parser_only", "summary": _summarize(out_rows), "by_stratum": by_stratum, "rows": out_rows}


def _oracle_union_summary(arms: dict[str, Any], parser_key: str, iso_key: str, v4_key: str, raw_key: str) -> dict[str, Any]:
    p_rows = {r["case_id"]: r for r in arms[parser_key]["rows"]}
    i_rows = {r["case_id"]: r for r in arms[iso_key]["rows"]}
    v_rows = {r["case_id"]: r for r in arms[v4_key]["rows"]}
    r_rows = {r["case_id"]: r for r in arms[raw_key]["rows"]}
    cids = list(p_rows.keys())
    union_ok, both_ok, parser_only_ok, slm_only_ok, neither_ok = 0, 0, 0, 0, 0
    conflicts_raw, conflicts_v4 = [], []
    for cid in cids:
        po = bool(p_rows[cid]["correct_route"])
        io = bool(i_rows[cid]["correct_route"])
        vo = bool(v_rows[cid]["correct_route"])
        ro = bool(r_rows[cid]["correct_route"])
        if po or io:
            union_ok += 1
        if po and io:
            both_ok += 1
        elif po and not io:
            parser_only_ok += 1
        elif io and not po:
            slm_only_ok += 1
        else:
            neither_ok += 1
        if po and not ro:
            conflicts_raw.append({"case_id": cid, "stratum": p_rows[cid]["stratum"], "parser": p_rows[cid]["attribution"], "hybrid_raw": r_rows[cid]["reason"] or r_rows[cid]["status"]})
        if po and not vo:
            conflicts_v4.append({"case_id": cid, "stratum": p_rows[cid]["stratum"], "parser": p_rows[cid]["attribution"], "hybrid_v4": v_rows[cid]["reason"] or v_rows[cid]["status"]})
    return {
        "n": len(cids),
        "oracle_union_correct": union_ok,
        "both_correct": both_ok,
        "parser_only_correct": parser_only_ok,
        "slm_only_correct": slm_only_ok,
        "neither_correct": neither_ok,
        "parser_won_but_hybrid_raw_lost": conflicts_raw,
        "parser_won_but_hybrid_v4_lost": conflicts_v4,
    }


def _score_outcome(row: dict[str, Any], outcome: Any, rt: _TracingRuntime, calls_before: int, lat_ms: float, gen: dict[str, Any]) -> dict[str, Any]:
    resp = outcome.response or {}
    rd = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    status = outcome.status or resp.get("status", "REFUSED")
    reason = (rd.get("refusal") or {}).get("code") or env.get("reason_code") or resp.get("error_code")
    slm_env = rd.get("slm_grounding_envelope") or {}
    expected = row.get("expected_status", "SERVED")
    ref_code = row.get("refusal_code")
    ans_ok = False
    wit_ok = False
    if status == "SERVED":
        formulas = row.get("exact_oracle_formulas") or {}
        ans_exact = env.get("answer_exact") or rd.get("answer_exact") or {}
        ans_ok = structured_oracle(row.get("oracle") or {}, formulas, ans_exact, gen["equivalent_number"]) if formulas else (not ans_exact)
        scene = env.get("scene3d") or rd.get("scene3d") or {}
        objs = {o["id"]: o for o in scene.get("objects", [])}
        wits = row.get("witnesses") or []
        try:
            wit_ok = bool(objs) and (all(gen["verify_witness"](w, resp, objs) for w in wits) if wits else True)
        except Exception:
            wit_ok = False

    if expected == "SERVED":
        correct = bool(status == "SERVED" and ans_ok and wit_ok)
        wrong_served = bool(status == "SERVED" and not correct)
        correct_strict = correct
    else:
        accepted = {str(c).upper() for c in (row.get("accepted_refusal_codes") or ([ref_code] if ref_code else []))}
        reason_u = str(reason or "").upper()
        scene = env.get("scene3d") or rd.get("scene3d") or {}
        # Strict match vs canonical domain out-of-scope equivalence (GATE_OUT_OF_SCOPE == OUT_OF_SCOPE)
        correct_strict = bool(status == "REFUSED" and (not accepted or reason_u in accepted) and not scene.get("objects"))
        accepted_equiv = set(accepted)
        if "OUT_OF_SCOPE" in accepted_equiv:
            accepted_equiv.add("GATE_OUT_OF_SCOPE")
        correct = bool(status == "REFUSED" and (not accepted_equiv or reason_u in accepted_equiv) and not scene.get("objects"))
        wrong_served = bool(status == "SERVED")

    slm_calls = rt.call_count - calls_before
    chosen_route = getattr(outcome.telemetry, "chosen_route", "")
    ext_mode = rd.get("extraction_mode")
    if expected != "SERVED" and correct:
        attrib = "clean_refusal_parser" if slm_calls == 0 else "clean_refusal_slm"
    elif wrong_served:
        attrib = "wrong_served"
    elif not correct:
        attrib = "failed"
    elif slm_calls == 0:
        attrib = "parser_only"
    else:
        attrib = "model1_only"

    tr = rt.last if slm_calls > 0 else None
    return {
        "case_id": row["case_id"],
        "stratum": row.get("stratum", ""),
        "expected_status": expected,
        "status": status,
        "reason": reason,
        "chosen_route": chosen_route,
        "extraction_mode": ext_mode,
        "slm_calls": slm_calls,
        "oracle": ans_ok,
        "witnesses": wit_ok,
        "correct_route": correct,
        "correct_strict_refusal": correct_strict,
        "wrong_served": wrong_served,
        "attribution": attrib,
        "latency_ms": round(lat_ms, 2),
        "completion_tokens": tr.completion_tokens if tr else None,
        "rss_mib": tr.server_rss_mib if tr else None,
    }


def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] != "SERVED"]
    lats = sorted(r["latency_ms"] for r in rows)
    n = len(lats)
    return {
        "n": len(rows),
        "correct": sum(r["correct_route"] for r in rows),
        "correct_strict_refusal": sum(r["correct_strict_refusal"] for r in rows),
        "positive_correct": sum(r["correct_route"] for r in pos),
        "n_positive": len(pos),
        "negative_correct": sum(r["correct_route"] for r in neg),
        "negative_strict_refusal": sum(r["correct_strict_refusal"] for r in neg),
        "n_negative": len(neg),
        "wrong_served": sum(r["wrong_served"] for r in rows),
        "total_slm_calls": sum(r["slm_calls"] for r in rows),
        "attribution_counts": dict(Counter(r["attribution"] for r in rows)),
        "p50_ms": round(lats[n // 2], 2) if n else 0.0,
        "p95_ms": round(lats[min(n - 1, int(0.95 * n))], 2) if n else 0.0,
        "total_ms": round(sum(lats), 2),
    }


def _run_hybrid_arm(
    name: str,
    rows: list[dict[str, Any]],
    *,
    model_key: str,
    wire_format: str | None,
    rt: _TracingRuntime,
    gen: dict[str, Any],
    policy: Any,
    raw_to_slm: bool = False,
) -> dict[str, Any]:
    out_rows: list[dict[str, Any]] = []
    for row in rows:
        cb = rt.call_count
        t0 = perf_counter()
        if not raw_to_slm:
            outcome = route_text_input_local_slm(
                row["text"],
                model_key=model_key,
                wire_format=wire_format,
                runtime=rt,
                strategy="compact_clause",
                closure_mode=lse.V9_CLOSURE_MODE,
                normalizer_version="v4",
                allow_download=False,
                recovery_mode="same_model_bounded" if wire_format != "compact_clause_refs_v2" else "off",
                use_cache=False,
                cache_prompt=False,
                threads=4,
                timeout_seconds=45.0,
                policy=policy,
            )
        else:
            # First run deterministic parser + v4 parser recovery cleanly; if SLM needed, pass raw source to r2
            class _NoCall:
                def chat_completion_json(self, **kw: Any) -> Any:
                    raise RuntimeError("_NO_SLM_DIRECT")

            try:
                outcome = route_text_input_local_slm(
                    row["text"],
                    model_key=model_key,
                    wire_format=wire_format,
                    runtime=_NoCall(),
                    strategy="compact_clause",
                    closure_mode=lse.V9_CLOSURE_MODE,
                    normalizer_version="v4",
                    allow_download=False,
                    recovery_mode="off",
                    use_cache=False,
                    cache_prompt=False,
                    threads=4,
                    timeout_seconds=45.0,
                    policy=policy,
                )
            except RuntimeError as exc:
                if "_NO_SLM_DIRECT" not in str(exc):
                    raise
                outcome = route_text_input_local_slm(
                    row["text"],
                    model_key=model_key,
                    wire_format=wire_format,
                    runtime=rt,
                    strategy="compact_clause",
                    closure_mode=lse.V9_CLOSURE_MODE,
                    use_verified_normalizer=False,
                    normalizer_version="v4",
                    allow_download=False,
                    recovery_mode="off",
                    use_cache=False,
                    cache_prompt=False,
                    threads=4,
                    timeout_seconds=45.0,
                    policy=policy,
                )
        lat_ms = (perf_counter() - t0) * 1000.0
        rec = _score_outcome(row, outcome, rt, cb, lat_ms, gen)
        out_rows.append(rec)
    by_stratum = {}
    for st in sorted({r["stratum"] for r in out_rows}):
        by_stratum[st] = _summarize([r for r in out_rows if r["stratum"] == st])
    return {"arm": name, "summary": _summarize(out_rows), "by_stratum": by_stratum, "rows": out_rows}


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--grammar-tag", choices=("pre_tighten", "tightened"), required=True)
    p.add_argument("--skip-val40", action="store_true")
    p.add_argument("--reverify-fixed", action="store_true")
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", GEMINI_API_KEY="", ALGOSIM_DISABLE_DOTENV="1", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    _apply_arm_env_p4(_arm_configs_p4()["P4-R"])
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(SLM_ROOT)
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    gen = generate_historical_context()

    hold_rows = [json.loads(l) for l in (P10_STUDY / "dataset/holdout.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    val_rows = [json.loads(l) for l in (P10_STUDY / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    p10_spec = P10_STUDY / "p10-r2-full/model/model_spec.json"
    p10_gguf = P10_STUDY / "p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf"
    p10_key, _ = _register_model("p10_full", p10_spec, p10_gguf, SLM_ROOT)

    grammar_override = _load_pre_tighten_grammar() if args.grammar_tag == "pre_tighten" else None
    active_grammar = grammar_override or w2.build_grammar()
    rt = _TracingRuntime(cache_dir=SLM_ROOT, parallel_slots=1, threads=4, grammar_override=grammar_override)
    out_path = RUN / f"DIAGNOSIS_{args.grammar_tag}.json"
    storage_diag = STORAGE_ROOT / f"research/SS1/semantic-reliability-hybrid-20261206/diag_{args.grammar_tag}.json"
    try:
        if args.reverify_fixed:
            if not storage_diag.is_file():
                raise FileNotFoundError(f"Expected existing {storage_diag} for --reverify-fixed")
            arms = json.loads(storage_diag.read_text(encoding="utf-8"))
            arms["p11_hybrid_prod_r2_fixed"] = _run_hybrid_arm(
                "p11_hybrid_prod_r2_fixed",
                hold_rows,
                model_key=p10_key,
                wire_format="compact_clause_refs_v2",
                rt=rt,
                gen=gen,
                policy=policy,
                raw_to_slm=False,
            )
            rt.shutdown()
            rt.grammar_override = None
            os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
            os.environ.pop("LOCAL_SLM_MODEL_PATH", None)
            v10r_spec = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/model_spec.json"
            v10r_gguf = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"
            v10r_key, _ = _register_model("v10r", v10r_spec if v10r_spec.is_file() else None, v10r_gguf, SLM_ROOT)
            arms["p8s_hybrid_reverified"] = _run_hybrid_arm(
                "p8s_hybrid_reverified",
                hold_rows,
                model_key=v10r_key,
                wire_format=None,
                rt=rt,
                gen=gen,
                policy=policy,
                raw_to_slm=False,
            )
            if "local_parser_only" in arms and f"p10_isolated_{args.grammar_tag}" in arms:
                v4_key = f"p11_hybrid_v4_to_slm_{args.grammar_tag}"
                arms["oracle_union_summary"] = {
                    "summary": _oracle_union_summary(
                        arms,
                        "local_parser_only",
                        f"p10_isolated_{args.grammar_tag}",
                        v4_key if v4_key in arms else "p11_hybrid_prod_r2_fixed",
                        "p11_hybrid_prod_r2_fixed",
                    )
                }
        else:
            arms = {}
            if args.grammar_tag == "tightened":
                arms["local_parser_only"] = _run_local_parser_arm(hold_rows, model_key=p10_key, gen=gen, policy=policy)
            # Run P11-Hybrid-v4-to-SLM and P11-Hybrid-Raw-to-SLM using production route_text_input_local_slm
            arms[f"p11_hybrid_v4_to_slm_{args.grammar_tag}"] = _run_hybrid_arm(
                f"p11_hybrid_v4_to_slm_{args.grammar_tag}",
                hold_rows,
                model_key=p10_key,
                wire_format="compact_clause_refs_v2",
                rt=rt,
                gen=gen,
                policy=policy,
                raw_to_slm=False,
            )
            arms[f"p11_hybrid_raw_to_slm_{args.grammar_tag}"] = _run_hybrid_arm(
                f"p11_hybrid_raw_to_slm_{args.grammar_tag}",
                hold_rows,
                model_key=p10_key,
                wire_format="compact_clause_refs_v2",
                rt=rt,
                gen=gen,
                policy=policy,
                raw_to_slm=True,
            )

            # Also evaluate P10-M1-r2-full isolated under current grammar (to quantify tightened-GBNF delta!)
            iso_rows: list[dict[str, Any]] = []
            for row in hold_rows:
                t0 = perf_counter()
                raw_txt, ctok, fin, infra = None, None, None, None
                try:
                    if not lse.detect_prompt_injection(row["text"]):
                        res = rt.chat_completion_json(
                            messages=w2.build_messages(row["text"]),
                            grammar=active_grammar,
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
                        infra = "PROMPT_INJECTION_REFUSED"
                except lsr.LocalSlmRuntimeError as exc:
                    infra = exc.reason_code
                lat = round((perf_counter() - t0) * 1000, 2)
                iso_rows.append(score_prediction_p11(row, raw_txt, gen, wire_mode="r2", completion_tokens=ctok, finish_reason=fin, latency_ms=lat, infra_error=infra))
            arms[f"p10_isolated_{args.grammar_tag}"] = {"summary": summarize_scored_p11(iso_rows), "rows": iso_rows}

            if not args.skip_val40:
                v40_rows: list[dict[str, Any]] = []
                for row in val_rows:
                    t0 = perf_counter()
                    raw_txt, ctok, fin, infra = None, None, None, None
                    try:
                        if not lse.detect_prompt_injection(row["text"]):
                            res = rt.chat_completion_json(
                                messages=w2.build_messages(row["text"]),
                                grammar=active_grammar,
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
                            infra = "PROMPT_INJECTION_REFUSED"
                    except lsr.LocalSlmRuntimeError as exc:
                        infra = exc.reason_code
                    lat = round((perf_counter() - t0) * 1000, 2)
                    v40_rows.append(score_prediction_p11(row, raw_txt, gen, wire_mode="r2", completion_tokens=ctok, finish_reason=fin, latency_ms=lat, infra_error=infra))
                arms[f"val40_isolated_{args.grammar_tag}"] = {"summary": summarize_scored_p11(v40_rows), "rows": v40_rows}

            if args.grammar_tag == "tightened":
                rt.shutdown()
                rt.grammar_override = None
                os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
                os.environ.pop("LOCAL_SLM_MODEL_PATH", None)
                v10r_spec = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/model_spec.json"
                v10r_gguf = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"
                v10r_key, _ = _register_model("v10r", v10r_spec if v10r_spec.is_file() else None, v10r_gguf, SLM_ROOT)
                arms["p8s_hybrid_reverified"] = _run_hybrid_arm(
                    "p8s_hybrid_reverified",
                    hold_rows,
                    model_key=v10r_key,
                    wire_format=None,
                    rt=rt,
                    gen=gen,
                    policy=policy,
                    raw_to_slm=False,
                )
                arms["oracle_union_summary"] = {
                    "summary": _oracle_union_summary(
                        arms,
                        "local_parser_only",
                        f"p10_isolated_{args.grammar_tag}",
                        f"p11_hybrid_v4_to_slm_{args.grammar_tag}",
                        f"p11_hybrid_raw_to_slm_{args.grammar_tag}",
                    )
                }
    finally:
        rt.shutdown()

    # Merge into repo-safe report without raw outputs (details in storage)
    storage_diag.parent.mkdir(parents=True, exist_ok=True)
    storage_diag.write_text(json.dumps(arms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    compact = {k: {"summary": v["summary"], **({"by_stratum": v["by_stratum"]} if "by_stratum" in v else {})} for k, v in arms.items()}
    out_path.write_text(json.dumps(compact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for k, v in compact.items():
        print(f"ARM [{k}]: {v['summary']}")


if __name__ == "__main__":
    main()
