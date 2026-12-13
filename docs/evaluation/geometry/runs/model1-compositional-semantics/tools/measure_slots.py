"""Offline paired slot admission pilot. Uses the same four gold problems in both arms."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import time

from app.ai.local_slm_extractor import run_local_slm_extraction
from evaluate_model1_semantic_scoring import check_raw_source_gate, score_semantic_payload
from evaluate_model1_phase2_runtime import _tree_cpu_s
import run_model1_phase4_comparative_eval as evaluation


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.output.exists() or args.repeats < 1:
        parser.error("Choose a new output file.")
    cfg = evaluation._arm_configs_p4()["P4-R"]
    evaluation._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    path = evaluation.REPO_ROOT / (
        "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json"
    )
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    family = {}
    for item in cases:
        family.setdefault(item["phrase_family"], item)
    picked = [*list(family.values())[:3], max(cases, key=lambda item: len(item["original_input"]))]
    assert len({x["case_id"] for x in picked}) == 4
    receipt = {
        "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "model_key": cfg["model_key"], "input_case_ids": [x["case_id"] for x in picked],
        "concurrent_clients": 4, "measurements": [],
        "scope": "localhost, isolated structured extraction without parser reconciliation or reusable prompt cache",
    }
    order = (1, 2, 2, 1)
    for round_number, slots in enumerate(order, 1):
        total_context = 1536 * slots
        os.environ["LOCAL_SLM_CTX_SIZE"] = str(total_context)
        runtime = evaluation.LSR.LocalSlmRuntime(
            cache_dir=args.scratch / f"round-{round_number}", parallel_slots=slots, ctx_size=total_context,
        )

        def measure(case):
            started = time.perf_counter()
            result = run_local_slm_extraction(
                case["original_input"], runtime=runtime, model_key=cfg["model_key"], allow_download=False,
                use_cache=False, cache_prompt=False, allow_parser_reconcile=False,
                wire_format=cfg["wire_format"], closure_mode=evaluation.V9_CLOSURE_MODE,
                recovery_mode=cfg["recovery_mode"], normalizer_version="v4",
            )
            inf = result.inference
            payload = result.canonical_payload or {}
            grounded, reason = check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
            semantic = {k: v for k, v in payload.items() if k != "problem_text"}
            return {
                "case_id": case["case_id"], "ok": bool(result.ok), "grounded": grounded, "reason": reason,
                "entailed_f1": score_semantic_payload(case, payload)["entailed_f1"],
                "semantic_sha256": hashlib.sha256(json.dumps(semantic, sort_keys=True).encode()).hexdigest() if semantic else None,
                "tokens_in": inf.prompt_tokens if inf else None, "tokens_out": inf.completion_tokens if inf else None,
                "finish_reason": inf.finish_reason if inf else None,
                "inference_ms": inf.inference_time_ms if inf else None,
                "queue_ms": inf.queue_wait_ms if inf else None,
                "process_rss_mib": inf.combined_rss_mib if inf else None,
                "wall_ms": round((time.perf_counter() - started) * 1000, 2),
                "recovery": bool((result.stage_timings_ms or {}).get("recovery_attempted")),
            }

        try:
            warmup = measure(picked[0])
            start_cpu, start = _tree_cpu_s(), time.perf_counter()
            with ThreadPoolExecutor(max_workers=4) as pool:
                rows = list(pool.map(measure, picked * args.repeats))
            elapsed = time.perf_counter() - start
            cpu_s = _tree_cpu_s() - start_cpu
            grounded = sum(bool(x["ok"] and x["grounded"] and x["tokens_out"]) for x in rows)
            receipt["measurements"].append({
                "round": round_number, "slots": slots, "total_context": total_context,
                "warmup": warmup, "rows": rows, "wall_seconds": elapsed,
                "cpu_seconds_per_request": cpu_s/len(rows), "grounded_successes": grounded,
                "attempted_requests_per_min": len(rows)*60/elapsed,
                "grounded_successes_per_min": grounded*60/elapsed,
            })
            print(f"round={round_number} slots={slots} success={grounded}/{len(rows)} wall={elapsed:.1f}s", flush=True)
        finally:
            runtime.shutdown()
        receipt["complete"] = round_number == len(order)
        args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
