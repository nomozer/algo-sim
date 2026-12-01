# Shared Contract Change Proposals (Deferred Outside Session 2)

**Run:** `geometry-construction-soundness-maturation`  
**Audit Status:** Read-only proposal; **zero locked files modified**.

## 1. Locked Surfaces Preserved Unchanged

All 16 locked files (`local_geometry_parser.py`, `registry.py`, `adapter4_route.py`, `engine.py`, `main.py`, `cache_identity.lock.json`, `axo-construction-policy-v3_s1.json`, `AGENTS.md`, canonical `docs/*`, etc.) and all 35 files under `docs/evaluation/geometry/runs/geometry-capability-expansion/` remain bit-for-bit identical to baseline commit `f03436667` (`SESSION_ISOLATION_AUDIT.json`: `59/59` SHA-256 matches, `0` mismatches).

## 2. Proposed Changes for Owner-Led Post-Freeze Integration

1. **Registry /33 Admission Review (9 Deferred Operators):**
   The following 9 operators currently carry `unification_decision = "DEFER_PROPOSE_REGISTRY_ADDITION"` inside `backend/app/simulation/construction/operators.py`:
   - `op.construct_dihedral_linear_angle`
   - `op.common_perpendicular_skew_lines`
   - `op.circumscribed_sphere_polyhedron`
   - `op.triangle_circumcenter`
   - `op.triangle_orthocenter`
   - `op.triangle_incenter`
   - `op.triangle_centroid`
   - `op.midpoint_segment`
   - `op.plane_through_line_parallel_line`
   *Proposal:* After Session 1 freezes Candidate 162, review whether any subset should be promoted to `Registry /33` vs retained purely as L0–L4 verified dynamic construction operators paired with `adapter4_route` via `answer_equivalence.py` (`exact-answer-equivalence/4`).

2. **Model 2 Policy Artifact Retraining (`axo-construction-policy-v3_s2`):**
   - Locked `axo-construction-policy-v3_s1.json` stays safely rejected with `INCOMPATIBLE_FEATURE_SCHEMA` under `FEATURE_DIM = 86` (`29` operators, `20` goal kinds, `14` witness relations) and falls back cleanly to `DeterministicStrategyAdvisor` (M0).
   - *Proposal:* Use `ExperienceLog.export_research_trajectories(...)` (`1,331` verified 14-field records already verified on the 96-case suite) during post-merge retraining to mint a compatible `v3_s2` artifact without changing feature schema again.

3. **Default Product Search Engine & Cache Identity Bump (`CACHE_VERSION` & `cache_identity.lock.json`):**
   - `SEARCH_ENGINES["optimized-s2"]` delivers a `12.94x` wall-clock speedup over `legacy` (`479.67 ms` vs `6205.07 ms`) and cuts expansions by `48.6%` (`234` vs `455`) with **zero lost valid plans**.
   - *Proposal:* During owner-led integration into `main`, promote `DEFAULT_SEARCH_ENGINE = "optimized-s2"` if accepted, update the 3 legacy `test_dynamic_analyze_hook.py` pins for `v3_s2`, and bump `CACHE_VERSION` + `backend/cache_identity.lock.json` cleanly in a single coordinated merge commit.

4. **Dynamic-Only Scene3D Serving Envelope Alignment (`adapter4_route.py` / Hybrid /4 Parity):**
   - Dynamic-only verified problems (`S4-06`, `S4-07`, `DEV-23`, `EV-31`, `EV-32`) remain intentionally blocked on the default `/api/analyze` Hybrid /4 product route until Hybrid /4 adds equivalent metric circumsphere goals. Meanwhile, `analyze_text_with_dynamic_construction` now includes a complete `semantic-program/1` `config` envelope cleanly consumable by the React frontend.
   - Notably, on `S3-06`, `DEV-25`, `DEV-26`, and `EV-33` (intersecting or coincident `distance_planes` negatives), Dynamic Construction Planner now catches the invalid precondition cleanly (`INVALID_PRECONDITION`, `expanded_states = 0`) even when Hybrid /4 served a raw numeric distance.
