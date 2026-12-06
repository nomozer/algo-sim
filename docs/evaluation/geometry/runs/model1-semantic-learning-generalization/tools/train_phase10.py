"""Controlled Phase 10 LoRA trainer (float32 on GTX 1650) with free-running FP32 checkpoint selection."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from datetime import datetime, timezone
import gc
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
SCORER = RUN / "tools/score_predictions_backend.py"

sys.path.insert(0, str(REPO / "backend/scripts"))
import train_and_export_slm_v10 as t10  # noqa: E402
import train_and_export_slm_v10r as t10r  # noqa: E402


def _sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _redact(path: Path, storage_root: Path, slm_root: Path) -> str:
    s = str(path).replace("\\", "/")
    for root, tag in ((REPO, "<REPO>"), (storage_root, "<AXO_STORAGE>"), (slm_root, "<AXO_SLM>")):
        rs = str(root).replace("\\", "/")
        if s.lower().startswith(rs.lower()):
            return tag + s[len(rs):]
    return Path(s).name


def _snapshot_preserved(storage_root: Path, slm_root: Path) -> dict[str, str | None]:
    p8 = storage_root / "research/SS1/learned-semantics-20261205/qualification/continued-learning-trial/model/AxoLearnedSemantics-Q4_K_M.gguf"
    p9 = storage_root / "research/SS1/semantic-representation-20261206/learned-refs/model/AxoCompactRefs-Q4_K_M.gguf"
    paths = {
        "parent_fp16": slm_root / "merged_hf/qwen3-0.6b-axo-v10r-fp16/model.safetensors",
        "active_model_json": slm_root / "active_model.json",
        "v10r_gguf": slm_root / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
        "v10_gguf": slm_root / "models/qwen3-0.6b-axo-v10-q4_k_m/Qwen3-0.6B-AxoV10-Q4_K_M.gguf",
        "v9_gguf": slm_root / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
        "p8_lora_gguf": p8,
        "p9_r1_gguf": p9,
        "v10_train": slm_root / "training/datasets_v10/train_v10.jsonl",
        "v11_train": slm_root / "training/datasets_v11/train_v11.jsonl",
        "v11_val": slm_root / "training/datasets_v11/val_v11.jsonl",
    }
    return {k: (_sha256(p) if p.is_file() else None) for k, p in paths.items()}


def _greedy_eval(
    model: Any,
    tokenizer: Any,
    val_rows: list[dict[str, Any]],
    val_labels_path: Path,
    backend_py: Path,
    ep_tag: str,
    out_dir: Path,
    device: str,
    max_new_tokens: int = 220,
) -> tuple[Path, dict[str, Any]]:
    """Run free-running FP32 greedy validation (with use_cache=True) and score via backend."""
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
                p_len = inp["input_ids"].shape[1]
                new_ids = gen_out[0][p_len:]
                ctok = int(new_ids.shape[0])
                hit_eos = tokenizer.eos_token_id in new_ids.tolist() if tokenizer.eos_token_id is not None else True
                finish = "stop" if hit_eos else ("length" if ctok >= max_new_tokens else "stop")
                txt = tokenizer.decode(new_ids, skip_special_tokens=True).strip()
                fh.write(
                    json.dumps(
                        {
                            "case_id": cid,
                            "raw_content": txt,
                            "completion_tokens": ctok,
                            "finish_reason": finish,
                            "latency_ms": lat_ms,
                        },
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
        [str(backend_py), str(SCORER), "--labels", str(val_labels_path), "--preds", str(preds_path), "--output", str(scored_path)],
        env=env,
        check=True,
    )
    return scored_path, json.loads(scored_path.read_text(encoding="utf-8"))


def _curriculum_order(train_enc: list[dict[str, Any]], raw_rows: list[dict[str, Any]], ep: int, use_curriculum: bool, rng: random.Random) -> list[int]:
    if use_curriculum and ep <= 2:
        buckets: dict[int, list[int]] = defaultdict(list)
        for i, r in enumerate(raw_rows):
            buckets[int(r.get("stage", 99))].append(i)
        ordered: list[int] = []
        for st in sorted(buckets):
            idxs = buckets[st]
            rng.shuffle(idxs)
            ordered.extend(idxs)
        return ordered
    order = list(range(len(train_enc)))
    rng.shuffle(order)
    return order


def _count_tf_wrong(model: Any, val_enc: list[dict[str, Any]], device: str) -> tuple[float, int, int]:
    if hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    model.eval()
    core = model.base_model.model if isinstance(model, PeftModel) else model
    core.config.use_cache = False
    nll_sum = 0.0
    toks = 0
    wrong = 0
    with torch.no_grad():
        for ex in val_enc:
            inp = ex["input_ids"].unsqueeze(0).to(device)
            lbl = ex["labels"].unsqueeze(0).to(device)
            out = core.model(input_ids=inp, use_cache=False)
            shift_lbl = lbl[:, 1:]
            mask = shift_lbl.ne(-100)
            n = int(mask.sum().item())
            if n > 0:
                logits = core.lm_head(out.last_hidden_state[:, :-1, :][mask]).float()
                sel = shift_lbl[mask]
                nll = float(F.cross_entropy(logits, sel, reduction="sum").item())
                if not math.isnan(nll) and not math.isinf(nll):
                    nll_sum += nll
                    toks += n
                wrong += int((logits.argmax(dim=-1) != sel).sum().item())
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    return nll_sum / max(1, toks), wrong, toks


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("ablation-same83", "half", "full"), required=True)
    p.add_argument("--storage-root", type=Path, default=Path(os.environ["AXO_STORAGE_ROOT"]))
    p.add_argument("--slm-root", type=Path, default=Path(os.environ["AXO_SLM_ROOT"]))
    p.add_argument("--backend-py", type=Path, required=True)
    p.add_argument("--train-jsonl", type=Path, required=True)
    p.add_argument("--val-jsonl", type=Path, required=True)
    p.add_argument("--val-labels", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--model-key", required=True)
    p.add_argument("--model-file", required=True)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--lr", type=float, default=1.5e-4)
    p.add_argument("--grad-accum", type=int, default=4)
    p.add_argument("--max-seq-len", type=int, default=1024)
    p.add_argument("--seed", type=int, default=20261206)
    p.add_argument("--skip-gguf", action="store_true")
    p.add_argument("--export-from-existing", action="store_true")
    p.add_argument("--min-free-gib", type=float, default=11.5)
    p.add_argument("--merge-work-dir", type=Path, default=None)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", ALGOSIM_DISABLE_DOTENV="1")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for Phase 10 training.")
    free_gib = shutil.disk_usage(args.storage_root).free / (1024 ** 3)
    if free_gib < args.min_free_gib:
        raise RuntimeError(f"Insufficient free space ({free_gib:.2f} GiB < {args.min_free_gib} GiB).")
    if args.output.exists() and not args.export_from_existing:
        raise FileExistsError(f"Refusing to overwrite existing training output directory: {args.output}")

    t10.AXO_SLM_HOME = args.slm_root
    parent = args.slm_root / "merged_hf/qwen3-0.6b-axo-v10r-fp16"
    before_hashes = _snapshot_preserved(args.storage_root, args.slm_root)

    train_rows = [json.loads(l) for l in args.train_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
    val_rows = [json.loads(l) for l in args.val_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]

    args.output.mkdir(parents=True, exist_ok=True)
    eval_dir = args.output / "val_epochs"
    eval_dir.mkdir(exist_ok=True)
    adapter_dir = args.output / "adapter"
    best_ckpt_dir = adapter_dir / "best"

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    rng = random.Random(args.seed)

    tokenizer = AutoTokenizer.from_pretrained(str(parent), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    device = "cuda"
    t_start = time.perf_counter()

    if args.export_from_existing:
        ts = torch.load(str(adapter_dir / "trainer_state.pt"), map_location="cpu", weights_only=False)
        history = ts["training_history"]
        best_epoch = int(ts["best_epoch"])
        peak_vram = 0.0
    else:
        train_enc = t10._encode_samples(train_rows, tokenizer, args.max_seq_len)
        val_enc = t10._encode_samples(val_rows, tokenizer, args.max_seq_len)

        base_model = AutoModelForCausalLM.from_pretrained(str(parent), dtype=torch.float32, trust_remote_code=False).to(device)
        lora_cfg = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            bias="none",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        model = get_peft_model(base_model, lora_cfg)
        model.enable_input_require_grads()
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

        total_updates = max(1, math.ceil(len(train_enc) / args.grad_accum) * args.epochs)
        warmup_steps = max(1, int(0.05 * total_updates))
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
        scheduler = get_cosine_schedule_with_warmup(optimizer, num_warmup_steps=warmup_steps, num_training_steps=total_updates)

        core = model.base_model.model
        history = []
        best_key = (-1, -1, -1, -1, -999.0)
        best_epoch = 0
        peak_vram = 0.0

        for ep in range(1, args.epochs + 1):
            ep_t0 = time.perf_counter()
            model.train()
            core.config.use_cache = False
            order = _curriculum_order(train_enc, train_rows, ep, use_curriculum=(args.mode == "full"), rng=rng)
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
                if torch.cuda.is_available():
                    peak_vram = max(peak_vram, torch.cuda.max_memory_allocated() / (1024 ** 2))

            train_loss = nll_acc / max(1, tok_acc)
            val_loss, tf_wrong, tf_toks = _count_tf_wrong(model, val_enc, device)
            _, scored = _greedy_eval(model, tokenizer, val_rows, args.val_labels, args.backend_py, f"epoch_{ep}", eval_dir, device)
            sm = scored["summary"]
            sel_key = (
                1 if sm["neg_wrong_served"] == 0 else 0,
                sm["correct_route"],
                sm["negative_correct"],
                sm["schema_valid"],
                -val_loss,
            )
            ep_rec = {
                "epoch": ep,
                "curriculum": (args.mode == "full" and ep <= 2),
                "train_loss": round(train_loss, 6),
                "val_loss": round(val_loss, 6),
                "tf_wrong_tokens": tf_wrong,
                "tf_total_tokens": tf_toks,
                "val_summary": sm,
                "elapsed_s": round(time.perf_counter() - ep_t0, 2),
            }
            history.append(ep_rec)
            print(
                f"[Epoch {ep}/{args.epochs}] train_loss={train_loss:.4f} val_loss={val_loss:.4f} "
                f"tf_wrong={tf_wrong}/{tf_toks} free_correct={sm['correct_route']}/{sm['n']} "
                f"schema={sm['schema_valid']} wrong_served={sm['wrong_served']}",
                flush=True,
            )
            ep_dir = adapter_dir / f"epoch_{ep}"
            ep_dir.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(str(ep_dir))
            if sel_key > best_key:
                best_key = sel_key
                best_epoch = ep
                if best_ckpt_dir.exists():
                    shutil.rmtree(best_ckpt_dir, ignore_errors=True)
                shutil.copytree(ep_dir, best_ckpt_dir)

        t10r._save_trainer_state(
            adapter_dir / "trainer_state.pt",
            epoch=args.epochs,
            best_epoch=best_epoch,
            best_val_loss=history[best_epoch - 1]["val_loss"],
            training_history=history,
            optimizer=optimizer,
            scheduler=scheduler,
            hyperparameters={
                "mode": args.mode, "epochs": args.epochs, "lr": args.lr, "grad_accum": args.grad_accum,
                "max_seq_len": args.max_seq_len, "seed": args.seed, "lora_r": 16, "lora_alpha": 32,
            },
        )

        del model, base_model, optimizer, scheduler
        gc.collect()
        torch.cuda.empty_cache()

    gguf_info: dict[str, Any] | None = None
    post_merge_eval: dict[str, Any] | None = None
    if not args.skip_gguf:
        free_now = shutil.disk_usage(args.storage_root).free / (1024 ** 3)
        if free_now < args.min_free_gib:
            raise RuntimeError(f"Insufficient free space before merge/export: {free_now:.2f} GiB.")
        scratch = args.merge_work_dir or args.output
        scratch.mkdir(parents=True, exist_ok=True)
        scratch_free = shutil.disk_usage(scratch).free / (1024 ** 3)
        if scratch_free < 4.0:
            raise RuntimeError(f"Insufficient scratch free space for merge/export: {scratch_free:.2f} GiB.")
        hf_dir = scratch / "merged_hf"
        f16_gguf = scratch / "merge-intermediate.gguf"
        q4_gguf = args.output / "model" / args.model_file
        q4_gguf.parent.mkdir(parents=True, exist_ok=True)

        merge_base = AutoModelForCausalLM.from_pretrained(str(parent), dtype=torch.float32, trust_remote_code=False)
        merged = PeftModel.from_pretrained(merge_base, str(best_ckpt_dir)).merge_and_unload()
        merged_fp32 = merged.to(device)
        _, post_scored = _greedy_eval(merged_fp32, tokenizer, val_rows, args.val_labels, args.backend_py, "post_merge_fp32", eval_dir, device)
        post_merge_eval = post_scored["summary"]
        try:
            merged_fp16 = merged_fp32.cpu().to(torch.float16)
            merged_fp16.save_pretrained(str(hf_dir), safe_serialization=True)
            tokenizer.save_pretrained(str(hf_dir))
            jinja = parent / "chat_template.jinja"
            if jinja.exists():
                shutil.copy2(jinja, hf_dir / "chat_template.jinja")
            del merged_fp16, merged_fp32, merged, merge_base
            gc.collect()
            torch.cuda.empty_cache()

            conv_py = t10._find_tool_path("convert_hf_to_gguf.py")
            q_exe = t10._find_tool_path("llama-quantize.exe")
            subprocess.run([sys.executable, str(conv_py), str(hf_dir), "--outfile", str(f16_gguf), "--outtype", "f16"], check=True)
            subprocess.run([str(q_exe), str(f16_gguf), str(q4_gguf), "Q4_K_M"], check=True)
        finally:
            # Clean up large transient HF merge and f16 GGUF immediately
            if f16_gguf.exists():
                f16_gguf.unlink()
            if hf_dir.exists():
                shutil.rmtree(hf_dir, ignore_errors=True)
            if args.merge_work_dir and scratch.exists() and not any(scratch.iterdir()):
                scratch.rmdir()

        spec = {
            "model_key": args.model_key,
            "role": "experimental",
            "repo_id": f"local/{args.model_key}",
            "revision": "phase10-experimental",
            "filename": args.model_file,
            "url": f"local://{args.model_key}/{args.model_file}",
            "size_bytes": q4_gguf.stat().st_size,
            "sha256": _sha256(q4_gguf),
            "license": "Apache-2.0",
            "family": "qwen3",
            "param_count_b": 0.6,
            "quantization": "Q4_K_M",
            "supports_thinking": True,
        }
        (q4_gguf.parent / "model_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        gguf_info = spec

    after_hashes = _snapshot_preserved(args.storage_root, args.slm_root)
    if after_hashes != before_hashes:
        raise RuntimeError("Preserved asset SHA-256 mutation detected!")

    summary = {
        "schema": "p10-training-summary/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": args.mode,
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "best_epoch": best_epoch,
        "history": history,
        "post_merge_fp32_val": post_merge_eval,
        "model_spec": gguf_info,
        "peak_vram_mib": round(peak_vram, 1),
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "preserved_assets_verified": before_hashes,
        "output_rel": _redact(args.output, args.storage_root, args.slm_root),
    }
    (args.output / "training-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] mode={args.mode} best_epoch={best_epoch} elapsed={summary['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
