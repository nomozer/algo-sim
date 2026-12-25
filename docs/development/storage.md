# Storage Governance & Link-Safe Operations

> Shared datasets, models, evaluation evidence, and runtime caches live outside Git under `<storage_root>` (`STORAGE_ROOT`), tracked in `<storage_root>/storage-manifest.json` and `governance/STORAGE_POLICY.md`.

## 1. Portable Runtime Path Resolution

- Product code **must not** hardcode developer home directories or fixed drive letters.
- Model 1 is found by `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()` from `LOCAL_SLM_CACHE_DIR` or `STORAGE_ROOT`; it never searches drives or profiles.
- Tests and scripts share one resolver, `backend/scripts/eval_tools/output_paths.py`. Script output goes to `<storage_root>/evidence/script-runs/<run>`, or to the system temp folder when no storage root exists, never into the checkout.

| Folder under `<storage_root>` | Holds | Needed on a server |
|---|---|---|
| `models/model1/` | `active_model.json`, `models/<key>/*.gguf`, `runtime/`, `archives/` (pinned llama.cpp builds) | Yes: the active GGUF, `active_model.json` and the runtime |
| `training/model1/`, `training/model2/` | base and merged weights, adapters, datasets, policy experience and labels | No |
| `research/`, `evidence/`, `archive/` | study inputs and results, acceptance evidence, closed material with manifests | No |
| `tools/postgresql-16/` | PostgreSQL 16 binaries for the database tests on a machine without Docker | No |
| `governance/`, `storage-manifest.json` | policy, handoff, asset registry | No |

The shipped Model 2 policy stays in the repository at `backend/app/simulation/construction/policy_artifacts/`; `training/model2/` never feeds the running product.

## 2. Protected Assets

- **Protected Assets:** `.venv`, `frontend/node_modules`, Model 1 GGUF weights, Model 2 policy artifacts, sealed datasets (`94` VMMU unopened), `WT-RESEARCH` / historical evidence packages.
- **Retired roots:** two earlier storage folders were merged into `<storage_root>`; `storage-manifest.json` (`path_migrations`) maps every old location to its new one for frozen research scripts. `backend/tests/test_repository_structure_guards.py` blocks the old names from returning to active code.
- **Folders another account owns:** do not take ownership or relax ACLs. Check the exact list, and let the Owner delete it as Administrator with `<storage_root>/governance/remove-acl-leftovers.ps1`.

## 3. Mandatory 11-Step Link-Safe Directory & Worktree Cleanup

When retiring temporary directories, worktrees, or caches, execute the link-safe protocol from [`../../AGENTS.md`](../../AGENTS.md):

1. Check process ownership and open file handles before touching any directory.
2. Inspect `git worktree list --porcelain` and active agent sessions.
3. Walk directories **without recursing across symlinks/junctions** (`os.scandir` / `os.lstat`).
4. Resolve canonical link targets and classify every `protected_assets` path.
5. Verify checkpoints, provenance manifests, and restore checksums.
6. Verify target asset integrity before modifying links.
7. **Unlink junctions/symlinks first** (`[System.IO.Directory]::Delete($link, $false)` on Windows, or `os.unlink`/`os.rmdir` without recursion).
8. Only remove empty leftover directories with plain non-recursive calls once confirmed empty of protected targets.
9. Never run `rm -rf`, `Remove-Item -Recurse`, `shutil.rmtree`, or `git worktree remove` across an uninspected junction tree.
10. Re-verify canonical protected targets remain byte-intact after cleanup.
11. Update `<storage_root>/storage-manifest.json` and cleanup receipt.

## 4. Resource Hygiene for Every Task

**Before:** measure free space on each drive the task will write to; list worktrees, branches, containers and running servers (`git worktree list`, `docker ps`); reuse a suitable one instead of making another. Below 10 GB free, clean up or ask the Owner before starting builds, model copies or full test runs.

**During:** watch growth in long runs. Never copy a model, dataset, `.venv` or `node_modules` that `<storage_root>` or the main checkout already has. Send test output to `<storage_root>/evidence/` or the session's scratch folder, never to the checkout. If the disk fills up, stop the run you started, keep its log, and report it.

**After:** stop the processes you started; remove your temporary folders, worktrees (§3), test containers and throwaway volumes; never delete a database volume that holds real users without an Owner decision. Measure again and report before and after. Keep only evidence that a living document cites, update `storage-manifest.json` and the living documents in place, and add no report file.

`python scripts/audit_docs_information_architecture.py` (from `backend/`) prints `Workspace resources clean` with free space, registered worktrees and stray items. An item that needs administrator rights is reported as blocked, never added to an ignore list.

## 5. Verified Storage Inventory, Dev DB Plan & Prior Incident Record (`2026-12-25`)

- **Storage root (`<storage_root>`, `storage-manifest.json` rev `19`):** `22.134 GiB` total (`training` `10.061 GiB`, `research` `4.859 GiB`, `evidence` `4.488 GiB`, `models` `2.553 GiB`, `tools` `0.094 GiB` PostgreSQL 16, `archive` `0.080 GiB`, `governance` `367 KB`). `C:` and `D:` reside on the same physical SSD (`Disk 0`), so local copies are not independent off-device backups.
- **Git bundles (`20/20` directly verified intact, `0` bad):** `8` large research bundles in `.superpowers/archives/` (`24.221 GB`, all `pack_sha1=OK` and `git bundle verify` exit `0`), `5` small bundles in `.superpowers/archives/` (`2.53 MiB`), and `7` other bundles (`4` in `.superpowers/{backups,preserved}` + `3` in `<storage_root>`). Keep the `8` large bundles until copied to another physical medium and restore-tested.
- **Local dev SQLite (`backend/algosim.db`) & `46` `@algosim.test` dry-run plan (awaiting Owner approval):** verified byte-for-row identical across all `24` tables (`PRAGMA integrity_check = ok`) against `<storage_root>/archive/algosim-local-sqlite-20261225.db`. Holds `49` users (`46` `@algosim.test` + `3` non-test, `0` admin). Because `5` retired classroom tables (`practice_sessions` `16`, `classroom_sessions` `8`, `assignments` `10`, `class_memberships` `20`, `classrooms` `12`) have `ON DELETE NO ACTION` FKs to `users` and `_delete_user_records()` does not touch them, Owner-approved cleanup must stop local `:8000`, capture a fresh backup + SHA-256, and delete children-before-parents in one `PRAGMA foreign_keys = ON` transaction (`practice_sessions → classroom_sessions → assignments → class_memberships → classrooms → step_edit_feedback (3) → step_edit_revisions (3) → step_edit_sessions (2) → analysis_usage_ledger (28) → NULL admin_analysis_telemetry.user_id (16) → auth_tokens (16) → user_account_meta (13) → users (46)`), then verify `PRAGMA foreign_key_check` empty and `users = 3`.
- **Prior incidents & locked ACL directories (honest record):** overwritten `a-edge.json` from `fa65f9fce` is `NOT_RECOVERABLE` (`0` backups; only text log `a.txt` survives). Prior `41` deleted test DBs have `RECOVERY_EVIDENCE = NONE / NOT_RECOVERABLE`. Existing WinError 5 ACL-locked folders (`5` under `.superpowers`, plus `%TEMP%\algosim-pg16-*` / `algosim-test-*`) remain untouched without requesting Administrator elevation.

For operational database backup/restore and Docker cache procedures, see [`../reference/configuration.md`](../reference/configuration.md).
