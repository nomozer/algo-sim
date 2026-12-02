# AXO VPS Model Storage & Provisioning Guide

- **Run:** `local-first-cutover-completion`
- **Status:** Design & container-verified storage contract (**VPS not yet deployed**).

## 1. Storage & Source-of-Truth Separation

- **No GGUF in PostgreSQL:** Model binaries (`.gguf`) and learned policy JSONs live on persistent host filesystem storage, never in PostgreSQL tables and never inside ephemeral container layers or Docker images.
- **No secret in image:** `GEMINI_API_KEY`, database URLs, and auth secrets come exclusively from host runtime environment (`env_file` / Docker secrets).
- **Single Active Authority:**
  - **Model 1:** `LOCAL_SLM_MODEL` env (`v9-active` -> `qwen3-0.6b-axo-v9-q4_k_m`) or pinned `/opt/axo/storage/models/active_model.json`. New saved models never auto-activate.
  - **Model 2:** `AXO_MODEL2_ADVISOR_MODE` (default `off`; opt-in `trained_policy` requires explicit `AXO_MODEL2_POLICY_PATH` + `AXO_MODEL2_POLICY_SHA256`).

## 2. Recommended Host Directory Layout on Linux VPS

```text
/opt/axo/storage/
  models/
    qwen3-0.6b-axo-v9-q4_k_m/
      Qwen3-0.6B-AxoV9-Q4_K_M.gguf       # sha256: 73f1484b...
    qwen3-0.6b-axo-v7-q4_k_m/
      Qwen3-0.6B-AxoV7-Q4_K_M.gguf       # sha256: 36e784d1... (rollback)
    model2/
      axo-construction-policy-v3_s1.json # sha256: e3a7f42a... (opt-in only)
    active_model.json
  runtime/
    llama.cpp-b12470-ubuntu-x64/
      llama-server                       # sha256 verified from pinned tar.gz
  manifests/
    UNIFIED_MODEL_ARTIFACT_MANIFEST.json
```

> Training datasets (`train_v9.jsonl`), LoRA adapters, and F16 intermediate builds live in research archival storage and off-machine encrypted backup (**currently `EXTERNAL_BACKUP_NOT_CONFIGURED`**), NOT on the production VPS runtime mount.

## 3. Docker Compose Mount & Resource Contract

```yaml
services:
  backend:
    image: axo-backend:<candidate-tag>
    cpus: "4.0"
    mem_limit: "4g"
    environment:
      LOCAL_SLM_CACHE_DIR: /opt/axo/storage
      LOCAL_SLM_THREADS: "4"
      HYBRID_ROUTE_MODE: "live" # switch to local-first only after Phase L approval
      AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental"
      AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized"
      AXO_CONSTRUCTION_EXECUTION: "process"
      AXO_MODEL2_ADVISOR_MODE: "off"
    volumes:
      - /opt/axo/storage/models:/opt/axo/storage/models:ro
      - /opt/axo/storage/runtime:/opt/axo/storage/runtime:ro
      - /opt/axo/storage/manifests:/opt/axo/storage/manifests:ro
```

## 4. Checksum Verification, Rollback & Incident Recovery

- Startup / readiness verifies Model 1 GGUF SHA-256 via `provision_local_slm.py --status --verify --no-download --json` and Model 2 via `load_policy_artifact(..., expected_sha256=...)`.
- **Rollback:**
  - Model 1: set `LOCAL_SLM_MODEL=finetuned` (`qwen3-0.6b-axo-v7-q4_k_m`) or run `provision_local_slm.py --rollback`, or switch `HYBRID_ROUTE_MODE=live`.
  - Dynamic Construction: set `AXO_DYNAMIC_CONSTRUCTION_MODE=off` (or `AXO_MODEL2_ADVISOR_MODE=off` for Model 2).
- **Important Caveat:** Docker clean provisioning acceptance verifies container storage persistence, checksum enforcement, and runtime startup on a 4 vCPU / 4 GiB Linux container; it is **not** a substitute for live VPS deployment acceptance.
