"""Paired offline Windows runtime probe for the Phase 5 development comparison."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import time

import evaluate_model1_phase4_runtime as runtime_benchmark
import run_model1_phase4_comparative_eval as evaluation
from app.ai.local_slm_extractor import run_local_slm_extraction


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--routed-only", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file.")

    cfg = evaluation._arm_configs_p4()["P4-R"]
    evaluation._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    phase4_cases, _ = evaluation._load_phase4_holdout_verified()
    repaired_case = next(row for row in phase4_cases if row["case_id"] == "PH4_27")
    fast, slm, _ = runtime_benchmark._load_phase4_benchmark_prompts()
    real_prompts = [*slm[:3], max(slm, key=len)]
    if len(set(real_prompts)) != len(real_prompts):
        real_prompts[-1] = max(slm[3:], key=len)
    # The historical workload loader imports a harness that sets dynamic-construction environment variables.
    evaluation._apply_arm_env_p4(cfg)
    policy = evaluation.HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    model_key = cfg["model_key"]
    runtime = evaluation.LSR.LocalSlmRuntime(cache_dir=args.scratch)
    cpu_meter = runtime_benchmark.P3R._tree_cpu_s

    def extract(prompt, cache_prompt=False, recovery_mode=cfg["recovery_mode"]):
        started = time.perf_counter()
        result = run_local_slm_extraction(
            prompt, model_key=model_key, runtime=runtime, use_cache=False, cache_prompt=cache_prompt,
            allow_download=False, allow_parser_reconcile=False, closure_mode=evaluation.V9_CLOSURE_MODE,
            wire_format=cfg["wire_format"], recovery_mode=recovery_mode,
        )
        inference = result.inference
        timings = result.stage_timings_ms or {}
        return {
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "wall_ms": round((time.perf_counter() - started) * 1000, 3),
            "extraction_ok": result.ok,
            "reason_code": result.reason_code,
            "inference_ms": timings.get("slm_inference_ms"),
            "recovery_attempted": bool(timings.get("recovery_attempted")),
            "recovery_success": bool(timings.get("recovery_attempted")) and result.ok,
            "genuine_inference": bool(inference and (inference.completion_tokens or 0) > 0),
            "prompt_tokens": inference.prompt_tokens if inference else None,
            "output_tokens": inference.completion_tokens if inference else None,
            "token_rate": inference.tokens_per_sec if inference else None,
            "first_token_ms": getattr(inference, "first_token_ms", None),
            "queue_ms": inference.queue_wait_ms if inference else timings.get("queue_wait_ms"),
            "context_size": inference.ctx_size if inference else None,
            "server_restarted": inference.server_restarted if inference else None,
            "combined_rss_mib": inference.combined_rss_mib if inference else None,
            "server_peak_rss_mib": inference.server_peak_rss_mib if inference else None,
        }

    def route(prompt):
        evaluation.clear_local_geometry_parser_cache()
        started = time.perf_counter()
        out = evaluation.route_text_input_local_slm(
            prompt, model_key=model_key, policy=policy, runtime=runtime,
            use_cache=False, cache_prompt=False, closure_mode=evaluation.V9_CLOSURE_MODE,
            normalizer_version="v4",
        )
        rd = (out.response or {}).get("route_d") or {}
        return {
            "wall_ms": round((time.perf_counter() - started) * 1000, 3),
            "route": out.telemetry.chosen_route, "status": out.status,
            "answers": rd.get("answers"), "reason_code": (rd.get("refusal") or {}).get("code"),
            "recovery_attempted": bool((rd.get("slm_grounding_envelope") or {}).get("recovery_attempted")),
        }

    def load(prompt_list, concurrency, cache_prompt=False):
        before = cpu_meter()
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            rows = list(pool.map(lambda prompt: extract(prompt, cache_prompt), prompt_list))
        wall = time.perf_counter() - started
        cpu_seconds = cpu_meter() - before
        successful = [
            row for row in rows if row["genuine_inference"] and row["extraction_ok"]
        ]
        return {
            "requests": len(rows), "wall_seconds": wall,
            "successful_genuine_extractions": len(successful),
            "attempted_requests_per_min": len(rows) * 60 / wall,
            "successful_requests_per_min": len(successful) * 60 / wall,
            "cpu_time_ms_per_attempt": cpu_seconds * 1000 / len(rows),
            "rows": rows,
        }

    try:
        cold = extract(real_prompts[0])
        parser_only = [route(fast[0]) for _ in range(3)]
        repaired_family = [route(repaired_case["problem_text"]) for _ in range(5)]
        if any(row["reason_code"] == "PREVIEW_IDENTITY_CHANGED" for row in parser_only + repaired_family):
            raise ValueError("The routed benchmark policy no longer matches the active runtime surface.")
        receipt = {
            "subject": args.subject, "config": cfg,
            "semantic_fingerprint": evaluation.LSR.compute_model1_semantic_fingerprint(),
            "platform": os.name, "logical_cpu_count": os.cpu_count(),
            "process": "isolated local llama.cpp server on loopback",
            "cold": cold, "parser_only": parser_only, "hosted_sphere_regression": repaired_family,
        }
        if args.routed_only:
            with ThreadPoolExecutor(max_workers=4) as pool:
                receipt["mixed_c4"] = list(pool.map(route, (fast[0], repaired_case["problem_text"], *real_prompts[:2])))
        else:
            receipt["inference_only_warm_process_cold_prompts"] = load(real_prompts, 1)
            receipt["prompt_cache_enabled"] = load(real_prompts, 1, cache_prompt=True)
            receipt["genuine_c4_batches"] = [load(real_prompts, 4) for _ in range(2)]
            receipt["same_requests_recovery_off"] = [extract(prompt, recovery_mode="off") for prompt in real_prompts]
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(receipt, output, indent=2, ensure_ascii=False)
            output.write("\n")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
