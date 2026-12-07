"""Measure context and request isolation with verified IP3 geometry fixtures."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import time

from app.ai.local_slm_extractor import run_local_slm_extraction
from evaluate_model1_semantic_scoring import check_raw_source_gate, score_semantic_payload
import run_model1_phase4_comparative_eval as evaluation


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    path = evaluation.REPO_ROOT / (
        "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json"
    )
    fixtures = json.loads(path.read_text(encoding="utf-8"))["cases"]
    families = {}
    for case in fixtures:
        families.setdefault(case["phrase_family"], case)
    cases = list(families.values())[:3]
    longest = max(fixtures, key=lambda case: len(case["original_input"]))
    cases.append(longest if longest not in cases else list(families.values())[3])
    cfg = evaluation._arm_configs_p4()["P4-R"]
    evaluation._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    report = {"fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "context": {}}

    for ctx in (1536, 2048, 3072):
        os.environ["LOCAL_SLM_CTX_SIZE"] = str(ctx)
        runtime = evaluation.LSR.LocalSlmRuntime(cache_dir=args.scratch / str(ctx))

        def measure(case):
            started = time.perf_counter()
            result = run_local_slm_extraction(
                case["original_input"], model_key=cfg["model_key"], runtime=runtime,
                use_cache=False, cache_prompt=False, allow_download=False, allow_parser_reconcile=False,
                closure_mode=evaluation.V9_CLOSURE_MODE, normalizer_version="v4",
                wire_format=cfg["wire_format"], recovery_mode=cfg["recovery_mode"],
            )
            payload = result.canonical_payload or {}
            semantic = {k: v for k, v in payload.items() if k != "problem_text"}
            inference = result.inference
            grounded, reason = check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
            return {
                "case_id": case["case_id"], "input_chars": len(case["original_input"]),
                "raw_source_grounding": grounded, "reason_code": reason,
                "semantic_sha256": hashlib.sha256(json.dumps(semantic, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if semantic else None,
                "entailed_f1": score_semantic_payload(case, payload)["entailed_f1"],
                "context": inference.ctx_size if inference else None,
                "completion_tokens": inference.completion_tokens if inference else None,
                "finish_reason": inference.finish_reason if inference else None,
                "wall_ms": round((time.perf_counter() - started) * 1000, 3),
                "recovery_attempted": bool((result.stage_timings_ms or {}).get("recovery_attempted")),
            }

        try:
            serial = [measure(case) for case in cases]
            report["context"][ctx] = serial
            if ctx == 1536:
                with ThreadPoolExecutor(max_workers=4) as pool:
                    concurrent = list(pool.map(measure, cases))
                hashes = {row["semantic_sha256"]: row["case_id"] for row in serial if row["semantic_sha256"]}
                matches = [
                    b["case_id"] for a, b in zip(serial, concurrent, strict=True)
                    if a["raw_source_grounding"] and b["raw_source_grounding"]
                    and a["semantic_sha256"] and a["semantic_sha256"] == b["semantic_sha256"]
                    and b["completion_tokens"]
                ]
                report["isolation"] = {
                    "concurrent": concurrent, "matching_case_ids": matches,
                    "distinct_serial_payloads": len(hashes),
                    "foreign_payload_match_case_ids": [
                        row["case_id"] for row in concurrent
                        if hashes.get(row["semantic_sha256"]) not in (None, row["case_id"])
                    ],
                }
        finally:
            runtime.shutdown()
    with args.output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, ensure_ascii=False, indent=2)
        result.write("\n")


if __name__ == "__main__":
    main()
