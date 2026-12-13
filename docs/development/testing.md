# Testing & Evaluation Reusability

> Authoritative tier label definitions remain in [`../TEST_TIERS.md`](../TEST_TIERS.md) (`IMPACT_GATE_PASS`, `DOMAIN_GATE_PASS`, `WAVE_GATE_PASS`, `FULL_PRODUCT_GATE_PASS`). This document defines day-to-day testing commands and the **Test & Evaluation Reusability** policy.

## 1. Test Reusability Policy

- **Reuse existing domain suites:** Add new regression tests to the module/domain suite that owns the behavior (e.g., `backend/tests/geometry/test_session2_quality_closure.py`, `frontend/src/components/__tests__/geometry-toolbar-interactions.test.tsx`).
- **No task/session-named suites:** Do not create one-off test files named after temporary waves, prompts, or agent sessions.
- **No empty or weakened assertions:** Never relax tolerances, delete failing assertions, or accept skipped checks just to make CI green.
- **Zero live AI in default tests:** Both `backend/conftest.py` and `frontend/src/test-setup.ts` enforce `0` live external AI calls by default.
- **Preserve research & freeze boundaries:** Do not merge tests in ways that blur independent holdout (`H-1`), freeze guards (`test_inv_20`), or runtime parity contracts.
- **Promote reusable harnesses:** Benchmarks and corpus audits needed across milestones live as portable scripts under `backend/scripts/` (indexed in [`../CODE_INDEX.md`](../CODE_INDEX.md)), never left indefinitely in temporary scratch directories.

## 2. Standard Commands

### Fast Targeted Loop (During Development)

```bash
# Frontend impact selector (T0):
cd frontend && node scripts/impact.mjs --files src/styles/global.css

# Targeted Vitest:
cd frontend && npx vitest run src/components/__tests__/geometry-toolbar-interactions.test.tsx

# Targeted Pytest:
cd backend && .venv/Scripts/python.exe -m pytest -q tests/geometry/test_session2_quality_closure.py
```

### Guard & Hygiene Suite (Before Commit)

```bash
backend/.venv/Scripts/python.exe backend/scripts/check_publication_safety.py --head
backend/.venv/Scripts/python.exe backend/scripts/audit_docs_information_architecture.py
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify --json
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify-historical --json
backend/.venv/Scripts/python.exe backend/scripts/lock_cache_identity.py --verify
backend/.venv/Scripts/python.exe -m pytest -q backend/tests/test_finalization_hygiene.py backend/tests/test_cache_identity.py backend/tests/test_current_state_identity.py backend/tests/geometry/test_docs_information_architecture.py
cd frontend && npm test && npx tsc --noEmit && npm run build
```

### Full Release Qualification (`T3` & Reconciled Audits)

- Full Product Gate: `node frontend/scripts/full-gate.mjs` (`pytest` + `vitest` + `tsc`/`vite build` + deterministic demo replay + crash surface audit).
- Reconciled non-dev L4 & negative audit: `backend/.venv/Scripts/python.exe backend/scripts/audit_pooled_nondev_l4_and_negatives.py`
- Lossless planner & adapter latency benchmark: `backend/.venv/Scripts/python.exe backend/scripts/benchmark_planner_latency.py --phase final`
