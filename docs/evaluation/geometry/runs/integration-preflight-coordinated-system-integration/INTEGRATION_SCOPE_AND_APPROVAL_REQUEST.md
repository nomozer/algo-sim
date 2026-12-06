# Coordinated System Integration Scope & Owner Approval Request

- **Gate Status:** **`OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING`** (`Stop 1: INTEGRATION_PREFLIGHT_REVIEW`)
- **Generated At (UTC):** `2026-12-06T01:21:48.426101+00:00`
- **Action Rule:** Stage II (`Phase B`–`Phase J`) MUST NOT execute until the Owner explicitly approves the scope items below.

---

## 1. Prerequisites Requiring Owner / Originating-Session Action Before Stage II

1. **Resolve Dirty `WT-MAIN` Working Tree (`67` uncommitted paths at HEAD `9d8dfa04ad60`):**
   - Request the MAIN product session to checkpoint/commit (or explicitly classify) its 24 modified tracked files (notably `local_slm_runtime.py`, `model2_advisor.py`, `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`, `frontend/` library/sharing/scene3d) and 39 untracked files.
   - Do NOT auto-stash or discard MAIN work in this session.
2. **Confirm Approved SS1 Checkpoint & Model 1 Weights (`WT-03` live WIP `c1151b4d70a8`, +1 commit ahead of qualified Phase 8 `0f4b4eeeb18a`):**
   - Owner must state explicitly whether Stage II integrates:
     - **(Option 1 - Latest Phase 8 `OWNER_REVIEW`):** Qualified Phase 8 commit `0f4b4eeeb18a` (semantic candidate `170251f706c3` / `P8-S`, excluding unqualified WIP `c1151b4d70a8`) with `qwen3-0.6b-axo-v10r-q4_k_m` (noting `RECONSTRUCTED_UNVERIFIED_IDENTITY` recovery tag), OR
     - **(Option 2 - Shipped Baseline Hold):** Development baseline `P6-C` (`cfd1b19bd41d`) / shipped `v9` GGUF `73f1484b08b97ed2` (`EXACT_RECOVERY`), OR
     - **(Option 3 - Wait):** Wait for Phase 9 (`model1-semantic-representation` / `c1151b4d70a8`) qualification & Owner review.
3. **Acknowledge SS2 Reconciled Integration Candidate (Baseline Commit `fc9a4bf66211` on `WT-01`):**
   - Candidate: `optimized-s2-deep-prereq-certified-stage-b-progress` (`stage_b_progress_window = 128`, `por_enabled = false`, `reuse_verified_proof_fragments = false`) + `unified_rel98_consolidated` (`Rel98` `efc30dde0009fd61...`) + `{'timeout_mode': 'work_units', 'max_call_work_units': 4096, 'optional_hard_wall_backstop_alternative': 'wall_and_work_units', 'requires_profile_plumbing_in_stage_ii': True}` + CIRC CoW + line-relation fix + `bridge.py`/`answer_equivalence.py` fixes.
   - Product defaults (`DEFAULT_SEARCH_ENGINE="optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"`, shipped Model 1 pointer) remain unchanged on initial integration branch merge; new candidate runs opt-in until Candidate 167 qualification passes.

---

## 2. Exact Permissions Requested for Stage II

| Permission ID | Requested Authorization | Proposed Target |
|---|---|---|
| **P-TOPO** | Create 1 sparse-checkout integration worktree & branch (keeping `WT-MAIN`, `WT-01`, `WT-03` untouched) | Branch `integration/axo-v1-coordinated-cutover` at `<repo_root>/.superpowers/worktrees/axo-v1-coordinated-cutover` (`~835 MiB` est. peak on `D:`, `16.54 GiB` free remaining) |
| **P-MERGE** | Merge MAIN base (`9d8dfa04a` or checkpointed clean MAIN) + approved SS1 commit + SS2 (`fc9a4bf66`), resolving `docs/EVIDENCE_INDEX.md` conflict & shared index entries cleanly | Integration worktree only (NEVER touch `main` branch or push) |
| **P-SHARED-C3C5** | Edit Shared Core (`registry.py`, `typed_fact_next.py`, `typed_fact_next_bridge.py`, `runtime_identity.py`) to close **C3 (`SYNC_H04`)** & **C5 (`FH_56`, `V(W.EFG)`, `P6_INLINE_SECTION`)** | Keep C1 (unnamed curved), C2 (standalone frustum), C4 (general tangency) deferred/fail-closed unless Owner explicitly expands scope |
| **P-HTTP-SAFE** | Close `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` across `integration.py`, `adapter4_route.py`, `main.py`, `library/service.py`, `sharing/snapshot.py`, and minimal frontend contracts (`construction-plan-bundle.ts`, `hybrid-preview-adapter.ts`, `SimulationWorkspace.tsx`) | Zero answer fields/tokens in student HTTP/cache/history/library/share outputs; no UI redesign |
| **P-CACHE-167** | Bump isolated integration `CACHE_VERSION = "166" -> "167"` & relock `cache_identity.lock.json` in integration worktree only | Candidate 166 historical freeze preserved; DB migration tested only in isolated SQLite/PG16 test instances (`P24` live container untouched) |
| **P-QUAL** | Execute integrated Full T3 backend/frontend/browser regression, Linux 4c/4g & clean Windows (`<= 15%` host CPU) runtime qualification, and sealed H-1 ONLY if separately authorized & unexposed | `ALLOW_LIVE_AI=0` (0 external LLM calls); no merge/push/deploy upon completion |

---

## 3. Rollback & Deferred Items Summary

- **Rollback Strategy:** Instant config rollback inside integration profile to `DEFAULT_SEARCH_ENGINE="optimized"` + `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"`; source rollback to pre-integration tagged HEAD (`9d8dfa04a` MAIN / `P6-C cfd1b19bd` SS1 / `fc9a4bf66` SS2); cache namespace rollback via `CACHE_VERSION` (`166` rows stay isolated from `167`, legacy envelopes read-sanitized so rollback never re-exposes raw answers on student endpoints).
- **Deferred Until Subsequent Release / Authorization:** General C1 unnamed solids, C2 standalone frustums, C4 composite tangency, `P24` live container DB migration, physical device hardware checks (`HW-01..HW-04`), external pedagogical study (`EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`), and sealed `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`.
