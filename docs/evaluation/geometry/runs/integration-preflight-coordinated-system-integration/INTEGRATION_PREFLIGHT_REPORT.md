# Integration Pre-flight Report — Axo Coordinated System Integration

- **Run ID:** `integration-preflight-coordinated-system-integration`
- **Generated At (UTC):** `2026-12-06T01:21:48.426101+00:00`
- **Stage Executed:** `STAGE_I_READ_ONLY_PREFLIGHT` (`stage_ii_authorized = false`)
- **Stop State:** **`INTEGRATION_PREFLIGHT_REVIEW`** (`OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING`)

---

## 1. Repository Source Identities & Workspace Hygiene (A1 / §3)

| Session / Worktree | Branch | Actual `HEAD` | Working Tree | Latest Readiness / Blocker |
|---|---|---|---|---|
| `WT-MAIN` | `main` | `9d8dfa04ad608b0ad521978d36d22eaeb785be88` | **Dirty (`67` paths)** (`28` M, `39` ??) | `INTEGRATED_PRODUCT_OWNER_POLICY_GATES_PENDING` (`P24 — NOT EXECUTED`, `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`) |
| `WT-03` (SS1) | `feat/model1-development-optimization` | `c1151b4d70a81411ca4c7af2d6bf0502d0f1c43f` (**+1 WIP** vs Phase 8 `0f4b4eeeb`) | **Dirty (`1` paths)** + Phase 9 active PIDs | Phase 8 `0f4b4eeeb` `OWNER_REVIEW` (`PARTIAL`, `BLOCKED`, `owner_accepted_candidate=false`); `c1151b4d7` is unqualified WIP (**do NOT auto-integrate**) |
| `WT-01` (SS2) | `feat/geometry-model2-development` | `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` | Clean (`0` dirty before preflight run dir) | CIRC `SHA256SUMS` `85/85`, H2 archive PASS; Gate G `mp1` closed, `mp3` CI `1.3771` / Win CPU `33.94%` open |

### Stale Registry Alert (`G01`)
- `storage-manifest.json` (`registry_revision = 7`, `2026-12-05T16:54+07:00`) lags behind live HEADs on all three active worktrees (`WT-MAIN`: `8ce1866a` -> `9d8dfa04a`; `WT-01`: `7c92106e` -> `fc9a4bf66`; `WT-03`: `a4bacf65` -> live `c1151b4d7` / Phase 8 `0f4b4eeeb`). All reports use verified live Git HEADs.

### Verification Checksums Re-verified Read-Only
- **SS2 CIRC:** `SHA256SUMS.txt` verified **`85/85`** (0 missing/mismatched); H2 clean-room archive `all_checks_passed=True` (`91` entries at `fc9a4bf66211437ebc23011ffb1b673ae6703a6b`).
- **SS1 Phase 8 (`0f4b4eeeb`):** `artifacts_sha256` verified **`18/18`** on LF-normalized Git bytes; `AxoV10-R` GGUF `3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844` (`378.33 MiB`) and shipped `v9` GGUF `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` (`378.33 MiB`) verified present via `<active_model_store>`.

---

## 2. SS2 Candidate Identity & Policy Timeout Reconciliation (A2 & A3)

- **Engine Discrepancy Closed (Append-Only):** `CIRC` mixed `optimized-s2-deep-prereq-certified` (in `CIRC_CANDIDATE_LOCK.json`, confirmatory runtime, student fixtures, adversarial eval, `SS2_STABLE_CANDIDATE_MANIFEST.json`) and `optimized-s2-deep-prereq-certified-stage-b-progress` (in SBRC lock, `circ_common.SELECTED_ENGINE`, Cycle 1/2/3a/4). Diff verified directly in `policy.py`: the Stage-B engine adds `stage_b_progress_window = 128` (`por_enabled = false`, `reuse_verified_proof_fragments = false`). Stage A (`mp=1`) is identical, so CIRC's `mp=1` closure holds for both.
- **Proposed Opt-In Integration Candidate (NOT Product Default):** `optimized-s2-deep-prereq-certified-stage-b-progress` + `unified_rel98_consolidated` (Rel98 Linear 98D `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`) + CIRC CoW + `EXPOSURE-SBRC-1` line-relation fix + `bridge.py`/`answer_equivalence.py` fixes.
- **Policy Timeout Selection (A3):** Recommend `timeout_mode = "work_units"` (`max_call_work_units = 4096`) for the opt-in integrated profile while retaining ``wall_clock` (`50 ms`)` on shipped `v5_shipped`. Under `work_units`, 6 passes (2,520 case runs incl. 4-way load) produced `0` policy timeouts (max observed dev-185 work = `246` units, ~16x headroom; Stage A `4.8338` vs matched M0 `9.0354`), whereas `wall_clock` saw 1 GC-induced timeout (`58.87 ms`). Requires wiring profile config key in Stage II (`effective_trained_policy_config()`).

---

## 3. SS1 Model 1 Acceptance & Phase 8 Summary (A4)

- **Owner Acceptance:** `owner_accepted_candidate = false` (STILL PENDING). Phase 8 (`0f4b4eeeb`) qualified `P6-C` (`cfd1b19bd`) as development baseline and submitted `P8-S` (`170251f706`) + `AxoV10-R` (`qwen3-0.6b-axo-v10r-q4_k_m`) for `OWNER_REVIEW`.
- **Important Caveats:** `AxoV10-R` is flagged `RECONSTRUCTED_UNVERIFIED_IDENTITY` in `storage-manifest.json`; `raw_SLM` scored `0/5` on nested unnamed Phase 7 probes (`P7_D01..D05`) without parser reconciliation; `L6`, `Full T3`, and `Independent H-1` remain `NOT_MEASURED`; `WT-03` has advanced `+1` unqualified Phase 9 commit (`c1151b4d7` — `Add an opt-in compact geometry reference wire`) plus active Phase 9 processes (do NOT auto-integrate WIP commits).

---

## 4. 3-Way Merge, Conflict & Semantic Dependency Audit (A5)

- **Common Merge-Base (`MAIN` / `SS1` / `SS2`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff`.
- **Pairwise Dry-Run (`git merge-tree --write-tree`):**
  - `MAIN + SS1`: **CONFLICT (`rc=1`)** on `docs/EVIDENCE_INDEX.md` (clean auto-merge on `docs/CODE_INDEX.md`).
  - `MAIN + SS2`: Clean tree merge (`rc=0`, 0 committed overlaps).
  - `SS1 + SS2`: Clean tree merge (`rc=0`, 0 committed overlaps).
- **Uncommitted Dirty Collisions (CRITICAL):** `WT-MAIN` has dirty edits in `backend/app/ai/local_slm_runtime.py` (+4L active SLM store lookup) that collide with SS1 committed `local_slm_runtime.py`, plus dirty `docs/CODE_INDEX.md` & `docs/EVIDENCE_INDEX.md` colliding with SS1. `WT-MAIN` also has uncommitted edits in `model2_advisor.py` and `SimulationWorkspace.tsx` + frontend UI/library runs (`63` total dirty paths).
- **Semantic Divergences Requiring Coordinated Stage II:**
  - `backend/cache_identity.lock.json` & `backend/app/runtime_identity.py` diverged on SS1 (`semantic_environment_hash = e45133b5...` vs MAIN/SS2 `e47b13a2...`).
  - Shared core (`registry.py`, `typed_fact_next.py`, `typed_fact_next_bridge.py`, `adapter4_route.py`, `construction-plan-bundle.ts`, `hybrid-preview-adapter.ts`) is identical across all 3 heads and needs Stage II implementation of C3/C5, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` projection, and `CACHE_VERSION 166 -> 167`.

---

## 5. Disk, Environment & Integration Topology (A6 & A7)

- **Disk Capacity:** Drive `D:` has **`17.35 GiB`** free (policy floor `10 GiB`); Drive `C:` has **`39.46 GiB`** free.
- **Checkout Size Optimization:** Full `WT-01` checkout is `4584.89 MiB` (`4504.61 MiB` in `docs/evaluation/geometry`), whereas sparse-checkout excluding heavy historical eval trees is only **`80.28 MiB`**.
- **Peak Stage II Additional Usage (Sparse):** `~835.0 MiB` -> projected `D:` free **`~16.54 GiB >= 10 GiB`** (reusing `.venv`, `node_modules`, `<active_model_store>`, and Docker images).
- **Live Concurrent Processes Observed (Do Not Disturb):** 10 active Python/worker process(es) detected on host (including SS1 Phase 9 `model1-semantic-representation` and/or MAIN pytest runs); ports `3000/8000/5432` idle; Docker daemon stopped.
- **Proposed Topology (A7):** Sparse worktree `<repo_root>/.superpowers/worktrees/axo-v1-coordinated-cutover` on **`integration/axo-v1-coordinated-cutover`** (retaining `WT-MAIN`, `WT-01`, `WT-03` untouched).

---

## 6. Gate A — Pre-flight Readiness Check (Honest Blockers)

| Gate A Check | Status | Actual State |
|---|---|---|
| `ss1_candidate_owner_accepted` | **BLOCKER / OPEN** | owner_accepted_candidate=False (Phase 8 0f4b4eeeb in OWNER_REVIEW; WT-03 at +1 unqualified Phase 9 commit c1151b4d7) |
| `ss2_candidate_identity_reconciled` | **PASS** | Append-only receipt created reconciling Stage-B W128 vs certified non-Stage-B engines + work_units |
| `ss2_standalone_runtime_status` | **BLOCKER / OPEN** | mp=1 closed; mp=3 CI_upper=1.3771 > 1.05 & Win CPU 33.94% > 15% |
| `main_worktree_hygiene_clean` | **BLOCKER / OPEN** | WT-MAIN has 67 dirty paths including local_slm_runtime.py and docs indexes |
| `integration_ownership_defined` | **PASS** | MAIN / Shared-Core / SS1 / SS2 ownership & sparse-checkout topology specified |
| `disk_capacity_sufficient` | **PASS** | D: 17.35 GiB free -> ~16.54 GiB projected with sparse checkout (>= 10 GiB) |
| `stage_ii_owner_authorization_granted` | **BLOCKER / OPEN** | OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING |

---

## 7. Truthful Boundary Flags

- `INTEGRATED_SYSTEM_QUALIFIED = false` · `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED = false`
- `INDEPENDENT_H1_VALIDATION = "NOT_MEASURED"` · `EXTERNAL_PEDAGOGICAL_VALIDATION = "NOT_MEASURED"` · `PRODUCTION_DEPLOYMENT_VERIFIED = "NO"`
- **Deliverables:** [`APPROVED_SOURCE_IDENTITIES.json`](APPROVED_SOURCE_IDENTITIES.json) · [`SS2_CANDIDATE_IDENTITY_RECONCILIATION.json`](SS2_CANDIDATE_IDENTITY_RECONCILIATION.json) · [`REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json`](REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json) · [`DISK_AND_ENVIRONMENT_READINESS.json`](DISK_AND_ENVIRONMENT_READINESS.json) · [`INTEGRATION_SCOPE_AND_APPROVAL_REQUEST.md`](INTEGRATION_SCOPE_AND_APPROVAL_REQUEST.md) · [`run.json`](run.json)
