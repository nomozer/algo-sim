# Main Integration Readiness Report (Blocked Only by Active `main` Ownership)

- **Generated (UTC):** `2026-12-01T18:53:24Z`
- **`PUBLICATION_READY`:** **`PASS`** (`57/57 APPROVED_BY_USER`, `4/4` live scans `PASS 0`)
- **`BACKUP_POLICY_RESOLVED`:** **`YES`**
- **`MAIN_INTEGRATION_COMPLETE`:** **`NO`** (`main` holds `66` dirty items owned by active session)
- **`POST_MERGE_FULL_T3_PASS`:** **`NOT_EXECUTED`**
- **Pinned Local `main`:** `d5db916ebe3b5d919afa616beafeafb4c66497d2` (`MAIN_AHEAD_OF_WT3 = 0`, `MERGE_BASE = d5db916ebe3b5d919afa616beafeafb4c66497d2`)
- **Observed `origin/main`:** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` (local == remote)
- **Integration Source (`WT3`):** `integration/candidate-165-main` (frozen Candidate 166 code/product `309657d2582f461ac9bc338ef44738702dd2bb8f`, `CACHE_VERSION = 166`)

## 1. Active `main` Ownership State (Untouched)

- **Dirty count:** **`66`** (`24` tracked modified + `42` collapsed untracked items; `simulation-sharing-export/*`, `frontend/src/*`, `admin-ui-polish/*`, latest writes `2026-12-02 01:07–01:08 AM`).
- **Read warning:** `could not open directory 'backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/': Permission denied`.

## 2. Manifest Hash Reconciliation (`EVALUATION_CANDIDATE.json`)

- Git `HEAD` LF (`2635` B) = `de84f4f9df7bbe12765b9708bda52a402da0745c8bc114049a40f49e17d522d6` vs Windows CRLF (`2708` B, `+73` `\r` bytes via `core.autocrlf`) = `4d488698eab54092713098cc29ddb466df5d963472c46bc361c0a5027b0eb6e3` (`identity_mismatch = false`).
