# Main Integration Readiness Report (Pre-Authorization)

- **Generated (UTC):** `2026-12-01T17:50:22Z`
- **`MAIN_INTEGRATION_COMPLETE`:** **`NO`** (`NOT_AUTHORIZED` — awaiting Owner approvals)
- **`POST_MERGE_FULL_T3_PASS`:** **`NOT_EXECUTED`**
- **Pinned Local `main`:** `d5db916ebe3b5d919afa616beafeafb4c66497d2` (`MAIN_AHEAD_OF_WT3 = 0`, `MERGE_BASE = d5db916ebe3b5d919afa616beafeafb4c66497d2`)
- **Observed `origin/main`:** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` (`main` is `2` local commits ahead of `origin/main`)
- **Integration Source (`WT3`):** `integration/candidate-165-main` (frozen Candidate 166 code/product at `309657d2582f461ac9bc338ef44738702dd2bb8f`, `CACHE_VERSION = 166`)
- **Rollback Anchor Preserved:** `rollback-pre-165-6da4aeb10` (`6da4aeb102e5df69a2df8800e71670e9afd71032`)

## 1. Host `main` Working Tree Inventory (Untouched)

Observed via `git -C <MAIN_REPO_ROOT> status --porcelain --untracked-files=normal`:

- **Total dirty items:** **`64`** (`23` tracked modified files + `41` collapsed untracked directories/files).
- **Non-blocking directory read warning:** `could not open directory 'backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/': Permission denied`.
- **Observed work scopes on `main`:** `frontend/src/*`, `frontend/src/components/__tests__/visual-polish-stages-f-g-h-i.test.tsx`, `docs/evaluation/geometry/runs/admin-ui-polish/*`, `docs/evaluation/geometry/runs/post-merge-cleanup-closure/*`, `docs/evaluation/geometry/runs/simulation-sharing-export/*` (including `verification_metrics.json`).
- **Safety guarantee:** Zero writes, resets, stages, or merges were performed on `<MAIN_REPO_ROOT>`.

## 2. Manifest Hash Reconciliation (`EVALUATION_CANDIDATE.json`)

- Why both hashes appear in reports without any content drift:
  - Git `HEAD` blob (LF, `2635` B): `de84f4f9df7bbe12765b9708bda52a402da0745c8bc114049a40f49e17d522d6`
  - Windows working tree (CRLF, `2708` B, `+73` `\r` bytes via `core.autocrlf`): `4d488698eab54092713098cc29ddb466df5d963472c46bc361c0a5027b0eb6e3`
  - Archived Candidate 165 (`archive/prior-EVALUATION_CANDIDATE-165.json`): Git LF (`2635` B) = `7f6dc8e8df5e4e48be7f3c2e4758b9d0d083d2498cb0e323839c7578c07ba576`, Windows CRLF (`2708` B) = `10b01657d2d850a00bc132b273976d1d805673accded57afaf1cbb5ce0e0175f`.

## 3. Merge Prerequisites (Ordered Execution Sequence After Owner Sign-Off)

1. Close Checkpoints 1A (`22` benign publication items) and 1B (`CANON-PUB-002` rotation/classification confirmation).
2. Close Checkpoint 2 (approve C3 off-host backup decoupling OR run verified external backup).
3. Owner / `<MAIN_REPO_ROOT>` session resolves the `64` dirty items (`commit` or `stash`).
4. Create clean backup branch/tag on `main` (`d5db916eb`), run `git merge --no-ff integration/candidate-165-main` on `main`, and run **Post-Merge Full T3**.
5. Close Checkpoint 4 (`hoclieu.tech` Vercel auto-deploy boundary per `VERCEL_DEPLOYMENT_RECEIPT.json`), then run controlled `git push origin main` and hand off Session 2 (`feat/geometry-capability-expansion-next`).
