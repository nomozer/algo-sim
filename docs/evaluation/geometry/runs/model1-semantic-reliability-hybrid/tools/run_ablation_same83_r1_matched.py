"""Workstream A2 controlled Same-83 r1 ablation under exact Phase 10 training protocol (no GGUF export)."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
from typing import Any

import torch
import torch.nn.functional as F
from peft import LoraConfig, PeftModel, TaskType, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"
SCORER = RUN / "tools/score_predictions_p11.py"

sys.path.insert(0, str(REPO / "backend/scripts"))
sys.path.insert(0, str(P10_TOOLS))
import train_and_export_slm_v10 as t10  # noqa: E402
import train_phase10 as tp10  # noqa: E402


def _eval_r1_epoch(
    model: Any,
    tokenizer: Any,
    val_rows: list[dict[str, Any]],
    val_labels_path: Path,
    backend_py: Path,
    ep_tag: str,
    out_dir: Path,
    device: str,
    max_new_tokens: int = 400,
) -> dict[str, Any]:
    if hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    model.eval()
    core = model.base_model.model if isinstance(model, PeftModel) else model
    core.config.use_cache = True

    preds_path = out_dir / f"{ep_tag}_preds.jsonl"
    scored_path = out_dir / f"{ep_tag}_scored.json"
    with preds_path.open("w", encoding="utf-8", newline="\n") as fh:
        with torch.no_grad():
            for row in val_rows:
                cid = row.get("case_id") or row.get("sample_id")
                prompt_txt = tokenizer.apply_chat_template(
                    row["messages"][:2], tokenize=False, add_generation_prompt=True, enable_thinking=False
                )
                inp = tokenizer(prompt_txt, return_tensors="pt", add_special_tokens=False).to(device)
                t0 = time.perf_counter()
                gen_out = model.generate(
                    **inp,
                    do_sample=False,
                    max_new_tokens=max_new_tokens,
                    pad_token_id=tokenizer.eos_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                    use_cache=True,
                )
                lat_ms = round((time.perf_counter() - t0) * 1000, 2)
                new_ids = gen_out[0][inp["input_ids"].shape[1]:]
                ctok = int(new_ids.shape[0])
                hit_eos = tokenizer.eos_token_id in new_ids.tolist() if tokenizer.eos_token_id is not None else True
                finish = "stop" if hit_eos else ("length" if ctok >= max_new_tokens else "stop")
                txt = tokenizer.decode(new_ids, skip_special_tokens=True).strip()
                fh.write(
                    json.dumps(
                        {"case_id": cid, "raw_content": txt, "completion_tokens": ctok, "finish_reason": finish, "latency_ms": lat_ms},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
    core.config.use_cache = False
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(REPO / "backend"), str(Path(sys.executable).resolve().parent.parent / "Lib/site-packages")])
    env.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", ALGOSIM_DISABLE_DOTENV="1")
    subprocess.run(
        [str(backend_py), str(SCORER), "--mode", "r1", "--labels", str(val_labels_path), "--preds", str(preds_path), "--output", str(scored_path)],
        env=env,
        check=True,
    )
    return json.loads(scored_path.read_text(encoding="utf-8"))


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--storage-root", type=Path, default=Path(os.environ["AXO_STORAGE_ROOT"]))
    p.add_argument("--slm-root", type=Path, default=Path(os.environ["AXO_SLM_ROOT"]))
    p.add_argument("--backend-py", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--lr", type=float, default=1.5e-4)
    p.add_argument("--grad-accum", type=int, default=4)
    p.add_argument("--max-seq-len", type=int, default=1152)
    p.add_argument("--max-new-tokens", type=int, default=400)
    p.add_argument("--seed", type=int, default=20261206)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", ALGOSIM_DISABLE_DOTENV="1")
    if args.output.exists():
        raise FileExistsError(f"Output already exists: {args.output}")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required.")

    p9_learn = args.storage_root / "research/SS1/semantic-representation-20261206/learning"
    train_jsonl = p9_learn / "train_v11.jsonl"
    val_jsonl = p9_learn / "val_v11.jsonl"
    val_labels = p9_learn / "validation.jsonl"

    t10.AXO_SLM_HOME = args.slm_root
    parent = args.slm_root / "merged_hf/qwen3-0.6b-axo-v10r-fp16"
    before_hashes = tp10._snapshot_preserved(args.storage_root, args.slm_root)

    train_rows = [json.loads(l) for l in train_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
    val_rows = [json.loads(l) for l in val_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]

    args.output.mkdir(parents=True, exist_ok=True)
    eval_dir = args.output / "val_epochs"
    eval_dir.mkdir(exist_ok=True)
    adapter_dir = args.output / "adapter"
    best_dir = adapter_dir / "best"

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    rng = random.Random(args.seed)

    tokenizer = AutoTokenizer.from_pretrained(str(parent), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    device = "cuda"
    t0 = time.perf_counter()

    train_enc = t10._encode_samples(train_rows, tokenizer, args.max_seq_len)
    val_enc = t10._encode_samples(val_rows, tokenizer, args.max_seq_len)
    base_model = AutoModelForCausalLM.from_pretrained(str(parent), dtype=torch.float32, trust_remote_code=False).to(device)
    model = get_peft_model(
        base_model,
        LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            bias="none",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        ),
    )
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    total_updates = max(1, math.ceil(len(train_enc) / args.grad_accum) * args.epochs)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    scheduler = get_cosine_schedule_with_warmup(optimizer, num_warmup_steps=max(1, int(0.05 * total_updates)), num_training_steps=total_updates)
    core = model.base_model.model

    history = []
    best_key = (-1, -1, -1, -1, -999.0)
    best_epoch = 0
    peak_vram = 0.0

    for ep in range(1, args.epochs + 1):
        ep_t0 = time.perf_counter()
        model.train()
        core.config.use_cache = False
        order = list(range(len(train_enc)))
        rng.shuffle(order)
        optimizer.zero_grad(set_to_none=True)
        nll_acc, tok_acc = 0.0, 0
        for step_i, idx in enumerate(order, start=1):
            ex = train_enc[idx]
            inp = ex["input_ids"].unsqueeze(0).to(device)
            lbl = ex["labels"].unsqueeze(0).to(device)
            out = core.model(input_ids=inp, use_cache=False)
            shift_lbl = lbl[:, 1:]
            mask = shift_lbl.ne(-100)
            nt = int(mask.sum().item())
            if nt > 0:
                logits = core.lm_head(out.last_hidden_state[:, :-1, :][mask])
                loss_sum = F.cross_entropy(logits, shift_lbl[mask], reduction="sum")
                nll_acc += float(loss_sum.item())
                tok_acc += nt
                ((loss_sum / nt) / args.grad_accum).backward()
            if step_i % args.grad_accum == 0 or step_i == len(order):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)
            peak_vram = max(peak_vram, torch.cuda.max_memory_allocated() / (1024 ** 2))

        train_loss = nll_acc / max(1, tok_acc)
        val_loss, tf_wrong, tf_toks = tp10._count_tf_wrong(model, val_enc, device)
        scored = _eval_r1_epoch(model, tokenizer, val_rows, val_labels, args.backend_py, f"epoch_{ep}", eval_dir, device, max_new_tokens=args.max_new_tokens)
        sm = scored["summary"]
        sel_key = (1 if sm["neg_wrong_served"] == 0 else 0, sm["correct_route"], sm["negative_correct"], sm["schema_valid"], -val_loss)
        history.append({
            "epoch": ep,
            "train_loss": round(train_loss, 6),
            "val_loss": round(val_loss, 6),
            "tf_wrong_tokens": tf_wrong,
            "tf_total_tokens": tf_toks,
            "val_summary": sm,
            "elapsed_s": round(time.perf_counter() - ep_t0, 2),
        })
        print(f"[r1-matched Ep {ep}/{args.epochs}] loss={train_loss:.4f} val_loss={val_loss:.4f} tf_w={tf_wrong}/{tf_toks} correct={sm['correct_route']}/{sm['n']} schema={sm['schema_valid']}", flush=True)
        if sel_key > best_key:
            best_key = sel_key
            best_epoch = ep
            if best_dir.exists():
                shutil.rmtree(best_dir, ignore_errors=True)
            best_dir.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(str(best_dir))

    after_hashes = tp10._snapshot_preserved(args.storage_root, args.slm_root)
    if after_hashes != before_hashes:
        raise RuntimeError("Preserved asset mutation detected!")

    summary = {
        "schema": "p11-a2-same83-r1-matched/1",
        "train_jsonl_sha256": sha256(train_jsonl.read_bytes()).hexdigest(),
        "val_jsonl_sha256": sha256(val_jsonl.read_bytes()).hexdigest(),
        "hyperparameters": {
            "parent": "qwen3-0.6b-axo-v10r-fp16",
            "epochs": args.epochs,
            "lr": args.lr,
            "grad_accum": args.grad_accum,
            "max_seq_len": args.max_seq_len,
            "max_new_tokens": args.max_new_tokens,
            "seed": args.seed,
            "selection_rule": "free_running_fp32_validation",
            "gguf_exported": False,
        },
        "best_epoch": best_epoch,
        "history": history,
        "peak_vram_mib": round(peak_vram, 1),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    (args.output / "ablation-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE r1-matched] best_epoch={best_epoch} elapsed={summary['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
