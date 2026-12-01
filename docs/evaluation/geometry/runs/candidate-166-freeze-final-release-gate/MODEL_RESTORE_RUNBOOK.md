# Model Archive & Minimal Reproducible Restore Runbook

- **Generated (UTC):** `2026-12-01T17:05:31Z`
- **Frozen Candidate 166 Commit:** `309657d2582f461ac9bc338ef44738702dd2bb8f` (`CACHE_VERSION = 166`)
- **External Backup Status:** **`EXTERNAL_BACKUP_NOT_CONFIGURED`** (`EXTERNAL_BACKUP_VERIFIED = NO`)
- **Originals Modified:** `false`

## 1. Size Summary (Zero Double-Counting)

| Package / Category | Files | Size (Bytes) | Human Size | Backup Decision |
|---|---:|---:|---:|---|
| Runtime Package (AxoV9 Q4_K_M + V5 + llama.cpp b12470 archives + active pointer) | 5 | 445,549,375 | 424.91 MiB | **INCLUDED** |
| Rollback Package (AxoV7 Q4_K_M + Qwen3-0.6B base Q4_K_M; M0 is code-native) | 2 | 793,410,208 | 756.65 MiB | **INCLUDED** |
| Research & Retraining Package (`base_hf/Qwen3-0.6B`, datasets, best LoRAs, Model 2 V1-V5, conservative `merged_hf/*-fp16`) | 561 | 4,886,830,144 | 4.551 GiB | **INCLUDED** |
| **Unique Minimal Off-Host Archive Total (External)** | **566** | **6,125,747,351** | **5.705 GiB** | Replaces `12.718 GiB` full copy (`-55.1%`) |
| Excluded: Regenerable (`training/.venv`, `needle3-venv`, extracted `runtime/`, intermediate `gguf_build/*-F16.gguf`) | 24508 | 7,413,036,247 | 6.904 GiB | **EXCLUDED** (reproducible with recorded locks/tools) |
| Excluded: Verified Exact SHA-256 Duplicates (`v7-lora/epoch_2==best`, `v9-lora/epoch_3==best`, etc.) | 35 | 112,830,299 | 107.6 MiB | **EXCLUDED** |
| Excluded: Ephemeral Caches (`logs/`, `needle3/.cache/`) | 359 | 4,213,925 | 4.02 MiB | **EXCLUDED** |

> **Honest Note (Phase E5):** `base_hf/Qwen3-0.6B` is `PRESENT`; `v9_trainer_state.pt` is `MISSING` (exact optimizer state resume is NOT possible without re-initializing AdamW). `merged_hf/*-fp16` merges are retained conservatively because bit-exact re-export was not re-executed during release freeze closure.

## 2. Offline Runtime Restore Procedure

```powershell
# 1. Copy archived models/, archives/, and active_model.json into $env:LOCALAPPDATA\axo-slm\
# 2. Extract Windows llama.cpp runtime & verify AxoV9 SHA-256 (73f1484b...) without network:
& ".\backend\.venv\Scripts\python.exe" backend/scripts/provision_local_slm.py --model v9 --no-download --smoke-test --json

# 3. Verify Model 2 V5 shipped policy (bd190eae...) & inventory:
& ".\backend\.venv\Scripts\python.exe" backend/scripts/manage_model_artifacts.py --out-dir <TEMP_DIR> --verify-backup-restore
```

## 3. Rollback Procedure

- **Model 1 (`AxoV9 -> AxoV7`):**
  `python backend/scripts/provision_local_slm.py --rollback --json` (or `--activate v7` -> SHA-256 `36e784d1...`)
- **Model 2 (`Adaptive V5 -> M0`):**
  Set `AXO_MODEL2_ADVISOR_MODE=off` (zero external model binary required; runtime also auto-falls back to M0 on `stall_expansions=24` or checksum mismatch).
- **Legacy `v3_s1`:** Kept strictly as research evidence (`INCOMPATIBLE_FEATURE_SCHEMA: construction-policy-features/1`).

## 4. Linux Container Provisioning (4 vCPU / 4 GiB / `--network none`)

```powershell
docker build -t axo-backend-c166:base backend
docker build -f backend/Dockerfile.model1 --build-arg BASE_IMAGE=axo-backend-c166:base --build-context "llama=${env:LOCALAPPDATA}\axo-slm\archives" -t axo-backend-c166:model1 backend
docker run --rm --cpus=4 --memory=4g --network none -v "${env:LOCALAPPDATA}\axo-slm\models\qwen3-0.6b-axo-v9-q4_k_m:/models:ro" axo-backend-c166:model1 ...
```
