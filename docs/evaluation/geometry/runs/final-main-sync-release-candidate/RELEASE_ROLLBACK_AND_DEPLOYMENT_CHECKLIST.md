# Release rollback and deployment checklist (not executed)

**Written for:** the owner / operator who will merge, push and deploy. Nothing below was executed in this run.

## 1. Defaults that ship (verified in code)

| variable | value at release | where read |
|---|---|---|
| `HYBRID_ROUTE_MODE` | `live` | `backend/app/main.py` |
| `AXO_DYNAMIC_CONSTRUCTION_MODE` | `off` | `construction/integration.py::resolve_dynamic_construction_mode` |
| `AXO_CONSTRUCTION_ROUTES` | `off` (404 before the body is read) | `construction/router.py::routes_mode` |
| `AXO_CONSTRUCTION_EXECUTION` | `process` (acts only when a construction path is on) | `construction/worker_pool.py::execution_mode` |
| `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES` | `2` per API process = pool size | `construction/admission.py` |
| `AXO_CONSTRUCTION_DEADLINE_MS` | `10000` (caller wait; not a hard kill) | `construction/admission.py` |
| `AXO_CONSTRUCTION_SEARCH_ENGINE` | unset ⇒ `optimized` (R1 + O2; O1 off) | `construction/policy.py` |
| `AXO_MODEL2_ADVISOR_MODE` | `off` | `construction/model2_advisor.py` |
| `CORS_ALLOW_ORIGINS` | unset ⇒ localhost dev origins + `hoclieu.tech` / `www.hoclieu.tech` | `backend/app/main.py` |

With these defaults no construction worker is ever spawned, no admission slot is taken and Model 2 is not loaded.

## 2. Merge (owner authorization required)

1. Re-read `main` and `origin/main`. If `main` moved since `9809ece5c`, audit the new delta before anything else.
2. Publication: the owner runs the command in `SCOPED_PUBLICATION_EXCEPTION_PROPOSAL.md` (12 entries), commits the
   exceptions file, and `check_publication_safety.py --range origin/main..HEAD` must end `verdict=PASS`.
3. From the main worktree (clean of tracked changes): `git merge --no-ff feat/axo-coordinated-hybrid-integration`.
   Expect a fast, conflict-free merge: the branch already contains `main` `9809ece5c`.
4. Post-merge: `freeze_evaluation_candidate.py --verify`, `lock_cache_identity.py --verify`, Full T3 on the merged commit.
5. Push only with a separate push authorization. No force-push, no history rewrite; keep the branch and worktrees.

## 3. Deployment (separate decision; not part of this run)

- Backend image: `backend/Dockerfile` (non-root `app` user, `HEALTHCHECK` on `/api/health`, `uvicorn` as PID 1 so
  SIGTERM reaches the lifespan and the worker pool is reaped). Postgres + `alembic upgrade head` run at start-up.
- Frontend: Vercel, `frontend/vercel.json` (SPA rewrite except `/api`, `/assets`, files with an extension; security
  headers). API base URL and CORS origin must match the production domain.
- Sizing if construction is ever enabled: 2 vCPU ⇒ 1 worker (`AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES=1`); 4 vCPU ⇒ 2
  workers. Each worker ≈ 85 MB idle; `uvicorn --workers N` multiplies pools.

## 4. Rollback (each verified in this or the previous run)

| problem | action |
|---|---|
| construction misbehaves in production | `AXO_DYNAMIC_CONSTRUCTION_MODE=off` (Hybrid unaffected; rows cached with plans carry their own policy suffix) |
| direct routes abused | `AXO_CONSTRUCTION_ROUTES=off` |
| worker pool misbehaves | turn construction off (preferred); `AXO_CONSTRUCTION_EXECUTION=inline` only at low load (inline recreates the light-route slowdown) |
| optimized engine suspect | `AXO_CONSTRUCTION_SEARCH_ENGINE=legacy-r1` (concurrency-safe; never `legacy` R0 under concurrency) |
| Model 2 | `AXO_MODEL2_ADVISOR_MODE=off` |
| release itself | `git revert -m 1 <merge commit>` on main; redeploy the previous image / Vercel deployment |
