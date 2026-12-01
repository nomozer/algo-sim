# Development Baseline Handoff — AI Development (Session 1) & Geometry Expansion (Session 2)

- **Generated (UTC):** `2026-12-01T18:29:13Z`
- **`SESSION1_DEVELOPMENT_BASELINE_READY`:** **`PREPARED_PENDING_MAIN_INTEGRATION`** (target branch from published `main`: `feat/ai-development-optimization` on WT3)
- **`SESSION2_DEVELOPMENT_BASELINE_READY`:** **`PREPARED_PENDING_MAIN_INTEGRATION`** (target branch from published `main`: `feat/geometry-capability-expansion-next` on `.superpowers/worktrees/dynamic-construction-planner-model2`)
- **Frozen Candidate Baseline:** Candidate `166` (`309657d2582f461ac9bc338ef44738702dd2bb8f`, product `b7a7bfc227678b276673d9de746453327bf09967`, `CACHE_VERSION = 166`)
- **Ancestry Status:** Branches NOT created yet because `main` merge (`66` dirty items), `#01/#02` historical dispositions, and Vercel `hoclieu.tech` boundary remain open. Existing Session 2 WT (`e9edbd96949af6270c0b9c93b3bba7457c2ac1be`) remains clean and untouched.

## 1. Session 1 — AI Development & Optimization Scope

- **Branch (post-push):** `feat/ai-development-optimization` (reusing WT3 after preserving `integration/candidate-165-main`).
- **Four Balanced Pillars (empirical-evidence driven):** `Intelligence` · `Learning` · `Performance` · `Efficiency`.
- **Handed-Off Verified Baseline (`309657d25`):**
  - Model 1: `qwen3-0.6b-axo-v9-q4_k_m` (`73f1484b…`, `396,704,736 B`, `llama.cpp b12470`, Windows & Linux `4c/4g`).
  - Model 2: `Arm_C_Runtime_Adaptive_V5` (`axo-construction-policy-v5.json`, `bd190eae…`, `86`-dim `construction-policy-features/1`, `first_plan_only=True`, `stall_expansions=24`, `share_operator_results=True`) + deterministic `M0` fallback.
  - Current Profile B runtime numbers (`32/30/16`): Windows Parser+DC `481.78 ms` / Model 1+DC `7518.49 ms`; Linux `4c/4g --network none` Parser+DC `492.84 ms` / Model 1+DC `10055.1 ms`, `cgroup` `1356.93 MiB`, `16/16` cache hits.
- **AI Development Backlog (8 Tracked Priorities — Not Started in Release Task):**
  1. Semantic error attribution (fine-grained NLU/fact failure taxonomy without touching symbolic authority).
  2. Generalization evaluation (held-out / independent blind H-1 evaluation where `EXTERNAL_INDEPENDENT_VALIDATION` is currently `NOT_MEASURED`).
  3. Model 1 inference profiling (llama-server prompt/token timing breakdown).
  4. Linux Model 1 + DC tail latency (`10,055.1 ms` warm p95 vs `<= 5,000 ms` stretch goal).
  5. Model 2 search efficiency & multi-plan policy expansion while maintaining `100%` answer invariance vs `M0`.
  6. Corrective learning quality (`verified_corrective_lifecycle.py` curation & replay weighting).
  7. Runtime concurrency (multi-request throughput under shared local SLM & worker pool).
  8. CPU/RAM optimization (footprint below `1356.93 MiB` `cgroup` peak on `4c/4g`).

## 2. Session 2 — Geometry Capability Expansion Scope

- **Branch (post-push):** `feat/geometry-capability-expansion-next` from published `main` (reusing `.superpowers/worktrees/dynamic-construction-planner-model2`; historical `feat/geometry-capability-expansion` @ `e9edbd969` preserved).
- **Owned Modules & Capabilities:** Geometry Operators (`29` specs), Registry (`33`), Exact Kernel (`24`), Dynamic Construction Planner (`20` goals, `14` witness relations), Goal-directed construction, Auxiliary constructions, Construction step quality, Multi-goal planning, `Scene3D`.
- **Geometry Priority Backlog (10 Items):** Details & residual cases (`P75_34_proj_cuboid_foot`, `D144_DC` `orthogonal_projections` `0/8`, `P75_23_int_mid_sq`, `P75_47_mg_rtri`, `lfa_nf_04..09`, `ln_064`/`lfa_nf_10`, `ln_099`, multi-plan coverage, `evaluate_phase_f_model2_adoption.py` unset-env update, independent blind H-1) tracked in [`SESSION2_BASELINE_HANDOFF.md`](SESSION2_BASELINE_HANDOFF.md).

## 3. Shared Contracts & Authority Boundaries

| Shared Surface | Coordinating Rule |
|---|---|
| `Typed Facts` (`typed-fact-next/2`) & `Source Gate` (`registry.kiem_nguon`) | Session 1 proposes extraction upgrades; Session 2 maintains symbolic gate/schema invariants. Never weaken quote provenance. |
| `Operator Contract` (`29` `OPERATOR_SPECS`) & `Model 2 Feature Schema` (`construction-policy-features/1`, `86` dims) | Schema changes require coordinated version bump and parity update in policy featurizer & training pipeline. |
| `Verified Experience Representation`, `Evaluation Datasets` & `Corrective Learning Interfaces` | Shared read/write schema coordinated cleanly before concurrent edits. |
| **Non-Negotiable Role Separation** | **Session 1 never replaces symbolic mathematical authority (`Exact Kernel` / `Source Gate`). Session 2 never self-trains or mutates model weights (`AxoV9` / `V5`).** |
