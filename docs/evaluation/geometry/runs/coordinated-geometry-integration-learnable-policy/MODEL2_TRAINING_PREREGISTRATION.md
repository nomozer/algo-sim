# Model 2 V5 Training, Corrective Learning & Local Ablation Preregistration

- **Campaign:** `COORDINATED GEOMETRY INTEGRATION & LEARNABLE CONSTRUCTION POLICY DEVELOPMENT`
- **Locked Date (UTC):** Pre-dataset generation & pre-holdout evaluation (`2026-12-01`)
- **Feature Schema:** `construction-policy-features/1` (`86`-dim, `operator_contract = a6dd514b48a50638`) — locked after `audit_dev` collision/calibration check in [`MODEL2_FEATURE_SCHEMA.json`](MODEL2_FEATURE_SCHEMA.json).
- **Isolated Data Root:** `%LOCALAPPDATA%\axo-slm\model2-policy\v5_integrated\` (historical `V1–V4` directories and `axo-construction-policy-v3_s1.json` stay untouched).
- **External AI Calls:** `0` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_KEY` unset).

---

## 1. Non-Leaking Split Architecture & Scope Disclaimers

All problems span the integrated solid generators and all `17` sampleable dynamic goal kinds (including `circumscribed_sphere_radius`, `circumscribed_sphere_surface_area`, `circumscribed_sphere_volume`, `construct_section`, `construct_intersection_line`, `distance_skew_lines`, `angle_plane_plane`, `section_area`, `midpoint_distance_plane`, plus multi-goal queries at `25%` rate where applicable).

| Split Name | Role | Families | Target Count / Seed | Selection / Tuning Access |
|---|---|---|---|---|
| `train` | Supervised listwise training | `F1_cuboid`, `F2_square_prism`, `F4_square_pyramid_perp_edge`, `F5_rect_pyramid_perp_edge`, `F10_rhombus_pyramid_perp_edge`, `F12_cube`, `F15_rect_pyramid_perp_second_vertex` | `280` (`40`/fam), seed `20261201` | Training only |
| `dev` | Architecture & hyperparameter selection + Round 1/2 stopping gate | `F6_right_tri_pyramid_perp_edge`, `F8_regular_square_pyramid`, `F11_right_tri_prism` | `108` (`36`/fam), seed `20261202` | Selection & early-stop gate only |
| `corrective_dev` | Policy failure collection & verified corrective group extraction | `F1_cuboid`, `F4_square_pyramid_perp_edge`, `F6_right_tri_pyramid_perp_edge`, `F8_regular_square_pyramid`, `F11_right_tri_prism`, `F21_square_pyramid_perp_second_vertex` | `180` (`30`/fam), seed `20261203`, filtered for **0** fingerprint & exact-text overlap against all other splits | Corrective rounds only |
| `frozen_internal_holdout` | Unseen-family internal evaluation (`locked before evaluation`) | `F13_regular_hex_pyramid`, `F14_regular_hex_prism`, `F19_rhombus_pyramid_perp_second_vertex` | `120` (`40`/fam), seed `20261204` | Single final read-only eval |
| `structural_holdout` | Structurally distinct held-out triangle/trapezoid/rhombus families | `F3_regular_tri_prism`, `F7_equilateral_pyramid_perp_edge`, `F9_regular_tri_pyramid`, `F16_rhombus_prism_right`, `F17_right_trapezoid_pyramid_perp_edge`, `F18_right_trapezoid_prism_right`, `F20_right_trapezoid_pyramid_perp_second_vertex` | `196` (`28`/fam), seed `20261205` | Single final read-only eval |

**Honest Generalization Boundaries:**
1. Every split has **zero** `structural_fingerprint` overlap with `frozen_internal_holdout` or `structural_holdout`, and **zero** shared families between `train`/`dev`/`corrective_dev` and `frozen_internal_holdout`/`structural_holdout`.
2. These datasets come from AXO's internal synthetic generator; **neither** `frozen_internal_holdout` **nor** `structural_holdout` is claimed as external independent textbook benchmark **H-1** (which remains `NOT_MEASURED`), and no `test3`/`test4` blind claim is made.

---

## 2. Candidate Architectures, Objectives & Multi-Seed Selection

All training uses pure Python listwise softmax cross-entropy with standard score normalization computed strictly on `train` (or `train + verified_corrections` per round) and Adam (`l2 = 1e-4`, `epochs = 35`):

1. **Sparse Linear Ranker (`hidden = 0`, `87` params):**
   - Config grid: `lr in {0.01, 0.005}`, `ctg_temp in {0.0, 0.5}` across seeds `{1, 2, 3}` (with `score_candidates_fast` zero-allocation runtime support).
2. **Small 1-Hidden-Layer Tanh MLP (`hidden = 16`, `1,409` params):**
   - Config grid: `lr in {0.005, 0.003}`, `ctg_temp = 0.5` across seeds `{1, 2, 3}`.
3. **Checkpoint Selection Rule (strictly `dev`-only):**
   - Pick best Round 1 (`R1`) model/config/seed maximizing `dev` search quality (primary: `dev` first-plan mean expansions; tie-breaker: `dev` tight-budget@4 solve rate then lowest `dev` `listwise_loss`, with 100% `L0–L4` & exact-answer invariance). Held-out splits are **never** inspected before `R1` and Corrective models are finalized.

---

## 3. Bounded Corrective Learning Protocol (`<= 2` Rounds)

1. **Round 1 Corrective:** Run `R1` (`beta = 0.5`) vs `M0` on `corrective_dev`, collect search trees (`M0` union `R1`), attribute policy-only failures (`REJECTED_INVALID` ranked first or non-preferred/detour ranked first when a verified shortest-continuation `PREFERRED_VERIFIED` candidate exists in the same state), and extract deduplicated `verified_correction` groups.
2. **Bounded Balanced / Proximal Update:** Train candidate corrective checkpoints from `R1` weights (fine-tune `lr = 0.003`, `epochs = 20`) and fresh init (`ctg_temp = 0.5`) with bounded corrective weight `1x` (no unbounded duplication), testing across seeds `{1, 2, 3}` strictly on **`dev`**.
3. **Early-Stop Rule:** If Round 1 Corrective fails to beat `R1` reproducibly on `dev` (`dev` mean first-plan expansions OR tight-budget@4 AND `listwise_loss`), stop immediately without executing Round 2; otherwise perform at most Round 2 on residual `corrective_dev` policy errors and select winner solely on `dev`.

---

## 4. Matched Local Ablation Protocol & Adoption Gates

All ablation arms run on identical integrated `29` operators, identical `optimized` search engine (`AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `structural_guard`, `reuse_operator_results=True`, `skip_duplicate_plan_verification=True`, `prune_redundant_root_actions=True`), `ALLOW_LIVE_AI = 0`, separate from any Model 1 or engine-level benchmark:

- **Arm A:** `M0` (Deterministic baseline, `AXO_MODEL2_ADVISOR_MODE=off`)
- **Arm B:** `V5_R1` (`trained_policy`, best `dev`-selected R1 checkpoint, `beta=0.5`)
- **Arm C:** `V5_Corrective` (`trained_policy`, post-corrective checkpoint selected on `dev`)
- **Arm D:** `V5_Selective_Gate` (best V5 checkpoint + runtime selective gate `adaptive_post_filter=True, m0_ambiguity_margin=0.6, warmup_m0_expansions=1, max_call_ms=3.0` on exact same `optimized` engine)

### Metrics & Statistical Reporting
Reported separately on `dev` (`n=108`), `frozen_internal_holdout` (`n=120`), and `structural_holdout` (`n=196`):
- Exact answer invariance vs `M0` (`%`), `L0–L4` verification pass rate (`%`)
- First-plan expansions (`mean`, `p50`, `p95`, `p99`), full-budget expansions, tight-budget solve rates (`B ∈ {2, 3, 4, 6, 8, 12}`)
- Policy latency overhead (`ms`, `p50`, `p95`, `p99`)
- Paired `1,000`-resample bootstrap 95% confidence interval for mean expansion difference `(Arm - M0)` and paired sign/Wilcoxon two-sided p-value.

### Adoption & Non-Auto-Promotion Rules
- Exact answer invariance MUST equal `100%` and `L0–L4` failures MUST equal `0`.
- Pin winning V5 model (`axo-construction-policy-v5.json`) for reproducible opt-in research (`AXO_MODEL2_ADVISOR_MODE=trained_policy`).
- **Source default `AXO_MODEL2_ADVISOR_MODE` MUST remain `"off"`** unless ALL held-out splits show statistically significant, practically meaningful search/latency improvement without any wall-clock regression on `optimized` M0 (`OPT_DEFAULT_PRESERVED` if overhead > benefit or gains are marginal).
