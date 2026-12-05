"""Prepare, train and grade an isolated AxoV10-R continued-learning trial."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch


RUN = Path(__file__).resolve().parents[1]
MODEL = "qwen3-0.6b-axo-v10r-q4_k_m"
TRIAL_MODEL = "qwen3-0.6b-axo-learned-semantics-q4_k_m"
EXCLUDED_FRESH_FAMILIES = {
    "cuboid/volume", "oblique_prism/volume", "square_pyramid/volume",
    "tetrahedron/volume", "right_prism/midpoint_distance",
}
MAX_TOKENS = 1152


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def save(path, doc):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(doc, output, indent=2, ensure_ascii=False)
        output.write("\n")


def file_hash(path):
    with path.open("rb") as source:
        from hashlib import file_digest

        return file_digest(source, "sha256").hexdigest()


def exact_values(values):
    return Counter((value["coef"], value["dim"], value.get("unit")) for value in values.values())


def prepare(data, output):
    from build_slm_v10_curated_dataset import norm_exact_text, skeleton_key

    holdout = RUN / "inputs/internal-holdout.json"
    fresh = json.loads(holdout.read_text(encoding="utf-8"))["cases"]
    exact = {norm_exact_text(case["problem_text"]) for case in fresh}
    skeletons = {skeleton_key(case["problem_text"]) for case in fresh}
    source = {row["case_id"]: row for row in jsonl(data / "learning_data_candidates.jsonl")}
    datasets, rejected = {}, Counter()
    for split in ("train", "validation"):
        rows = jsonl(data / f"learning_data_{split}.jsonl")
        blocked_groups = set(EXCLUDED_FRESH_FAMILIES)
        for row in rows:
            case = source[row["sample_id"]]
            group = row["split_group_id"]
            assert case["compact_training_eligible"] and case["disposition"] == split
            text = case["gold_typed_facts"]["problem_text"]
            if norm_exact_text(text) in exact or skeleton_key(text) in skeletons:
                blocked_groups.add(group)
        kept = [row for row in rows if row["split_group_id"] not in blocked_groups]
        rejected[split] = len(rows) - len(kept)
        datasets[split] = kept
    groups = {split: sorted({r["split_group_id"] for r in rows}) for split, rows in datasets.items()}
    assert set(groups["train"]).isdisjoint(groups["validation"])
    output.mkdir()
    file_names = {"train": "train_v11.jsonl", "validation": "val_v11.jsonl"}
    for split, rows in datasets.items():
        with (output / file_names[split]).open("x", encoding="utf-8", newline="\n") as target:
            for row in rows:
                target.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    save(output / "protocol.json", {
        "training_hypothesis": "Improve verified, representable polyhedral premises and named goals with one bounded LoRA epoch. Unnamed operands stay outside tuple V10.",
        "fresh_holdout_sha256": file_hash(holdout),
        "fresh_excluded_groups": sorted(EXCLUDED_FRESH_FAMILIES),
        "rejected": dict(rejected),
        "groups": groups,
        "rows": {split: len(rows) for split, rows in datasets.items()},
        "split_sha256": {split: file_hash(output / name) for split, name in file_names.items()},
        "include_legacy_replay": False,
        "training_config": {"epochs": 1, "lr": 5e-5, "grad_accum": 4, "max_seq_len": MAX_TOKENS},
        "decision_rule": "AxoV10-R must show a reproducible validation deficit on verified representable labels. Selection needs source grounding, exact oracle, held-out semantic improvement and independent regression retention.",
    })


def evaluate(data, prepared, output, model, runtime_dir):
    from app.ai import local_slm_runtime as lsr
    from app.ai.adapter4_route import run_typed_fact_next_v2_route
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction
    from evaluate_model1_semantic_scoring import check_raw_source_gate, extract_atoms_from_payload
    from run_model1_phase4_comparative_eval import RM3, _apply_arm_env_p4, _arm_configs_p4

    cfg = _arm_configs_p4()["P4-R"]
    _apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    if model == TRIAL_MODEL:
        local_spec = lsr._load_experimental_model_spec(model)
        weights = Path(os.environ.get("LOCAL_SLM_MODEL_PATH", ""))
        if (not local_spec or local_spec.model_key != model or local_spec.role != "experimental"
                or not weights.is_file() or file_hash(weights) != local_spec.sha256):
            raise ValueError("Experimental model identity or on-disk weights do not match.")
        # Register only in this evaluator process. The product resolver
        # otherwise recognizes shipped model keys and the V10/V10-R aliases.
        lsr.LOCAL_SLM_MODELS[model] = local_spec
    spec = lsr.resolve_local_slm_model_spec(model)
    wanted = {row["sample_id"] for row in jsonl(prepared / "val_v11.jsonl")}
    cases = [row for row in jsonl(data / "learning_data_candidates.jsonl") if row["case_id"] in wanted]
    runtime = lsr.LocalSlmRuntime(cache_dir=runtime_dir, parallel_slots=1)
    rows = []
    try:
        for case in cases:
            gold = case["gold_typed_facts"]
            result = run_local_slm_extraction(
                gold["problem_text"], runtime=runtime, model_key=model, allow_download=False,
                use_cache=False, cache_prompt=False, allow_parser_reconcile=False, wire_format="compact_tuple_v10",
                strategy="compact_clause", closure_mode=V9_CLOSURE_MODE, recovery_mode="off",
                normalizer_version="v4", threads=4,
            )
            payload = result.canonical_payload
            grounded, reason = (
                check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
            )
            result_exact = run_typed_fact_next_v2_route(payload) if grounded else None
            oracles = list(case["independent_exact_oracles"].values())
            served = bool(result_exact and result_exact.status == "SERVED")
            legacy_display_oracle = bool(served and len(result_exact.answers) == len(oracles)
                                         and RM3._check_positive_oracle_phase2(result_exact.answers, exact_oracles=oracles)[0])
            # Compare the authoritative coefficient with its dimension and unit.
            # The paired area/volume labels use distinct dimensions even when
            # the decoded question IDs are ordered differently.
            expected_answers = case["verification"]["answer_exact"]
            answer_ok = bool(served and exact_values(result_exact.answer_exact) == exact_values(expected_answers))
            semantic_match = bool(payload and set(extract_atoms_from_payload(payload)[0])
                                  == set(extract_atoms_from_payload(gold)[0]))
            inf = result.inference
            rows.append({"case_id":case["case_id"], "group":case["structural_group"],
                         "grounded":grounded, "reason":reason, "semantic_match":semantic_match,
                         "exact_oracle":answer_ok, "legacy_display_oracle":legacy_display_oracle,
                         "strict":grounded and answer_ok and semantic_match,
                         "inference_ms":inf.inference_time_ms if inf else None,
                         "tokens_out":inf.completion_tokens if inf else None})
            print(case["case_id"], rows[-1]["strict"], reason, flush=True)
    finally:
        runtime.shutdown()
    save(output, {"model":model,"model_sha256":spec.sha256,"scope":"VALIDATION_USED_FOR_SELECTION",
                  "oracle":"structured_exact_coefficient_dimension_unit",
                  "validation_sha256":file_hash(prepared / "val_v11.jsonl"),
                  "strict":sum(row["strict"] for row in rows),"rows":rows})


def train(storage, prepared, output, baseline):
    import torch
    import train_and_export_slm_v10r as trainer
    from transformers import AutoTokenizer

    if not torch.cuda.is_available():
        raise RuntimeError("Preregistered CUDA training device is unavailable.")
    measured = json.loads(baseline.read_text(encoding="utf-8"))
    if measured["validation_sha256"] != file_hash(prepared / "val_v11.jsonl"):
        raise ValueError("Validation receipt mismatch")
    if measured.get("oracle") != "structured_exact_coefficient_dimension_unit":
        raise ValueError("Training requires the structured exact-oracle validation receipt")
    if not measured["rows"] or measured["strict"] == len(measured["rows"]):
        raise ValueError("No validation deficit on the current model")
    if any(row["reason"] in {"LOCAL_SLM_TIMEOUT", "MODEL_RUNTIME_UNAVAILABLE", "LOCAL_SLM_BUSY"} for row in measured["rows"]):
        raise ValueError("Resolve baseline infrastructure failures before training")

    parent = storage / "merged_hf/qwen3-0.6b-axo-v10r-fp16"
    tokenizer = AutoTokenizer.from_pretrained(str(parent), local_files_only=True)
    lengths = []
    for name in ("train_v11.jsonl", "val_v11.jsonl"):
        for row in jsonl(prepared / name):
            rendered = tokenizer.apply_chat_template(row["messages"], tokenize=False, enable_thinking=False)
            lengths.append(len(tokenizer(rendered, add_special_tokens=False)["input_ids"]))
    if not lengths or max(lengths) > MAX_TOKENS:
        raise ValueError("Sample exceeds locked token budget. No truncation allowed.")

    protected = {
        "parent": parent / "model.safetensors",
        "active_pointer": storage / "active_model.json",
        "v10r": storage / "models" / MODEL / "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
    }
    for version in (9, 10, 11):
        for split in ("train", "val"):
            protected[f"v{version}_{split}"] = storage / f"training/datasets_v{version}/{split}_v{version}.jsonl"

    def snapshot():
        return {name:file_hash(path) if path.is_file() else None for name,path in protected.items()}

    output.mkdir()
    gguf = output / "model" / "AxoLearnedSemantics-Q4_K_M.gguf"
    save(output / "training-preflight.json", {"parent_hf_sha256":file_hash(protected["parent"]),
         "train_sha256":file_hash(prepared / "train_v11.jsonl"),
         "validation_sha256":measured["validation_sha256"],"maximum_tokens_seen":max(lengths),
         "samples":len(lengths),"gpu":torch.cuda.get_device_name(),"cuda_memory_bytes":torch.cuda.mem_get_info(),
         "selection": "Fresh LoRA on preserved AxoV10-R merged HF parent. This is continued learning, not exact resume."})
    paths = {
        "BASE_V9_HF":parent, "V11_DIR":prepared, "OUT_V10R_ADAPTER":output/"adapter",
        "OUT_V10R_HF":output/"merged_hf", "OUT_V10R_MODEL_DIR":gguf.parent,
        "V10R_MODEL_KEY":TRIAL_MODEL, "V10R_FILENAME":gguf.name, "OUT_V10R_GGUF":gguf,
        "OUT_V10R_F16_GGUF":output/"intermediate-f16.gguf",
        "TRAINING_SUMMARY_PATH":output/"training-summary.json",
        "snapshot_preserved_assets":snapshot,
    }
    with patch.multiple(trainer, **paths):
        trainer.train_and_export(epochs=1, lr=5e-5, grad_accum=4, max_seq_len=MAX_TOKENS)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "evaluate", "train"))
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--prepared", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--storage-manifest", required=True, type=Path)
    args = parser.parse_args()
    storage = json.loads(args.storage_manifest.read_text(encoding="utf-8"))
    registered = next(x for x in storage["storage_locations"] if x["asset_id"] == "SS1-04")
    root = Path(registered["preserved_copy_path"]).resolve()
    if args.output.exists() or not args.output.resolve().is_relative_to(root):
        parser.error("Choose a new output below the registered Phase 8 research directory.")
    os.environ.update(ALLOW_LIVE_AI="0", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", ALGOSIM_DISABLE_DOTENV="1")
    if args.stage == "prepare":
        prepare(args.data, args.output)
    elif args.stage == "evaluate" and args.prepared and args.runtime_dir:
        evaluate(args.data, args.prepared, args.output, args.model, args.runtime_dir)
    elif args.stage == "train" and args.prepared and args.baseline:
        active = next(x for x in storage["storage_locations"] if x["asset_id"] == "MODEL-STORAGE-01")
        train(Path(active["active_path"]), args.prepared, args.output, args.baseline)
    else:
        parser.error("Missing stage-specific arguments.")


if __name__ == "__main__":
    main()
