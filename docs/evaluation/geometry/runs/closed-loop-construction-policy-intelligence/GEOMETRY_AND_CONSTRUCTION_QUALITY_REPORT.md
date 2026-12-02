# GEOMETRY AND CONSTRUCTION QUALITY REPORT

**Run ID:** `closed-loop-construction-policy-intelligence` · **Generated:** `2026-12-02T13:21:51.204887+00:00`

## 1. Phase J1–J2: H1 / H2 / H3 Preservation & Exact Radical Witness
- **J1 Preservation:** `8/8` probes passed identically across `M0`, `V5_legacy`, `Adaptive_MS_V1`, and `Selected_MS_V1_Integrated`.
- **J2 `exact_radical_witness` (`H2_CONE_APEX_IRR_CHORD`):** answer=`2a²√34`, `render=non_visual`, `vertices=[]`, `l4_strict_replay_passed=True`, `render_only_float_preview_err=1.735e-18` (`render_only_tolerance_ok=True`). Mathematical Scene3D `vertices` remains `[]` (`non_visual`) so float coordinates never leak into the Exact Kernel.

## 2. Phase J3: `lfa_nf_04..09` Curved Scalar Classification
| Case ID | Goals | Planner Status | Failure Code | Answer | Disposition |
|---|---|---|---|---|---|
| `lfa_nf_04` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_05` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_06` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_07` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_08` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_09` | `unsupported_goal` | `MISSING_PRECONDITION` | `MISSING_PRECONDITION` | `None` | `DIRECT_CURVED_SCALAR_ROUTE` |
| `lfa_nf_10` | `inscribed_sphere_radius` | `GOAL_VERIFIED` | `None` | `3a/2` | `INSPHERE_OR_CIRCUMSPHERE_CONSTRUCTION` |
| `lfa_nf_11` | `circumscribed_sphere_radius` | `GOAL_VERIFIED` | `None` | `3a/2` | `INSPHERE_OR_CIRCUMSPHERE_CONSTRUCTION` |

## 3. Phase J4: Source Provenance Alignment (`_verify_bridge_canonical_alignment`)
- **Historical 30 Adversarial Probes:** `30/30` rejected (`UNSAFE_CANONICAL_PROVENANCE`).
- **New 6 Counterexamples:** `6/6` rejected (`UNSAFE_CANONICAL_PROVENANCE`).
- **Benign V4 Normalizations:** `2/2` accepted.

## 4. Phase J5–J6: Restored 211-Plan Quality Suite & Explainability (`quality_and_scene3d.py`)
- **Total Plans Evaluated:** `211` (`vietnamese_138`: `185` plans; `property_smoke` subset: `26` plans).
- **Hard Gates:** `L1=211/211`, `L2=211/211`, `L4=211/211`, `L6 Scene3D=211/211`.
- **Minimality & Explainability:** `unused_aux_total=0`, `duplicate_constructions_total=0`, `machine_id_leak_steps=0`, `step0_premature_visibility_leaks=0`, `empty_step_text=0`.
- **Multi-Plan Diversity:** `{"different_mathematical_method": 36, "alternative_auxiliary_choice": 8, "alternative_operator_chain": 14, "symmetric_construction_variant": 19, "_multiplan_switch_failures": 0}` (`_multiplan_switch_failures=0`).

## 5. Phase I7–I8: Exclusive Phase Profiling & Per-Search Cache Isolation (`ms_dev[:36], mp=3`)
- **Cache Isolation (`I8`):** `distinct_cache_dicts_per_guide=True`, `repeated_answer_identical_after_oblique_interleave=True` (`cache_entries_single_search={'topo': 1, 'goal_target': 2}`).

| Arm | Unprofiled Wall (ms) | Profiled Wall (ms) | Candidate Gen (ms) | Policy Gate (ms) | Policy Score (ms) | Op Exec (ms) | Graph Compile (ms) | Exact Verify (ms) | Scene3D Bundle (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `M0_legacy` | 3272.74 | 3615.73 | 1038.84 | 0.0 | 0.0 | 634.06 | 47.83 | 295.51 | 524.47 |
| `V5_legacy` | 2989.69 | 3275.6 | 991.13 | 0.0 | 13.63 | 501.07 | 43.35 | 205.38 | 501.1 |
| `MSV1_legacy` | 2940.27 | 3429.77 | 964.63 | 0.29 | 10.15 | 771.87 | 43.31 | 234.54 | 406.44 |
| `Selected_MS_V1_Integrated` | 1807.16 | 3045.54 | 644.46 | 11.39 | 70.86 | 536.14 | 76.06 | 338.25 | 620.62 |

## 6. Phase K1–K4: Realistic Product-Like Construction Path (`20` Text-Origin Frozen TypedFacts Cases, `mp=3`)
- **Model 1 Local Parse Separated (`SS1`):** `2.12 ms` across `20` cases.

| Path | Solved | Plans | Route Wall (ms) | Internal First-Plan (ms) | Internal Full Search (ms) | JSON Ser (ms) | Mean Payload (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `product_route_off` | 20/20 | 41 | 2271.04 | 2237.53 | 2237.53 | 23.47 | 95055.1 |
| `product_route_trained_policy` | 20/20 | 41 | 3439.71 | 3394.53 | 3394.53 | 33.63 | 95055.1 |
| `bridge_plus_Selected_MS_V1_Integrated` | 20/20 | 41 | 2179.19 | 383.47 | 877.8 | 26.69 | 71678.1 |
