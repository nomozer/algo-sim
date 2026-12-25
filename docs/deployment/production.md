# Production & Deployment Readiness

> How to put Axo on one Linux server (4 vCPU / 4 GB RAM) behind Nginx, with the frontend on Vercel (`https://hoclieu.tech`). Architecture boundaries live in [`../architecture/overview.md`](../architecture/overview.md); every environment variable is described in [`../reference/configuration.md`](../reference/configuration.md).

## 1. Status

Nothing in this file says the production backend is running. The release status lives in [Current state](../CURRENT_STATE.md); what was measured, and on which commit, lives in [Evaluation results](../evaluation/results.md). The production backend counts as verified only after the checks in section 6 pass on the real server.

## 2. Parts

| Part | File | Notes |
|---|---|---|
| Frontend | [`frontend/vercel.json`](../../frontend/vercel.json) | Vercel root directory `frontend`, build `npm run build`, output `dist`. Never put a backend secret in a `VITE_*` variable. |
| Backend and PostgreSQL 16 | [`docker-compose.prod.yml`](../../docker-compose.prod.yml) | Used on its own, never together with `docker-compose.yml`, which is for development. |
| Backend image | [`backend/Dockerfile`](../../backend/Dockerfile), then [`backend/Dockerfile.model1`](../../backend/Dockerfile.model1) | The second adds the checked llama.cpp runtime for Linux. The model file is not in the image. |
| TLS and public address | [`nginx.conf`](nginx.conf) | Runs on the host. Only `/api/` is published. |

The backend runs as a non-root user on a read-only file system, as one Uvicorn worker. Step editing and VACL keep locks in memory, so do not add workers or a second backend container. PostgreSQL has no published port. The backend port is bound to loopback for Nginx.

## 3. First installation

A layout that works is `/srv/axo/app` for the checkout, `/srv/axo/model1` for the model file and `/srv/axo/axo.env` for the settings. Any other location works too; only `axo.env` knows the paths.

1. Copy `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (397 MB) from `<storage_root>/models/model1/models/qwen3-0.6b-axo-v9-q4_k_m/` into `/srv/axo/model1`, and `llama-b12470-bin-ubuntu-x64.tar.gz` from `<storage_root>/models/model1/archives/` into `/srv/axo/build`. Nothing else from the storage root belongs on the server. The build checks the archive, and the backend checks the size and SHA-256 of the model before its first answer.
2. Build the image and name it by commit, never `latest`:

   ```bash
   cd /srv/axo/app && SHA=$(git rev-parse --short HEAD)
   docker build -t axo-backend:base-$SHA --build-arg GIT_SHA=$(git rev-parse HEAD) backend
   docker build -f backend/Dockerfile.model1 --build-arg BASE_IMAGE=axo-backend:base-$SHA \
     --build-context llama=/srv/axo/build -t axo-backend:$SHA backend
   ```

3. Write `/srv/axo/axo.env` and run `chmod 600` on it. A missing required value stops the start.

   | Name | Value |
   |---|---|
   | `BACKEND_IMAGE` | `axo-backend:<sha>` |
   | `MODEL1_DIR` | `/srv/axo/model1` |
   | `POSTGRES_PASSWORD`, `ALGOSIM_OTP_SECRET`, `ALGOSIM_VACL_SECRET` | three different values from `openssl rand -hex 32` |
   | `ALGOSIM_PUBLIC_APP_URL` | `https://hoclieu.tech` |
   | `POSTGRES_DB_NAME` | optional; `axo` by default, another name only after a restore (section 4) |
   | `EMAIL_ENABLED`, `EMAIL_FROM`, `RESEND_API_KEY` | optional; without them, features that send mail report that they are unavailable |
   | `VACL_MODE` | optional; `off` by default, so the server keeps no VACL data. `isolated_test` stores teacher feedback and lets an administrator train a trial model; it never changes the model that serves learners |

   Keep `ALGOSIM_VACL_SECRET` for good. After a change, some stored feedback can no longer be matched to its sender and is withdrawn ([data contracts](../reference/data-contracts.md)).

4. Start it, then create the administrator:

   ```bash
   docker compose -f docker-compose.prod.yml --env-file /srv/axo/axo.env up -d
   docker compose -f docker-compose.prod.yml --env-file /srv/axo/axo.env exec backend python scripts/manage_admin.py --apply --create-if-missing --email <address>
   ```

   It asks for the password. Without `--email` the account gets a placeholder address. Run it later with `--check` to see the account without changing it.

   The backend checks the database and applies the Alembic migrations before it listens.

5. Install `nginx.conf` with the real host name and certificate paths, then run `nginx -t` and reload.
6. Connect the frontend. The browser calls `/api/*` on the frontend's own origin, and `vercel.json` has no upstream for it yet. Add a rewrite from `/api/:path*` to `https://api.hoclieu.tech/api/:path*` in staging and check sign-in, cookies, a role-gated request and one analysis. Behind such a rewrite the backend sees Vercel's address instead of the visitor's. The limits per address (240 sign-ins, 240 openings of shared links, 40 registrations and 20 password recoveries a minute) would then cover the whole site. Look at the client address in the backend log in staging. If it is Vercel's, either point the frontend's domain at this Nginx for `/api/`, or let Nginx take the visitor's address from a header that only the frontend host can set.

## 4. Backup and restore

Take both backups before every update. Keep copies off the server.

```bash
C="docker compose -f docker-compose.prod.yml --env-file /srv/axo/axo.env"
# Database: consistent while the service runs
$C exec -T db pg_dump -U axo -d axo -Fc > axo-$(date +%F-%H%M%S).dump
# VACL state: stop the backend first, because the folder holds SQLite files that are being written
$C stop backend
docker run --rm -v axo_vacl_state:/s:ro alpine tar -C /s -cf - . > vacl-$(date +%F-%H%M%S).tar
$C start backend
```

Rehearse a restore into a separate database before you need one:

```bash
$C exec -T db createdb -U axo axo_restore
$C exec -T db pg_restore -U axo -d axo_restore --exit-on-error < axo-2026-01-31-020000.dump
$C exec -T db psql -U axo -d axo_restore -c "select version_num from alembic_version"
```

To go back to an older image after an incompatible migration, stop the backend, restore the matching dump into a new database as above, and put the VACL state of the same time back:

```bash
$C stop backend
docker run --rm -i -v axo_vacl_state:/s alpine sh -c 'find /s -mindepth 1 -delete && tar -C /s -xpf -' < vacl-2026-01-31-020000.tar
```

Then set `POSTGRES_DB_NAME=axo_restore` and the old `BACKEND_IMAGE` in `axo.env`, run `up -d`, and check the service before opening writes again. A newer schema must not be used with an older image. The backup command above names the database `axo`: use the new name from then on.

## 5. Update and rollback

1. Take both backups. Record the current `BACKEND_IMAGE` and the migration head (`exec backend alembic current`).
2. Build the new image, change `BACKEND_IMAGE` and run `up -d`. Sign-ins survive the restart. The first Model 1 answer after a restart takes longer, because the model has to load.
3. If a check in section 6 fails, set the previous image name and run `up -d` again. If the migration head changed, follow section 4.

## 6. Checks on the server

- `curl -s https://api.hoclieu.tech/api/health` reports `dbConnected: true` and `db: postgresql`.
- Plain HTTP redirects to HTTPS. A path outside `/api/` returns 404. Ports 5432 and 8000 are closed from outside.
- Sign in as a student and as a teacher. The student cannot edit a step; the teacher can.
- Solve one problem that the parser reads by itself and one that needs Model 1. The recorded texts and answers are in [Evaluation results](../evaluation/results.md).
- Save a problem, reopen it, share it and open the share link.
- Restart the backend and repeat one saved problem.
- `docker stats` stays below the limits: 3 GB for the backend and 512 MB for PostgreSQL.

If Model 1 cannot start, problems that need it get HTTP 503 and the parser keeps answering the rest. `docker compose logs backend` then has a line that starts with `Model 1 is not available:` and names the file or setting to fix. No cloud model is used instead.

One server answers Model 1 problems one after another, so many of them at once wait in a queue. On 4 CPUs each one takes about 4.6 to 5.5 seconds: six to eight sent together fit in the 45-second limit. A busier or slower server fits fewer. A request that cannot finish in time is refused at once with HTTP 503 and `LOCAL_SLM_BUSY`, costs no turn, and can be sent again a few seconds later; the requests already accepted are not disturbed. HTTP 504 with `LOCAL_SLM_TIMEOUT` is left for a single answer that takes longer than the limit. A longer limit does not serve more people; more CPUs do. Problems the parser reads by itself are not held up.

## 7. Before the production backend opens

1. Owner acceptance of the release named in [Current state](../CURRENT_STATE.md), and permission to push it.
2. A server, DNS for `api.hoclieu.tech`, a certificate and a place for backups outside the server.
3. Section 6 on that server, including the client address check from section 3, step 6.
