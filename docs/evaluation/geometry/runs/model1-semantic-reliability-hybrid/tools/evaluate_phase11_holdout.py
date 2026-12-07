"""Workstream G: Locked Phase 11 internal holdout (100) + exposed P10 (69) Isolated & Hybrid evaluation."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import file_digest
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

from app.ai import local_clause_refs_wire as w2, local_semantic_wire as w1, local_slm_extractor as lse, local_slm_runtime as lsr  # noqa: E402
from app.ai.hybrid_offline import hybrid_offline_policy  # noqa: E402
from evaluate_phase10 import _register_model  # noqa: E402
from evaluate_phase11_hybrid_diagnosis import _TracingRuntime, _run_hybrid_arm, _run_local_parser_arm  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4  # noqa: E402
from score_predictions_p11 import score_prediction_p11, summarize_scored_p11  # noqa: E402


def _eval_isolated(rows: list[dict[str, Any]], model_key: str, spec_path: Path | None, gguf_path: Path, wire_mode: str, gen: dict[str, Any]) -> dict[str, Any]:
    family = "v10r" if wire_mode == "v10" else model_key
    if family == "v10r":
        os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
        os.environ.pop("LOCAL_SLM_MODEL_PATH", None)
    mkey, _ = _register_model(family, spec_path, gguf_path, SLM_ROOT)
    rt = _TracingRuntime(cache_dir=SLM_ROOT, parallel_slots=1, threads=4)
    scored_rows: list[dict[str, Any]] = []
    grammar = w1.build_grammar() if wire_mode == "v10" else w2.build_grammar()
    try:
        for row in rows:
            t0 = perf_counter()
            raw_txt, ctok, fin, infra = None, None, None, None
            msgs = w1.build_messages(row["text"]) if wire_mode == "v10" else w2.build_messages(row["text"])
            try:
                if not lse.detect_prompt_injection(row["text"]):
                    res = rt.chat_completion_json(
                        messages=msgs, grammar=grammar, model_key=mkey,
                        ctx_size=1536, max_tokens=220, threads=4, cache_prompt=False, allow_download=False, timeout_s=30,
                    )
                    raw_txt, ctok, fin = res.raw_content, res.completion_tokens, res.finish_reason
                else:
                    infra = "PROMPT_INJECTION_REFUSED"
            except lsr.LocalSlmRuntimeError as exc:
                infra = exc.reason_code
            lat = round((perf_counter() - t0) * 1000.0, 2)
            scored_rows.append(score_prediction_p11(row, raw_txt, gen, wire_mode=wire_mode, completion_tokens=ctok, finish_reason=fin, latency_ms=lat, infra_error=infra))
    finally:
        rt.shutdown()
    by_stratum = {}
    for st in sorted({r["stratum"] for r in scored_rows}):
        by_stratum[st] = summarize_scored_p11([r for r in scored_rows if r["stratum"] == st])
    return {"summary": summarize_scored_p11(scored_rows), "by_stratum": by_stratum, "rows": scored_rows}


def _eval_hybrid(name: str, rows: list[dict[str, Any]], model_key: str, spec_path: Path | None, gguf_path: Path, wire_format: str | None, gen: dict[str, Any], policy: Any) -> dict[str, Any]:
    family = "v10r" if wire_format is None else model_key
    if family == "v10r":
        os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
        os.environ.pop("LOCAL_SLM_MODEL_PATH", None)
    mkey, _ = _register_model(family, spec_path, gguf_path, SLM_ROOT)
    rt = _TracingRuntime(cache_dir=SLM_ROOT, parallel_slots=1, threads=4)
    try:
        return _run_hybrid_arm(name, rows, model_key=mkey, wire_format=wire_format, rt=rt, gen=gen, policy=policy, raw_to_slm=False)
    finally:
        rt.shutdown()


def _union_pair(parser_arm: dict[str, Any], iso_arm: dict[str, Any]) -> dict[str, Any]:
    p_map = {r["case_id"]: r for r in parser_arm["rows"]}
    i_map = {r["case_id"]: r for r in iso_arm["rows"]}
    u, both, po, so, neither = 0, 0, 0, 0, 0
    for cid, pr in p_map.items():
        p_ok = bool(pr["correct_route"])
        i_ok = bool(i_map[cid]["correct_route"])
        if p_ok or i_ok:
            u += 1
        if p_ok and i_ok:
            both += 1
        elif p_ok:
            po += 1
        elif i_ok:
            so += 1
        else:
            neither += 1
    return {"n": len(p_map), "oracle_union_correct": u, "both_correct": both, "parser_only": po, "slm_only": so, "neither": neither}


def _eval_suite(suite_name: str, rows: list[dict[str, Any]], p11_spec: Path, p11_gguf: Path, p10_spec: Path, p10_gguf: Path, v10r_spec: Path | None, v10r_gguf: Path, gen: dict[str, Any], policy: Any) -> dict[str, Any]:
    print(f"=== Evaluating suite [{suite_name}] n={len(rows)} ===", flush=True)
    arms: dict[str, Any] = {}
    os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
    os.environ.pop("LOCAL_SLM_MODEL_PATH", None)
    v10r_key, _ = _register_model("v10r", v10r_spec, v10r_gguf, SLM_ROOT)
    arms["local_parser_only"] = _run_local_parser_arm(rows, model_key=v10r_key, gen=gen, policy=policy)
    arms["v10r_isolated"] = _eval_isolated(rows, "v10r", v10r_spec, v10r_gguf, "v10", gen)
    arms["p10_full_isolated"] = _eval_isolated(rows, "p10_full", p10_spec, p10_gguf, "r2", gen)
    arms["p11_selected_isolated"] = _eval_isolated(rows, "p11_selected", p11_spec, p11_gguf, "r2", gen)
    arms["p8s_hybrid_prod"] = _eval_hybrid("p8s_hybrid_prod", rows, "v10r", v10r_spec, v10r_gguf, None, gen, policy)
    arms["p10_hybrid_prod"] = _eval_hybrid("p10_hybrid_prod", rows, "p10_full", p10_spec, p10_gguf, "compact_clause_refs_v2", gen, policy)
    arms["p11_hybrid_prod"] = _eval_hybrid("p11_hybrid_prod", rows, "p11_selected", p11_spec, p11_gguf, "compact_clause_refs_v2", gen, policy)
    arms["oracle_union_p11"] = {"summary": _union_pair(arms["local_parser_only"], arms["p11_selected_isolated"])}
    arms["oracle_union_p10"] = {"summary": _union_pair(arms["local_parser_only"], arms["p10_full_isolated"])}
    return arms


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--p11-spec", type=Path, required=True)
    p.add_argument("--p11-gguf", type=Path, required=True)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", GEMINI_API_KEY="", ALGOSIM_DISABLE_DOTENV="1", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    _apply_arm_env_p4(_arm_configs_p4()["P4-R"])
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(SLM_ROOT)
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    gen = generate_historical_context()

    # Strictly verify holdout lock BEFORE evaluating!
    lock_path = RUN / "inputs/phase11-internal-holdout.lock.json"
    hold_path = P11_STUDY / "datasets/holdout_p11.jsonl"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    with hold_path.open("rb") as fh:
        actual_sha = file_digest(fh, "sha256").hexdigest()
    if actual_sha != lock["holdout_sha256"]:
        raise RuntimeError(f"Holdout lock SHA mismatch: {actual_sha} != {lock['holdout_sha256']}")

    p11_hold_rows = [json.loads(l) for l in hold_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    p10_hold_rows = [json.loads(l) for l in (P10_STUDY / "dataset/holdout.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    p10_spec = P10_STUDY / "p10-r2-full/model/model_spec.json"
    p10_gguf = P10_STUDY / "p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf"
    v10r_spec_p = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/model_spec.json"
    v10r_spec = v10r_spec_p if v10r_spec_p.is_file() else None
    v10r_gguf = SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"

    locked_res = _eval_suite("locked_p11_100", p11_hold_rows, args.p11_spec, args.p11_gguf, p10_spec, p10_gguf, v10r_spec, v10r_gguf, gen, policy)
    diag69_res = _eval_suite("exposed_p10_69", p10_hold_rows, args.p11_spec, args.p11_gguf, p10_spec, p10_gguf, v10r_spec, v10r_gguf, gen, policy)

    (P11_STUDY / "eval_holdout_full.json").write_text(json.dumps({"locked_p11_100": locked_res, "exposed_p10_69": diag69_res}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def compact(suite_dict: dict[str, Any]) -> dict[str, Any]:
        return {k: {"summary": v["summary"], **({"by_stratum": v["by_stratum"]} if "by_stratum" in v else {})} for k, v in suite_dict.items()}

    report = {
        "schema": "p11-isolated-and-hybrid-eval/1",
        "holdout_lock_sha256_verified": actual_sha,
        "locked_p11_holdout_100": compact(locked_res),
        "exposed_p10_diagnostic_69": compact(diag69_res),
    }
    (RUN / "ISOLATED_AND_HYBRID_EVALUATION.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for sname, sdata in (("locked_p11_100", report["locked_p11_holdout_100"]), ("exposed_p10_69", report["exposed_p10_diagnostic_69"])):
        print(f"--- {sname} ---")
        for k, v in sdata.items():
            print(" ", k, "=>", v["summary"])


if __name__ == "__main__":
    main()
