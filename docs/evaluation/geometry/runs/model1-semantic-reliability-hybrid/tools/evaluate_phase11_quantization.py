"""Workstream F: Paired quantization & GBNF diagnosis on P10 val40 and Phase 11 val60 (FP32 vs Q4/Q5 x no-GBNF/GBNF)."""
from __future__ import annotations

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SLM_ROOT = Path(os.environ.get("AXO_SLM_ROOT", r"C:\tmp\axo-slm"))
P10_STUDY = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206"
P11_STUDY = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS), str(RUN / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2, local_slm_extractor as lse, local_slm_runtime as lsr  # noqa: E402
from evaluate_phase10 import _register_model  # noqa: E402
from evaluate_phase11_hybrid_diagnosis import _TracingRuntime, _load_pre_tighten_grammar  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from score_predictions_p11 import score_prediction_p11, summarize_scored_p11  # noqa: E402


def _eval_gguf_arm(
    name: str,
    rows: list[dict[str, Any]],
    spec_path: Path,
    gguf_path: Path,
    grammar: str | None,
    gen: dict[str, Any],
) -> dict[str, Any]:
    rt = _TracingRuntime(cache_dir=SLM_ROOT, parallel_slots=1, threads=4)
    model_key, _ = _register_model(name, spec_path, gguf_path, SLM_ROOT)
    scored_rows: list[dict[str, Any]] = []
    try:
        for row in rows:
            t0 = perf_counter()
            raw_txt, ctok, fin, infra, rss = None, None, None, None, None
            try:
                if not lse.detect_prompt_injection(row["text"]):
                    res = rt.chat_completion_json(
                        messages=w2.build_messages(row["text"]),
                        grammar=grammar,
                        model_key=model_key,
                        ctx_size=1536,
                        max_tokens=220,
                        threads=4,
                        cache_prompt=False,
                        allow_download=False,
                        timeout_s=30,
                    )
                    raw_txt, ctok, fin, rss = res.raw_content, res.completion_tokens, res.finish_reason, res.server_rss_mib
                else:
                    infra = "PROMPT_INJECTION_REFUSED"
            except lsr.LocalSlmRuntimeError as exc:
                infra = exc.reason_code
            lat = round((perf_counter() - t0) * 1000.0, 2)
            rec = score_prediction_p11(row, raw_txt, gen, wire_mode="r2", completion_tokens=ctok, finish_reason=fin, latency_ms=lat, infra_error=infra)
            rec["rss_mib"] = rss
            scored_rows.append(rec)
    finally:
        rt.shutdown()
    lats = sorted(r["latency_ms"] for r in scored_rows)
    ctoks = [r["completion_tokens"] for r in scored_rows if r.get("completion_tokens") is not None]
    rss_vals = [r["rss_mib"] for r in scored_rows if r.get("rss_mib") is not None]
    n = len(lats)
    sm = summarize_scored_p11(scored_rows)
    sm["p50_ms"] = round(lats[n // 2], 2) if n else None
    sm["p95_ms"] = round(lats[min(n - 1, int(0.95 * n))], 2) if n else None
    sm["avg_completion_tokens"] = round(sum(ctoks) / len(ctoks), 2) if ctoks else None
    sm["peak_rss_mib"] = round(max(rss_vals), 2) if rss_vals else None
    return {"summary": sm, "rows": scored_rows}


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--p11-run-name", required=True)
    p.add_argument("--p11-model-prefix", default="AxoP11R2")
    p.add_argument("--p11-fp32-scored", type=Path, required=True)
    p.add_argument("--skip-val40", action="store_true")
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", GEMINI_API_KEY="", ALGOSIM_DISABLE_DOTENV="1", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(SLM_ROOT)
    gen = generate_historical_context()

    pre_gbnf = _load_pre_tighten_grammar()
    tight_gbnf = w2.build_grammar()
    p10_spec = P10_STUDY / "p10-r2-full/model/model_spec.json"
    p10_gguf = P10_STUDY / "p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf"
    out: dict[str, Any] = {"schema": "p11-quantization-diagnosis/1", "p11_run_name": args.p11_run_name}

    if not args.skip_val40:
        val40_rows = [json.loads(l) for l in (P10_STUDY / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        p10_fp32 = json.loads((P10_STUDY / "p10-r2-full/val_epochs/post_merge_fp32_scored.json").read_text(encoding="utf-8"))["summary"]
        q4_no = _eval_gguf_arm("p10_val40_nogbnf", val40_rows, p10_spec, p10_gguf, None, gen)
        q4_pre = _eval_gguf_arm("p10_val40_pre", val40_rows, p10_spec, p10_gguf, pre_gbnf, gen)
        q4_tight = _eval_gguf_arm("p10_val40_tight", val40_rows, p10_spec, p10_gguf, tight_gbnf, gen)
        out["p10_val40"] = {
            "fp32_merged": p10_fp32,
            "q4_k_m_no_gbnf": q4_no["summary"],
            "q4_k_m_pre_tighten_gbnf": q4_pre["summary"],
            "q4_k_m_tightened_gbnf": q4_tight["summary"],
        }

    val60_rows = [json.loads(l) for l in (P11_STUDY / "datasets/val_p11_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    p11_fp32_sum = json.loads(args.p11_fp32_scored.read_text(encoding="utf-8"))["summary"]
    mroot = SLM_ROOT / f"experimental/p11-20261206/models/{args.p11_run_name}"
    q4_dir = mroot / f"{args.p11_run_name}-q4_k_m"
    q5_dir = mroot / f"{args.p11_run_name}-q5_k_m"

    v60_p10_tight = _eval_gguf_arm("p10_val60_tight", val60_rows, p10_spec, p10_gguf, tight_gbnf, gen)
    v60_q4_no = _eval_gguf_arm("p11_q4_nogbnf", val60_rows, q4_dir / "model_spec.json", q4_dir / f"{args.p11_model_prefix}-Q4_K_M.gguf", None, gen)
    v60_q4_gb = _eval_gguf_arm("p11_q4_gbnf", val60_rows, q4_dir / "model_spec.json", q4_dir / f"{args.p11_model_prefix}-Q4_K_M.gguf", tight_gbnf, gen)
    v60_q5_no = _eval_gguf_arm("p11_q5_nogbnf", val60_rows, q5_dir / "model_spec.json", q5_dir / f"{args.p11_model_prefix}-Q5_K_M.gguf", None, gen)
    v60_q5_gb = _eval_gguf_arm("p11_q5_gbnf", val60_rows, q5_dir / "model_spec.json", q5_dir / f"{args.p11_model_prefix}-Q5_K_M.gguf", tight_gbnf, gen)

    q4s, q5s = v60_q4_gb["summary"], v60_q5_gb["summary"]
    q4_key = (1 if q4s["wrong_served"] == 0 else 0, q4s["correct_route"], q4s["negative_correct"], -(q4s["p50_ms"] or 99999))
    q5_key = (1 if q5s["wrong_served"] == 0 else 0, q5s["correct_route"], q5s["negative_correct"], -(q5s["p50_ms"] or 99999))
    # Select Q5_K_M strictly if it gives >= +2 correct (with 0 wrong_served) or fixes wrong_served; otherwise keep Q4_K_M for efficiency.
    if q5s["wrong_served"] == 0 and (q4s["wrong_served"] > 0 or (q5s["correct_route"] - q4s["correct_route"]) >= 2):
        selected_q = "Q5_K_M"
    elif q4_key >= q5_key:
        selected_q = "Q4_K_M"
    else:
        selected_q = "Q5_K_M" if (q5s["correct_route"] - q4s["correct_route"]) >= 2 else "Q4_K_M"

    out["p11_val60"] = {
        "p10_full_q4_k_m_tightened_gbnf": v60_p10_tight["summary"],
        "fp32_merged": p11_fp32_sum,
        "q4_k_m_no_gbnf": v60_q4_no["summary"],
        "q4_k_m_tightened_gbnf": q4s,
        "q5_k_m_no_gbnf": v60_q5_no["summary"],
        "q5_k_m_tightened_gbnf": q5s,
        "selected_quantization": selected_q,
        "selection_rationale": "Deterministic strict selection on val_p11 (0 wrong_served priority; Q5 selected only if >= +2 correct or avoids wrong_served; else Q4_K_M for latency/RSS efficiency).",
    }

    (P11_STUDY / "quantization_diagnosis_full.json").write_text(
        json.dumps({"p11_val60_arms": {k: v["rows"] for k, v in (("p10_tight", v60_p10_tight), ("q4_no", v60_q4_no), ("q4_gb", v60_q4_gb), ("q5_no", v60_q5_no), ("q5_gb", v60_q5_gb))}}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (RUN / "QUANTIZATION_DIAGNOSIS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SELECTED_QUANT:", selected_q, "Q4:", q4s["correct_route"], "Q5:", q5s["correct_route"])


if __name__ == "__main__":
    main()
