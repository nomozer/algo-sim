# Testing Tiers, Impact Selection & Reusability Policy

> Single living source of truth for AlgoSim's 4 test tiers (`T0–T3`), semantic label contract (locked by `frontend/src/test-tiers.test.ts` and `frontend/scripts/impact.mjs`), visual capture hygiene, and test reusability rules.

---

## 1. Four Verification Tiers (`TEST_TIERS`)

| Tier | Scope | Command | Emitted Label | Allowed Claim |
|---|---|---|---|---|
| **T0** IMPACT | Fast feedback during edits | `node frontend/scripts/impact.mjs` | `IMPACT_GATE_PASS` | Only impacted files passed — **never** full-product green |
| **T1** DOMAIN | Completed a domain slice | `cd frontend && npm run test:domain:<domain>` | `DOMAIN_GATE_PASS` | Single domain passed (`geometry`, `semantic`, `shared-ui`) |
| **T2** WAVE | Pre-commit milestone check | `cd frontend && npm run test:wave` | `WAVE_GATE_PASS` | Typecheck + build + architecture guards passed |
| **T3** FULL | Candidate freeze / release gate | `node frontend/scripts/full-gate.mjs` | `FULL_PRODUCT_GATE_PASS` | Full backend `pytest` + frontend `vitest` + `tsc`/`vite build` + deterministic demo replay & crash surface |

### Mandatory Tier Invariants (Non-Negotiable)
- **Quy tắc bắt buộc:** không bao giờ được chọn 0 test khi có thay đổi mã sản phẩm: nếu `impact.mjs` không tra ra chủ sở hữu, phải phát `IMPACT_MAPPING_MISSING` và leo thang lên tầng rộng hơn — tuyệt đối không trả về `"0 test, xanh"`.
- **Shared owners widen blast radius:** thay đổi ở module dùng chung (`store.ts`, `global.css`, `SimulationWorkspace.tsx`, `scene3d-model.ts`) tự động kích hoạt các suite phụ thuộc và guard kiến trúc (`graphify-navigation.test.ts`, `tokens.test.ts`, `ui-hygiene.test.ts`, `rules-hygiene.test.ts`).

- **Dynamic construction E2E.** Chạy `node scripts/verify-dynamic-construction-e2e.mjs` từ `frontend/` sau khi build. Mặc định chạy `local-only-scoped`. Dùng `E2E_TIER_C_CORPUS` với corpus staging replay có sẵn khi cần kiểm thử offline. Biên nhận lưu vào thư mục mới dưới `<storage_root>/evidence/script-runs/` hoặc thư mục mới chỉ định bằng `--out-dir`.
- **Tầng nhỏ không nói giọng tầng lớn:** chỉ T3 được phát `FULL_PRODUCT_GATE_PASS`; các tầng T0–T2 chỉ xác nhận tập chọn của chúng.
- **Live AI is opt-in only:** cả `backend/conftest.py` và `frontend/src/test-setup.ts` khóa `0` external API calls mặc định.

---

## 2. Test Reusability & Capture Hygiene Rules

1. **Reuse existing domain suites:** Add new regression cases to the owning domain suite (e.g., `backend/tests/geometry/test_construction_presentation_quality.py`, `backend/tests/geometry/test_presentation_adapter*.py`, `frontend/src/simulations/domains/geometry/scene3d.test.tsx`, `root-cause-visual-regression.test.tsx`, and existing 2D illustration tests `illustration/illustration-mode.test.tsx`). Do not create temporary task/session-named test files. Acceptance QA screenshots capture **3D simulation mode only** (never generate redundant 2D captures).
2. **No weakened assertions or silent skips:** Never relax numeric tolerances, drop failing checks, or inflate skipped counts to force green CI.
3. **Preserve frozen research boundaries:** Keep `research-candidate-168` (`--verify-historical`), `test_inv_20`, and independent `H-1` separation intact.
4. **Promote reusable harnesses & keep single-owner fixtures decoupled from `docs/`:** Store committed active test fixtures directly beside their owning test suite under `backend/tests/fixtures/` (`solids/`, `parsing/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `research/`, `probes/`) and `frontend/tests/fixtures/` (`preview/`, `solids/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `probes/`) — root `tests/` and `backend/experimental/` are permanently eliminated, never duplicate canonical `frontend/tests/fixtures/preview/` bundles elsewhere, and never reintroduce legacy `runs/` trees. Keep reusable CLI runners under `backend/scripts/` and `frontend/scripts/` with consolidated shared evaluation modules in `backend/scripts/eval_tools/` (`benchmark_workloads.py`, `presentation/educational_rubric.py`, `common_io.py`, `output_paths.py`, `legacy_paths.py`), consolidate cache policy invalidation checks in `backend/tests/test_cache_policy_invalidation.py` (never proliferate single-bump `test_cache_*_invalidation.py` files), and write script outputs out of Git to `<storage_root>/evidence/script-runs/` via `eval_tools.output_paths.resolve_script_out_dir()`. Only outputs move: a script's pre-registered inputs (split manifests, locks, gates, holdout sets) and any tool it imports stay committed under `backend/tests/fixtures/` / `backend/scripts/eval_tools/` — never read them from the output dir (C176 L6 regression, fixed in `efe5b8e3b`).
5. **Zero-`PYTHONPATH` test isolation & real fault-injection assertions:** Every backend test module must pass standalone, sharded, and full-suite from both `backend/` and repo root with **zero `PYTHONPATH` workarounds** — load helper scripts via `importlib.util.spec_from_file_location` with unique module names (never mutate global `sys.path` or shadow short module names across tests) and clean up any patched global registries in `try/finally`. Fault-injection (`FI-*`) tests must execute real audit/collector/validator functions rather than asserting constant literals.
6. **Browser capture discipline & multi-angle visual verification:** Check pixel invariants in memory (`canvasFrame`) rather than saving thousands of intermediate PNGs into Git. Keep screenshots outside Git under `<storage_root>/evidence/` for Owner review, isolate headless Chromium temp profiles with cleanup/ownership tracking (`frontend/scripts/capture-policy.mjs`, `browser-runner.mjs`), and verify 3D visibility fixes across **multiple camera azimuths (front vs 180° back orbit)** with direct visual inspection of rendered 3D PNGs (a clean capture exit code alone is never a visual pass).
7. **Browser gates outside T3 must fail loudly:** production builds expose `window.__ALGO_SIM_STORE__` only when built with `VITE_ENABLE_TEST_HOOKS=1`; a store-driven script must build with it and stop on a missing hook instead of reporting a per-case failure (`scene3d-orbit-gate.mjs` was silently dead from 2026-12-09 to C177: `DIST_KHONG_CO_MOC_DO` now). Its harness test is `frontend/scripts/*.node-test.mjs` (`node --test "scripts/*.node-test.mjs"`, check `ℹ tests` > 0); `--tiem <fault>` gives each gate a witness window. The orbit gate counts `/api/` calls during the drag program (rotation never asks the server) and records start-up calls separately.

---

## 3. Standard Commands

```bash
# --- Fast Targeted Loop (Do NOT run Full T3 on every small edit) ---
cd frontend && node scripts/impact.mjs --files src/styles/global.css
cd frontend && npx vitest run src/simulations/domains/geometry/scene3d.test.tsx
cd backend && .venv\Scripts\python.exe -m pytest -q tests/geometry/test_construction_presentation_quality.py

# --- Guard & Governance Checks (Before Commit) ---
backend/.venv/Scripts/python.exe backend/scripts/check_publication_safety.py --head
backend/.venv/Scripts/python.exe backend/scripts/audit_docs_information_architecture.py
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify --json
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify-historical --json
backend/.venv/Scripts/python.exe backend/scripts/lock_cache_identity.py --verify
backend/.venv/Scripts/python.exe -m pytest -q backend/tests/test_finalization_hygiene.py backend/tests/test_cache_identity.py backend/tests/test_current_state_identity.py backend/tests/geometry/test_docs_information_architecture.py
cd frontend && npm test && npx tsc --noEmit && npm run build
cd frontend && node scripts/scene3d-orbit-gate.mjs --ra <storage_root>/evidence/<run>/orbit-gate   # touches domains/geometry/**

# --- Full Release Qualification (`T3`, PG16 Gate C & Reconciled Audits) ---
node frontend/scripts/full-gate.mjs
cd backend && .venv\Scripts\python.exe -m pytest -m postgres -v   # Real PostgreSQL 16 Gate C (e.g., isolated .superpowers/pgsql16)
backend/.venv/Scripts/python.exe backend/scripts/audit_pooled_nondev_l4_and_negatives.py
backend/.venv/Scripts/python.exe backend/scripts/benchmark_planner_latency.py --phase final
```
