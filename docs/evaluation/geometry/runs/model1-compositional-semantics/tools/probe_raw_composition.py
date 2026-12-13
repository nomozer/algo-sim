"""Probe the current checkpoint on development positives, with reconciliation disabled."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path

from app.ai.local_slm_extractor import run_local_slm_extraction
from evaluate_model1_semantic_scoring import check_raw_source_gate
from run_model1_phase4_comparative_eval import LSR, V9_CLOSURE_MODE, _apply_arm_env_p4, _arm_configs_p4


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file.")
    run = Path(__file__).resolve().parents[1]
    positives = [case for case in json.loads((run / "inputs/development.json").read_text(encoding="utf-8"))
                 if case["expected_outcome"] == "SERVED"]
    report = json.loads(args.reference.read_text(encoding="utf-8"))
    references = {row["case_id"]: row["record"]["verified_corrected_output"] for row in report["verified_records"]}
    arm = _arm_configs_p4()["P4-R"]
    _apply_arm_env_p4(arm)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    runtime = LSR.LocalSlmRuntime(cache_dir=args.runtime)
    rows = []
    try:
        for case in positives:
            result = run_local_slm_extraction(
                case["problem_text"], runtime=runtime, model_key=arm["model_key"], allow_download=False,
                use_cache=False, cache_prompt=False, allow_parser_reconcile=False,
                wire_format=arm["wire_format"], closure_mode=V9_CLOSURE_MODE,
                recovery_mode=arm["recovery_mode"], normalizer_version="v4",
            )
            payload = result.canonical_payload or {}
            grounded, gate_code = (
                check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
            )
            expected = references.get(case["case_id"])
            rows.append({
                "case_id": case["case_id"], "schema_accepted": bool(result.ok),
                "grounded": grounded, "gate_code": gate_code,
                "raw_described_points": len(payload.get("described_points", [])),
                "raw_goal_kinds": [goal.get("goal_type") for goal in payload.get("math_goals", [])],
                "verified_reference_described_points": len(expected.get("described_points", [])) if expected else None,
                "recorded_tokens": result.inference.completion_tokens if result.inference else None,
            })
    finally:
        runtime.shutdown()
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"subject": report["subject"], "model_key": arm["model_key"],
                   "semantic_fingerprint": LSR.compute_model1_semantic_fingerprint(), "rows": rows}, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
