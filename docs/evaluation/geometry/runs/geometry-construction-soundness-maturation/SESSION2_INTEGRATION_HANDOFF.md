# Session 2 Integration Handoff (`geometry-construction-soundness-maturation`)

- **Branch:** `feat/geometry-capability-expansion`
- **Worktree:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\dynamic-construction-planner-model2`
- **Isolation Status:** Complete (`59/59` locked files unchanged vs `f03436667`; `0` ports bound; WT3 / `main` / `localhost:3000` untouched).
- **Full T3 Status:** `FULL_T3_STATUS = FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION`

## Integration Checklist for Owner (Post-Candidate 162 Freeze)

1. Verify Session 1 (`feat/axo-coordinated-hybrid-integration`, WT3) has frozen Candidate 162 and Final Full T3.
2. Merge or cherry-pick `feat/geometry-capability-expansion` (containing `backend/app/simulation/construction/{answer_equivalence.py,bridge.py,graph.py,integration.py,operators.py,planner.py,policy.py,state.py}`, `backend/tests/geometry/test_session2_soundness_and_maturation.py`, `frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx`, and the `docs/evaluation/geometry/runs/geometry-construction-soundness-maturation/` evidence run).
3. Review [`SHARED_CONTRACT_CHANGE_PROPOSALS.md`](SHARED_CONTRACT_CHANGE_PROPOSALS.md):
   - Decide whether to promote `"optimized-s2"` to `DEFAULT_SEARCH_ENGINE`.
   - Retrain Model 2 (`axo-construction-policy-v3_s2`) against `FEATURE_DIM = 86` using the 14-field `ExperienceLog.export_research_trajectories(...)` format (`EXPERIENCE_TRACE_INTEGRITY_REPORT.json`), then update `test_dynamic_analyze_hook.py` artifact pins.
   - Re-lock `CACHE_VERSION` and `backend/cache_identity.lock.json`.
4. Run full integrated T3 + live product acceptance on the unified branch.
