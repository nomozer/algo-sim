# Main Integration Report (`Candidate 165` -> `main`)

- **STATUS:** **`NOT_EXECUTED`** / **`BLOCKED`**
- **MERGE_AUTHORIZATION:** **`NOT_AUTHORIZED`**
- **Planned Strategy (when unblocked):** Non-fast-forward `git merge --no-ff feat/axo-coordinated-hybrid-integration` after `git branch backup/pre-c165-merge main` (NEVER `-X ours`, `-X theirs`, or destructive reset).

## 1. Active Blockers Preventing Execution
1. **`PUBLICATION_READY = BLOCKED`:** `--head` (`240` pending lines across 12 branch-only logs), `--range main..HEAD` (`241`), `--range origin/main..HEAD` (`241` incl. `backend/.env.example` `fa87951a8d` + `32ee88c2` + `22` `PENDING_OWNER_DECISION` entries).
2. **`MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT`:** Main worktree (`eb46ce6492e4354e53b1b8cc526a3de67d6d02e7`) currently holds `61` dirty/untracked items (`simulation-sharing-export`, `admin-ui-polish`) owned by another agent/task. Untouched per non-interference constraint.
3. **`BRANCH_DIVERGENCE`:** `69` commits `main` ahead of WT3, `179` commits WT3 ahead of `main` (common merge-base `7a9dc97bc`), **`13` content conflicts** requiring manual semantic reconciliation (`PRE_MERGE_RELEASE_GATE.json`).
4. **`EXTERNAL_BACKUP_NOT_CONFIGURED`** (`8.036 GiB` model artifact package awaiting Owner off-host destination or explicit separation decision) and **no separate Owner merge authorization**.

## 2. Controlled Execution Checklist Once Owner Unblocks & Authorizes
1. Confirm `publication_exceptions.json` / history remediation resolved by Owner and `check_publication_safety.py --head` + `--range origin/main..HEAD` return exit `0` (`PASS`).
2. Confirm other agent finishes/commits/cleans `main` worktree so `git -C <main> status --short` is clean; confirm `main == eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` (or re-audit if moved).
3. Create pre-merge bookmark without overwriting if present: `git branch backup/pre-c165-merge main`.
4. Merge cleanly `git merge --no-ff feat/axo-coordinated-hybrid-integration`, manually resolving all `13` conflicts (retaining WT3 `CACHE_VERSION=165`, local-only-scoped Gemini removal, `Arm_C_Runtime_Adaptive_V5` default, `libgomp1` Dockerfile + main's `observability/`, Phase D.2 perf, `accounts/` hardening, `c7e3a1f9d2b4` migration, `step_edit_router.py` RBAC, `AdminWorkspaceView.tsx`, and union of `publication_exceptions.json` approvals).
5. Run Section XXIII product identity verification and Section XXIV Authoritative Post-Merge Full T3 on the exact clean merged commit BEFORE any push request.
