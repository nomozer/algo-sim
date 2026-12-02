# SCIENTIFIC METHOD AND REPRODUCIBILITY REPORT (PHASE H)

- **Campaign:** `COORDINATED GEOMETRY INTEGRATION & LEARNABLE CONSTRUCTION POLICY DEVELOPMENT`
- **Baseline / Worktree Branch:** `feat/axo-coordinated-hybrid-integration` (`127087f67` product code pinned)
- **External AI Calls:** `0` (`ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE="local-only-scoped"`)

---

## 1. End-to-End Scientific Trace Verification (`M0` vs Opt-in `V5`)

The real E2E trace extraction recorded **10 paired execution scenarios (20 full traces total)** across exact Hybrid `/4` + Dynamic Construction (`M0` default vs `V5` opt-in `trained_policy`), documented in [CONSTRUCTION_EXECUTION_TRACES.json](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/CONSTRUCTION_EXECUTION_TRACES.json) (`schema_version="axo-construction-execution-traces/2"`, `sha256_prefix="cb0e94741f971ec0"`):

| Case ID | Category | Exact Answer | M0 Expanded | V5 Expanded | M0 ms | V5 ms | Best Plan Steps | Exact / L0–L4 Status |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `T01_PYR_DIST_PT_PL` | `distance_point_plane` | `a√2` | 10 | 10 | 31.309 | 34.064 | 3 | IDENTICAL / PASS |
| `T02_PYR_DIST_TRANSFER_D` | `distance_point_plane` | `a√2` | 22 | 22 | 36.363 | 35.632 | — | IDENTICAL / PASS |
| `T03_CIRCUM_S406_ORTHO_TETRA` | `circumscribed_sphere_polyhedron` | `9πa²` | 15 | 15 | 33.685 | 31.391 | 9 | IDENTICAL / PASS |
| `T04_CIRCUM_EV32_TRI_PRISM` | `circumscribed_sphere_polyhedron` | `a√21/3` | 15 | 15 | 38.044 | 38.526 | — | IDENTICAL / PASS |
| `T05_DIHEDRAL_BRACKET` | `dihedral_angle` | `cos²=1/2` | 6 | 6 | 28.091 | 33.719 | — | IDENTICAL / PASS |
| `T06_SKEW_LINES` | `distance_skew_lines` | `2a` | 9 | 8 | 27.449 | 26.527 | — | IDENTICAL / PASS |
| `T07_LINE_PLANE_ANGLE` | `angle_line_plane` | `cos²=1/2` | 1 | 1 | 4.175 | 3.903 | — | IDENTICAL / PASS |
| `T08_POLY_SECTION_MID` | `polyhedron_section` | `3a²√2/2` | 4 | 4 | 6.682 | 7.084 | — | IDENTICAL / PASS |
| `T09_AUX_PENDING_PROJ` | `auxiliary_projection` | `a` | 3 | 3 | 5.709 | 6.026 | — | IDENTICAL / PASS |
| `T10_MULTI_GOAL_VOL_DIST` | `multi_goal_volume_distance` | `q1=8a³/3, q2=a√2` | 10 | 10 | 36.485 | 37.685 | — | IDENTICAL / PASS |

Key trace observations:
1. **100% Answer Invariance & Algebraic Certification:** All `10/10` trace pairs produced exact answers identical to Hybrid `/4` and passed all verification levels `L0–L4` (`Graph schema`, `SPD Gram metric / Sylvester`, `algebraic operator re-execution`, `witness + exact Fraction/Radical`, `Scene3D cumulative continuity` with `0` issues).
2. **Closed Soundness (`T03_CIRCUM_S406_ORTHO_TETRA`):** Solved via `6` chained operators (`triangle_circumcenter -> line_perp_plane_through_point -> midpoint_segment -> plane_through_point_perp_line -> intersect_line_plane -> circumscribed_sphere_polyhedron`) over `14` proof nodes, `9` presentation steps, and `14` Scene3D objects to `9πa²`.
3. **Reduction Trace (`T06_SKEW_LINES`):** `V5` expanded `8` states vs `M0`'s `9` states (`26.527 ms` vs `27.449 ms`) while maintaining identical answer `2a`.

---

## 2. Model 2 V5 Attribution Methodology

- **Feature Contract:** `86`-dim `construction-policy-features/1` locked with `operator_contract_hash="a6dd514b48a50638"` ([MODEL2_FEATURE_SCHEMA.json](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/MODEL2_FEATURE_SCHEMA.json)).
- **Architecture:** `1`-hidden-layer `tanh` MLP (`hidden=16`, `1,409` parameters, weights `W1`, `b1`, `w2`, `b2`), pinned at [axo-construction-policy-v5.json](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json) (`sha256: bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, `weights_sha256: cbea582ad711c742fc0fa56333d1e406043749f08a1e493ed340885a74a43f04`).
- **Exact Local Feature Attribution:** Since `V5` is a non-linear `tanh` MLP rather than a linear model, decision attribution computes the exact first-order local input gradient contribution on standardized inputs $z_i$:
  $$\text{attr}_i = z_i \sum_{j=1}^{16} w_{2,j} \left(1 - h_j^2\right) W_{1,j,i}$$
  complemented by the secondary linear reference $w_i z_i$ (`exact_linear_w_times_z`).
- **Observed Decision Inspection (`T06_SKEW_LINES`, depth 0):** `op.common_perpendicular_skew_lines` scored `v5_mlp16_score = 3.577591` (with `secondary_linear_w_x_score = 1.522283`), decisively outranking `op.plane_through_line_parallel_line` (`v5_mlp16_score = -1.971211`, top negative `op=op.plane_through_line_parallel_line` attribution `-4.509662` vs linear `-5.757351`).

---

## 3. Reproducibility Artifacts & Hashes

All evaluation and policy artifacts carry cryptographic provenance and zero-leakage guarantees across train/dev/holdout splits:

| Artifact | Path / Identifier | SHA-256 (16-char prefix or full) | Role |
| :--- | :--- | :--- | :--- |
| Pinned Policy V5 | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json` | `bd190eae346bbe7b...f479abb` | Opt-in V5 corrective MLP-16 policy |
| Legacy Policy V3 S1 | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` | `e3a7f42ae956595a...7b442fa` | Preserved historical 69-dim artifact (fail-closed) |
| Model 1 GGUF | `AxoV9` (`axo-intent-typedfact-v9-q4_k_m.gguf`) | `73f1484b08b97ed2...ffc6cc35` | Preserved Vietnamese semantic parser |
| Feature Schema | `MODEL2_FEATURE_SCHEMA.json` | `ce4e7e03a7fa5231` | Locked 86-dim schema & invariance audit |
| Dataset Manifest | `MODEL2_DATASET_MANIFEST.json` | `5294b891bbec2b1f` | 280 train / 108 dev / 180 corr / 120 int-holdout / 196 struct-holdout (`0` leaks) |
| Training Report | `MODEL2_TRAINING_REPORT.json` | `d64ce2685a63c608` | 18 Round-1 candidates & selection metrics |
| Corrective Learning | `MODEL2_CORRECTIVE_LEARNING_REPORT.json` | `34488bdc5c34979f` | Round 1 (`177` groups) gain & Round 2 early-stop |
| Local Ablation Report | `MODEL2_LOCAL_ABLATION_REPORT.json` | `cc989733e676f14d` | Single-process paired `M0` vs `V5` (`424` eval problems, `0` regressions) & `AxoV9` preservation |
| Adoption Decision | `MODEL2_ADOPTION_DECISION.json` | `840292cf43687a84` | `PIN_V5_OPT_IN_KEEP_M0_OPTIMIZED_DEFAULT_OFF` |
| Soundness Report | `GEOMETRY_SOUNDNESS_CLOSURE_REPORT.json` | `b61e4dbbf5d9fac7` | Phase D `S4-06` & curved/polyhedron closure |
| Execution Traces | `CONSTRUCTION_EXECUTION_TRACES.json` | `cb0e94741f971ec0` | 10 paired `M0`/`V5` E2E proof/Scene3D/attribution traces |

---

## 4. Scientific Guarantees & Scope Honesty

- Planner search ([CONSTRUCTION_PLANNING_METHOD_SPEC.md](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/CONSTRUCTION_PLANNING_METHOD_SPEC.md)) is explicitly specified as **bounded goal-directed forward best-first search** within structural resource caps (`max_depth=8`, `max_expanded_states=250`, `max_wall_clock_ms=2000.0`), with **zero claims** of global completeness or backward chaining.
- Default production policy remains **`AXO_MODEL2_ADVISOR_MODE="off"`** (`M0` `optimized`), while **`V5` (`trained_policy`)** is pinned and reproducible via explicit opt-in or env selection.
- Local-native validation is mathematically verified against Exact Kernel & algebraic `L0–L4` witnesses; independent external `H-1` validation remains `NOT_MEASURED` (`GEMINI_API_CALLS=0`).
