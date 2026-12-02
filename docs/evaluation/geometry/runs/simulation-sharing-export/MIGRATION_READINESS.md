# Migration & Rollback Readiness Report — `simulation-sharing-export`

- **Campaign:** `simulation-sharing-export` (Updated for **Release Integration & Functional Completion**, `NATIVE_PG_DUMP_RESTORE_VERIFICATION — RE-RUN PASS`)
- **Live Target Boundary:** `algo-sim-db-1` schema was **NOT modified or migrated** (remains at `c7e3a1f9d2b4` awaiting Owner authorization on `DP-1`, `DP-3`, `DP-4`, `DP-5` for `P24`; restored cleanly to Stopped after backup capture).
- **Native Rehearsal Target:** Docker `postgres:16-alpine` throwaway container `algosim-p24-verify-pg` (`127.0.0.1:5441`) restored from real `pg_dump -Fc` of `algo-sim-db-1` (`algo-sim-backend-1` never started).
- **Target Migration Chain:** `c7e3a1f9d2b4` -> `e1b4c9d7a2f8` (`add_shared_simulations_table`) -> `f2c9a4e8b1d3` (`add_saved_simulations_table`) -> `a4d7e2b9c5f1` (`add_history_hidden_at_to_learning_history`)
- **Rehearsal Verdict:** **`RE-RUN PASS`** (`NATIVE_PG_DUMP_RESTORE_VERIFICATION` complete)

---

## 1. AF4.6 Isolated PostgreSQL 16.6 Rehearsal Summary

1. **Seeded Legacy Baseline (`c7e3a1f9d2b4`):** Initialized an isolated PostgreSQL 16.6 source cluster at `c7e3a1f9d2b4` populated across all 9 pre-sharing tables (`users`, `user_account_meta`, `classrooms`, `class_memberships`, `assignments`, `practice_sessions`, `classroom_sessions`, `learning_history_entries`, `step_edit_sessions`).
2. **Pre-Migration Backup & Restore Verification:**
   - **Cold PGDATA physical backup/restore parity:** `true`
   - **Logical cross-database `psycopg2` snapshot/restore parity:** `true`
3. **Preflight Safety Check (`backend/alembic/migration_preflight.py`):**
   - Exit code: `0` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`)
   - Verifies all revisions (`e1b4c9d7a2f8`, `f2c9a4e8b1d3`, `a4d7e2b9c5f1`) contain zero destructive drops/truncates on pre-existing user data.
4. **Upgrade, Schema Drift & Downgrade-to-`f2c9a4e8b1d3` / Re-Upgrade Verification:**
   - `alembic upgrade head`: cleanly stepped `["c7e3a1f9d2b4", "e1b4c9d7a2f8", "f2c9a4e8b1d3", "a4d7e2b9c5f1"]`
   - `alembic check` after upgrade: **`true`** (`0` drift)
   - `alembic downgrade f2c9a4e8b1d3` -> re-upgrade `head` (`a4d7e2b9c5f1`) -> `alembic check`: **`true`** (`0` drift)
5. **Verified Column, Constraints & Indexes in PG16.6 `pg_catalog` / `information_schema`:**
   - `learning_history_entries.history_hidden_at`: `data_type = "timestamp without time zone"`, `is_nullable = "YES"`
   - `saved_simulations` constraints: `saved_simulations_pkey` (`p`), `uq_saved_sim_user_source` (`u`), `saved_simulations_user_id_fkey` (`f`)
   - `saved_simulations` indexes: `ix_saved_sim_source`, `ix_saved_sim_user_id`, `ix_saved_sim_user_updated`, `saved_simulations_pkey`, `uq_saved_sim_user_source`

---

## 2. Preserved Table Data Integrity (`9/9` Populated Tables — Exact Pre/Post SHA-256 Parity)

| Table | Preserved Rows | Verified Pre/Post SHA-256 Digest |
|---|---|---|
| `users` | `2` | `0f11cd2c747ac9b8d1f99f4fad4d8db26f0d2df33b5160245dd9b97574584578` |
| `user_account_meta` | `2` | `0663316b855888d155273d3983c538f31f1b88233061ddfdacf2e0087af0b861` |
| `classrooms` | `1` | `a90bbfd846c59c9a5457b4f2b71c7714d2d18af2020a53c1ea35d9ef165d52b0` |
| `class_memberships` | `1` | `69deee944fcc3f926c80aeefed8c84277f615ff7752f0e0f0765ad5517ead32f` |
| `assignments` | `1` | `ad45d83776a7f544d4839244d33267dd7bc26de6baf6411a7760d3bf977cef23` |
| `practice_sessions` | `1` | `fa31033b4ee24e78e0fdc2f10e47952aec858606c7d9392f138ec7c40cd8f8cf` |
| `classroom_sessions` | `1` | `6f9963e6b68fef73392b663ceb236410c7f753659e6f931772a0194b6ab57331` |
| `learning_history_entries` | `1` | `d728e4c9751503b66b2e0c54a92d166b1868385115f1aade3a82ff811f42d4ec` |
| `step_edit_sessions` | `1` | `2b1dafc8af1f191686c80c5bc23b4031b6784ec7d56a1e2dd43b854c680ed81` |

Post-edit PG16 pytest suite (Step 4B, solo run without `TEST_POSTGRES_URL`): `.venv\Scripts\python.exe -m pytest -m postgres tests/test_postgres_integration.py tests/test_postgres_axo_history_migration.py tests/test_database_safety_closure.py tests/test_personal_library_concurrency_pg.py -q` -> **`10 passed, 9 deselected, 2 warnings in 204.14s`**, and isolated PG16 rehearsal `run_af_migration_rehearsal.py` re-verified (`PASS`, `9/9` SHA-256 parity). Host `Get-Command pg_dump, pg_restore, psql` returned empty alongside portable PG16.6 omitting client CLIs (`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`).

---

## 3. PostgreSQL Lock Behavior & Fail-Safe Rollback Guidance

- **Lock Assessment:** `a4d7e2b9c5f1` issues `ALTER TABLE learning_history_entries ADD COLUMN history_hidden_at TIMESTAMP WITHOUT TIME ZONE NULL` (metadata-only instant operation in PostgreSQL 11+, though acquiring brief `ACCESS EXCLUSIVE` on `learning_history_entries`), while `e1b4c9d7a2f8` / `f2c9a4e8b1d3` register foreign keys to `users(id)` (`SHARE ROW EXCLUSIVE`). Schedule a brief write-drained maintenance window at `P24`.
- **Safe Rollback Strategy:**
  1. Take and verify a native `pg_dump -Fc` backup before `alembic upgrade head` in `P24`.
  2. During post-release rollback, prioritize application-level rollback while preserving user data rather than dropping tables/columns via `alembic downgrade` unless a clean teardown is explicitly intended.

---

## 4. Native `pg_dump -Fc` / `pg_restore` Verification (`NATIVE_PG_DUMP_RESTORE_VERIFICATION — RE-RUN PASS`, 2026-12-02)

- **Native Backup Capture (`algo-sim-db-1`, `c7e3a1f9d2b4`):**
  - Started only `algo-sim-db-1` (kept `algo-sim-backend-1` stopped), verified `c7e3a1f9d2b4` across all 23 `public` tables (`users=11`, `auth_sessions=1360`, `learning_history_entries=4`, `classrooms=1`, `assignments=1`, `class_memberships=2`, `admin_audit_logs=17`, `simulation_cache=4`, `simulation_patterns=9`, `reuse_metrics=4`, etc.).
  - Captured `pg_dump -Fc` (`203,403` bytes) to local `.superpowers/db-safety-backups/2026-12-02-release-integration/algo-sim-db-1_pre_p24.dump` (gitignored); container SHA-256 == host SHA-256 (`9B4E135B55C755245E38F940CB7B3B39933ADC00FE183453B17DC2625EDCDA20`); `pg_restore --list` exited `0` (`233` lines).
- **Isolated `algosim-p24-verify-pg` (`postgres:16-alpine`) Restore -> Upgrade -> Rollback Drill:**
  - `pg_restore --no-owner --no-privileges` restored `c7e3a1f9d2b4` with exact 23/23 table row-count parity.
  - `alembic/migration_preflight.py --startup`: `PASS` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`).
  - `alembic upgrade head`: `c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1` (`0` errors) + `alembic check` (`0` drift) + all constraints/indexes & 23 pre-existing table counts preserved.
  - Full database rollback (`DROP DATABASE` + `CREATE DATABASE` + `pg_restore`) restored `c7e3a1f9d2b4` with `ROLLBACK_EXACT_MATCH=True`.
  - Targeted `-m postgres` tests (`test_personal_library_concurrency_pg.py`, `test_postgres_axo_history_migration.py`): **`6 passed`**.
  - Throwaway container removed; live `algo-sim-db-1` confirmed untouched at `c7e3a1f9d2b4` and stopped cleanly.
  - Authoritative summary: [`RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md) (§B).
