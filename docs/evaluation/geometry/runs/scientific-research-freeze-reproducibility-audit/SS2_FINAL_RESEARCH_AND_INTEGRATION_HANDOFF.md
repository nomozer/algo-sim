# SS2 Final Research Freeze & Coordinated Integration Handoff (`SRFRA`)

## J1. Recoverable Baselines vs. Preferred Research Candidate
| Role | Commit SHA | Tree State / Purpose | Integration Status |
|---|---|---|---|
| Original Audited Integration Handoff | `864cbe26d239cb1a28383db89bc6359f90284b04` (`864cbe26`) | Preserves baseline `v5_shipped` / pre-CSISV integration reference (also ancestors `7c92106e`, `fc9a4bf6`) | **Recoverable via Git** (NOT active default) |
| CPSEQ Exact Product Source Subject | `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54` (`28b0d933`) | Last commit altering `backend/app/simulation/**` (`backend/app` tree `38432de48f5cc07d807b57775e4b65928a67c39e`) | **Preferred SS2 Research Candidate `B7b_CPSEQ_Rel98`** |
| CPSEQ Final Documentation Commit | `4be8c6ce27c31cb1b8d8611b63bbc19702e2c00f` (`4be8c6ce`) | Identical `backend/app` tree to `28b0d933` + CPSEQ evidence/tests | Ancestor of SRFRA freeze commit |

## J2. Exact Effective Configuration & Crucial Plumbing Discovery
```text
AXO_CONSTRUCTION_SEARCH_ENGINE = "optimized-s2-cpseq-stage-b-progress"
AXO_MODEL2_POLICY_PROFILE      = "unified_rel98_consolidated"
Rel98 Artifact SHA-256         = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
Planner Defaults Preserved     = max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0
```
> [!IMPORTANT]
> **Verified Config Plumbing Finding (`J2`):** Setting ONLY `AXO_MODEL2_POLICY_PROFILE="unified_rel98_consolidated"` does **NOT** automatically match the research harness's deterministic work-unit cap! In `backend/app/simulation/construction/policy.py`, both `MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]` and `policy_guide_from_env()` leave `timeout_mode = "wall_clock"`, whereas all CPSEQ/SRFRA research evaluations explicitly override `timeout_mode = "work_units"` and `max_call_work_units = 4096`. Any future Coordinated System Integration wiring `B7b_CPSEQ_Rel98` must explicitly choose and test either `timeout_mode="work_units"` (for cross-host determinism) or `timeout_mode="wall_clock"` under target container telemetry.
- **Untouched Production Defaults Verified (`test_srfra_scientific_freeze_and_config.py`):** `DEFAULT_SEARCH_ENGINE = "optimized"` · `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` · `CACHE_VERSION = 166` · `operator_contract_hash_v2() = "be5d09cbf387319c"`. 

## J3. Unresolved Blockers Requiring Coordinated Integration / Owner Authorization
1. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (SS1/Backend/API Boundary):** Standalone SS2 `student-construction-bundle/1` prevents leakage at projection layer, but integrated FastAPI `POST /api/analyze` formatting and SS1/adapter integration require coordinated joint testing.
2. **`LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`:** Docker daemon unavailable on Windows development host (`docker_daemon_available = False`); `4-vCPU / 4-GiB` Linux qualification remains mandatory before Candidate 167 promotion.
3. **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE` on Windows:** Host background CPU varied `6.0%–83.0%` and `hard59` `mp=3` `B7b/B5b` `p95 CI95 = [0.7852, 1.2241]` exceeded `1.10`.
4. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`:** Sealed integrated `H-1` corpus and `Model 1` (`backend/app/ai/**`) remain untouched by SS2.
5. **`max_depth=8` Multi-Goal Operational Limit:** 3-goal hosted-sphere chains needing >=9 sequential construction steps hit resource caps unless budget/depth policy is explicitly revisited at system integration time.

## J4. Governance & Authority Boundaries
- `OWNER_INTEGRATION_APPROVAL_PENDING`: No promotion of `DEFAULT_SEARCH_ENGINE`, no Candidate 167 creation, no `CACHE_VERSION` bump, no merge to `main`, and no changes to `WT-MAIN` or `WT-03` were performed.

## J5. Archive & Verification Recovery Commands
```powershell
# Verify in-repo deliverables, SHA-256 sums, path cleanliness, and recompute raw statistics:
python docs/evaluation/geometry/runs/scientific-research-freeze-reproducibility-audit/tools/reproduce_srfra.py --verify --recompute-stats --json
# Recover exact evaluated product source code via Git:
git checkout 28b0d933a92c3d0a899826cdff7d6ab0ae5faf54 -- backend/app
# Inspect freeze tests:
pytest -c backend/pytest.ini -q backend/tests/geometry/test_srfra_scientific_freeze_and_config.py backend/tests/geometry/test_cpseq_acceptance_gates.py
```
