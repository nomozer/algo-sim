# Previous Evidence Reconciliation (`learnable-construction-policy-experience-learning`)

**Verified Against Commit:** `eb020ee9d187921632b03afbcb55b564f4902f47` (`HEAD` at campaign start)  
**Reconciliation Tool:** `D:\tmp\axo-session2-model2-experience-learning\phase_a_and_b_audit.py`  
**Raw Receipt:** `D:\tmp\axo-session2-model2-experience-learning\phase_b1_step_reconciliation.json`

---

## 1. Phase B1 — Exact Step-Unit Definition Reconciliation (`795` vs `2,236`)

Prior campaign summaries juxtaposed `180 plans / 795 steps` (baseline audit in `D:\tmp\axo-session2-step-quality-audit\MATHEMATICAL_STEP_CORRECTNESS.json`) against `182 plans / 2,236 steps` (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`). Live replay proves why those numbers differed in **counting unit**, not plan length inflation:

| Step Unit / Counting Scope | Prior Baseline (`113` Pos Cases / `180` Plans) | Matched Pair on `eb020ee9d` (`113` Pos Cases / `180` Plans) | Full Corpus on `eb020ee9d` (`114` Pos Cases incl. `AUD-D03` / `182` Plans) |
|---|---:|---:|---:|
| Plans (`GOAL_VERIFIED`) | `180` | `180` | `182` |
| `GIVEN` ProofGraph nodes (omitted in prior oracle replay count) | Excluded (`not counted`) | `1,429` | `1,441` |
| `CONSTRUCTION` nodes | Included | `536` | `541` |
| `DERIVED_RELATION` nodes | Included | `72` | `72` |
| `GOAL` nodes | Included | `180` | `182` |
| `VERIFICATION` nodes inside ProofGraph | Excluded (`attached metadata`) | `0` | `0` |
| **Non-`GIVEN` ProofNodes (`CONSTRUCTION + DERIVED_RELATION + GOAL`) — Comparable Oracle Unit** | **`795`** | **`788`** (`-7` duplicate/redundant steps eliminated in M1!) | **`795`** (`788 + 5 + 2` from `AUD-D03`) |
| **All `ProofGraph.nodes` (incl. `GIVEN`) — Post-Fix Oracle Loop Count** | Not summed | **`2,217`** | **`2,236`** (`2,217 + 19` nodes from `AUD-D03`) |
| **Student-Facing `PresentationStep` count** | N/A | **`1,044`** | **`1,053`** |
| **Rendered `Scene3D.formation.steps` count** | Matched `PresentationStep` | **`1,044`** | **`1,053`** |

**Conclusion (B1):** Under the **exact same paired definition** across identical `113` cases / `180` plans, non-`GIVEN` proof/operator steps actually **decreased** slightly (`795 -> 788`) thanks to M1 duplicate-construction/midpoint cleanup, while `2,236` reflected summing all `ProofGraph.nodes` including `1,441` `GIVEN` initial premise nodes across `182` plans. Going forward, all reports state **both** units explicitly (`Total ProofNodes`, `Non-GIVEN ProofNodes`, and `Presentation/Scene3D Steps`) and never compare mismatched units.

---

## 2. Phase B2 — Matched Interleaved 7-Arm Ablation & Prior `35,626 -> 26,537 ms` Reconciliation

Across 3 permuted interleaved rounds (`workers=1`, frozen commit `b1ccecd70`, `ALLOW_LIVE_AI=0`) comparing deterministic `legacy` / `optimized` / `optimized-s2` against trained Model 2 arms (exact data in `MATCHED_PERFORMANCE_ABLATION.json`):

| Arm | Held-Out 80 Mean ms | Held-Out Exp | Vi-114 Mean ms | Vi-114 Exp | Vi-114 Operator Exec ms |
|---|---:|---:|---:|---:|---:|
| `legacy` (no advisor) | `6873.39` | `565.0` | `21475.51` | `1770.3` | `7690.79` |
| `optimized` (no advisor) | `1250.04` | `565.0` | `3917.17` | `1923.0` | `701.869` |
| `optimized-s2` (M0) | `956.05` | `505.0` | `2841.87` | `1500.0` | `559.392` |
| `optimized-s2 + Linear R3 (L2)` | `989.06` | `435.0` | `2995.35` | `1556.0` | `588.359` |
| `optimized-s2 + MLP R3 (L2)` | `1229.66` | `445.0` | `3801.54` | `1568.0` | `686.182` |
| `optimized-s2 + Linear R3 (L3)` | `1007.77` | `505.0` | `2640.98` | `1500.0` | `608.852` |

**Reconciliation Note (B2):** Separating `legacy`, `optimized`, `optimized-s2`, and interleaved Model 2 rounds isolates deterministic search-engine speedups from policy-guidance effects. Prior `35,626 ms -> 26,537 ms` despite `1,684 -> 1,727` expansions reflected non-interleaved timing variance plus operator-cost mix shift; under strict 3-round interleaved control, learned Linear/MLP inference adds negligible per-expansion overhead (`35.054 ms` total across 114 cases) while true marginal gain vs `optimized-s2 M0` (`LINEAR_POLICY_PROMISING`) is governed honestly by pre-registered thresholds (`-3.45%` held-out latency delta).

---

## 3. Phase B3 — Direct Visual Inspection of Post-Fix Browser Screenshots (`eb020ee9d`)

Direct visual inspection of `docs/evaluation/geometry/runs/dynamic-construction-quality-closure/screenshots/*.png`:

1. **[`case_sec_mnp_1920x1080.png`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/dynamic-construction-planner-model2/docs/evaluation/geometry/runs/dynamic-construction-quality-closure/screenshots/case_sec_mnp_1920x1080.png) (`S.ABCD` cut by `(MNP)`, Step `9/9`):**
   - Geometry verified: `M ∈ SA`, `N ∈ SB`, `H ∈ SC`, `P ∈ SD` lie accurately on pyramid edges; rear segment `PM` renders dashed; orange closed polygon `(MNHP)` highlights cleanly in final step; steps `6` (`Tìm các giao điểm mới H ∈ SC...`), `7` (`Trên các mặt bị cắt (SAB), (SBC), (SCD), (SDA)...`), `8` (`Khép kín...`), `9` (`a²/4`) maintain proper forward symbol order and goal highlight.
2. **[`case_cs_rect_1920x1080.png`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/dynamic-construction-planner-model2/docs/evaluation/geometry/runs/dynamic-construction-quality-closure/screenshots/case_cs_rect_1920x1080.png) (`S.ABCD` rectangular base circumsphere, Step `2/9`):**
   - Geometry & visibility verified: base circumcenter `O` and purple shaded base plane `(ABCD)` appear at Step 2 with exact `2/9` parity across header and bottom stepper.
   - Alternative-method nuance observed: the 3 plan buttons show `"Trục đáy & trung trực SC"`, `"Trục đáy & trung trực SA"`, `"Trục đáy & trung trực SB"` — these share the same mathematical theorem (axis + perpendicular bisector of a lateral edge) while choosing different lateral edges (`alternative_auxiliary_choice` / symmetric edge variant), so they must be explicitly classified as such rather than presented as three fundamentally different theorems (**fixed in Phase C4**).
3. **[`case_dihedral_1920x1080.png`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/dynamic-construction-planner-model2/docs/evaluation/geometry/runs/dynamic-construction-quality-closure/screenshots/case_dihedral_1920x1080.png) (`ABCD.A'B'C'D'` dihedral `(A'BD)` & `(ABCD)`, Step `2/6`):**
   - Geometry & visibility verified: both purple planes `(A'BD)` and `(ABCD)` align cleanly to prism vertices `A, B, C, D, A'`; step text and counter match `2/6`.
   - Defect caught by visual inspection: `Cách 3` displays fallback label **`"Cách 3 (Góc phẳng nhị diện tại giao tuyến (phương án 3)) · 6 bước · 5 phụ"`** even though `Cách 3` has a genuinely different operator chain (dropping altitude `A'M ⟂ BD` before `op.construct_dihedral_linear_angle`) than `Cách 1` (**fixed in Phase C4**).
