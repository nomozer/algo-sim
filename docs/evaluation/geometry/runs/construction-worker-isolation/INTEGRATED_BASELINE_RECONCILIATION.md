# Integrated baseline reconciliation (2026-11-27)

**Written for:** the owner and the next integrator. What each branch contained when this run started, and what this
run did with it. All SHAs were read from git, not from earlier reports.

## 1. Branches and worktrees at start (15:19 +07)

| branch | HEAD | worktree | state |
|---|---|---|---|
| `main` | `dead8cefb` | repository root | uncommitted user/agent edits (deployment security, Vercel); not touched |
| `feat/model1-text-capability-performance` (Session 1) | `c05c1c886` | `.superpowers/worktrees/model1-text-capability-performance` | clean |
| `feat/dynamic-construction-planner-model2` (Session 2) | `00fd025e8` | `.superpowers/worktrees/dynamic-construction-planner-model2` | clean |
| `feat/axo-coordinated-hybrid-integration` (WT3) | `bdade3b20` | `.superpowers/worktrees/simulation-intent-slm-recovery` | clean, no merge/cherry-pick/rebase in progress, no process in it; last commit 12:27 |

Ancestry (`git merge-base --is-ancestor`):
- WT3 contains Session 1 at its tip (`c05c1c886`) and Session 2 up to `fe49da315` (Task A).
- WT3 did NOT contain `e2852fd04`, `d6f473e31` or `e53cd6ebd` (product), nor the harness commits up to `7f2291fc7`, nor
  the closure evidence `00fd025e8`.
- `main` moved to `dead8cefb` (5 commits after `08b40cc3c`, landing/Vercel work). WT3 and Session 2 both branch from
  `08b40cc3c`. Integrating `main`'s new commits was out of scope (no authorization); it is a pending step before any
  merge to `main`.

Candidate 159 (WT3): product `eef3e4cba`, freeze `52c4497d9` (142 files, tree `1991bcc0…`), `CACHE_VERSION 159`, Full T3
PASS on `acfac1b1f`. That evidence is preserved unchanged in `axo-coordinated-integration-candidate159/`; it does not
describe the tree produced by this run.

## 2. Ownership

WT3 was idle and clean. The owner decided (this run) that this agent takes over WT3 for the delta merge and the worker
isolation work. Session 1's worktree and `main` were not modified. No new development worktree was created; the
measurement checkout for the freeze and Full T3 is a detached checkout removed afterwards (`run.json`).

## 3. What this run added on WT3

| commit | kind | content |
|---|---|---|
| `1a7d0d408` | merge | Session 2 `00fd025e8` (the missing delta) + conflict resolution + two semantic fixes (see `SHARED_CONTRACT_RECONCILIATION.md`) |
| `09647c0d7` | product | construction worker pool |
| `17db75025` | product | workers exit with a dead parent; job modules preloaded; lifecycle measurement |
| later | eval / docs | preregistration, receipts, freeze, Full T3, canonical docs (`run.json`) |

## 4. Environment

The shared `backend/.venv` was not used or repaired. Tests and measurements used an isolated venv at
`D:/tmp/claude-s2-worker-venv` (Python 3.12.10, 55 packages from
`optimized-engine-final-runtime-closure/receipts/test_environment_freeze.txt`, Pillow 12.3.0, `uv pip check` clean),
outside the Temp folder that was cleaned during the previous run.
