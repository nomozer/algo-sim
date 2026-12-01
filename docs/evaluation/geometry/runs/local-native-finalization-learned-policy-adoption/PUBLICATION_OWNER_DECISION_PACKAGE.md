# Publication Owner Decision Package (`local-native-finalization-learned-policy-adoption`)

- **Generated (UTC):** `2026-12-01T08:18:58Z`
- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **Current WT3 HEAD:** `beb4e47517e0df2f862d04d4804fa312c8fa2188` (baseline `6da4aeb10`)
- **Gate Policy:** Zero auto-approval by automation; zero Git history rewrite; raw secrets redacted (`0` emitted here).
- **Overall Verdict:** **`PUBLICATION_READY = BLOCKED`** (`PENDING_OWNER_DECISION` on historical exceptions and legacy history items).

---

## 1. Boundary Separation: Campaign Range vs HEAD vs Main Publication Range

| Scope | Scanner Command | Objects / Msg Scanned | Violations | Pending Exception Lines | Verdict |
|---|---|---|---:|---:|---|
| **Campaign Changes Only** | `--range 6da4aeb10..HEAD` | `SUMMARY scanned=132 messages=6 violations=0 pending_exception=0 verdict=PASS` | **0** | **0** | **PASS** |
| **Full HEAD Tree** | `--head` | `SUMMARY scanned=35485 messages=0 violations=336 pending_exception=336 verdict=BLOCKED` | 336 | 336 | **BLOCKED** |
| **Cumulative Branch vs `main`** | `--range main..HEAD` | `SUMMARY scanned=1903 messages=170 violations=241 pending_exception=240 verdict=BLOCKED` | 241 | 240 | **BLOCKED** |

> Campaign range cleanliness (`--range 6da4aeb10..HEAD` = PASS) does **not** override `HEAD` or `main..HEAD` publication blockers.

---

## 2. Classification of 39 Pending Historical Exceptions (`publication_exceptions.json`)

- **Total Registry Entries:** `53` (`14` pre-approved historically + **`39` `PENDING_OWNER_DECISION`**).
- **Distribution Across Required Classes (Automated Classification — Requires Owner Disposition):**

| Classification | Count | Scope Note |
|---|---:|---|
| `REAL_CREDENTIAL` | 0 | Audited without exposing literal content |
| `SYNTHETIC_TEST_CREDENTIAL` | 9 | Audited without exposing literal content |
| `SAFE_PLACEHOLDER` | 0 | Audited without exposing literal content |
| `NON_SECRET_FALSE_POSITIVE` | 29 | Audited without exposing literal content |
| `UNKNOWN_REQUIRES_OWNER` | 1 | Audited without exposing literal content |

---

## 3. Priority Historical Items Highlighted in Campaign Directive (§XLV)

### `backend/.env.example` (`blob fa87951a8d6b5c443af9c40bd0c064f0e85d9638`)
- **Classification:** `UNKNOWN_REQUIRES_OWNER`
- **Triggered Rules:** `['SECRET_ASSIGNMENT']` | **Scope:** `LEGACY_TIP_AND_HISTORY` | **On `origin/main`:** `True`
- **In-Memory Boolean Host `.env` Match:** `False` | **Placeholder/Test Cues:** `False`
- **Recommended Owner Disposition:** Review historical blob; either record explicit Owner exception decision after confirming placeholder/synthetic non-production nature, or schedule credential rotation + clean history remediation if any token was ever live.

### `backend/tests/test_curved_acceptance_manifest.py` (`blob a8143fce1ad21a3a90d737ec08a415e3ac01cd51`)
- **Classification:** `SYNTHETIC_TEST_CREDENTIAL`
- **Triggered Rules:** `['GOOGLE_API_KEY']` | **Scope:** `LEGACY_TIP_AND_HISTORY` | **On `origin/main`:** `True`
- **In-Memory Boolean Host `.env` Match:** `False` | **Placeholder/Test Cues:** `True`
- **Recommended Owner Disposition:** Review historical blob; either record explicit Owner exception decision after confirming placeholder/synthetic non-production nature, or schedule credential rotation + clean history remediation if any token was ever live.

### Historical Blob `32ee88c2b545aeaba570c755d04ff690fa432d96` (`docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh`)
- **Classification:** `SYNTHETIC_TEST_CREDENTIAL`
- **HEAD Remediated:** `True` (commit `30a8a7eb2d4bc605b3a903a27879303865f94b27` removes quoted literal on `HEAD`; legacy blob remains in `11f3e633` history).
- **Matches Host `.env` `ADMIN_PASSWORD`:** `False` | **Ephemeral `--network none` Test Context:** `True`
- **Recommended Owner Disposition:** Since `--network none` throwaway test credential predates baseline and HEAD is already clean, Owner may decide between explicit `HISTORY_ONLY` exception or targeted history rewrite prior to public push (never auto-rewritten by agent).

---

## 4. Branch Diff Summary (`git diff --stat main...HEAD`, Read-Only)

- **Summary Line:** ` 1557 files changed, 747899 insertions(+), 2877 deletions(-)`
- **Remote Push / Merge / Production Deploy:** **BLOCKED** pending Owner exception/credential decisions and Step 21–24 gates.
