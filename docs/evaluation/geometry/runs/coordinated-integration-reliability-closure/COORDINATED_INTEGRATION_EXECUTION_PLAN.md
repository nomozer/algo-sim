# Coordinated Integration Execution Plan (MAIN + SS1 + SS2)

- **Campaign:** `coordinated-integration-reliability-closure` (CIRC, Session 2)
- **Governance State:** `OWNER_INTEGRATION_APPROVAL_PENDING`
- **Hard Boundary:** No merge into `main`, no push, no PR, no deploy, no edits to `MAIN`, `SS1`, `backend/app/main.py`, `backend/app/ai/**`, Shared `registry.py`/`TypedFactNext /2`, `frontend/**`, or `cache_identity.lock.json` happen inside CIRC.

---

## 1. Baseline & Cross-Session Ownership Matrix

From `BASELINE_AND_OWNERSHIP_RECEIPT.json` and `REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json` (relative to `MERGE_BASE = 2864d1fb58693e8dac55649ab5af25cd405be6ff`):

| Track / Repo State | Reference Commit | Changed Paths vs Base | Owner | Integration Notes |
|---|---|---|---|---|
| `MAIN` | `9d8dfa04ad608b0ad521978d36d22eaeb785be88` (+63 dirty paths) | 190 | MAIN / Product UI & Persistence | Active uncommitted UI/library session in `MAIN`; Owner must commit/stash/clean those 63 paths before opening the integration branch (`SS2 ∩ MAIN dirty = ∅`) |
| `SS1` (`dev_baseline` / `semantic_candidate` / `record`) | `cfd1b19bd` / `7b5e1d313` / `a4bacf65f` | 112 / 112 / 128 | Session 1 (Model 1 / NLU / `local_*`) | Owns `local_geometry_parser.py`, `local_curved_sphere_lowering.py`, `local_slm_*`, `adaptive_input_router.py`, `slm_verified_normalizer.py` |
| `SS2` (this worktree) | Base `7c92106e84c98a58e3b75e0b01f0630712ea2620` -> CIRC HEAD | 437 | Session 2 (M0 / Model 2 / Exact Kernel / Verifier) | Owns `backend/app/simulation/construction/**`, `geometry/curved.py`, `geometry/radical.py`, SS2 geometry tests & run artifacts |
| Direct Textual Overlaps | — | **2** (`docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`) | Shared Docs | **Zero source-code merge conflicts** between `MAIN`, `SS1`, and `SS2` |

### 1.1 Four Semantic Dependencies Without Textual Conflict

Even though Git auto-merges cleanly across source files, four silent semantic interfaces exist:
1. `backend/app/ai/adapter4_route.py` (`MAIN`) <-> `backend/app/simulation/construction/integration.py` (`SS2`): raw `answer`/`answers`/`bundle["plans"]` exposure (`STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md`).
2. `backend/app/main.py` (`CACHE_VERSION = "166"`) <-> SS2 planner/policy/domain identity (`CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`).
3. `SS2 bridge.py` <-> `SS1 TypedFactNext /2` lowering & `registry.py` Source Gate (`SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md`).
4. `frontend/src/simulations/domains/geometry/{construction-plan-bundle.ts, hybrid-preview-adapter.ts}` (`MAIN`) <-> `student-construction-bundle/1` schema (`STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md`).

---

## 2. Ten-Step Coordinated Execution Order (Post-Owner Approval)

### Phase I — Pre-Flight & Shared Core Readiness (Owner + Maintainer)
1. **Owner Sign-Off & MAIN Hygiene:** Confirm `OWNER_INTEGRATION_APPROVAL_PENDING` is approved; resolve/commit or quarantine MAIN's 63 dirty working-tree files on their originating branch. Tag the pre-integration `main` commit for clean rollback.
2. **Create Dedicated Integration Worktree:** Branch cleanly from updated `main` (e.g., `int/axo-v1-coordinated-cutover`); do not mutate Session 1 or Session 2 research archives.
3. **Merge Shared Core Contracts (`C1–C5` + `runtime_identity.py`):**
   - Apply `SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md` updates to `backend/app/simulation/geometry_functions/registry.py` (`_DIEU_KIEN_SAU` `"khi"` scoping for `FH_56`; `ask_volume` `V(...)` shorthand without colliding with `ask_volume_ratio`; C1–C4 schema support as authorized).
   - Unify `backend/app/runtime_identity.py` combining SS1's `resolve_ss1_dev_baseline_enabled()` and SS2's `dynamic_construction_surface` fingerprint.

### Phase II — Subsystem Merges (Zero-Conflict Order)
4. **Integrate SS1 Model 1 Package:** Merge `SS1` Model 1 semantic updates + `C3`/`C5` lowering updates (`local_curved_sphere_lowering.py` inline axial section lowering for `SYNC_H04`, `local_geometry_parser.py` `V(...)` & inline section lowering for `P6_INLINE_SECTION`).
5. **Integrate SS2 M0 + Model 2 Package:** Merge `feat/geometry-model2-development` (preserving Rel98 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, `EXPOSURE-SBRC-1` parallel-line domain remediation, `P7_D02`–`P7_D04` bridge/provenance fixes, and the opt-in deterministic policy call budget per `SS2_STABLE_CANDIDATE_MANIFEST.json`). Wait for `SS2_STABLE_CANDIDATE_MANIFEST.json` / Owner approval to decide whether product defaults promote or remain flag-gated.

### Phase III — Release-Blocker Cutover (HTTP Projection + Frontend + Cache `167`)
6. **Apply Server-Side Student HTTP Output Projection (`STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md`):**
   - Enforce `project_student_facing_construction_bundle(...)` in `integration.py` / `adapter4_route.py` for `/api/analyze`.
   - Remove `route_d.answers` and `route_d.answer_exact` from student HTTP payloads and strip `kq_*` answer overlays from student `scene3d.objects`.
   - Add idempotent read-path sanitization in `main.py`, `library/service.py` (`open_saved_simulation`), and `sharing/snapshot.py` so legacy stored `envelope_json` / `snapshot_json` cannot leak answers.
7. **Apply Minimal Frontend Bundle Contract Migration:**
   - Update `construction-plan-bundle.ts` (`answer_parity_verified` invariant instead of `prevPlan.answer !== nextPlan.answer`) and `hybrid-preview-adapter.ts` (`dungHybridView` structural validation without `route_d.answers`).
8. **Execute Candidate `167` Cache Bump & Relock (`CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`):**
   - Set `CACHE_VERSION = "167"` in `backend/app/main.py`.
   - Update/retire the 11 Candidate-166 freeze tests alongside explicit `test_cache_candidate_167_invalidation.py`.
   - Run `python backend/scripts/lock_cache_identity.py --relock` and `lock_cache_identity.py --verify`.

### Phase IV — Documentation & Integrated End-to-End Qualification
9. **Reconcile Shared Docs:** Manually merge `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`, `docs/CURRENT_STATE.md`, `docs/OPEN_ISSUES.md`, and `docs/MIGRATION_CHECKLIST.md` (`HYBRID_DEFAULT_CUTOVER_COMPLETE`, `INTEGRATED_SYSTEM_QUALIFIED` updated only after Phase IV Stage 10 passes).
10. **Run Integrated Qualification (`INTEGRATED_QUALIFICATION_PROTOCOL.json`):**
    - Cross-layer `C1–C5` + HTTP zero-answer-leak verification across cold/warm `/api/analyze`, `SimulationCache` hits, History/SavedLibrary/Sharing read paths, frontend Vitest/Playwright plan switching, Linux 4c/4g container HTTP latency, and independent `H-1` held-out validation (`INDEPENDENT_H1_VALIDATION` finally measured in the integrated track!).

---

## 3. Prerequisites Before Candidate `167` Can Begin

- [ ] Owner explicit approval resolving `OWNER_INTEGRATION_APPROVAL_PENDING`.
- [ ] MAIN 63 dirty paths cleanly committed/stashed by their originating session.
- [ ] Choice of integrated default engine/profile/timeout mode confirmed from `SS2_STABLE_CANDIDATE_MANIFEST.json`.
- [ ] All shared core `C3`/`C5` tests (`FH_56`, `SYNC_H04`, `P75_70`, `P6_INLINE_SECTION` + fail-closed negatives) passing on the integration branch.
- [ ] Zero prohibited HTTP keys or numeric/symbolic target answer tokens in `/api/analyze`, `/api/library/*`, `/api/sharing/*` integration tests.

---

## 4. Rollback Plan

- **Before Merging to `main`:** Integration happens strictly on an isolated integration branch; `main`, `SS1`, and `SS2` remain untouched.
- **After Cutover Commit on `main`:**
  1. Never rewrite history (`no force-push`, `no reset --hard`, `no amend` on shared commits). Create a forward `git revert` commit restoring the pre-cutover tag or advance `CACHE_VERSION = "168"` if schema rollback touches `SimulationCache` rows so stale `167` envelopes never deserialize into older code.
  2. Immediately restore `ALLOW_LIVE_AI=0` emergency halt or revert container tag if any student HTTP answer-leak check fails in staging smoke tests.
