# E2E reliability, failure analysis and browser time-to-usable — run `optimized-engine-final-runtime-closure`

**Harness:** `frontend/scripts/verify-session2-dynamic-construction-e2e.mjs` (Chromium/Playwright, real `uvicorn`, fresh `dist/`).

**Protocol:**
- Every batch was preregistered (attempt count fixed before it started), and every attempt is kept in `e2e/candidate-<commit>/<mode>/attempt-<n>/`:
  - `attempt.json` (exit code, seconds), `stdout.log`, `stderr.log`;
  - reports, or `E2E_FAILURE_RECEIPT.json` plus a screenshot on failure.
- No attempt was dropped. A new batch started only after the cause of the previous one was diagnosed from its receipts.

**Tiers:**

| tier | path |
|---|---|
| B | UI → intercepted `/api/analyze` answered by the real `/api/simulation/construction/analyze-text` (routes opened with `AXO_CONSTRUCTION_ROUTES=open` on the test backend) |
| C-offline | UI → **real** `/api/analyze`: `HYBRID_ROUTE_MODE=staging-replay` (local-parser payloads, no provider) → Hybrid → dynamic hook (`AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`), no interception |
| C-live | not run (no provider budget / authorization) |

## 1. All attempts (85)

| batch | candidate | result | classification (from receipts) |
|---|---|---|---|
| 1 | `e2852fd04` | 0/15 | **HARNESS**: my new "usable" predicate required Next enabled; the screenshot shows a usable 1-step plan ("Bước 1/1") |
| 2 | `98072b993` | 0/15 | 6 **HARNESS** (the workspace opens a multi-step plan on its last step, "Bước 2/2", fully usable) · 9 **INFRASTRUCTURE**: the shared `backend/.venv` lost Pillow (~13:36, `PIL` 22/211 files) while an external Antigravity agent worked on the main repo; uvicorn could not import `app.main` |
| 3 | `0c9cae89e` | 10/15 | Tier B 10/10 · Tier C 5 **HARNESS**: a reload restores the previous problem, so the composer is absent for case 2 |
| 4 | `0a734c8e0` | 0/5 (Tier C) | **PRODUCT DEFECT 1**: case `accept3_F2_square_prism_006` showed "Mâu thuẫn phương trình giao tuyến hai mặt phẳng". A dihedral linear-angle ray listed both planes in `depends`; the Scene3D policy reads that as an intersection line and refused the whole scene. Fixed in `d6f473e31`. |
| 5 | `d6f473e31` | 10/15 | Tier B 10/10 · Tier C 5 **PRODUCT DEFECT 2**: the browser still got the broken scene **from the Route D cache**. Rows written before the fix shared the `:dyn:` suffix, because the suffix did not cover the Scene3D bridge version. Fixed in `e53cd6ebd`: the suffix hashes the Scene3D bridge, presentation schema and input bridge; bridge bumped to `/2`. |
| 6 | `e53cd6ebd` | 10/15 | Tier B 10/10 · Tier C 5 **HARNESS**: `ConstructionPlanSwitcher` renders only for ≥ 2 plans; the dihedral case (1 plan) now renders correctly (screenshot: 3 steps, intersection B′F, linear angle) |
| 7 | `7f2291fc7` | **5/5** (Tier C) | all cases served, attached, EQUIVALENT, 0 machine-id leaks |

**Environment:**
- From batch 3 on, the backend ran on an **isolated test venv** (owner decision):
  - `%TEMP%/axo_s2_closure_venv`, Python 3.12.10;
  - package set synced to the shared venv's freeze (55 packages), with Pillow pinned to 12.3.0 (the version of the last authoritative T3);
  - `pip check` clean; list in `receipts/test_environment_freeze.txt`.
- Interpreter selected by `E2E_PYTHON`. The shared venv was not modified, and the external agent's processes were not touched.

## 2. Final-candidate results

- **Tier B** (`e53cd6ebd`, batch 6): **10/10**, i.e. 5 default engine + 5 V3 + C\*.
  - V3 loaded in 5/5 and switched to M0 after the first plan.
  - All 8 flows passed, including the machine-id leak sweep, keyboard switching and step reset.
- **Tier C-offline** (`7f2291fc7`, batch 7): **5/5 attempts × 5 cases = 25 cases**, all HTTP 200, `route_d` SERVED.
  - Plans attached (1–3 per case), all `answer_agreement = EQUIVALENT`, 0 machine-id leaks.
  - The cases include the 3 accept3 angle problems the old text comparator refused: their attachment is recovered and rendered.
- **Reliability statement:**
  - Since its last product change, the final candidate passed 15/15 (Tier B 10 + Tier C 5).
  - Over the whole run, 35/85 attempts passed, and every failure has a diagnosed class.
  - 15 attempts per tier cannot exclude low-rate intermittency.
  - The two early exits of run `search-engine-optimization-model2-v3` remain **UNDIAGNOSED**.

## 3. Browser time-to-usable Scene3D (Windows, Chromium headless/SwiftShader, offline)

"Usable" means all of:
- the canvas is laid out;
- the step toolbar shows "Bước k/N";
- when N > 1, a step-navigation control is enabled.

| tier | measure | p50 | p95 | max | n |
|---|---|---:|---:|---:|---:|
| C-offline | submit → `/api/analyze` response | 110 ms | 313 ms | 342 ms | 25 |
| C-offline | submit → canvas | 349 ms | 598 ms | 601 ms | 25 |
| C-offline | **submit → usable** | **364 ms** | **622 ms** | 642 ms | 25 |
| B | backend `/analyze-text` (inside the intercepted request) | 831 ms | 1151 ms | 1151 ms | 10 |
| B | **submit → usable** | **1403 ms** | **1735 ms** | 1735 ms | 10 |

**Caveats:**
- Tier C attempts share one DB, so later attempts are mostly Route D cache **hits**. The cache state per request was not recorded, so the C numbers mix hits and misses.
- The extraction is a staging replay, so provider time is excluded.
- Tier B is the first construction request after backend boot (one sample per attempt).
- These are Windows numbers, not a Linux SLA, and no SLA is defined in the repository.
