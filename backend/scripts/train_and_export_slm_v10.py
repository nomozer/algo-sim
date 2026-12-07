# -*- coding: utf-8 -*-
"""Train & Export Experimental AxoV10 (compact_tuple_v10 + Curated V10) on GTX 1650.

Designed specifically to avoid the slow token-by-token PyTorch autoregressive
validation loop in V9:
1. Initializes LoRA (r=16, lora_alpha=32, fp32 master weights + gradient
   checkpointing) from `<LOCALAPPDATA>/axo-slm/merged_hf/qwen3-0.6b-axo-v9-fp16`.
2. Trains on `datasets_v10/train_v10.jsonl` (`compact_tuple_v10` wire format) for
   2 epochs with grad_accum=8, lr=1.5e-4, evaluating fast single-pass cross-entropy
   `val_loss` on `datasets_v10/val_v10.jsonl` at Epoch 0, 1, and 2 (~10-20s each).
3. Merges the best-val-loss LoRA epoch -> HF -> f16 GGUF (`convert_hf_to_gguf.py`)
   -> Q4_K_M (`llama-quantize.exe`) into
   `<LOCALAPPDATA>/axo-slm/models/qwen3-0.6b-axo-v10-q4_k_m/Qwen3-0.6B-AxoV10-Q4_K_M.gguf`
   with `model_spec.json` matching `LocalSlmModelSpec`.
4. Preserves all shipped assets (`AxoV9`, `AxoV7`, `Qwen3-0.6B-Q4_K_M`,
   `datasets_v9/*`, `active_model.json`) verified via before/after SHA-256.
5. Hand-off `--eval-val-only` (via backend `.venv`) evaluates `AxoV10` vs `AxoV9`
   rapidly via `llama-server` on `val_v10.jsonl` with 4-tier semantic scoring.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import sys
import time
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"


def _local_slm_home() -> Path:
    lad = os.environ.get("LOCALAPPDATA")
    base = Path(lad) if lad else (Path.home() / "AppData/Local")
    return base / "axo-slm"


AXO_SLM_HOME = _local_slm_home()
V10_DIR = AXO_SLM_HOME / "training/datasets_v10"
V9_DIR = AXO_SLM_HOME / "training/datasets_v9"
BASE_V9_HF = AXO_SLM_HOME / "merged_hf/qwen3-0.6b-axo-v9-fp16"
OUT_V10_ADAPTER = AXO_SLM_HOME / "adapters/qwen3-0.6b-axo-v10-lora"
OUT_V10_HF = AXO_SLM_HOME / "merged_hf/qwen3-0.6b-axo-v10-fp16"
OUT_V10_MODEL_DIR = AXO_SLM_HOME / "models/qwen3-0.6b-axo-v10-q4_k_m"
OUT_V10_GGUF = OUT_V10_MODEL_DIR / "Qwen3-0.6B-AxoV10-Q4_K_M.gguf"
OUT_V10_F16_GGUF = AXO_SLM_HOME / "gguf_build/Qwen3-0.6B-AxoV10-f16.gguf"
TRAINING_SUMMARY_PATH = V10_DIR / "training_summary_v10.json"

V10_MODEL_KEY = "qwen3-0.6b-axo-v10-q4_k_m"
V10_FILENAME = "Qwen3-0.6B-AxoV10-Q4_K_M.gguf"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def redact_path(p: str | Path) -> str:
    s = str(p).replace("\\", "/")
    home_s = str(AXO_SLM_HOME).replace("\\", "/")
    repo_s = str(REPO_ROOT).replace("\\", "/")
    if s.lower().startswith(home_s.lower()):
        return "<LOCALAPPDATA>/axo-slm" + s[len(home_s):]
    if s.lower().startswith(repo_s.lower()):
        return "<REPO_ROOT>" + s[len(repo_s):]
    return s


def _historical_asset_paths() -> dict[str, Path]:
    return {
        "axov9_gguf": AXO_SLM_HOME / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
        "axov7_gguf": AXO_SLM_HOME / "models/qwen3-0.6b-axo-v7-q4_k_m/Qwen3-0.6B-AxoV7-Q4_K_M.gguf",
        "base_qwen3_gguf": AXO_SLM_HOME / "models/qwen3-0.6b-q4_k_m/Qwen3-0.6B-Q4_K_M.gguf",
        "active_model_json": AXO_SLM_HOME / "active_model.json",
        "datasets_v9_train": V9_DIR / "train_v9.jsonl",
        "datasets_v9_val": V9_DIR / "val_v9.jsonl",
        "merged_v9_fp16_safetensors": BASE_V9_HF / "model.safetensors",
    }


def snapshot_historical_hashes() -> dict[str, str]:
    out: dict[str, str] = {}
    for name, p in _historical_asset_paths().items():
        if p.exists():
            out[name] = _sha256_file(p)
    return out


def verify_historical_unchanged(before: dict[str, str]) -> dict[str, str]:
    after = snapshot_historical_hashes()
    if after != before:
        diffs = {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}
        raise RuntimeError(f"Historical asset mutation detected: {diffs}")
    return after


def _find_tool_path(filename: str) -> Path:
    direct_candidates = [
        AXO_SLM_HOME / "training/llama_cpp_b12470" / filename,
        AXO_SLM_HOME / "runtime/llama.cpp-b12470-win-cpu-x64" / filename,
    ]
    for c in direct_candidates:
        if c.exists():
            return c
    for root in (AXO_SLM_HOME / "training", AXO_SLM_HOME / "runtime"):
        if root.exists():
            hits = list(root.rglob(filename))
            if hits:
                return hits[0]
    raise FileNotFoundError(f"Could not locate {filename} under <LOCALAPPDATA>/axo-slm")


def _encode_samples(rows: list[dict[str, Any]], tokenizer: Any, max_seq_len: int) -> list[dict[str, Any]]:
    import torch

    encoded: list[dict[str, Any]] = []
    truncated = 0
    for row in rows:
        msgs = row["messages"]
        prompt_text = tokenizer.apply_chat_template(
            msgs[:2],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        full_text = tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            enable_thinking=False,
        )
        if not full_text.startswith(prompt_text):
            raise AssertionError(f"Chat template mismatch on {row.get('sample_id')}")
        prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
        full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]
        if len(full_ids) > max_seq_len:
            truncated += 1
            full_ids = full_ids[:max_seq_len]
        p_len = min(len(prompt_ids), len(full_ids))
        labels = [-100] * p_len + full_ids[p_len:]
        if all(x == -100 for x in labels):
            continue
        encoded.append({
            "sample_id": row["sample_id"],
            "input_ids": torch.tensor(full_ids, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        })
    print(f"[Tokenize] count={len(encoded)} max_seq_len={max_seq_len} truncated={truncated} max_len_seen={max((len(x['input_ids']) for x in encoded), default=0)}")
    return encoded


def _evaluate_val_loss(model: Any, val_encoded: list[dict[str, Any]], device: str) -> float:
    import torch
    import torch.nn.functional as F

    if hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    model.eval()
    core = model.base_model.model if hasattr(model, "base_model") else model
    core.config.use_cache = False
    total_nll = 0.0
    total_tokens = 0
    with torch.no_grad():
        for ex in val_encoded:
            inp = ex["input_ids"].unsqueeze(0).to(device)
            lbl = ex["labels"].unsqueeze(0).to(device)
            out = core.model(input_ids=inp, use_cache=False)
            hidden = out.last_hidden_state[:, :-1, :]
            shift_lbl = lbl[:, 1:]
            mask = shift_lbl.ne(-100)
            valid_toks = int(mask.sum().item())
            if valid_toks > 0:
                logits = core.lm_head(hidden[mask])
                nll = float(F.cross_entropy(logits.float(), shift_lbl[mask], reduction="sum").item())
                if not math.isnan(nll) and not math.isinf(nll):
                    total_nll += nll
                    total_tokens += valid_toks
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    return total_nll / max(1, total_tokens)


def train_and_export(*, epochs: int = 2, lr: float = 1.5e-4, grad_accum: int = 8, max_seq_len: int = 1408) -> dict[str, Any]:
    import torch
    import torch.nn.functional as F
    from peft import LoraConfig, PeftModel, TaskType, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

    t_start = time.perf_counter()
    before_hashes = snapshot_historical_hashes()

    train_p = V10_DIR / "train_v10.jsonl"
    val_p = V10_DIR / "val_v10.jsonl"
    if not train_p.exists() or not val_p.exists():
        raise FileNotFoundError(f"datasets_v10 missing at {V10_DIR}; run build_slm_v10_curated_dataset.py first")

    train_rows = [json.loads(l) for l in train_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    val_rows = [json.loads(l) for l in val_p.read_text(encoding="utf-8").splitlines() if l.strip()]

    random.seed(20261202)
    torch.manual_seed(20261202)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(20261202)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[Train AxoV10] device={device} base={redact_path(BASE_V9_HF)} train={len(train_rows)} val={len(val_rows)}", flush=True)

    tokenizer = AutoTokenizer.from_pretrained(str(BASE_V9_HF), trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    attempt_seq_len = max_seq_len
    training_history: list[dict[str, Any]] = []
    best_epoch = 0
    best_val_loss = float("inf")
    best_ckpt_dir = OUT_V10_ADAPTER / "best"

    while True:
        try:
            train_enc = _encode_samples(train_rows, tokenizer, attempt_seq_len)
            val_enc = _encode_samples(val_rows, tokenizer, attempt_seq_len)

            # Use float32 with masked lm_head + gradient checkpointing (~2.9 GB peak VRAM, ~9.6x faster than fp16 on GTX 1650 TU117)
            base_model = AutoModelForCausalLM.from_pretrained(
                str(BASE_V9_HF),
                dtype=torch.float32,
                attn_implementation="sdpa",
                trust_remote_code=False,
            )
            base_model.config.use_cache = False
            base_model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

            lora_cfg = LoraConfig(
                task_type=TaskType.CAUSAL_LM,
                r=16,
                lora_alpha=32,
                lora_dropout=0.05,
                target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
                bias="none",
            )
            model = get_peft_model(base_model, lora_cfg).to(device)
            model.enable_input_require_grads()
            model.print_trainable_parameters()

            val_loss_0 = _evaluate_val_loss(model, val_enc, device)
            print(f"[Epoch 0] init val_loss={val_loss_0:.4f} elapsed={time.perf_counter()-t_start:.1f}s", flush=True)
            training_history = [{"epoch": 0, "train_loss": None, "val_loss": round(val_loss_0, 6), "elapsed_s": round(time.perf_counter() - t_start, 2)}]

            steps_per_epoch = math.ceil(len(train_enc) / grad_accum)
            total_steps = max(1, steps_per_epoch * epochs)
            optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.01)
            scheduler = get_cosine_schedule_with_warmup(
                optimizer,
                num_warmup_steps=max(1, int(0.05 * total_steps)),
                num_training_steps=total_steps,
            )

            best_val_loss = float("inf")
            best_epoch = 1
            if OUT_V10_ADAPTER.exists():
                shutil.rmtree(OUT_V10_ADAPTER, ignore_errors=True)
            OUT_V10_ADAPTER.mkdir(parents=True, exist_ok=True)

            core = model.base_model.model
            rng = random.Random(20261202)
            for ep in range(1, epochs + 1):
                ep_t0 = time.perf_counter()
                model.train()
                core.config.use_cache = False
                order = list(range(len(train_enc)))
                rng.shuffle(order)
                optimizer.zero_grad(set_to_none=True)
                running_nll = 0.0
                running_toks = 0

                for step_i, idx in enumerate(order, start=1):
                    ex = train_enc[idx]
                    inp = ex["input_ids"].unsqueeze(0).to(device)
                    lbl = ex["labels"].unsqueeze(0).to(device)
                    out = core.model(input_ids=inp, use_cache=False)
                    hidden = out.last_hidden_state[:, :-1, :]
                    shift_lbl = lbl[:, 1:]
                    mask = shift_lbl.ne(-100)
                    sel_lbl = shift_lbl[mask]
                    n_tok = int(sel_lbl.numel())
                    if n_tok > 0:
                        logits = core.lm_head(hidden[mask])
                        loss_sum = F.cross_entropy(logits, sel_lbl, reduction="sum")
                        loss_val = float((loss_sum / n_tok).item())
                        if not math.isnan(loss_val) and not math.isinf(loss_val):
                            running_nll += float(loss_sum.item())
                            running_toks += n_tok
                        ((loss_sum / n_tok) / grad_accum).backward()
                    if (step_i % grad_accum == 0) or (step_i == len(order)):
                        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                        optimizer.step()
                        scheduler.step()
                        optimizer.zero_grad(set_to_none=True)
                    if step_i % 25 == 0 or step_i == len(order):
                        vram_mb = (torch.cuda.max_memory_allocated() / (1024 ** 2)) if torch.cuda.is_available() else 0.0
                        print(f"[Epoch {ep}/{epochs}] step={step_i}/{len(order)} avg_loss={running_nll/max(1,running_toks):.4f} elapsed={time.perf_counter()-ep_t0:.1f}s vram_peak_mib={vram_mb:.0f}", flush=True)

                mean_train = running_nll / max(1, running_toks)
                val_loss = _evaluate_val_loss(model, val_enc, device)
                ep_s = time.perf_counter() - ep_t0
                print(f"[Epoch {ep}/{epochs}] train_loss={mean_train:.4f} val_loss={val_loss:.4f} elapsed={ep_s:.1f}s", flush=True)
                training_history.append({
                    "epoch": ep,
                    "train_loss": round(mean_train, 6),
                    "val_loss": round(val_loss, 6),
                    "elapsed_s": round(ep_s, 2),
                })

                ep_dir = OUT_V10_ADAPTER / f"epoch_{ep}"
                ep_dir.mkdir(parents=True, exist_ok=True)
                model.save_pretrained(str(ep_dir))
                if val_loss <= best_val_loss:
                    best_val_loss = val_loss
                    best_epoch = ep
                    if best_ckpt_dir.exists():
                        shutil.rmtree(best_ckpt_dir, ignore_errors=True)
                    shutil.copytree(ep_dir, best_ckpt_dir)

            del model, base_model, optimizer, scheduler
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            break
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower() and attempt_seq_len > 1152:
                print(f"[WARN] CUDA OOM at max_seq_len={attempt_seq_len}; retrying with 1152...")
                attempt_seq_len = 1152
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                continue
            raise

    # Merge best LoRA adapter onto fresh FP32 base model on CPU, then convert to FP16
    print(f"[Merge] best_epoch={best_epoch} best_val_loss={best_val_loss:.4f}", flush=True)
    if OUT_V10_HF.exists():
        shutil.rmtree(OUT_V10_HF, ignore_errors=True)
    OUT_V10_HF.mkdir(parents=True, exist_ok=True)

    merge_base = AutoModelForCausalLM.from_pretrained(str(BASE_V9_HF), dtype=torch.float32, trust_remote_code=False)
    peft_loaded = PeftModel.from_pretrained(merge_base, str(best_ckpt_dir))
    merged = peft_loaded.merge_and_unload().to(torch.float16)
    merged.save_pretrained(str(OUT_V10_HF), safe_serialization=True)
    tokenizer.save_pretrained(str(OUT_V10_HF))
    # Preserve exact chat_template.jinja from V9 HF if tokenizer did not emit it
    src_jinja = BASE_V9_HF / "chat_template.jinja"
    dst_jinja = OUT_V10_HF / "chat_template.jinja"
    if src_jinja.exists() and not dst_jinja.exists():
        shutil.copy2(src_jinja, dst_jinja)
    del merged, peft_loaded, merge_base
    gc.collect()

    # Convert HF -> f16 GGUF -> Q4_K_M GGUF
    OUT_V10_F16_GGUF.parent.mkdir(parents=True, exist_ok=True)
    OUT_V10_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_V10_F16_GGUF.exists():
        OUT_V10_F16_GGUF.unlink()
    if OUT_V10_GGUF.exists():
        OUT_V10_GGUF.unlink()

    convert_py = _find_tool_path("convert_hf_to_gguf.py")
    quantize_exe = _find_tool_path("llama-quantize.exe")
    print(f"[GGUF Convert] {redact_path(convert_py)}")
    subprocess.run(
        [sys.executable, str(convert_py), str(OUT_V10_HF), "--outfile", str(OUT_V10_F16_GGUF), "--outtype", "f16"],
        check=True,
    )
    print(f"[GGUF Quantize Q4_K_M] {redact_path(quantize_exe)}")
    subprocess.run(
        [str(quantize_exe), str(OUT_V10_F16_GGUF), str(OUT_V10_GGUF), "Q4_K_M"],
        check=True,
    )
    # Remove intermediate huge F16 GGUF to keep disk lean
    if OUT_V10_F16_GGUF.exists():
        OUT_V10_F16_GGUF.unlink()

    gguf_sha = _sha256_file(OUT_V10_GGUF)
    gguf_bytes = OUT_V10_GGUF.stat().st_size

    spec_payload = {
        "model_key": V10_MODEL_KEY,
        "role": "experimental",
        "repo_id": "axo/qwen3-0.6b-axo-v10",
        "revision": "experimental-v10",
        "filename": V10_FILENAME,
        "url": f"local://{V10_MODEL_KEY}/{V10_FILENAME}",
        "size_bytes": gguf_bytes,
        "sha256": gguf_sha,
        "license": "Apache-2.0",
        "family": "qwen3",
        "param_count_b": 0.6,
        "quantization": "Q4_K_M",
        "supports_thinking": True,
    }
    (OUT_V10_MODEL_DIR / "model_spec.json").write_text(json.dumps(spec_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    after_hashes = verify_historical_unchanged(before_hashes)
    summary = {
        "schema_version": "axo-v10-training-summary/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "initialized_from": redact_path(BASE_V9_HF),
        "dataset_dir": redact_path(V10_DIR),
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "hyperparameters": {
            "lora_r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.05,
            "dtype": "float32_masked_lm_head",
            "epochs": epochs,
            "lr": lr,
            "grad_accum": grad_accum,
            "max_seq_len": attempt_seq_len,
            "gradient_checkpointing": True,
            "val_decode_at_epoch": False,
        },
        "training_history": training_history,
        "best_epoch": best_epoch,
        "best_val_loss": round(best_val_loss, 6),
        "total_train_export_s": round(time.perf_counter() - t_start, 2),
        "exported_model": {
            "model_key": V10_MODEL_KEY,
            "gguf_path": redact_path(OUT_V10_GGUF),
            "sha256": gguf_sha,
            "size_bytes": gguf_bytes,
            "size_mb": round(gguf_bytes / (1024 * 1024), 2),
            "model_spec_path": redact_path(OUT_V10_MODEL_DIR / "model_spec.json"),
        },
        "historical_assets_preserved_sha256": after_hashes,
    }
    TRAINING_SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[EXPORT DONE] sha256={gguf_sha} size_mb={summary['exported_model']['size_mb']} total_s={summary['total_train_export_s']}")
    return summary


def eval_val_v10_with_llama_server() -> dict[str, Any]:
    """Evaluates AxoV9 vs AxoV10 on val_v10.jsonl via llama-server + 4-tier scorer."""
    os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p2"

    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    if str(BACKEND_DIR / "scripts") not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR / "scripts"))

    from app.ai import local_slm_runtime as LSR
    from app.ai.hybrid_offline import ReplayExtractor, hybrid_offline_policy, run_hybrid_offline
    from app.ai.local_slm_extractor import (
        V9_CLOSURE_MODE,
        build_compact_clause_context,
        run_local_slm_extraction,
        validate_and_lower_compact_clause,
    )
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
    from evaluate_model1_semantic_scoring import check_raw_source_gate, score_semantic_payload

    before_hashes = snapshot_historical_hashes()
    val_p = V10_DIR / "val_v10.jsonl"
    val_rows = [json.loads(l) for l in val_p.read_text(encoding="utf-8").splitlines() if l.strip()]

    LSR.ensure_local_slm_provisioned(allow_download=False)
    rt = LSR.LocalSlmRuntime()
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    arms = [
        ("AxoV9", LSR.V9_LOCAL_SLM_MODEL_KEY, "v9_dict"),
        ("AxoV10", LSR.V10_EXPERIMENTAL_MODEL_KEY, "compact_tuple_v10"),
    ]
    eval_results: dict[str, Any] = {}

    for arm_name, model_key, wf in arms:
        # Warmup server cleanly on target model with sticky 2048 ctx under p2 profile
        rt.warmup(model_key=model_key, ctx_size=2048, allow_download=False, run_dummy_inference=True)
        pos_total = 0
        pos_kernel_ok = 0
        pos_raw_sg_ok = 0
        neg_total = 0
        neg_refused = 0
        cube_total = 0
        cube_kernel_ok = 0
        strict_f1s: list[float] = []
        entailed_f1s: list[float] = []
        exact_payloads = 0
        hallucinations = 0
        latencies_ms: list[float] = []
        prompt_toks: list[int] = []
        comp_toks: list[int] = []

        for val_idx, r in enumerate(val_rows, start=1):
            txt = str(r.get("source_text") or r.get("canonical_text") or "")
            is_pos = bool(r.get("positive_label", True))
            gold_ir = r.get("gold_compact_output") or {}
            is_cube = (gold_ir.get("s") or [None, None])[1] == "cube"

            norm_txt = normalize_for_slm_grounding(txt, normalizer_version="v4").canonical_text
            ctx = build_compact_clause_context(norm_txt)
            gold_tf = None
            if is_pos:
                gold_tf, _ = validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=gold_ir, closure_mode=V9_CLOSURE_MODE)

            t0 = time.perf_counter()
            ext = run_local_slm_extraction(
                txt,
                model_key=model_key,
                runtime=rt,
                allow_download=False,
                use_cache=False,
                closure_mode=V9_CLOSURE_MODE,
                wire_format=wf,
            )
            dt_ms = (time.perf_counter() - t0) * 1000.0
            st = ext.stage_timings_ms or {}
            latencies_ms.append(float(st.get("slm_inference_ms") or dt_ms))
            if st.get("prompt_tokens"):
                prompt_toks.append(int(st["prompt_tokens"]))
            if st.get("completion_tokens"):
                comp_toks.append(int(st["completion_tokens"]))

            if is_pos:
                pos_total += 1
                if is_cube:
                    cube_total += 1
                k_ok = False
                sg_ok = False
                if ext.ok and isinstance(ext.canonical_payload, dict):
                    sg_ok, _ = check_raw_source_gate(ext.norm_text, ext.canonical_payload)
                    ho = run_hybrid_offline(
                        ext.norm_text,
                        ReplayExtractor({ext.norm_text: ext.canonical_payload}),
                        policy=pol,
                    )
                    rd = ho.response.get("route_d") or {}
                    ans = rd.get("answers") or {}
                    gold_ans = r.get("verified_kernel_answers") or {}
                    k_ok = (str(rd.get("status") or "") == "SERVED") and (len(ans) >= len(gold_ans))
                if sg_ok:
                    pos_raw_sg_ok += 1
                if k_ok:
                    pos_kernel_ok += 1
                    if is_cube:
                        cube_kernel_ok += 1
                if gold_tf:
                    gold_tf_wrap = dict(gold_tf)
                    gold_tf_wrap.setdefault("original_input", txt)
                    t4 = score_semantic_payload(gold_tf_wrap, ext.canonical_payload if ext.ok else None)
                    strict_f1s.append(float(t4["strict_f1"]))
                    entailed_f1s.append(float(t4["entailed_f1"]))
                    if t4["exact_payload_match"]:
                        exact_payloads += 1
                    hallucinations += int(t4["hallucinated_count"])
            else:
                neg_total += 1
                if not ext.ok:
                    neg_refused += 1
            if val_idx % 25 == 0 or val_idx == len(val_rows):
                print(f"[{arm_name}] {val_idx}/{len(val_rows)} pos_kernel={pos_kernel_ok}/{pos_total} neg_ref={neg_refused}/{neg_total}", flush=True)

        lat_sorted = sorted(latencies_ms)
        p50 = lat_sorted[len(lat_sorted) // 2] if lat_sorted else 0.0
        p95 = lat_sorted[min(len(lat_sorted) - 1, int(0.95 * len(lat_sorted)))] if lat_sorted else 0.0
        eval_results[arm_name] = {
            "model_key": model_key,
            "wire_format": wf,
            "val_total": len(val_rows),
            "pos_total": pos_total,
            "pos_raw_sg_ok": pos_raw_sg_ok,
            "pos_kernel_ok": pos_kernel_ok,
            "pos_kernel_rate": round(pos_kernel_ok / max(1, pos_total), 4),
            "cube_total": cube_total,
            "cube_kernel_ok": cube_kernel_ok,
            "cube_kernel_rate": round(cube_kernel_ok / max(1, cube_total), 4),
            "neg_total": neg_total,
            "neg_refused": neg_refused,
            "neg_refusal_rate": round(neg_refused / max(1, neg_total), 4),
            "strict_relation_f1": round(sum(strict_f1s) / max(1, len(strict_f1s)), 4),
            "entailed_relation_f1": round(sum(entailed_f1s) / max(1, len(entailed_f1s)), 4),
            "exact_payload_rate": round(exact_payloads / max(1, pos_total), 4),
            "hallucinated_facts": hallucinations,
            "latency_p50_ms": round(p50, 1),
            "latency_p95_ms": round(p95, 1),
            "avg_prompt_tokens": round(sum(prompt_toks) / max(1, len(prompt_toks)), 1),
            "avg_completion_tokens": round(sum(comp_toks) / max(1, len(comp_toks)), 1),
        }
        print(f"[Val_V10 {arm_name}] {json.dumps(eval_results[arm_name], ensure_ascii=False)}", flush=True)

    rt.shutdown()
    LSR.shutdown_global_local_slm_runtimes()
    verify_historical_unchanged(before_hashes)

    if TRAINING_SUMMARY_PATH.exists():
        summary = json.loads(TRAINING_SUMMARY_PATH.read_text(encoding="utf-8"))
    else:
        summary = {"schema_version": "axo-v10-training-summary/1"}
    summary["val_v10_llama_server_eval"] = eval_results
    TRAINING_SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report_path = REPO_ROOT / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/MODEL1_DATASET_AND_LEARNING_REPORT.json"
    if report_path.exists():
        rep = json.loads(report_path.read_text(encoding="utf-8"))
        rep["axov10_training_and_val_eval"] = summary
        report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return eval_results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-only", action="store_true")
    parser.add_argument("--eval-val-only", action="store_true")
    parser.add_argument("--epochs", type=int, default=2)
    args = parser.parse_args()

    if args.eval_val_only:
        eval_val_v10_with_llama_server()
        return 0

    train_and_export(epochs=args.epochs)
    if args.train_only:
        return 0

    # Handoff to backend/.venv for llama-server val_v10 evaluation
    backend_py = REPO_ROOT / "backend/.venv/Scripts/python.exe"
    if not backend_py.exists():
        # Handle worktree vs main repo backend/.venv (worktree sits under .superpowers/worktrees/<slug>)
        for anc in REPO_ROOT.parents:
            cand_py = anc / "backend/.venv/Scripts/python.exe"
            if cand_py.exists():
                backend_py = cand_py
                break
        else:
            backend_py = Path(sys.executable)
    print(f"[Handoff] Running --eval-val-only via {redact_path(backend_py)}")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(BACKEND_DIR)
    subprocess.run([str(backend_py), str(Path(__file__).resolve()), "--eval-val-only"], check=True, env=env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
