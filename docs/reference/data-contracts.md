# Data Contracts & API Reference

> Concise index of active backend schemas, frontend build provenance, and REST endpoints. Authoritative geometry/kernel specifications live in [`../architecture/README.md`](../architecture/README.md).

## 1. Core Pipeline Contracts

- **`TypedFactNext /2` (`typed-fact-next/2`):** Structured extraction schema emitted by Model 1 (`backend/app/ai/typed_fact_next.py`) with verbatim source quotes and verified through `typed_fact_next_bridge.py::bridge_v2`.
- **`Hybrid /4` (`hybrid-route-d-simulation/4`):** Response contract from `backend/app/ai/adapter4_route.py` combining verified exact quantities, `ProofGraph`, `PresentationStepGraph`, and `Scene3D`.
- **`RequestContract` (`COMPATIBILITY_REQUIRED`):** Internal deterministic IR verification contract inside `backend/app/simulation/semantic_program/route.py::verify_and_compile` (not an LLM output).
- **`semantic-presentation-contract/1` & `construction-scene3d-bridge/4`:** Lifecycle contracts for `visibility_lifecycle`, `hide_after_step`, `reappear_steps`, `active_goal_groups`, `stepVisualRoles`, witness-only objects, and 3-tier non-repetitive step descriptions.
- **Student Answer Projection (`response_projection.py`):** Strips certified numeric answers from initial Student Mode A views and shared `/s/<share_id>` links while keeping Mode B / Teacher / Admin access gated by RBAC.

## 2. Primary Backend HTTP Surface (`backend/app/main.py` & Routers)

| Group | Endpoints | Auth / Role Notes |
|---|---|---|
| Health & Diagnostics | `GET /api/health`, `GET /api/diagnostics/runtime`, `GET /api/diagnostics/semantic` | `/api/diagnostics/*` gated to Admin (or diagnostics token) when `EXPOSE_RUNTIME_DIAGNOSTICS=0` |
| Geometry Analysis | `POST /api/analyze`, `POST /api/input/prepare`, `POST /api/image/extract` | Image vision disabled fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` in `local-only-scoped`; `.docx`/text `.pdf` extract cleanly |
| Authentication | `POST /api/auth/{register,login,logout,password,forgot-password,verify-recovery-code,reset-password,activate,verify-email}`, `GET /api/auth/{me,recovery-status}`, `PATCH /api/auth/profile` | HttpOnly cookie `algosim_session`, CSRF Origin/Sec-Fetch-Site protection, rate limited |
| Student Workspace | `/api/history` (list/create/patch/delete), `/api/saved` (list/save/open/delete/illustrations), `/api/shares` (`GET /api/shares/{share_id}`) | Deleting history preserves saved simulations and `/s/<share_id>` shares |
| Teacher Step Editor | `POST /api/simulation/steps/edit`, `POST /api/simulation/steps/cancel`, `GET /api/simulation/sessions/{id}/state`, `POST /api/simulation/feedback/{id}/approve`, `GET /api/simulation/feedback/status` | RBAC `teacher`/`admin`; every edit is re-verified by the Exact Kernel before it is applied (see [Step edit outcomes](#step-edit-outcomes)) |
| Controlled VACL (`isolated_test`) | `GET /api/simulation/vacl/status`, `POST /api/simulation/vacl/feedback/b7b-edit` (`teacher`/`admin`); `GET /api/simulation/vacl/audit`, `POST /api/simulation/vacl/cycles/run`, `POST /api/simulation/vacl/rollback` (`admin` only) | Strictly RBAC-gated, `Cache-Control: no-store`, zero-PII HMAC actor digests, rejects forged client assertions/role claims (`403`), zero-I/O `503` on mutating endpoints when `VACL_MODE=off`; protects shipped `v5_shipped` & frozen `Rel98`/`H-1` |
| Admin | `GET /api/admin/overview`, `GET/POST/PATCH/DELETE /api/admin/users*`, `PUT /api/admin/settings`, `/api/admin/export/*` | Strictly `admin` role |

> **v1.0 Scope Note:** Dedicated multi-student classroom/assignment HTTP endpoints (`classrooms`, `assignments`) are retired from HTTP routing (`404`); Teacher workflows in v1.0 cover Teacher authentication, answer view, Step Editor, and simulation sharing.

### Analysis failures and client compatibility

| Condition | Public behavior |
|---|---|
| Missing or ambiguous geometry data | `insufficient_specification`, with a reason such as `MISSING_DIMENSION`, `UNDERDETERMINED_POINT` or `AMBIGUOUS_FACT` |
| Inconsistent facts or degenerate geometry | `geometry_generation_failed`, with a reason such as `INCONSISTENT_FACTS`, `DEGENERATE_SOLID` or `LINES_NOT_SKEW` |
| Source verification gap | `verification_gap` |
| Outside the domain, or an unavailable operation | `GATE_OUT_OF_SCOPE` with `status="unsupported"` for the domain gate. `capability_gap` for an unavailable operation within the domain. |
| Infrastructure failure | HTTP `502`, `503` or `504` with `Cache-Control: no-store` and no cache write |

A history refresh (`/api/history/{history_key}/refresh`, `/api/history/refresh-local`) costs no trial or daily quota, so it only rebuilds a problem this server has solved before. Anything else is returned unchanged with `status="preserved_legacy"`, `reason="NOT_SOLVED_BEFORE"`; the reader solves it through `/api/analyze`, which counts.

Two construction searches run at the same time in one process. `/api/analyze` waits up to 3 seconds for a free slot; after that it still answers, with the direct construction steps and one plan. `/api/simulation/construction/*` answers `503` at once instead of waiting.

Teacher-step requests use `X-Axo-Client-Session`. Browser auth and save flows use `axo_auth_sync_v1`, `axo_intended_destination_v1` and `axo_pending_auth_save_v1`. These literals identify the HTTP session scope and persisted or cross-tab browser data. Internal TypeScript names can change while their values stay fixed.

### Step edit outcomes

A teacher's edit goes through the Exact Kernel first; feedback handling never changes that verdict.

| What the edit does | Editor | What VACL records |
|---|---|---|
| Says the same step in other words | Applied | Same method, no preference |
| Uses another helper that later steps rely on, moves nothing else, and is not named by the problem | Applied | Valid method, queued for sample extraction |
| Changes something the problem defines, or anything later steps or the goal rely on | Original scene kept, the edit is withdrawn on the server | Diagnostic only |
| Breaks a dependency, a perpendicular or the centre of a sphere | Refused (`422`, for example `DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN`) | Negative evidence only |

- The client sends `problem_text`. Without it the server assumes the problem defines the edited object.
- Two teachers who choose different valid methods, even opposite ones, are both kept; `relation_to_prior` only describes how they relate. One teacher can never remove another teacher's feedback.
- A contradiction exists only between samples the server verified itself: opposite preferences for the same construction state are both set aside (`CONFLICT_QUARANTINED`) until one of them is withdrawn. Identical samples count once.
- At most 25 eligible edits per teacher count in 24 hours (`RATE_LIMIT_EXCEEDED` beyond that); refused and withdrawn edits do not use up the limit. A separate cap of 250 submissions stops abuse.
- Queued edits are planned and verified again on the server when a training cycle starts, so a teacher never waits for training. Preference pairs come from measured construction cost, not from the teacher's opinion; methods of equal cost give no pair (`ALL_CANDIDATES_COST_EQUIVALENT`).
- Feedback stops counting, and its stored problem text is cleared, when the teacher undoes or replaces the edit, a reviewer rejects it, or the account is deleted. The server checks this against the main database before a cycle trains and again before it decides, so a withdrawal made while VACL was off, or while a model was being evaluated, still holds. A pseudonymous record of the decision is kept.
- A withdrawal is final for that submission. If a reviewer approves it later, or the teacher undoes the edit that replaced it, training still leaves it out; sending the edit again counts as a new submission.
- If feedback is withdrawn after a model learned from it, the next cycle first rolls the isolated registry back to a model that did not (`TRAINING_FEEDBACK_WITHDRAWN`).
- A candidate is not promoted if feedback it was trained on was withdrawn during the cycle (`FEEDBACK_CHANGED_DURING_CYCLE`), if the active model changed (`STALE_GENERATION`), or if nothing new was learned since the last promotion (`NO_NEW_FEEDBACK_SINCE_PROMOTION`).
- `ALGOSIM_VACL_SECRET` signs receipts and turns accounts into pseudonyms. Edits made in the editor survive a change of it, because each has its own row in the main database. Feedback sent straight to `/vacl/feedback/b7b-edit` has none, so after a change it can no longer be matched to an account and the next cycle withdraws it (`SENDER_UNKNOWN`). Without a secret, a development server makes a new one at every start.

## 3. Frontend Build Provenance (`dist/build-provenance.json`)

Each Vite production build emits `/build-provenance.json` containing `git_sha`, `branch`, `cache_version`, `app_version`, and `built_at_utc` (`must-revalidate` in `frontend/vercel.json`) for independent live frontend verification.
