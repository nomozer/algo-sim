# Scientific Paper Research Evidence Matrix

**Paper (Vietnamese):** *"Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic."*  
**Paper (English):** *"Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning."*  
**Run ID:** `dynamic-construction-quality-closure` · **Policy Mode:** `AXO_MODEL2_ADVISOR_MODE = off` · **Live AI:** `0`

---

## 1. Strict Component Contribution Separation Table

| # | Component | What It Actually Does in Code | Empirical Evidence & Artifact | Boundaries / What We Do NOT Claim |
|---|---|---|---|---|
| 1 | **Symbolic Construction Planning** (`planner.py`, `operators.py`, `verifier.py`) | Goal-directed candidate generation + `DERIVED_RELATION` premise reuse + L0–L4 exact `Fraction`/Gram verification (`29` ops, `19` solved goal kinds). | `114/115` positive solved (`AUD-D03` fixed), `23/23` negatives safely refused, `182/182` plans (`2,236` steps) passed independent oracle (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`). | Does NOT solve `AUD-S05` or `EXP-B4_given_H` due to Session-1 parser (`LOCAL_PARSE_PARTIAL`); not general automated theorem proving across arbitrary Euclidean geometry. |
| 2 | **Deterministic Optimization** (`optimized-s2` in `policy.py`, `planner.py`) | Structural resource guard, cached operator results, duplicate plan skip, redundant root pruning. | Speeds mean planning time from `252.025 ms` (`M0 legacy`) down to `35.626 ms` (`7.07x`), reducing expansions `1,827 -> 1,684` across `114` solved cases (`SEARCH_PERFORMANCE_ABLATION.json`). | All `7.07x` baseline-to-S2 speedup belongs to deterministic search engineering, **NOT** Model 2 neural components. |
| 3 | **Neural Search Policy (Model 2 Offline Study)** (`Linear 86->1`, `MLP 86->32->1`, `MLP 86->64->32->1`) | Listwise scoring over `86`-dim label-invariant candidate/state features (verified `5/5` invariant under vertex renaming, `max_abs_diff = 0.0`). | Offline held-out (`17` states, `5` structural groups): `1.0000` top-1 vs `0.8235` heuristic baseline; 5-fold CV `0.9269` (Linear) / `0.9353` (MLP-32). Closed-loop: Linear reduces all-case mean to `26.537 ms` (`0.443 ms` inference/case), held-out `21.719 ms` (`11.667` exp vs `16.667`); MLP-32 `35.394 ms`; larger MLP-64-32 slows down to `57.279 ms` (`17.201 ms` inf overhead). | **Supporting & refuting evidence both reported:** `18` structural groups (`6` held-out closed-loop cases) is too small to establish broad generalization; larger MLP hurts wall-clock latency; auxiliary count (`203`) unchanged across arms; `MODEL2_PRODUCTION_ADOPTION = OFF`. |
| 4 | **Learned Plan Ranking** (`8`-dim Linear LtR) | Ranks candidate verified plans (`44` multi-plan cases, `39` train / `5` test). | Train top-1 `0.7692 -> 1.0000`; held-out `1.0000` for both default and learned (`MODEL2_TRAINING_AND_RANKING_RESULTS.json`). | Trained strictly on `SYNTHETIC_PREFERENCE_LABEL` heuristics (`reflects_real_teacher_ground_truth: false`); does NOT measure real educator preference. |
| 5 | **Pedagogical Presentation** (`graph.py`) | Causal `birth_rank` symbols preserving textbook `(P)` & vertices, 29-op Vietnamese templates, `derive_section_constituents`, composite decomposition, prose normalization. | Automated internal score improved `30.31 -> 30.77 / 32` across `182` plans; `0` doubled nouns, `0` `"SSM"` prefixes, `0` `"đáy ABCD"` on triangles, `0` non-scalar readout leaks, `0` undecomposed `section`/`circumsphere` steps, `58/58` distinct plan labels (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`). | `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED` (no classroom/teacher study conducted); `6` plans (`common_perpendicular_skew_lines` / `project_line_to_plane`) remain single-step; `missing_why_rationale = 68` plans; `generic_fallback_symbol = 59`. |
| 6 | **Scene3D Visualization** (`presentation_adapter.py`, `scene3d-semantic-policy.ts`) | Gated 1:1 `PresentationStepGraph` -> `Scene3D.formation.steps` projection + mobile responsive switcher & header control. | `0 / 182` backend step mismatches; `15 / 15` cases (`28 / 28` plans `max_delta = 0`) + `mobile_390x844 PASS` in zero-port Playwright Chromium (`FRONTEND_BROWSER_ACCEPTANCE.json`, `STEP_SCENE3D_SYNCHRONIZATION_REPORT.json`). | Offline Playwright mocks `/api/analyze` routes (`not_live_http_product_acceptance: true`); live HTTP / WebSocket server product routing & Full T3 await coordinated Session 1 integration. |

---

## 2. Explicit Evidence & Refutation Summary for Scientific Paper Framing

- **Supporting Evidence:**
  - Exact symbolic kernel + `optimized-s2` solves `114/115` curated spatial geometry benchmarks and refuses `23/23` invalid problems with `182/182` (`2,236` steps) verified by a completely independent rational/Gram oracle.
  - Vertex-renaming invariance holds `5/5` (`0.0` feature difference) in the `86`-dim representation and search expansions.
  - Ultra-lightweight Linear policy (`87` params, `0.443 ms/case`) avoids the inference-overhead bottleneck that slows down larger neural models (`MLP 86->64->32->1` at `17.201 ms/case`), achieving both faster held-out search (`40.307 -> 21.719 ms`) and lower held-out node expansions (`16.667 -> 11.667`).
  - Frontend gating preserves legacy scenes while guaranteeing `0`-delta synchronization across all `28` tested multi-plan views.
- **Refuting / Limiting Evidence (Threats to Validity):**
  - Independent structural diversity is bounded at `18` template-metric-goal groups (`150` decision states, `6` held-out closed-loop problems).
  - Across all `114` cases, Linear policy slightly increased total expanded nodes (`1,684 -> 1,727`) despite faster mean latency (`35.626 -> 26.537 ms`), and achieved zero reduction in auxiliary construction count (`203` across all arms).
  - Pure-Python neural inference overhead grows super-linearly enough (`17.201 ms` for `7,681` params) that any deeper network without native C/batched runtime hurts end-to-end latency on exact fast solvers.
  - Plan LtR labels are synthetic (`SYNTHETIC_PREFERENCE_LABEL`), and classroom pedagogical utility has not yet been externally validated (`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`).
  - `10` Dynamic-only verified cases and `5` Hybrid negative mismatches demonstrate unresolved boundaries between Dynamic Planner and Hybrid /4 before coordinated integration.
