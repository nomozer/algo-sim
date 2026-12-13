"""Run the preregistered local-SLM load profiles inside offline Linux Docker."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

from app.ai import local_slm_runtime as runtime
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction
from evaluate_model1_semantic_scoring import check_raw_source_gate, score_semantic_payload


MODEL = "qwen3-0.6b-axo-v10r-q4_k_m"
CGROUP = Path("/sys/fs/cgroup")
CACHE = Path("/tmp/slm_cache")
MODEL_SOURCE = Path("/tmp/axo-slm")


def cgroup_keys(name):
    return {key: int(value) for key, value in (
        row.split() for row in (CGROUP / name).read_text().splitlines()
    )}


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def percentiles(rows, key):
    values = sorted(x[key] for x in rows if x.get(key) is not None)
    return {
        "n": len(values),
        "p50": values[math.ceil(len(values) * .5) - 1] if values else None,
        "p95": values[math.ceil(len(values) * .95) - 1] if values else None,
    }


def measure_slm(case, active, *, timeout=None):
    start = time.perf_counter()
    try:
        result = run_local_slm_extraction(
            case["original_input"], runtime=active, model_key=MODEL, allow_download=False,
            use_cache=False, cache_prompt=False, allow_parser_reconcile=False,
            wire_format="compact_tuple_v10", closure_mode=V9_CLOSURE_MODE,
            recovery_mode="same_model_bounded", normalizer_version="v4", timeout_s=timeout,
        )
    except runtime.LocalSlmRuntimeError as exc:
        return {
            "traffic": "SLM", "case_id": case["case_id"], "input_chars": len(case["original_input"]),
            "schema_valid": False, "source_gate_accepted": False, "reason": exc.reason_code,
            "finish_reason": exc.finish_reason or None,
            "payload_source_matches": None, "elapsed_ms": (time.perf_counter() - start) * 1000,
        }
    inf = result.inference
    payload = result.canonical_payload or {}
    grounded, reason = check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
    source_sha256 = hashlib.sha256(result.norm_text.encode()).hexdigest()
    return {
        "traffic": "SLM",
        "case_id": case["case_id"],
        "input_chars": len(case["original_input"]),
        "schema_valid": bool(result.ok),
        "source_gate_accepted": grounded,
        "reason": reason,
        "entailed_f1": score_semantic_payload(case, payload)["entailed_f1"],
        "semantic_sha256": sha({k: v for k, v in payload.items() if k != "problem_text"}) if payload else None,
        "normalized_source_sha256": source_sha256,
        "payload_source_matches": payload.get("problem_text") == result.norm_text if payload else None,
        "inference_ms": inf.inference_time_ms if inf else None,
        "prefill_ms": inf.prompt_eval_ms if inf else None,
        "decode_ms": inf.token_gen_ms if inf else None,
        "queue_ms": inf.queue_wait_ms if inf else None,
        "load_ms": inf.server_load_time_ms if inf else None,
        "tokens_in": inf.prompt_tokens if inf else None,
        "tokens_out": inf.completion_tokens if inf else None,
        "slm_pid": inf.server_pid if inf else None,
        "server_restarted": inf.server_restarted if inf else None,
        "model_rss_mib": inf.server_rss_mib if inf else None,
        "combined_rss_mib": inf.combined_rss_mib if inf else None,
        "active_total_context": inf.ctx_size if inf else None,
        "finish_reason": inf.finish_reason if inf else None,
        "elapsed_ms": (time.perf_counter() - start) * 1000,
        "recovery_attempted": bool(result.stage_timings_ms.get("recovery_attempted")),
        "recovery_succeeded": result.stage_timings_ms.get("recovery_succeeded"),
        "recovery_latency_ms": result.stage_timings_ms.get("recovery_latency_ms"),
        "context_escalations": result.stage_timings_ms.get("adaptive_ctx_escalations"),
    }


def measure_parser(case):
    start = time.perf_counter()
    parsed = parse_geometry_problem_locally(case["original_input"], use_cache=False)
    checked = run_typed_fact_next_v2_route(parsed.payload) if parsed.payload else None
    return {
        "traffic": "PARSER",
        "case_id": case["case_id"],
        "parser_status": parsed.status,
        "route_status": checked.status if checked else None,
        "input_chars": len(case["original_input"]),
        "elapsed_ms": (time.perf_counter() - start) * 1000,
    }


def run_stage(active, genuine, parser_case, concurrency, repeats, minimum_s, maximum_repeats, mixed):
    start = time.perf_counter()
    initial_cpu = cgroup_keys("cpu.stat")["usage_usec"]
    rows = []
    samples = []
    round_number = 0
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        while round_number < repeats or (round_number < maximum_repeats and time.perf_counter() - start < minimum_s):
            tasks = [
                executor.submit(measure_parser, parser_case)
                if mixed and (index + round_number) % len(genuine) == len(genuine) - 1
                else executor.submit(measure_slm, case, active)
                for index, case in enumerate(genuine)
            ]
            rows.extend(task.result() for task in tasks)
            status = active.status()
            pid = status["server_pid"]
            memory = runtime.get_process_memory_info(pid) if pid else None
            samples.append({
                "elapsed_s": time.perf_counter() - start,
                "server_pid": pid,
                "model_rss_mib": memory["working_set_mib"] if memory else None,
                "active_total_context": status["active_ctx_size"],
                "queue_depth_after_wave": status["queue_depth"],
            })
            round_number += 1
    elapsed = time.perf_counter() - start
    slm_rows = [row for row in rows if row["traffic"] == "SLM"]
    successes = [row for row in slm_rows if row["source_gate_accepted"] and row["tokens_out"]]
    return {
        "concurrency": concurrency,
        "mixed": mixed,
        "elapsed_s": elapsed,
        "minimum_registered_s": minimum_s,
        "all_attempts": len(rows),
        "attempted_requests_per_min": len(rows) * 60 / elapsed,
        "slm_attempts": len(slm_rows),
        "slm_grounded_successes": len(successes),
        "slm_grounded_successes_per_min": len(successes) * 60 / elapsed,
        "busy_rejections": sum(row["reason"] == "LOCAL_SLM_BUSY" for row in slm_rows),
        "timeouts": sum(row["reason"] == "LOCAL_SLM_TIMEOUT" for row in slm_rows),
        "source_mismatches": sum(row["payload_source_matches"] is False for row in slm_rows),
        "parser_served": sum(row.get("route_status") == "SERVED" for row in rows),
        "cpu_seconds_per_attempt": (cgroup_keys("cpu.stat")["usage_usec"] - initial_cpu) / 1e6 / len(rows),
        "elapsed_all_ms": percentiles(rows, "elapsed_ms"),
        "elapsed_slm_ms": percentiles(slm_rows, "elapsed_ms"),
        "elapsed_slm_grounded_successes_ms": percentiles(successes, "elapsed_ms"),
        "inference_ms": percentiles(slm_rows, "inference_ms"),
        "prefill_ms": percentiles(slm_rows, "prefill_ms"),
        "decode_ms": percentiles(slm_rows, "decode_ms"),
        "queue_ms": percentiles(slm_rows, "queue_ms"),
        "samples": samples,
        "rows": rows,
    }


def advertised_context():
    logs = sorted((CACHE / "logs").glob("llama-server-*.log"))
    if len(logs) != 1:
        return {}
    pattern = r"(?<!\w)(n_ctx_slot|n_ctx_per_seq|n_ctx|n_seq_max)\s*=\s*(\d+)"
    return {key: int(val) for key, val in re.findall(pattern, logs[0].read_text(errors="replace"))}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--slots", type=int, choices=(1, 2), required=True)
    parser.add_argument("--threads", type=int, choices=(3, 4), required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    workload = parser.add_mutually_exclusive_group()
    workload.add_argument("--screen", action="store_true")
    workload.add_argument("--tail-after", choices=("bursts", "sustained"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output")
    total_context = args.slots * 1536
    os.environ["LOCAL_SLM_CTX_SIZE"] = str(total_context)
    CACHE.mkdir()
    for key in ("models", "archives"):
        (CACHE / key).symlink_to(MODEL_SOURCE / key, target_is_directory=True)
    cases = json.loads(args.fixture.read_text(encoding="utf-8"))["cases"]
    by_family = {}
    for case in cases:
        by_family.setdefault(case["phrase_family"], case)
    genuine = [*list(by_family.values())[:3], max(cases, key=lambda case: len(case["original_input"]))]
    assert len({case["case_id"] for case in genuine}) == 4
    parser_case = {
        "case_id": "P7_D01",
        "original_input": (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
            "Tính diện tích tam giác tạo bởi trung điểm của SC, trung điểm của SD và A."
        ),
    }
    active = runtime.LocalSlmRuntime(cache_dir=CACHE, parallel_slots=args.slots, threads=args.threads)
    receipt = {
        "slots": args.slots,
        "threads": args.threads,
        "total_requested_context": total_context,
        "per_slot_requested_context": 1536,
        "model_key": MODEL,
        "tail_after": args.tail_after,
        "fixture_sha256": hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        "model_case_order": [case["case_id"] for case in genuine],
        "stages": [],
    }

    def save():
        args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    try:
        receipt["cold"] = measure_slm(genuine[0], active)
        receipt["server_context"] = advertised_context()
        receipt["verified_model_sha256"] = active.loaded_model_identity()["actual_disk_sha256"]
        sustained = (4, 18, 180, 30, True)
        if args.screen:
            workloads = [(4, 3, 0, 3, False)]
        elif args.tail_after == "sustained":
            workloads = []
        elif args.tail_after == "bursts":
            workloads = [sustained]
        else:
            workloads = [(1, 1, 0, 1, False), (2, 1, 0, 1, False), (4, 2, 0, 2, False), sustained]
        save()
        for concurrency, repeats, minimum_s, maximum_repeats, mixed in workloads:
            stage = run_stage(active, genuine, parser_case, concurrency, repeats, minimum_s, maximum_repeats, mixed)
            receipt["stages"].append(stage)
            save()
            print(args.slots, args.threads, concurrency, mixed, stage["slm_grounded_successes"], stage["elapsed_s"], flush=True)
        if not args.screen:
            receipt["busy_c8_probe"] = run_stage(active, genuine * 2, parser_case, 8, 1, 0, 1, False)
            save()
            receipt["timeout_probe"] = measure_slm(genuine[-1], active, timeout=.05)
            receipt["after_timeout"] = measure_slm(genuine[0], active)
        receipt["cgroup_peak_mib"] = int((CGROUP / "memory.peak").read_text()) / (1024 * 1024)
        receipt["cgroup_memory_events"] = cgroup_keys("memory.events")
        receipt["worker_before_shutdown"] = active.status()["server_pid"]
    finally:
        active.shutdown()
    old_pid = receipt["worker_before_shutdown"]
    receipt["worker_process_leaked"] = Path(f"/proc/{old_pid}").exists() if old_pid else None
    receipt["complete"] = True
    save()


if __name__ == "__main__":
    main()
