# Coordinated Integration Handoff (Session 2 -> Integration Owner)

**Session 2 Branch:** `feat/geometry-capability-expansion`  
**Code Commit 1 (Frozen Research Subject):** `b1ccecd70110267b97b54c3dd386a2977572286b` (`tree=c5d0292474d021f8407d02bda92cae4e8da59947`)  
**Historical Predecessors Preserved:** `115c057c`, `7f83e52ae`, `eb020ee9d`  
**Model 2 Research Bundle Archive:** `session2_model2_experience_learning_bundle.zip` (`sha256=c98958e16c924caa75b152139e8d22874623b1aa49f7add07b3caed9c6da90b5`) in `D:\Documents\projects\algo-sim\.superpowers\archives\session2-model2-experience-learning\`

---

## 1. Ready-to-Merge Session 2 Assets & Safety Status

- **Ownership Clean:** Zero new file overlap with `WT3` (`7051fab20`) or `main` (`18f2b9b41`) since `115c057c`. All 3 historical overlap files (`integration.py`, `test_dynamic_construction_runtime.py`, `docs/CODE_INDEX.md`) and `axo-construction-policy-v3_s1.json` (`sha256=e3a7f42ae956595a...`) remain byte-identical to baseline.
- **Production Default Safe:** `ALLOW_LIVE_AI=0` offline verified, `advisor_mode=off` (`M0 optimized-s2` remains deterministic default).

---

## 2. Explicit Shared-Contract Integration Checklist (Phase Q)

### 2.1 Five Negative Contract Mismatches (Shared Parity Surface)
1. **`S3-06`**, **`DEV-25`**, **`DEV-26`**, **`EV-33`**, **`AUD-D08`**: Preserve Dynamic safe refusals (`DEGENERATE_CONSTRUCTION`, `CONTRADICTORY_CONSTRAINTS`, `MISSING_PRECONDITION`) without mutating Hybrid answer authority or prohibiting valid zero-distance incidence (`distance = 0` when point already lies on target plane/line). Reconcile semantic goal contracts explicitly at merge time.

### 2.2 Ten Dynamic-Only Solved Cases (Parity Proposal Needed)
- **`S4-06`**, **`S4-07`**, **`DEV-23`**, **`EV-31`**, **`EV-32`**, **`AUD-S01`**, **`AUD-C02`**, **`AUD-C03`**, **`AUD-C04`**, **`AUD-C06`**: All 10 solve cleanly via `DynamicConstructionPlanner` with `L4` verification and independent oracle parity; prepare post-integration Source Gate / Hybrid parity proposals without bypassing Hybrid authority.

### 2.3 Three Upstream Local Parser Boundaries
- **`AUD-S05`**, **`EXP-B4_given_H`**, **`EXP-C2-SH-midpoint-AB`**: Local Parser still rejects/partially parses these Vietnamese formulations (preserving `AUD-S05` `REQUEST_NOT_ANSWERED`), whereas downstream isolated planner tests prove the symbolic planner solves them once parsed (`test_session2_quality_closure.py`).

### 2.4 Latent Planner Bug Discovered During Structured Dataset Mining
- **`backend/app/simulation/construction/planner.py:1866` (`_goal_invalid_precondition`):** `if area_val <= 0:` raises `TypeError: '<=' not supported between instances of 'Radical' and 'int'` when `polygon_area` evaluates an equilateral/radical triangle under Gram metric (`48` `IMPLEMENTATION_ERROR` records logged cleanly in `EXPERIENCE_DATASET_MANIFEST.json`). Left untouched to keep frozen `b1ccecd70` intact; trivial post-integration fix (`MS.exact_is_positive(area_val)` or exact sign check).

### 2.5 Cache Lock & 69->86 Policy Artifact Migration Strategy
- **`backend/cache_identity.lock.json`:** Session 1 ownership prevented re-locking here (`inv_20` fails intentionally at `dynamic_construction_surface`). Re-lock after coordinated merge.
- **`axo-construction-policy-v3_s1.json` (69-dim) vs Session 2 86-dim Schema:** Keep `v3_s1` untouched; `load_policy_artifact` cleanly fails closed with `INCOMPATIBLE_FEATURE_SCHEMA` (`21 passed / 3 failed` expected on `test_dynamic_analyze_hook.py`). Do NOT pad/truncate 69-dim vectors. After coordinated merge, keep `advisor_mode = off` by default and optionally run shadow A/B evaluation using archived `linear_r1.json` / `linear_r3_corr.json` (with L3 `warmup_m0_expansions=2`).
- **Full T3 Requirement:** `FULL_T3_STATUS = NOT_RUN_PENDING_COORDINATED_INTEGRATION`. Execute Full T3 end-to-end only after Session 1 + Session 2 coordinated integration & cache re-lock.
