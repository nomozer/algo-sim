# Session 2 Baseline & Geometry Handoff (Post-Staged Integration)

- **Generated (UTC):** `2026-12-01T14:35:37Z`
- **Status:** **`PREPARED_PENDING_MAIN_INTEGRATION`**
- **Integrated Pre-Merge Branch:** `integration/candidate-165-main` @ `b1fda9e30b4b722fa80774cf8b4b1922463cdcdb` (`product = d5aacc0d12cfc23824071b44a9c9fc65b7f42f85`)
- **Existing Session 2 Worktree (Untouched):** `.superpowers/worktrees/dynamic-construction-planner-model2` (`feat/geometry-capability-expansion` @ `e9edbd96949af6270c0b9c93b3bba7457c2ac1be`, `dirty=0`, `0` unintegrated commits relative to `integration/candidate-165-main`).
- **Rule:** Do NOT start Session 2 expansion on top of unmerged integration branches. After Owner authorizes Candidate 166 freeze, security approval, `main` merge, post-merge Full T3, and `git push origin main`, branch **`feat/geometry-capability-expansion-next`** from published `main`.

---

## Updated 7-Item Phase J Geometry Backlog

1. **`ln_064` & `lfa_nf_10` Genuine Bridge Provenance Mismatch:** Both serve on `route_d`, yet direct `bridge_verified_facts_to_construction_input` fails closed with `QUOTE_NOT_IN_SOURCE` when normalized quotes differ from raw input text (also note `ln_099` `BRIDGE_CONDITIONAL_CLAUSE` skip in Phase F3 rerun). Fix provenance span/quote alignment without weakening Source Gate.
2. **Orthogonal Projections (`ln_057..ln_063` in `D144_DC` + 1 additional case = 8 in rerun):** `route_d = SERVED`, dynamic construction hits `MISSING_PRECONDITION`; add/unlock orthogonal projection witness operators cleanly in `construction/`.
3. **Curved Geometry Dynamic Construction (`lfa_nf_04..09` — 6 cone/cylinder/sphere cases):** Served via `curved.py` + Adapter `/4`, outside polyhedral `DynamicConstructionPlanner`; extend verified dynamic construction support to curved solids.
4. **`Prospective-75` Residual 3 Cases:** `P75_23_int_mid_sq` (`UNVERIFIED_CONSTRUCTION`), `P75_34_proj_cuboid_foot` (`MISSING_PRECONDITION`), `P75_47_mg_rtri` (`SWITCH_TO_M0_ON_STALL` at 24 calls then `SEARCH_RESOURCE_LIMIT`). Treat as regression evidence, NOT blind holdout.
5. **Operator Composition Expansion:** Multi-step derived constructions & multi-goal decomposition within `construction-operator/1` (`29` ops -> version `operator_contract_hash()` carefully).
6. **Auxiliary Construction, Step Continuity & Scene3D Quality:** Preserve `validate_construction_continuity`, exact certificates, and learner-friendly naming across merged sharing/export views.
7. **Model 2 Verified Experience Collection (`construction-policy-features/1`, 86 dims):** Keep `AxoV9` (`73f1484b…`) and `Adaptive V5` (`bd190eae…`) intact until verified operator changes justify offline corrective retraining under `verified_corrective_lifecycle.py`.
