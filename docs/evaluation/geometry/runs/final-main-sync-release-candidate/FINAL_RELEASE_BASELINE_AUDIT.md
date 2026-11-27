# Final release baseline audit (2026-11-27, 20:21 +07)

**Written for:** the owner and the release reviewer. State read from git and the process table before any change.

| item | value |
|---|---|
| WT3 (`feat/axo-coordinated-hybrid-integration`) | `7528dddca`, clean, no merge / cherry-pick / rebase state, no process inside it |
| Session 1 / Session 2 worktrees | `c05c1c886` / `00fd025e8`, clean, both already contained in WT3 |
| `main` | `9809ece5c` — 14 commits after `08b40cc3c`, newest at 19:30 (governance, security) |
| `origin/main` | `3cdc68cc3` — local `main` is 5 commits ahead (not pushed) |
| main worktree | untracked docs only (`runs/post-merge-cleanup-closure/`); a vite dev server on :3000 owned by another agent |
| other activity | Antigravity and VS Code processes (~1 CPU core) during measurements |

Integrated candidate on WT3 at start (evidence in `../construction-worker-isolation/`): CACHE 159, freeze `6cf9a0802`
(145 files, tree `c7adfc72903136c3…`), Full T3 PASS on `531a6cf60`, publication BLOCKED, production NOT_READY. Its Full
T3 is historical for this run: the tree changed when `main` was merged, so everything was measured again.

Owner decisions taken in this run: merge `main` into WT3 and keep `main` still during acceptance; write the scoped
publication exceptions as PENDING and give the owner the approval command; keep CACHE 159 and re-freeze; start Docker
for the Linux confirmation. `main` was re-read before each measurement and the final report: still `9809ece5c`.
