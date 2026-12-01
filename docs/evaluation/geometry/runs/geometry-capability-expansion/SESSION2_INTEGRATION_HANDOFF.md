# Session 2 Integration Handoff — Shared Surfaces & Cache Governance

- **Branch:** `feat/geometry-capability-expansion` (branched from Session 1 checkpoint `492fb758ca2e041961bb477b2ca345353c657588`).
- **Worktree:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\dynamic-construction-planner-model2`.
- **Isolated / Untouched:** WT3 (`simulation-intent-slm-recovery`), `main`, running `llama-server`/Vite port `3000`, `CACHE_VERSION` (`"161"`), `backend/cache_identity.lock.json`, and `axo-construction-policy-v3_s1.json` were **never touched**.

---

## 1. Shared Surfaces Modified (Additive Changes Only)

| Shared File | Change Summary | Backward Compatibility Note |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` | Additive clauses: `tứ diện vuông`, bracketed dihedral `[P, XY, Q]` in `#7j`, direct circumsphere goals (`_ensure_rel_sphere`) in `#7f`, dotless `m_sph_rel`/`m_sph_ctr`. | Zero breaking change to existing `TypedFactNext /2` payload schema. |
| `backend/app/simulation/geometry_functions/registry.py` | Additive `_TU_DIEN_VUONG_TRUOC`, bracketed dihedral cue in `_CUM_HOI["ask_angle_plane_plane"]`, `vuông` in `_host_cum`. | Existing Source Gate guards & `eval` restrictions untouched. |
| `backend/app/simulation/construction/bridge.py` | Expanded `chart_premises` allowlist, added `projection`/`section`/`intersection_line`, `point_kind`/`goal_trees`, `distance_planes`, and `circumscribed_sphere_*` mappings. | Additive only; 1-to-1 `ask_section_area` guard avoids duplicate goals. |
| `backend/app/simulation/construction/objects.py` | Added `SphereWitness` & `"sphere3"` kind + `canonical_sphere_key`. | Existing object kinds unchanged. |
| `backend/app/simulation/construction/operators.py` | Added 6 operators & 6 `SUPPORTED_GOAL_KINDS` (`29` ops / `20` goals total). | Existing operator I/O contracts unchanged. |
| `backend/app/simulation/construction/policy.py` | Added `sphere` category & 4 `WITNESS_RELATIONS` (`FEATURE_DIM` `70 -> 86`). | Fails closed old `v3_s1` (`INCOMPATIBLE_FEATURE_SCHEMA` -> M0 fallback). |
| `backend/app/simulation/construction/planner.py` | Fixed projection `out_slot = "foot"`, added section/intersection/parallel-plane/circumsphere multi-plan search candidates. | M0 / V2 completeness preserved. |
| `backend/app/simulation/construction/verifier.py` | Added `SphereWitness` L2/L3 replay (`spheres_by_id`). | Existing L0–L4 levels strictly strengthened. |
| `backend/app/simulation/construction/presentation_adapter.py` | Added `sphere3` → `curved_solid` (`curved_kind: "ball"`) compilation. | Matches `scene3d-circumsphere-fixture.json` contract. |
| `backend/app/simulation/construction/answer_equivalence.py` | Added `feet`, `construct_section`/`construct_intersection_line` witness match, `distance_planes`, `section_area`, single-$\pi$ circumsphere match. | Scalar & angle fail-closed guarantees preserved. |
| `docs/CODE_INDEX.md` | Added top Session 2 index section (sync-lock green). | Additive documentation entry. |

---

## 2. Measured Cache Identity & Model 2 Deltas (`test_cache_identity.py`)

Observed on `feat/geometry-capability-expansion` (with `CACHE_VERSION` left untouched at `"161"`):

- `cache_version`: `"161"` (untouched)
- `semantic_environment_fingerprint` total SHA-256:
  - Locked (`492fb758c`): `ca5005d5cfe245219e7d981dcddec6a21c188456c7732e2b1bb115833031ce0a`
  - Session 2 HEAD: `f4912b9ecd0dd64828771ae711b8fe33df1562ba1e5f5557861ce4e6cb6949a8`
- Changed components (`3` of `9`):
  - `model1_semantic_fingerprint`: `b7c7cedb8ebd5612e2e80e655c9231284675097919d4b155930b81db7006255a` → `51d62f481001c38d…` (from additive `local_geometry_parser.py` rules)
  - `dynamic_construction_surface`: `c1075aaff083b6539331af5296cde1c967f8a108cae7074793e76fd14a55fcca` → `c736e72d98d2dc787d4a82d6fa44d1577544e06437c51b07196732bb49`
  - `hybrid_route_surface`: `c71d2a87fba93a4499979facc56bf49a4229c046eb72b2f1004e6ef8975ca391` → `0852f4a65db096f41335bc1a4da249b0ec401bfc6f53a0b051938d9d15845870`
- Unchanged components (`6` of `9`): `prompts`, `source_gate_surface`, etc.

---

## 3. Merge & Integration Protocol for Candidate 162+ / Owner

1. Merge Session 1 (`feat/axo-coordinated-hybrid-integration` / Candidate 162) into integration branch first (or rebase/merge Session 2 onto Candidate 162 after Session 1 freeze).
2. Retrain / re-pin Model 2 artifact for `FEATURE_DIM = 86` (`operator_contract_hash()`) if `trained_policy` mode is enabled in Candidate 162+ (otherwise M0 fallback safely handles `v3_s1`).
3. Bump `CACHE_VERSION` (in `backend/app/main.py` and `adapter4_route.py` per repo protocol) and run `backend/scripts/lock_cache_identity.py` **only during final Candidate integration**.
4. Known remaining limitation for future wave: derived relation-plane `ask_section_area` (`(P) qua M // (ABCD)`) computes identical exact answers on both solvers (`a²`), while `answer_equivalence` conservatively returns `UNKNOWN` until Hybrid `ask_section_area` exposes its logical plane name rather than translated internal labels `[M, X1, X2]`.
