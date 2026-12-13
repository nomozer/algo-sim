# SESSION 2 INTEGRATION HANDOFF — `learnable-multi-step-construction-intelligence`

**Target Branch:** `feat/geometry-model2-development` (**NOT** merged, **NOT** pushed per governance)  
**Worktree (`SS2_WT`):** `D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development`  
**Prior Historical Handoff Commit (Preserved):** `b5b0829dba46b96840d18732992933ca501533df` (ancestor `2864d1fb58693e8dac55649ab5af25cd405be6ff` / C166 `c97313f491018e0be294cf0e20cdc3f8523066a0`)  
**Code/Artifact/Test Commit (Commit 1):** `c20bd9d4c3adfad2c5286505e80c8f0733ef9aec`  
**Stop Gate:** `SESSION2_MULTI_STEP_INTELLIGENCE_ACCEPTANCE_AND_INTEGRATION_REVIEW`

---

## 1. Code, Model Artifact, Script & Test Ownership (SS2 Only)

### 1.1 Product Code Modified (`backend/app/simulation/construction/` — 6 files)
- `backend/app/simulation/construction/policy.py` — `construction-policy-features/3` (`141` full -> `83` compact dims via `V3_G5_NAMES` long-horizon prerequisite & Gram right-angle/incidence features), fused sparse V3 scoring, per-search `PolicyGuide` caches (`_state_topo_cache`, `_goal_target_cache` without mutating shared `ConstructionPolicy`), `multistep_adaptive_gate=True` (`immediate_1step_goal_solved` & `m0_clear_winner` skipping), and `ExperienceLog.use_v3_features: bool = False`.
- `backend/app/simulation/construction/planner.py` — wired `post_filter_mode` for both `adaptive_post_filter` and `multistep_adaptive_gate`, keeping mathematical authority & `L0–L4` deterministic.
- `backend/app/simulation/construction/objects.py`, `operators.py`, `presentation_adapter.py` — H2 `CurvedSectionWitness` symbolic chord witnesses (`chord_midpoint`, `apex_or_top_foot`, `chord_dir`, `half_chord_sq`) serialized into `exact_radical_witness` (`algebraic_field: "Q(sqrt(...))"`) on `render="non_visual"` without float injection (`operator_contract_hash_v2 = "be5d09cbf387319c"` unchanged).
- `backend/app/simulation/construction/bridge.py` — pure-stdlib `_verify_bridge_canonical_alignment` hardening against canonical source mismatches under both `provenance_meta=None` and `safety_verified=True` (`0` `"app.ai."` or `"app.main"` imports).

### 1.2 Research Candidate Policy Artifact (Opt-In Only, Auto-Activated = False)
- **Path:** `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json`
- **Model ID:** `axo-construction-policy-ms@1-candidate`
- **Feature Schema:** `construction-policy-features/3` (`83` compact active features `< 130` limit)
- **Bytes / SHA-256:** `9,862` bytes · `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294`
- **Recommended Opt-In `PolicyGuide` Kwargs (`Adaptive_MS_V1`):**
  `beta=0.75`, `first_plan_only=True`, `stall_expansions=36`, `fast_linear_scoring=True`, `skip_single_candidate=True`, `multistep_adaptive_gate=True`, `min_candidates=2`, `m0_ambiguity_margin=0.25`.
- **Manifest Integrity Note:** `manifests/preregistered_acceptance_gates.json` (locked before eval) carries a truncated/preliminary 62-char typo in `selected_candidate_checkpoint.sha256` (`e0c2a816fc2bcbbb89fc...`); the file is left unmodified post-eval by discipline, and the authoritative verified 64-char SHA-256 of the deployed test artifact is `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294` (recorded identically in `VERIFIED_LEARNING_AND_CORRECTION_RESULTS.json` and `MODEL2_ADOPTION_DECISION.json`).

### 1.3 Campaign Reproduction Scripts & New Tests
- `backend/scripts/audit_historical_v6_evidence.py`
- `backend/scripts/reproduce_v5_v6_latency.py`
- `backend/scripts/build_multistep_hard_dataset.py`
- `backend/scripts/train_and_ablate_multistep_policy.py`
- `backend/scripts/run_model2_multistep_eval.py`
- `backend/scripts/run_multistep_automated_validation.py`
- `backend/scripts/export_multistep_scientific_traces.py`
- `backend/tests/geometry/test_model2_multistep_intelligence.py`
- `backend/tests/geometry/test_source_provenance_adversarial.py`

### 1.4 Untouched / Preserved Assets (Verified)
- **`D:\Documents\projects\algo-sim` (`MAIN`):** `HEAD = 2864d1fb58693e8dac55649ab5af25cd405be6ff` (`0` SS2 touches; pre-existing local tree preserved).
- **`model1-development-optimization` (`SS1`):** Untouched by SS2 (`backend/app/ai/*`, `AxoV9.gguf`, `local_geometry_parser.py`, `slm_verified_normalizer.py`, `registry.py` = `0` SS2 edits).
- **`axo-construction-policy-v5.json` (Shipped Default):** `35,804` bytes · `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb` (untouched).
- **`axo-construction-policy-v6-candidate.json` (Prior Opt-In Candidate):** `10,466` bytes · `28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0` (untouched).
- **`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`:** `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` (untouched).
- **`EVALUATION_CANDIDATE.json` & `cache_identity.lock.json`:** Untouched (`--verify-historical PASS`, `161` historical files; `lock_cache_identity.py --verify` `CACHE_VERSION 166` pass).
- **`frontend/**` & Prior Run Directories/Archives:** `0` bytes touched.

---

## 2. Adoption Decision & Runtime Guidance

- **Decision (`MODEL2_ADOPTION_DECISION.json`):** **`KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT`** (`auto_activated = false`).
- **Verdict Tags (`phase_m5_verdict_tags`):**
  `["CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED", "V6_REMAINS_OPT_IN", "REPRESENTATION_GAIN_VERIFIED", "SELECTIVE_ADOPTION_CANDIDATE"]`
- **Rationale:**
  1. `Adaptive_MS_V1` passed all M1 hard correctness gates (`wrong_served_total = 0`, `neg_false_accepts = 0`, `2,308 / 2,308` L0–L4 verified), eliminated `Adaptive_V6`'s `p95` latency regression vs `Adaptive_V5` (`-1.236%` on `ms_final_eval`, `-9.514%` on `S2_48`, `-0.401%` on `Prospective_75`, `-0.031%` on `Bridged_D144_DC_and_LFA12`), cut policy calls `87.7%` vs `V5` (`36` vs `292` on `ms_final_eval`), and solved `+1` extra multi-goal case over `M0` (`ms_final_eval_MG_F14_regular_hex_prism_001`).
  2. However, `Adaptive_MS_V1` did not meet the preregistered `-10%` closed-loop search-expansion reduction target on `ms_hard_diagnostic` (`+3.401%` `fp_exp` vs `V5`), and showed `+3.322%` `fp_exp` / `+5.346%` `p95` vs `V5` on unseen `ms_structural_holdout` (while improving over `V6` by `76` expansions: `597` vs `673`). Therefore `Arm_C_Runtime_Adaptive_V5` stays active default, while `Adaptive_MS_V1` is proposed strictly as a **selective opt-in candidate** pending idle-host confirmation and Owner approval.

---

## 3. Shared Contract & Cross-Session Coordination Requests

1. **`backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/33`, `64` entries — Unchanged by SS2):**
   - Complete specs in `GEOMETRY_MATURATION_AND_QUALITY_REPORT.md §3` for optional Route-D schema registration of: `op.sphere_plane_intersection`, `op.sphere_plane_tangency`, `op.curved_solid_plane_section`, and `op.inscribed_sphere_polyhedron`.
2. **`CACHE_VERSION` & `EVALUATION_CANDIDATE.json` Synchronization (At Merge Checkpoint Only):**
   - `lock_cache_identity.py --verify` passes (`CACHE_VERSION 166`) and `freeze_evaluation_candidate.py --verify-historical` passes (`161` C166 files). Upon integrating SS2 onto `main`, adding `axo-construction-policy-ms-v1-candidate.json` (`161 -> 163` files with V6+MS_V1 in `backend/app`) and Scene3D H2 `exact_radical_witness` enhancements requires coordinated Owner review of `CACHE_VERSION` / `EVALUATION_CANDIDATE.json` freeze bump (`test_cat14` in `test_axo_construction_v2_integrity_and_integration.py` detects this pre-integration delta by design).
3. **Session 1 (`backend/app/ai/*`) Parser & Curved-Scalar Boundaries (Unchanged Ownership):**
   - Remaining parser boundaries: `AUD-S05` (`LOCAL_PARSE_PARTIAL / REQUEST_NOT_ANSWERED`), `ln_099` (`BRIDGE_CONDITIONAL_CLAUSE`), `EXP-B4_given_H`, `EXP-C2-SH-midpoint-AB`, natural Vietnamese H1/H2 templates, and direct scalar curved-formula handling for `lfa_nf_04..09` (`LOCAL_PARSE_UNSUPPORTED`, intentionally not forced into synthetic 3D multi-step constructions).
4. **Frontend UI Handoff Note (Unchanged Ownership):**
   - Zero `frontend/**` modifications in this campaign; historical `1366x768` desktop header `"Bài toán mới"` `26x26 px` tap-target size note (`ui_header_tap_target_32px.patch`) remains routed to the UI owner for independent disposition.
5. **Rollback Path:**
   - Because `axo-construction-policy-ms-v1-candidate.json` is not auto-activated and `axo-construction-policy-v5.json` is byte-identical, disabling any opt-in usage is instantaneous via configuration (`PolicyGuide` disabled / default `V5`); branch-level rollback before merge requires no history rewrite (`b5b0829db` preserved intact).

---

## 4. Authoritative Verification Commands (`SS2_WT`, Offline)

```powershell
Set-Location "D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development"
$env:ALLOW_LIVE_AI="0"; $env:ALGOSIM_DISABLE_DOTENV="1"; $env:PYTHONDONTWRITEBYTECODE="1"
$PY = "D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe"

# 1. Historical audit & V5/V6 latency reproduction
& $PY backend/scripts/audit_historical_v6_evidence.py
& $PY backend/scripts/reproduce_v5_v6_latency.py

# 2. Hard decision counterfactual dataset, V3 83d training & ablations (ms_dev only)
& $PY backend/scripts/build_multistep_hard_dataset.py
& $PY backend/scripts/train_and_ablate_multistep_policy.py

# 3. 5-round matched policy evaluation & isolated RSS/CPU measurement
& $PY backend/scripts/run_model2_multistep_eval.py --rounds 5

# 4. Full automated geometry validation, 22-mutant sandbox & Session 2 pytest suites
& $PY backend/scripts/run_multistep_automated_validation.py

# 5. Scientific multi-step execution traces
& $PY backend/scripts/export_multistep_scientific_traces.py

# 6. Publication safety & Docs IA gates
& $PY backend/scripts/check_publication_safety.py --range b5b0829dba46b96840d18732992933ca501533df..HEAD
& $PY backend/scripts/check_publication_safety.py --head
& $PY -m pytest backend/tests/geometry/test_docs_information_architecture.py -q
```
