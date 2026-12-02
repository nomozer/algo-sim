# FINAL MASTER REPORT — Semantic Grounding, Local-First & Adaptive Construction (Phase 12)

- **Run:** `semantic-grounding-adaptive-construction` · WT3 `.superpowers/worktrees/simulation-intent-slm-recovery` · branch `feat/axo-coordinated-hybrid-integration`
- **Owner decision:** PHASE 11 → PHASE 12 (2026-11-28). Not merged into `main`, not pushed, not deployed, production `.env` untouched, no live Gemini call.
- **External AI calls in this phase:** `0` (`ALLOW_LIVE_AI=0`; netguard log empty, 0 non-loopback TCP connections of the backend tree in every HTTP run).
- **Status vocabulary:** PASS · FAIL · PARTIAL · BLOCKED · READY · ACTIVE · NOT_MEASURED.

## 1. Final candidate identity

| item | value |
|---|---|
| product commit (freeze rule `product-paths-excluding-test-only/1`) | `8a54d2d64` (CACHE 161 bump) |
| freeze commit / manifest | `afcaed146` → `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` (commit `74413dee9`), frozen in a clean detached worktree |
| measured system | `149` files, tree `a7f21dbe7746404bf54fb624799cafd8d5cc8b775b7e98e0b1ad005ff7cd400a` (148 + shipped Model 2 checkpoint) |
| `CACHE_VERSION` / lock | `161` / `semantic_environment_hash ca5005d5cfe24521…` (`backend/cache_identity.lock.json`) |
| Model 1 | `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, 396,704,736 B, SHA-256 `73f1484b…`; O0 (threads 6, max_tokens 256, cache_prompt, `compact_clause`) — no retrain |
| Model 2 | `axo-construction-policy@v3_s1` linear, 70 params, file SHA-256 `e3a7f42a…` (= `search-engine-optimization-model2-v3/MODEL2_VERSION_REGISTRY.json`) |
| candidate configuration | [`CANDIDATE_CONFIGURATION.env`](CANDIDATE_CONFIGURATION.env) |
| Full T3 subject | `6301273d8` (clean detached worktree) — see §7 |

Phase 12 commits: `ecc5abd0c` (Model 2 on the hook) · `8a54d2d64` (CACHE 161) · `afcaed146` (archive 160 manifest) · `74413dee9` (re-freeze) · `a49cf6f5d` (governance re-anchor + template refresh) · `6301273d8` (acceptance evidence) · final docs commit.

## 2. Defect found and fixed in Phase 12 — Model 2 never ran on `/api/analyze`

`integration._hook_work` (the construction worker behind `/api/analyze`) planned with advisor mode hard-coded to `"off"`. With `AXO_MODEL2_ADVISOR_MODE=trained_policy` the policy was **never loaded or called** on the product path. Consequences for earlier evidence (immutable; corrected here, see `docs/EVIDENCE_INDEX.md`):

- Phase 10 `INTEGRATED_RUNTIME_ACCEPTANCE.json` Part C ("parser+construction+Model 2" in Docker) ran M0 only; `model2_fault_fallback_ok` was vacuously true (no load was attempted).
- Phase 10 Part B wrote `ALGOSIM_NETGUARD_LOG`, but the netguard reads `AXO_NETGUARD_LOG`: its `netguard_blocked_external_calls = 0` is a count of a log nobody wrote (the guard itself was active via `PYTHONPATH`).
- The copied Tier D tool read `plan_count` but the hook writes `plans_count`: every earlier `multi_plan` count of that tool (local-first-cutover-acceptance, IP-3 arms) is 0 by construction.

Fix (`ecc5abd0c`): the hook uses the **server's** mode (a request still cannot raise it), returns `dynamic_construction.model2_policy` (`loaded`, `artifact_sha256`, `policy_calls`, `switch_or_fallback`, `m0_restart`; absent when off ⇒ default response unchanged), the checkpoint ships in `backend/app/simulation/construction/policy_artifacts/` (exact bytes via `.gitattributes -text`), a relative `AXO_MODEL2_POLICY_PATH` resolves from `backend/` (no `LOCALAPPDATA`, no Windows path), and the pin + controller env join the dynamic-construction cache suffix. Tests red before the fix: `test_dynamic_analyze_hook.py` (+6, inline and process worker, missing/corrupt artifact ⇒ exact M0 plans, cache separation).

## 3. Final configuration acceptance (real HTTP, IP-3, `ALLOW_LIVE_AI=0`)

Harness `tools/final_candidate_http_acceptance.py --env-file CANDIDATE_CONFIGURATION.env` (fresh uvicorn, throwaway SQLite, netguard + TCP sampler, independent `scene_oracle.py`), 188 IP-3 cases, 2 passes. Result `results/final_candidate_ip3_http.json`.

| gate | result | status |
|---|---|---|
| actual Model 1 inference | 41/140 positives invoked AxoV9 (`localSlmReady`, llama-server peak 911 MiB) | PASS |
| actual Model 2 execution | 99/99 attached plans loaded the pinned artifact; 54 searches called the policy, 70 calls total; 0 M0 restarts; 0 load failures | PASS |
| dynamic steps + exact verification | 99/99 attached with `answer_agreement = EQUIVALENT`; 15 multi-plan; attached only after L0–L4 + Scene3D + comparator | PASS |
| Hybrid answer authority | served set and answers identical to frozen Arm E except IP3NG06 (now refused — post-fix, §6) | PASS |
| positives correct served (G3 numerator) | 106/140 = 0.757 (Wilson 95 % ≈ [0.680, 0.820]) | G3 ≥ 0.95 **FAIL** (unchanged from Phase 7) |
| wrong-served positives | 0 | PASS |
| negatives refused | 43/44 raw; the one served is IP3NM11 (answer `0`, label error — §6) | PARTIAL (raw) / 43/43 adjudicated |
| out-of-scope decoys | 4/4 not served | PASS |
| cache | pass 2: 107 HIT, 76 uncached refusals, outcomes byte-identical | PASS |
| hidden external calls | netguard 0 · non-loopback TCP 0 · provider calls reported 0 | PASS |
| parser HTTP p95 ≤ 500 ms | 691.6 ms (DC + Model 2 on); Arm C 3 reps 610–889 ms | FAIL |
| Model 1 HTTP p95 ≤ 10 s | 5,908 ms this single rep; Arm C 3 reps 5,798 / 6,749 / 11,204 ms; Arm E 9,185 ms | PARTIAL (not robust across reps) |
| peak process-tree RAM ≤ 2 GiB | 1,186 MiB | PASS |

Companion probes (`results/final_candidate_route_probes.json`, `final_candidate_model1_unavailable.json`, `final_candidate_construction_routes_closed.json`):

- **Usage ledger:** guest — session bootstrap 401 → `MISSING_DIMENSION` 200 REFUSED (refunded) → SERVED (charged) → 402 `guest_trial_exhausted`. PASS.
- **Auth / admin:** `manage_admin.py --apply`/`--check` exit 0, admin login 200, `/api/admin/overview` 200. PASS — but see the pre-existing admin image defect below.
- **Image/scan:** identical under the source default and the candidate (401 without a session; 503 `LIVE_AI_DISABLED` for a student). No regression. PASS.
- **503 compatibility:** Model 1 runtime unavailable ⇒ parser cases still 200 SERVED, Model-1-required cases 503 `LIVE_AI_DISABLED` (infrastructure, not cached, not a math refusal), negatives 200 REFUSED. Source default `live` + `ALLOW_LIVE_AI=0` still answers 503 `LIVE_AI_DISABLED` before any work. PASS.
- **`AXO_CONSTRUCTION_ROUTES=off`:** no `/api/construction/*` route mounted (404). PASS.
- **Pre-existing defect (NOT introduced here, also on `main` `d482ae988`):** `POST /api/image/extract` as an **admin** returns 500 — `main.py::_cong_luot_thu` calls `Role(user.role)` and `Role` has only `student`/`teacher`. Not fixed in WT3: the main checkout has the owner's uncommitted admin/accounts work; the fix belongs there (`OPEN_ISSUES.md`).

## 4. Default adoption matrix

| switch | candidate config | source default after Phase 12 | decision | blocker(s) |
|---|---|---|---|---|
| `CACHE_VERSION` | 161 | **161 (changed)** | ADOPTED (owner-approved, identity verified: only `model1_semantic_fingerprint` and `hybrid_route_surface` moved, both explained) | — |
| Model 1 inference O0 | O0 | O0 (unchanged) | ADOPTED as-is | — |
| `HYBRID_ROUTE_MODE` | `local-first` | **`live` (kept)** | `LOCAL_FIRST_DEFAULT_CANDIDATE_READY` | real Gemini fallback acceptance NOT_MEASURED (no authorization); Linux llama.cpp Model 1 NOT_MEASURED (production is Linux Docker; without it local-first degrades to parser → provider); parser HTTP p95 FAIL |
| local-only replacement (G3) | — | not adopted | FAIL (0.757 < 0.95) | Source Gate generalization, student-natural coverage (20/40) |
| `AXO_DYNAMIC_CONSTRUCTION_MODE` | `experimental` | **`off` (kept)** | `DYNAMIC_CONSTRUCTION_DEFAULT_CANDIDATE_READY` | acceptance behind the real `live` provider route NOT_MEASURED; Linux container not re-measured with the shipped artifact |
| `AXO_MODEL2_ADVISOR_MODE` | `trained_policy` | **`off` (kept)** | `MODEL2_DEFAULT_BLOCKED` | on the real hook path (3 plans) `trained_policy` is SLOWER than M0 (p50 ×1.354, p95 ×1.102, identical plans); preregistration deviation (§5); depends on dynamic construction default |
| `AXO_CONSTRUCTION_ROUTES` | `off` | `off` | unchanged | — |

## 5. Model 2 — owner's mandatory checks

Post-hoc diagnostic: `backend/scripts/model2_controller_diagnostics.py` → `results/model2_controller_diagnostics.json` (labelled `POST_HOC_DIAGNOSTIC_NOT_A_SCORE`; the locked test3 numbers are not changed).

1. **k=0 vs preregistered k ∈ {2,4,8}.** The preregistration (`9f9830393`, 12:44) was **never amended**. `k=0` (and `first_plan_only=True`, `stall_expansions=24`, also not preregistered for G) entered through the selection grid inside `phase9_model2_research.py` (its docstring still says `{2,4,8}`). Selection on dev2 ran before test3 inside the same run (models written 14:09–14:10, test3 results 14:13:56), but the only written amendment (`MODEL2_ADAPTIVE_POLICY_SPEC.md`, `k ∈ {0,2,4,8}`) was committed at 14:14:25 — **after** test3 exposure. Whether test3 was touched by any earlier run: UNKNOWN (no artifact of one). Classification: `UNDECLARED_PROTOCOL_DEVIATION`; the G test3 result is **exploratory, not confirmatory**. The preregistered G (k ∈ {2,4,8}) was never evaluated on test3; on dev2 its p95 (13.2 / 17.1 / 16.1 ms) was worse than k=0 (10.5 ms) and than M0 for k=4/8 (15.6 ms).
2. **What k=0 does.** `planner.py` guides when `expanded_states > warmup_k`, and the counter is incremented before children are scored ⇒ k=0 scores the children of expansion 1. Measured: 109/120 test3 searches call the policy at k=0; 92 have more calls than at k=1 (362 vs 310 calls). **There is no M0 warm-up**; the honest name is "first-plan-guided C* with stall switch and M0 re-run", not "M0-first escalation".
3. **Speed-ups.** test3 first plan: p95 37.50 → 19.10 ms (ratio 0.5095, ≈1.96×), p50 ratio 1.0007 (none). Product set, first plan only (Phase 9): p95 9.33 → 8.97 ms (0.9618), p50 0.9651 (≈0.36 ms). **Product set on the real hook path (3 plans, default budget): p50 5.28 → 7.15 ms (×1.354), p95 530.5 → 584.5 ms (×1.102), mean 89.6 → 103.4 ms — slower**, 0 mismatches, 0 lost, plans identical.
4. **Multi-plan p95 192.44 → 218.19 ms.** Reproduced and larger over 5 interleaved reps: median-of-rep p95 291.96 → 439.34 ms, p50 9.48 → 13.82 ms, with **identical expansions and plans on every problem**. Mechanism: after the first plan the frontier is re-keyed to M0 and the remaining search is the same; the extra time is policy feature/scoring during the guided phase of budget-bound searches (stall switch at 24, no expansion saved), plus a full M0 re-run on the 3 searches the guided phase could not solve (the two largest tail rows). Systematic, not noise.
5. **Called on real HTTP / worker path.** Before `ecc5abd0c`: 0 calls (hard-coded off). After: §3 (99 loaded, 70 calls); worker `process` path covered by `test_hook_runs_the_server_trained_policy_and_reports_its_calls[process]`.
6. **Provisioning.** Checkpoint in the repo (and thus in the Docker image via `COPY app`), SHA-256 pinned by env, relative path resolved from `backend/` regardless of cwd (test with `chdir`). Loading inside a rebuilt Linux image: NOT_MEASURED in this phase.
7. **Missing / corrupt artifact.** `MISSING_MODEL_ARTIFACT` / `CHECKSUM_MISMATCH` ⇒ `loaded: false`, attached plans byte-identical to M0 (tests).
8. **Preservation.** V1–V4 models (52 files), 13 datasets, training receipts, ablations and the M0 baseline remain under `%LOCALAPPDATA%/axo-slm/model2-policy/` and in the committed registries; nothing deleted, no V5, no new campaign. Model 2 is **not** claimed to replace M0.

Corrective learning: Iter-2 improved dev2 p95 (16.96 → 12.66 ms), but dev2 also selected the configuration, and the selected G uses **v3_s1, not a corrective model** ⇒ no claim that corrective learning produced the candidate's gain.

## 6. Scientific integrity

- IP-3 frozen scores are unchanged (Arm B/C 106/140, negatives 42/44 raw). The Phase 12 run is a separate candidate measurement.
- **IP3NG06** (CMR proof goal) is refused after `12d78a2ac`: `POST_FIX_EXPOSED`, not a re-score.
- **IP3NM11** ("lăng trụ tam giác đều … cạnh đáy 3; khoảng cách từ E đến (F'GE)"): served `0`, correct for every height because E lies in the plane; the corpus label (`neg_missing_dimension`) is wrong. But the envelope carries **no invariance certificate** (arbitrary height 1). Probe of 7 variants: every height-dependent target (E′→(EFG), prism volume, A→(A′BC)) is refused `MISSING_DIMENSION`; only height-invariant ones are served (`0`, `3√3/2` for E→(FGG′), correct). Status: no wrong answer observed; **evidence gap** — invariance is enforced without an attached certificate (`OPEN_ISSUES.md`).
- Fact recall: entity/goal 41/41 on SLM-invoked cases; fact recall measured on part of the set, **21 cases UNKNOWN**.
- test3 families F16–F18 are synthetic unseen structural families; the oracle-fed product set (222) is exposed internal data. Neither is external independent evaluation (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`; protocol `INDEPENDENT_CORPUS_PROTOCOL.md`).
- Model 1 latency: in-process parser p95 41.5 ms and in-process Model 1 pooled p95 5,668 ms are **not** HTTP numbers; HTTP parser p95 742 ms (Phase 7) / 692 ms (here) and HTTP Model 1 warm p95 8,377 ms (Phase 7) / 5,908 ms (here, 1 rep).
- Linux Model 1 acceptance: NOT_MEASURED (runtime on disk is Windows-only).

## 7. Full T3, cache and freeze verification

- **Full T3** (`node scripts/full-gate.mjs`, clean detached worktree `D:/tmp/wt3-p12-t3` at `6301273d8`, frontend built first, PowerShell `D:\`, `ALGO_SIM_PYTHON=D:\tmp\claude-rc-venv\Scripts\python.exe`): **FULL_PRODUCT_GATE_PASS**, exit 0, 1,772 s — pytest 15,628 passed / 0 failed (8 skipped, 9 deselected, 13 xfailed), vitest 196/196 files, 2,329/2,329 tests, build PASS, thesis demo PASS, demo crash surface PASS; tree clean before and after ([`FULL_T3_REPORT.json`](FULL_T3_REPORT.json)). T3 does not run the `*.node-test.mjs` harnesses or browser gates.
- **Cache:** `lock_cache_identity.py --verify` PASS at 161; invalidation test `test_cache_semantic_grounding_v4_invalidation.py` red with the constants forced to 160, green at 161.
- **Freeze:** `freeze_evaluation_candidate.py --verify` PASS (149 files, `a7f21dbe…`); historical freeze CACHE 160 archived as `archive/wt3-EVALUATION_CANDIDATE-38cf91953.json`; `--verify-historical` PASS (governance tests). The four red governance tests were identity pins (cache 160→161 ×2, measured files 148→149, lineage core-file list) — re-anchored in `a49cf6f5d` with the exact file list, no assertion weakened. Templates K-1/R-1/S-2 re-bound, still `PENDING_OWNER_DECISION`.

## 8. Publication safety

See [`PUBLICATION_SAFETY.json`](PUBLICATION_SAFETY.json). The 12 historical publication exceptions are **not** self-approved; they stay `PENDING_OWNER_DECISION`.

## 9. Remaining blockers (owner)

1. Live Gemini fallback acceptance for `local-first` (needs explicit authorization + budget).
2. Linux llama.cpp Model 1 inference inside the Docker image (production platform).
3. Text coverage: G3 0.757 — Source Gate generalization and student-natural wording (20/40); needs an externally written corpus.
4. Dynamic construction behind the real `live` route.
5. Model 2: product-path slowdown; a confirmatory re-run of a preregistered controller on a fresh split would be needed before any default.
6. IP3NM11-class invariance certificates.
7. Admin `/api/image/extract` 500 (pre-existing, `main` too).
8. Publication: 12 historical entries (owner script); then the WT3 → `main` merge and push are separate owner decisions.

Reproducibility: [`RESEARCH_REPRODUCIBILITY_REPORT.md`](RESEARCH_REPRODUCIBILITY_REPORT.md) · machine summary: [`run.json`](run.json).
