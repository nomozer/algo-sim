# Model 1 Phase 10 — Semantic Learning and Generalization

## Baseline & Governance

- **Branch:** `feat/model1-development-optimization`
- **Phase 9 Code Commit:** `c1151b4d70a81411ca4c7af2d6bf0502d0f1c43f` | **Phase 9 Evidence Commit:** `72c65fb06`
- **Incumbent Baseline:** `P8-S` (`170251f706`), rollback `P6-C` (`cfd1b19bd`), default model `AxoV10-R` (`compact_tuple_v10`), `active_model.json` untouched, `0` external AI calls.
- **SS2 Pinned Read-Only Snapshot:** `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (do not modify SS2 worktree or active SS2 experiments).
- **Phase 9 62-Case Holdout Reclassification:** Reclassified as **`EXPOSED_DIAGNOSTIC_DEVELOPMENT`** for Phase 10 Workstream A analysis. A brand-new stratified internal holdout is built and locked before Phase 10 training.

## Workstreams

1. **Workstream A (`diagnose_phase9.py`):** 18-category first-failing-layer attribution (`val_v11`, exposed Phase 9 diagnostic 62, Phase 7 dev 5) + 15-factor training/quantization/grammar diagnosis (`merged_hf` float32 vs Q4_K_M no-GBNF vs Q4_K_M + GBNF).
2. **Workstream B (`local_clause_refs_wire.py` + `train_phase10.py` ablation):** Design `compact_clause_refs_v2` (`r2`) eliminating verbatim quote-copying via clause IDs `[0]..`, packed vertex chains, derived `length_unit`, implicit `construct_object`, deterministic sub-span provenance for described points (up to depth 2), Vietnamese `/no_think` clause prompt matching `AxoV10-R`, and 100% strictly typed GBNF (no `object-4`). Validate causal gain via Same-83 ablation vs `r1`.
3. **Workstream C (`build_phase10_dataset.py`):** Construct & verify multi-capability synthetic Vietnamese geometry corpus (9 solid types, nested/described points, curved & axial sections, construction-only, multi-goal, 6+ natural phrasing styles, hard negatives), dedup/leakage check, lock new `phase10-internal-holdout.lock.json` and `phase10-acceptance-criteria.json` before training.
4. **Workstream D (`train_phase10.py`):** Learning curve (Same-83 vs Half vs Full) + Curriculum (Stages 1–7 → cosine full mix), selecting checkpoints by free-running validation route correctness (`0` wrong-served) rather than diluted teacher-forcing `val_loss`, with disk capacity guard (`D: >= 10 GiB`).
5. **Workstreams E, F, G, H (`evaluate_phase10.py`, `evaluate_phase10_hybrid.py`, `replay_phase10_ss2.py`, Linux 4c/4g):** Isolated Model 1 vs Full Hybrid Pipeline attribution, IP3-41 legacy retention & pytest regressions, read-only SS2 `fc9a4bf662` replay (gold + self-generated + hybrid + 6 `MISSING_GOAL` handoffs), Linux 4 vCPU / 4 GiB `--network none` qualification, pre-registered candidate selection, and Owner Review handoff.
