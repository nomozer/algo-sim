# RUNTIME_RELIABILITY_REPORT — Linux Readiness, GGUF Provisioning, Deadlines, Concurrency & Cache Fingerprint

**Run ID:** `model1-text-capability-performance`  
**Date:** 2026-11-22  
**Owner Scope:** Session 1 (`local_slm_runtime.py`, `local_slm_extractor.py`, `adaptive_input_router.py`, `hybrid_offline.py`).  
**Deployment Guardrails Honored:** Production default remains `HYBRID_ROUTE_MODE = live` (`ALLOW_LIVE_AI = 0` in all offline tests); zero production deployment; zero shared-contract edits.

---

## 1. Cross-Platform Linux `llama.cpp` Runtime Pin & Extraction Safety

Previously (`ISSUE-OPS-LOCAL-SLM-LINUX-RUNTIME-AND-GGUF-PROVISIONING`), `local_slm_runtime.py` pinned only Windows (`llama-b12470-bin-win-cpu-x64.zip` / `llama-server.exe`) and had no `.tar.gz` extraction or Linux RSS telemetry.

Session 1 implemented complete cross-platform runtime resolution (`resolve_llama_cpp_runtime_spec(platform_name)`):

| Platform Key | Release Tag | Official Asset | Size (Bytes) | SHA-256 | Server Binary | Archive Format |
|---|---|---|---|---|---|---|
| `win-cpu-x64` | `b12470` | `llama-b12470-bin-win-cpu-x64.zip` | `25,272,394` | `fc83371644b501647c253ca1e42277795eca7ed15851a218b20294275b45d67f` | `llama-server.exe` | `zip` |
| `ubuntu-x64` | `b12470` | `llama-b12470-bin-ubuntu-x64.tar.gz` | `23,536,192` | `84a3de67737ca598ebda239d475d21518e794db9dcf327f418b18487bd8b0261` | `llama-server` | `tar.gz` |

**Hardening Details:**
- **Traversal- & Symlink-Safe `.tar.gz` Extraction (`_safe_extract_tar_gz`):** Rejects absolute paths, `..` traversal members, and symlinks/hardlinks escaping the staging directory; restores POSIX executable bits (`chmod +x`) on `llama-server`.
- **Linux `/proc/<pid>/status` Telemetry (`_parse_proc_status_memory`):** Parses `VmRSS`, `VmHWM`, and `RssAnon`/`VmData` into the same standard MiB telemetry structure used by Win32 `GetProcessMemoryInfo`.
- **Container Binary Override (`LOCAL_SLM_SERVER_BIN`):** Supports pre-baked container images (e.g., `python:3.12-slim`) with explicit executable verification; fails closed with `MODEL_RUNTIME_UNAVAILABLE` if missing or non-executable.
- **Latent Bug Fixed:** Fixed an undefined `log_path` variable in `_ensure_server_running_locked`'s startup-crash error path (previously silently masked by `except Exception: pass`), and isolated server log paths by worker PID (`llama-server-<model_key>-<pid>.log`) to prevent multi-worker file-lock collisions.
- **Important Caveat:** Physical Linux container execution was **NOT** run on this Windows development host (`PHYSICAL_LINUX_EXECUTION = NOT_MEASURED`); Linux `.tar.gz` extraction, traversal rejection, `/proc/<pid>/status` parsing, and spec resolution are unit-tested deterministically on this host.

---

## 2. GGUF Provisioning, Backup & Strict Checksum Integrity

Pinned active model: `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736` bytes, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`).

- **`LOCAL_SLM_MODEL_PATH` (Pre-mounted Volume Override):** Strictly validates exact `size_bytes` and `sha256` via `_verify_model_file` before use; corrupted or mismatched files ALWAYS fail closed with `503 MODEL_CHECKSUM_MISMATCH` (zero checksum bypass).
- **`LOCAL_SLM_MODEL_BACKUP_DIR` (Local/NAS Backup Restore):** Supports `os.pathsep`-delimited backup directories. Verifies backup integrity BEFORE atomic temp copy (`<name>.<pid>.<tid>.bak.part`) -> re-verify -> `os.replace`, ensuring multi-worker idempotency.
- **`LOCAL_SLM_MODEL_MIRROR_URLS` (Private Object Storage / Mirror Fallback):** Supports comma/semicolon-separated internal mirror URLs when `allow_download=True`, strictly verifying every download against the pinned `size_bytes` + `sha256`.
- **Remaining Operational Action:** Hosting the `AxoV9` GGUF artifact on an internal bucket/mirror and setting `LOCAL_SLM_MODEL_BACKUP_DIR` or `LOCAL_SLM_MODEL_MIRROR_URLS` remains an Owner deployment step (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).

---

## 3. End-to-End Request Deadline, Queue Backpressure & Multi-Worker Concurrency

Previously (`ISSUE-OPS-LOCAL-ROUTE-CAPACITY-AND-DEADLINE`), `chat_completion_json` blocked indefinitely on `with self._infer_semaphore:` before applying the per-request socket timeout, and `route_text_input_local_slm` had no end-to-end request deadline budget.

Session 1 hardened queue, concurrency, and timeout handling across all 3 layers:
1. **Deadline-Aware Semaphore Acquisition (`LocalSlmRuntime.chat_completion_json`):** Checks remaining `deadline_monotonic` before enqueuing, bounds `self._infer_semaphore.acquire(timeout=min(eff_timeout, rem))`, and clamps the HTTP loopback timeout to remaining budget. Exhaustion fails closed immediately with HTTP **`504 LOCAL_SLM_TIMEOUT`** (never stalls indefinitely; `queue_depth` is always decremented in `finally`).
2. **End-to-End Route Deadline (`route_text_input_local_slm` & `LOCAL_ROUTE_DEADLINE_S`):** Computes `deadline_at = t0 + resolve_default_local_route_deadline_s(timeout_seconds)` (`30.0s` default, env-overridable) and propagates remaining budget through deterministic parsing, `run_local_slm_extraction` (including `_V9_INFLIGHT_EVENTS.wait`), `chat_completion_json`, and `run_hybrid_offline`.
3. **Configurable Concurrency & Batch Controls:** Added env resolvers `LOCAL_SLM_THREADS` (default `6`), `LOCAL_SLM_BATCH_SIZE` (`512`), `LOCAL_SLM_UBATCH_SIZE` (`512`), `LOCAL_SLM_PARALLEL_SLOTS` (`1`), `LOCAL_SLM_MAX_QUEUE` (`4`), `LOCAL_SLM_REQUEST_TIMEOUT_S` (`45.0`), `LOCAL_SLM_STARTUP_TIMEOUT_S` (`45.0`), and `LOCAL_ROUTE_DEADLINE_S` (`30.0`). When `parallel_slots > 1`, requests use isolated per-request `HTTPConnection` objects instead of sharing the single-slot keep-alive socket.
4. **Multi-Worker Atomic Temp Files:** All temp files (`active_model.json`, downloads, extraction staging, backup copies, logs) incorporate `os.getpid()` + `threading.get_ident()`, eliminating cross-worker race/lock collisions.
5. **Health & Readiness Diagnostics:** Added `LocalSlmRuntime.health_check()` (non-spawning `/health` probe), expanded `LocalSlmRuntime.status()` with `platform_key`, `queue_depth`, `max_queue`, `parallel_slots`, `batch_size`, `ubatch_size`, and `model1_semantic_fingerprint`, and surfaced `runtimePlatform` + `model1SemanticFingerprint` on `local_slm_ready_status` and `hybrid_route_identity`.

---

## 4. Performance Before vs After & CPU Thread Sweep (Dev Host Only)

Measured sequentially with zero concurrent Session 2 load on Intel Core i5-11400H (`6C/12T`, Windows, `ALLOW_LIVE_AI = 0`, `Qwen3-0.6B-AxoV9-Q4_K_M`):

| Metric | Baseline (`08b40cc3c`) | Session 1 After | Delta |
|---|---|---|---|
| Cold Start SLM Total (`ms`) | `7,099.73` (`load 764.33`) | `6,872.34` (`load 768.25`) | `-3.2%` |
| Deterministic Uncached E2E `p50 / p95` (`ms`, `n=18`) | `34.52 / 46.70` | `35.22 / 52.70` | Neutral (`~35 ms`) |
| Deterministic Parser-Cached E2E `p50 / p95` (`ms`, `n=18`) | `22.98 / 31.05` | `22.79 / 24.09` | `-22.4%` p95 |
| Warm Uncached SLM `p50 / p95` (`ms`, `n=8`, `6T`) | `3,038.14 / 4,197.21` (`38.45 tok/s`) | `2,803.38 / 3,695.84` (`41.28 tok/s`) | **`-7.7%` p50 / `-11.9%` p95** |
| Warm Cached SLM `p50 / p95` (`ms`, `n=10`) | `1.12 / 1.53` | `1.63 / 1.80` | Sub-2 ms |
| Concurrent 4 SLM Probe Wall / Throughput | `12,193.81 ms` (`19.68 req/min`) | `10,651.55 ms` (`22.53 req/min`) | **`+14.5%` throughput** |
| Combined Peak RSS (`Python + llama-server`) | `964.55 MiB` | `965.66 MiB` | Flat (`< 1 GiB`) |
| Holdout-7 Positive Requests Escalated to SLM | `15` (`3` served, `4,377 / 8,075 ms`) | `3` (`2` served, `3,205 / 3,421 ms`; `55` det/v3 `22.88 / 33.08 ms`) | **`-80%` SLM load (`~140x` faster on 12 recovered cases)** |

**CPU Thread Sweep (`AxoV9`, warm uncached, 4 prompts each):**
- `threads = 4`: `median = 2,995.81 ms` (`37.89 tok/s`)
- `threads = 6`: `median = 2,867.73 ms` (`41.08 tok/s`) — safe default matching 6 physical cores
- `threads = 8`: `median = 2,582.02 ms` (`43.48 tok/s`) — fastest (`-10.0%` vs `6T`), opt-in via `LOCAL_SLM_THREADS=8`

**Rust Rewrite Verdict:** **`RUST_NOT_JUSTIFIED`**. `llama.cpp` C++ inference accounts for **~98.8%** of warm SLM latency (`2,769 ms` out of `2,803 ms`), while Python parsing/grounding takes `< 15 ms` total. No Rust/PyO3 build complexity was added.

---

## 5. Cache Semantic Fingerprint Protection

- **Implemented inside Session 1:** `compute_model1_semantic_fingerprint()` computes a CRLF-normalized, checkout-path-independent SHA-256 digest (`f4b41f69dd324176eca42ed15c065316f08ac436c80af347dfb88b8561fe5bd9`) across the 5 Model 1 semantic modules (`local_geometry_parser.py`, `slm_verified_normalizer.py`, `local_slm_extractor.py`, `compositional_clause_analysis.py`, `adaptive_input_router.py`).
- **Bound automatically into ALL Model 1 local caches** (`build_local_slm_cache_identity`, `build_local_first_cache_identity`, `prepare_local_first_hybrid`, `prepare_local_slm_hybrid`, `prepare_local_slm_v9_hybrid`), guaranteeing zero stale cache replay across semantic edits even when coarse version strings (`local-geometry-parser/3`, `CACHE_VERSION = 158`) are unchanged.
- **Shared lock coordination:** Binding `compute_model1_semantic_fingerprint()` into shared `backend/app/runtime_identity.py` + `backend/cache_identity.lock.json` + `CACHE_VERSION` bump is documented in `SHARED_CONTRACT_CHANGE_PROPOSAL.md` Proposal 1 for coordinated Session 1 + Session 2 integration.
