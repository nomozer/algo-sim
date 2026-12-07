"""Train a bounded mixed-wire LoRA from the protected AxoV10-R FP16 parent."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
from unittest.mock import patch

import torch
from transformers import AutoTokenizer

import train_and_export_slm_v10r as trainer

MODEL = "qwen3-0.6b-axo-compact-refs-q4_k_m"
MODEL_FILE = "AxoCompactRefs-Q4_K_M.gguf"
MAX_TOKENS = 1152


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(data,stream,indent=2)
        stream.write("\n")


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--registry",required=True,type=Path)
    p.add_argument("--data",required=True,type=Path)
    p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--wire-smoke",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    os.environ.update(ALLOW_LIVE_AI="0",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",ALGOSIM_DISABLE_DOTENV="1")
    storage=read(args.registry)
    active=Path(next(r["active_path"] for r in storage["storage_locations"] if r["asset_id"]=="MODEL-STORAGE-01"))
    ss1=Path(storage["storage_root"])/"research/SS1"
    if args.output.exists() or not args.output.resolve().is_relative_to(ss1.resolve()):
        p.error("Choose a new output beneath the canonical SS1 research directory.")
    runner=read(args.baseline)
    smoke=read(args.wire_smoke)
    manifest=read(args.data/"manifest.json")
    if not (runner["scorer_check"]==smoke["scorer_check"]=="PASS" and runner["mode"]=="v10" and smoke["mode"]=="refs"):
        p.error("Exact scorer and format-specific measurements are required.")
    if not any(row["raw_json"] for row in smoke["rows"]):
        p.error("Verify the native expanded grammar before learning.")
    if runner["label_sha256"]!=manifest["artifacts"]["validation.jsonl"] or len(runner["rows"])!=manifest["validation"]:
        p.error("The baseline must match the full locked validation labels.")
    if runner["infrastructure_count"] or not any(r["expected_status"]=="SERVED" and not r["correct_route"] for r in runner["rows"]):
        p.error("A reproducible semantic or wire deficit is required.")
    for filename in ("train_v11.jsonl","val_v11.jsonl"):
        if sha(args.data/filename)!=manifest["artifacts"][filename]:
            p.error("Training labels differ from the locked manifest.")
    budget=storage["storage_capacity_policy"]["minimum_free_space_d_gib"] + 5
    if shutil.disk_usage(args.output.parent).free < budget*1024**3:
        p.error("Insufficient disk for the checkpoint, merge and export with the storage reserve.")
    if not torch.cuda.is_available():
        p.error("The preregistered CUDA device is unavailable.")

    parent=active/"merged_hf/qwen3-0.6b-axo-v10r-fp16"
    tokenizer=AutoTokenizer.from_pretrained(parent,local_files_only=True)
    lengths=[]
    for filename in ("train_v11.jsonl","val_v11.jsonl"):
        for sample in rows(args.data/filename):
            prompt=tokenizer.apply_chat_template(sample["messages"],tokenize=False,enable_thinking=False)
            lengths.append(len(tokenizer(prompt,add_special_tokens=False)["input_ids"]))
    if max(lengths)>MAX_TOKENS:
        p.error("A training sample exceeds the preregistered sequence limit.")
    preserved = {
        "parent":parent/"model.safetensors","active_pointer":active/"active_model.json",
        "v10r":active/"models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
        "p8_lora":Path(next(r["preserved_copy_path"] for r in storage["storage_locations"] if r["asset_id"]=="SS1-04"))
                  /"qualification/continued-learning-trial/model/AxoLearnedSemantics-Q4_K_M.gguf",
    }
    for version in (9,10,11):
        for split in ("train","val"):
            preserved[f"v{version}_{split}"]=active/f"training/datasets_v{version}/{split}_v{version}.jsonl"

    def snapshot():
        return {key:sha(path) if path.is_file() else None for key,path in preserved.items()}

    out=args.output
    out.mkdir()
    gem=out/"model"/MODEL_FILE
    write(out/"preflight.json",{
        "hypothesis":"Teach the expanded wire with verified construction/curved/compositional labels and mixed compact V10 replay.",
        "validation_receipt_sha256":sha(args.baseline),"grammar_probe_sha256":sha(args.wire_smoke),
        "data_manifest_sha256":sha(args.data/"manifest.json"),"maximum_training_tokens":max(lengths),
        "gpu":torch.cuda.get_device_name(),"n_train":manifest["train"]+manifest["legacy_replay"],
        "n_validation":manifest["validation"],"epochs":2,"lr":1.2e-4,"grad_accum":4,"max_seq_len":MAX_TOKENS,
        "resume":"Fresh LoRA on the merged FP16 parent","protected_before":snapshot(),
    })
    with patch.multiple(trainer,BASE_V9_HF=parent,V11_DIR=args.data,OUT_V10R_ADAPTER=out/"adapter",
        OUT_V10R_HF=out/"merged_hf",OUT_V10R_MODEL_DIR=gem.parent,V10R_MODEL_KEY=MODEL,V10R_FILENAME=MODEL_FILE,
        OUT_V10R_GGUF=gem,OUT_V10R_F16_GGUF=out/"merge-intermediate.gguf",
        TRAINING_SUMMARY_PATH=out/"training-summary.json",snapshot_preserved_assets=snapshot):
        trainer.train_and_export(epochs=2,lr=1.2e-4,grad_accum=4,max_seq_len=MAX_TOKENS)


if __name__=="__main__":
    main()
