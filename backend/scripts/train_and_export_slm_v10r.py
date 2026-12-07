# -*- coding: utf-8 -*-
"""Train & Export Experimental AxoV10-R (datasets_v11 on GTX 1650).

Builds on `train_and_export_slm_v10.py` while targeting `datasets_v11` and
saving full resumable `trainer_state.pt` artifacts alongside LoRA adapters,
merged FP16 weights, Q4_K_M GGUF, `model_spec.json`, and
`MODEL1_DATASET_AND_LEARNING_REPORT.json`.

Preserves all shipped and prior Phase 2 assets (`AxoV9`, `AxoV10`, `AxoV7`,
`Qwen3-0.6B-Q4_K_M`, `datasets_v9/*`, `datasets_v10/*`, `active_model.json`,
and the locked Phase 3 capability holdout).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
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

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from train_and_export_slm_v10 import (
    AXO_SLM_HOME,
    BASE_V9_HF,
    V10_DIR,
    _encode_samples,
    _evaluate_val_loss,
    _find_tool_path,
    _sha256_file,
    redact_path,
    snapshot_historical_hashes as _v10_base_hashes,
)

V11_DIR = AXO_SLM_HOME / "training/datasets_v11"
OUT_V10R_ADAPTER = AXO_SLM_HOME / "adapters/qwen3-0.6b-axo-v10r-lora"
OUT_V10R_HF = AXO_SLM_HOME / "merged_hf/qwen3-0.6b-axo-v10r-fp16"
OUT_V10R_MODEL_DIR = AXO_SLM_HOME / "models/qwen3-0.6b-axo-v10r-q4_k_m"
V10R_MODEL_KEY = "qwen3-0.6b-axo-v10r-q4_k_m"
V10R_FILENAME = "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"
OUT_V10R_GGUF = OUT_V10R_MODEL_DIR / V10R_FILENAME
OUT_V10R_F16_GGUF = AXO_SLM_HOME / "gguf_build/Qwen3-0.6B-AxoV10R-f16.gguf"
TRAINING_SUMMARY_PATH = V11_DIR / "training_summary_v10r.json"

RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization"
)
V11_MANIFEST_PATH = RUN_DIR / "MODEL1_DATASET_V11_MANIFEST.json"
LEARNING_REPORT_PATH = RUN_DIR / "MODEL1_DATASET_AND_LEARNING_REPORT.json"
PHASE3_HOLDOUT_PATH = RUN_DIR / "inputs/model1_phase3_capability_holdout.json"
PHASE2_HOLDOUT_PATH = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json"
)


def snapshot_preserved_assets() -> dict[str, str]:
    out = dict(_v10_base_hashes())
    extra = {
        "axov10_gguf": AXO_SLM_HOME / "models/qwen3-0.6b-axo-v10-q4_k_m/Qwen3-0.6B-AxoV10-Q4_K_M.gguf",
        "axov10_spec": AXO_SLM_HOME / "models/qwen3-0.6b-axo-v10-q4_k_m/model_spec.json",
        "datasets_v10_train": V10_DIR / "train_v10.jsonl",
        "datasets_v10_val": V10_DIR / "val_v10.jsonl",
        "datasets_v10_corr": V10_DIR / "corrective_experiences_v10.jsonl",
        "datasets_v11_train": V11_DIR / "train_v11.jsonl",
        "datasets_v11_val": V11_DIR / "val_v11.jsonl",
        "datasets_v11_corr": V11_DIR / "corrective_experiences_v11.jsonl",
        "phase3_holdout": PHASE3_HOLDOUT_PATH,
        "phase2_holdout": PHASE2_HOLDOUT_PATH,
    }
    for key, path in extra.items():
        if path.exists():
            out[key] = _sha256_file(path)
    return out


def verify_preserved_assets(before: dict[str, str]) -> dict[str, str]:
    after = snapshot_preserved_assets()
    if after != before:
        diffs = {
            k: (before.get(k), after.get(k))
            for k in set(before) | set(after)
            if before.get(k) != after.get(k)
        }
        raise RuntimeError(f"Preserved asset mutation detected: {diffs}")
    return after


def _save_trainer_state(
    path: Path,
    *,
    epoch: int,
    best_epoch: int,
    best_val_loss: float,
    training_history: list[dict[str, Any]],
    optimizer: Any,
    scheduler: Any,
    hyperparameters: dict[str, Any],
) -> None:
    import torch

    payload: dict[str, Any] = {
        "epoch": epoch,
        "best_epoch": best_epoch,
        "best_val_loss": float(best_val_loss),
        "training_history": training_history,
        "optimizer_state_dict": optimizer.state_dict(),
        "scheduler_state_dict": scheduler.state_dict(),
        "python_random_state": random.getstate(),
        "torch_rng_state": torch.get_rng_state(),
        "torch_cuda_rng_state": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
        "hyperparameters": hyperparameters,
    }
    torch.save(payload, str(path))


def train_and_export(
    *,
    epochs: int = 2,
    lr: float = 1.2e-4,
    grad_accum: int = 8,
    max_seq_len: int = 1408,
) -> dict[str, Any]:
    import torch
    import torch.nn.functional as F
    from peft import LoraConfig, PeftModel, TaskType, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

    t_start = time.perf_counter()
    before_hashes = snapshot_preserved_assets()

    train_p = V11_DIR / "train_v11.jsonl"
    val_p = V11_DIR / "val_v11.jsonl"
    if not train_p.exists() or not val_p.exists():
        raise FileNotFoundError(f"datasets_v11 missing at {redact_path(V11_DIR)}")

    train_rows = [json.loads(l) for l in train_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    val_rows = [json.loads(l) for l in val_p.read_text(encoding="utf-8").splitlines() if l.strip()]

    seed = 20261204
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(
        f"[Train AxoV10-R] device={device} base={redact_path(BASE_V9_HF)} "
        f"train={len(train_rows)} val={len(val_rows)}",
        flush=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(str(BASE_V9_HF), trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    attempt_seq_len = max_seq_len
    training_history: list[dict[str, Any]] = []
    best_epoch = 0
    best_val_loss = float("inf")
    best_ckpt_dir = OUT_V10R_ADAPTER / "best"
    peak_vram_mib = 0.0

    while True:
        try:
            train_enc = _encode_samples(train_rows, tokenizer, attempt_seq_len)
            val_enc = _encode_samples(val_rows, tokenizer, attempt_seq_len)

            if torch.cuda.is_available():
                torch.cuda.reset_peak_memory_stats()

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
            training_history = [
                {
                    "epoch": 0,
                    "train_loss": None,
                    "val_loss": round(val_loss_0, 6),
                    "elapsed_s": round(time.perf_counter() - t_start, 2),
                }
            ]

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
            if OUT_V10R_ADAPTER.exists():
                shutil.rmtree(OUT_V10R_ADAPTER, ignore_errors=True)
            OUT_V10R_ADAPTER.mkdir(parents=True, exist_ok=True)

            hyperparams = {
                "seed": seed,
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
            }

            core = model.base_model.model
            rng = random.Random(seed)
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
                        peak_vram_mib = max(peak_vram_mib, float(vram_mb))
                        print(
                            f"[Epoch {ep}/{epochs}] step={step_i}/{len(order)} "
                            f"avg_loss={running_nll/max(1, running_toks):.4f} "
                            f"elapsed={time.perf_counter()-ep_t0:.1f}s vram_peak_mib={vram_mb:.0f}",
                            flush=True,
                        )

                mean_train = running_nll / max(1, running_toks)
                val_loss = _evaluate_val_loss(model, val_enc, device)
                ep_s = time.perf_counter() - ep_t0
                print(
                    f"[Epoch {ep}/{epochs}] train_loss={mean_train:.4f} val_loss={val_loss:.4f} elapsed={ep_s:.1f}s",
                    flush=True,
                )
                training_history.append(
                    {
                        "epoch": ep,
                        "train_loss": round(mean_train, 6),
                        "val_loss": round(val_loss, 6),
                        "elapsed_s": round(ep_s, 2),
                    }
                )

                ep_dir = OUT_V10R_ADAPTER / f"epoch_{ep}"
                ep_dir.mkdir(parents=True, exist_ok=True)
                model.save_pretrained(str(ep_dir))
                _save_trainer_state(
                    ep_dir / "trainer_state.pt",
                    epoch=ep,
                    best_epoch=best_epoch if val_loss > best_val_loss else ep,
                    best_val_loss=min(best_val_loss, val_loss),
                    training_history=training_history,
                    optimizer=optimizer,
                    scheduler=scheduler,
                    hyperparameters=hyperparams,
                )
                if val_loss <= best_val_loss:
                    best_val_loss = val_loss
                    best_epoch = ep
                    if best_ckpt_dir.exists():
                        shutil.rmtree(best_ckpt_dir, ignore_errors=True)
                    shutil.copytree(ep_dir, best_ckpt_dir)

            _save_trainer_state(
                OUT_V10R_ADAPTER / "trainer_state.pt",
                epoch=epochs,
                best_epoch=best_epoch,
                best_val_loss=best_val_loss,
                training_history=training_history,
                optimizer=optimizer,
                scheduler=scheduler,
                hyperparameters=hyperparams,
            )

            del model, base_model, optimizer, scheduler
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            break
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower() and attempt_seq_len > 1152:
                print(f"[WARN] CUDA OOM at max_seq_len={attempt_seq_len}; retrying with 1152...", flush=True)
                attempt_seq_len = 1152
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                continue
            raise

    print(f"[Merge] best_epoch={best_epoch} best_val_loss={best_val_loss:.4f}", flush=True)
    if OUT_V10R_HF.exists():
        shutil.rmtree(OUT_V10R_HF, ignore_errors=True)
    OUT_V10R_HF.mkdir(parents=True, exist_ok=True)

    merge_base = AutoModelForCausalLM.from_pretrained(str(BASE_V9_HF), dtype=torch.float32, trust_remote_code=False)
    peft_loaded = PeftModel.from_pretrained(merge_base, str(best_ckpt_dir))
    merged = peft_loaded.merge_and_unload().to(torch.float16)
    merged.save_pretrained(str(OUT_V10R_HF), safe_serialization=True)
    tokenizer.save_pretrained(str(OUT_V10R_HF))
    src_jinja = BASE_V9_HF / "chat_template.jinja"
    dst_jinja = OUT_V10R_HF / "chat_template.jinja"
    if src_jinja.exists() and not dst_jinja.exists():
        shutil.copy2(src_jinja, dst_jinja)
    del merged, peft_loaded, merge_base
    gc.collect()

    OUT_V10R_F16_GGUF.parent.mkdir(parents=True, exist_ok=True)
    OUT_V10R_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_V10R_F16_GGUF.exists():
        OUT_V10R_F16_GGUF.unlink()
    if OUT_V10R_GGUF.exists():
        OUT_V10R_GGUF.unlink()

    convert_py = _find_tool_path("convert_hf_to_gguf.py")
    quantize_exe = _find_tool_path("llama-quantize.exe")
    print(f"[GGUF Convert] {redact_path(convert_py)}", flush=True)
    subprocess.run(
        [sys.executable, str(convert_py), str(OUT_V10R_HF), "--outfile", str(OUT_V10R_F16_GGUF), "--outtype", "f16"],
        check=True,
    )
    print(f"[GGUF Quantize Q4_K_M] {redact_path(quantize_exe)}", flush=True)
    subprocess.run(
        [str(quantize_exe), str(OUT_V10R_F16_GGUF), str(OUT_V10R_GGUF), "Q4_K_M"],
        check=True,
    )
    if OUT_V10R_F16_GGUF.exists():
        OUT_V10R_F16_GGUF.unlink()

    gguf_sha = _sha256_file(OUT_V10R_GGUF)
    gguf_bytes = OUT_V10R_GGUF.stat().st_size

    spec_payload = {
        "model_key": V10R_MODEL_KEY,
        "role": "experimental",
        "repo_id": "local/Qwen3-0.6B-AxoV10R-LoRA-Merged",
        "revision": "axo-v10r-experimental",
        "filename": V10R_FILENAME,
        "url": f"local://{V10R_MODEL_KEY}/{V10R_FILENAME}",
        "size_bytes": gguf_bytes,
        "sha256": gguf_sha,
        "license": "Apache-2.0",
        "family": "qwen3",
        "param_count_b": 0.6,
        "quantization": "Q4_K_M",
        "supports_thinking": True,
    }
    (OUT_V10R_MODEL_DIR / "model_spec.json").write_text(
        json.dumps(spec_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    trainer_state_sha = _sha256_file(OUT_V10R_ADAPTER / "trainer_state.pt")
    after_hashes = verify_preserved_assets(before_hashes)

    summary = {
        "schema_version": "axo-v10r-training-summary/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "initialized_from": redact_path(BASE_V9_HF),
        "dataset_dir": redact_path(V11_DIR),
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "hyperparameters": hyperparams,
        "training_history": training_history,
        "best_epoch": best_epoch,
        "best_val_loss": round(best_val_loss, 6),
        "peak_vram_mib": round(peak_vram_mib, 1),
        "total_train_export_s": round(time.perf_counter() - t_start, 2),
        "trainer_state_pt": {
            "path": redact_path(OUT_V10R_ADAPTER / "trainer_state.pt"),
            "sha256": trainer_state_sha,
            "size_bytes": (OUT_V10R_ADAPTER / "trainer_state.pt").stat().st_size,
        },
        "exported_model": {
            "model_key": V10R_MODEL_KEY,
            "gguf_path": redact_path(OUT_V10R_GGUF),
            "sha256": gguf_sha,
            "size_bytes": gguf_bytes,
            "size_mb": round(gguf_bytes / (1024 * 1024), 2),
            "model_spec_path": redact_path(OUT_V10R_MODEL_DIR / "model_spec.json"),
        },
        "preserved_assets_sha256": after_hashes,
    }
    TRAINING_SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[EXPORT DONE] sha256={gguf_sha} size_mb={summary['exported_model']['size_mb']} "
        f"vram_peak_mib={summary['peak_vram_mib']} total_s={summary['total_train_export_s']}",
        flush=True,
    )
    return summary


def eval_val_v11_with_llama_server() -> dict[str, Any]:
    """Evaluates AxoV9 vs AxoV10 vs AxoV10-R on val_v11.jsonl via llama-server."""
    os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p3"

    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))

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

    before_hashes = snapshot_preserved_assets()
    val_p = V11_DIR / "val_v11.jsonl"
    val_rows = [json.loads(l) for l in val_p.read_text(encoding="utf-8").splitlines() if l.strip()]

    LSR.ensure_local_slm_provisioned(allow_download=False)
    rt = LSR.LocalSlmRuntime()
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    arms = [
        ("AxoV9", LSR.V9_LOCAL_SLM_MODEL_KEY, "v9_dict"),
        ("AxoV10", LSR.V10_EXPERIMENTAL_MODEL_KEY, "compact_tuple_v10"),
        ("AxoV10-R", LSR.V10R_EXPERIMENTAL_MODEL_KEY, "compact_tuple_v10"),
    ]
    eval_results: dict[str, Any] = {}

    for arm_name, model_key, wf in arms:
        rt.warmup(model_key=model_key, ctx_size=2048, allow_download=False, run_dummy_inference=True)
        pos_total = 0
        pos_kernel_ok = 0
        pos_raw_sg_ok = 0
        neg_total = 0
        extractor_neg_refused = 0
        neg_refused = 0
        neg_wrong_served = 0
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

            norm_txt = normalize_for_slm_grounding(txt, normalizer_version="v4").canonical_text
            ctx = build_compact_clause_context(norm_txt)
            gold_tf = None
            if is_pos and gold_ir:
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
                    extractor_neg_refused += 1
                    neg_refused += 1
                else:
                    ho_n = run_hybrid_offline(
                        ext.norm_text,
                        ReplayExtractor({ext.norm_text: ext.canonical_payload}),
                        policy=pol,
                    )
                    rd_n = ho_n.response.get("route_d") or {}
                    if str(rd_n.get("status") or "") != "SERVED":
                        neg_refused += 1
                    else:
                        neg_wrong_served += 1
            if val_idx % 25 == 0 or val_idx == len(val_rows):
                print(
                    f"[{arm_name}] {val_idx}/{len(val_rows)} pos_kernel={pos_kernel_ok}/{pos_total} neg_ref={neg_refused}/{neg_total} (ext_ref={extractor_neg_refused}/{neg_total})",
                    flush=True,
                )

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
            "neg_total": neg_total,
            "extractor_neg_refused": extractor_neg_refused,
            "neg_refused": neg_refused,
            "neg_wrong_served": neg_wrong_served,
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
        print(f"[Val_V11 {arm_name}] {json.dumps(eval_results[arm_name], ensure_ascii=False)}", flush=True)

    rt.shutdown()
    LSR.shutdown_global_local_slm_runtimes()
    verify_preserved_assets(before_hashes)

    summary = (
        json.loads(TRAINING_SUMMARY_PATH.read_text(encoding="utf-8"))
        if TRAINING_SUMMARY_PATH.exists()
        else {"schema_version": "axo-v10r-training-summary/1"}
    )
    summary["val_v11_llama_server_eval"] = eval_results
    TRAINING_SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    v11_manifest = json.loads(V11_MANIFEST_PATH.read_text(encoding="utf-8")) if V11_MANIFEST_PATH.exists() else {}
    learning_report = {
        "schema_version": "model1-dataset-and-learning-report/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "owner_preserved_baseline": {
            "primary_model_key": "qwen3-0.6b-axo-v9-q4_k_m",
            "experimental_preserved_model_key": "qwen3-0.6b-axo-v10-q4_k_m",
            "phase3_experimental_candidate_key": V10R_MODEL_KEY,
        },
        "datasets_v11_manifest": v11_manifest,
        "axov10r_training_and_val_eval": summary,
    }
    LEARNING_REPORT_PATH.write_text(json.dumps(learning_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[Learning Report Written] {redact_path(LEARNING_REPORT_PATH)}", flush=True)
    return eval_results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-only", action="store_true")
    parser.add_argument("--eval-val-only", action="store_true")
    parser.add_argument("--epochs", type=int, default=2)
    args = parser.parse_args()

    if args.eval_val_only:
        eval_val_v11_with_llama_server()
        return 0

    train_and_export(epochs=args.epochs)
    if args.train_only:
        return 0

    backend_py = REPO_ROOT / "backend/.venv/Scripts/python.exe"
    if not backend_py.exists():
        for anc in REPO_ROOT.parents:
            cand_py = anc / "backend/.venv/Scripts/python.exe"
            if cand_py.exists():
                backend_py = cand_py
                break
        else:
            backend_py = Path(sys.executable)
    print(f"[Handoff] Running --eval-val-only via {redact_path(backend_py)}", flush=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{BACKEND_DIR}{os.pathsep}{SCRIPTS_DIR}"
    subprocess.run([str(backend_py), str(Path(__file__).resolve()), "--eval-val-only"], check=True, env=env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
