# E2E reliability and failure analysis — Session 2 dynamic construction (Chromium, real backend)

**Harness:** `frontend/scripts/verify-session2-dynamic-construction-e2e.mjs`.
- It starts a real `uvicorn app.main:app` with `ALLOW_LIVE_AI=0`, `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, `HYBRID_ROUTE_MODE=live`.
- The fresh `dist/` is served by a static + `/api` proxy gateway.
- Chromium runs headless through Playwright (SwiftShader GL).
- The flows use the opt-in `/api/simulation/construction/*` routes. They do not use `/api/analyze`, whose hook stays off
  (Tier B, not Tier C).

**Protocol (preregistered before each batch):**
- 5 attempts per mode, all reported, no rerun-until-pass.
- Build, backend start and E2E are separate steps: `npm run build` ran once, then the attempts.
- Each attempt keeps `attempt.json` (exit code, seconds), `stdout.log`, `stderr.log`, the report JSONs, and on failure
  `E2E_FAILURE_RECEIPT.json` + `E2E_FAILURE_SCREENSHOT.png`.

## 1. The two undiagnosed early exits of the previous run

- **What was recorded:** in run `search-engine-optimization-model2-v3`, attempt 1 of each mode exited before writing a
  report, inside a chained command right after the dist build, and output was not captured.
- **This run cannot reproduce them, so they stay UNDIAGNOSED.** No cause is claimed.
- **Harness defects found that can each produce exactly that symptom (all fixed):**
  1. **Backend stdout was piped but never read.** uvicorn's access log goes to stdout, and an unread pipe eventually
     blocks the server.
  2. **The failure path wrote no receipt.** It printed to stderr and exited 1, so a chained command that did not capture
     stderr left nothing.
  3. **The backend boot deadline was a fixed 25 s.**
- **Measured boot time:** 20/20 attempts in this run booted in **2.4–2.7 s**. A cold start would have to be about 10×
  slower to hit 25 s, so hypothesis 3 is *not supported* in warm conditions. It was raised to 90 s
  (`E2E_BACKEND_BOOT_TIMEOUT_MS`) and is now recorded per attempt.

## 2. Batch 1 — candidate `5b8a43564` (receipts: `e2e/candidate-5b8a43564/`)

| mode | attempts | pass | fail |
|---|---:|---:|---:|
| default engine (R1+O2), Model 2 off | 5 | 5 | 0 |
| V3 + C\* (`trained_policy`, SHA-pinned `v3_s1`) | 5 | 4 | **1** (attempt 4) |

**Attempt 4 (V3 mode), classified as a TEST HARNESS FAILURE, with evidence:**
- **Assertion:** "Expected step reset to Bước 1 on ArrowLeft switch, got Bước 2/2", after flows 1–3 passed.
- **Context:** no page errors, no console errors; the backend was alive.
- **Screenshot:** taken immediately after the throw, it shows plan "Cách 1" with **"Bước 1/2"**. The reset happened; the
  harness read the toolbar once, right after `keyboard.press`, before the re-render.
- **Fix:** a bounded `waitForFunction` (3 s) before the same, unchanged assertion.

**The same screenshot exposed a PRODUCT defect that the harness never checked.**
- Step titles read "Dựng đường thẳng **dt_target_2**" and "Xác định **P2_perp**": machine object ids shown to learners.
- **Root cause:**
  - `graph._friendly_obj_name` built learner text from id prefixes (`dt_target_2` → "đường thẳng (target_2)",
    `H_A` → "chân đường vuông góc H_A").
  - The Scene3D adapter copied ids into `label`/`display_label`/`notation`.
- **Fixed in `176c70cda`:**
  - `graph.learner_display_names` is the single authority. It names from geometry by exact incidence:
    `dt_target_2` → `BD`, `mat_SBC` → `(SBC)`, `H_A` → `H`.
  - Machine ids stay in `id`/`reference`/edges.
- **Tests:**
  - Backend: `backend/tests/geometry/test_scene3d_learner_labels.py`, red before the fix and covering all 4 goal kinds,
    every plan, every Scene3D field and the presentation graph.
  - E2E: a page-wide leak assertion over every plan and step.

## 3. Batch 2 — candidate `176c70cda` (receipts: `e2e/candidate-176c70cda/`)

| mode | attempts | pass | fail | boot ms | notes |
|---|---:|---:|---:|---|---|
| default engine (R1+O2), Model 2 off | 5 | 5 | 0 | 2432–2719 | 0 page / 0 console errors |
| V3 + C\* | 5 | 5 | 0 | 2683–2704 | V3 loaded in 5/5; guidance switched to M0 after the first plan in 5/5 |

Every attempt covered:
- 8/8 flows;
- the new machine-id leak check over all plans and steps;
- `/step/select` 422 security gate;
- fail-closed `MISSING_PRECONDITION` / `CONTRADICTORY_CONSTRAINTS`;
- camera orbit/zoom/reset;
- keyboard plan switching with step reset.

## 4. Classification summary

| failure | class | status |
|---|---|---|
| previous run, attempt 1 × 2 (no output) | UNDIAGNOSED | not reproducible here; 3 harness defects that could cause it fixed; boot-time hypothesis not supported |
| batch 1, V3 attempt 4 | TEST_HARNESS (read before re-render) | fixed; 0/10 in batch 2 |
| machine ids in step titles | PRODUCT | fixed in `176c70cda`; unit + E2E guards |

**`E2E_RELIABILITY`:** 19/20 attempts passed across both batches, and the one failure is explained.
- 20 attempts are a small sample. Intermittency below about 5% cannot be excluded.
- The early exits of the previous run remain undiagnosed.
