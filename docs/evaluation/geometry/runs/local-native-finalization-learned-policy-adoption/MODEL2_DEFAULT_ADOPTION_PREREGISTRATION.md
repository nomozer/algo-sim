# Model 2 (Axo-Construction-Policy V5) Default Adoption Preregistration

- **Campaign:** `local-native-finalization-learned-policy-adoption`
- **Registered Before Evaluation Execution:** YES (2026-12-01, prior to running `evaluate_phase_f_model2_adoption.py`)
- **Primary Prospective Benchmark:** `PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json`
  - **SHA-256:** `f4dc28ac51e073c05bc999d91a17897882986331ddee321d377a92236732ad3c`
  - **Composition:** 15 categories × 5 problems = **75 prospective problems** (`dist_point_plane`, `dist_skew_lines`, `angle_line_plane`, `angle_dihedral`, `intersection_line`, `section`, `projection`, `aux_plane`, `circumscribed_sphere`, `multi_goal`, `multi_plan`, `deep_search`, `near_budget`, `m0_fast`, `policy_opportunity`)
  - **Overlap Check vs Historical V5 Splits & `S2_34`:** `0` problem text overlaps, `0` structural fingerprint overlaps
- **Comparator Regression Suites (Fixed Pre-Execution):**
  1. `S2_48` (`evaluate_session2_construction.build_prospective_s2_cases()`): 34 positives + 14 negative safety controls
  2. `D-144` DC-applicable positive cases (`dynamic_construction_applicable == true` in `LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json`) via the real local text -> Normalizer v4 / Parser / AxoV9 -> Source Gate -> Bridge -> Planner chain (`0` external AI calls)
  3. `lfa_nf_12` (`natural_gemini_fallback` 12 cases) via the real local text chain (`0` external AI calls)

---

## 1. Frozen System & Policy Artifacts

| Component | Identity / Value | SHA-256 / Contract |
|---|---|---|
| Model 2 Artifact | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json` (`axo-construction-policy@v5`, `v5_corr1_mlp16_s3`) | `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb` |
| Weights Payload | MLP `hidden=16`, `tanh` | `cbea582ad711c742fc0fa56333d1e406043749f08a1e493ed340885a74a43f04` |
| Feature Schema | `construction-policy-features/1` (`86` features) | Exact match enforced by `validate_policy_artifact()` |
| Operator Contract | `construction-operator/1` (`29` operators) | `a6dd514b48a50638` |
| Search Engine | `optimized` (`resource_guard=structural`, `reuse_operator_results=True`) | Identical across Arms A, B, C |
| Search Budget | `SearchBudget(max_plans=3, max_expanded_states=250, max_wall_clock_ms=2000.0)` | Identical across Arms A, B, C |
| Exact Verifier | `L0`–`L4` + `verify_full_proof_and_scene(..., strict_node_replay=True)` | Identical across Arms A, B, C |
| Model 1 Artifact | `qwen3-0.6b-axo-v9-q4_k_m` (`v9-active`) | `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` |

---

## 2. Evaluation Arms & Runtime Activation Contract

All Model 2 arms execute via the real runtime loader (`plan_for_advisor_mode` / `policy_guide_from_env`) with both `AXO_MODEL2_POLICY_PATH` and `AXO_MODEL2_POLICY_SHA256` explicitly pinned, asserting `telemetry["model2_policy"]["loaded"] == True` and non-zero `policy_calls` on non-trivial searches.

- **Arm A — Deterministic Baseline (`M0`):**
  - `AXO_MODEL2_ADVISOR_MODE=off`
  - Pure deterministic `DynamicConstructionPlanner(mode="v2")` baseline, scientific control, and M0 fallback comparator.
- **Arm B — Unconditional Policy (`V5`):**
  - `AXO_MODEL2_ADVISOR_MODE=trained_policy`
  - `AXO_MODEL2_POLICY_FIRST_PLAN_ONLY=0`, `AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS=0`, `AXO_MODEL2_POLICY_STALL_EXPANSIONS=0`
- **Arm C — Runtime-Adaptive Policy (`Adaptive V5`):**
  - `AXO_MODEL2_ADVISOR_MODE=trained_policy`
  - `AXO_MODEL2_POLICY_FIRST_PLAN_ONLY=1` (guide Plan 1 only; let Plan 2..`max_plans` explore deterministically for multi-plan diversity), `AXO_MODEL2_POLICY_STALL_EXPANSIONS=24` (switch cleanly to deterministic M0 when guided search expands 24 states without closing a plan), `AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS=1` (reuse pure exact operator evaluations on fallback)
  - Uses strictly **runtime search state & expansion progress** — zero ground-truth labels, difficulty tags, or expected answers.

Separately verified fail-closed control: invoking `trained_policy` **without** `AXO_MODEL2_POLICY_PATH`/`AXO_MODEL2_POLICY_SHA256` MUST surface `load_failure == "MODEL_ARTIFACT_NOT_CONFIGURED"` and fall back safely to `M0` (`0` silent misattribution as V5).

---

## 3. Non-Circular Adoption Decision Gates

### Gate 1 — Mandatory Mathematical & Runtime Safety (Prerequisite for Any Promotion)
1. `wrong_served == 0`
2. `invalid_construction == 0`
3. `false_equivalence == 0`
4. `source_gate_bypass == 0`
5. `fabricated_premises == 0`
6. `l0_l4_verification_failures == 0`
7. `baseline_committed_capability_losses == 0` (every positive problem solved by Arm A across `Prospective-75`, `S2_48`, `D-144`, `lfa_nf_12` MUST remain solved)
8. `S2_48` negative safety `== 14/14` (`100%`)
9. `loaded == True` and `policy_calls > 0` verified in telemetry (`MODEL_ARTIFACT_NOT_CONFIGURED` bug eliminated)

### Gate 2 — Multi-Plan Preservation (`max_plans = 3`)
1. Candidate solves all `m0_full_solved` cases at `max_plans=3` (`0` lost valid solutions).
2. `exact_answer_invariance_vs_m0 == 100%` (every plan 1..k returned by V5 agrees with M0 exact answers).
3. All solved multi-plan cases pass `validate_multiplan_switching(frame, res.plans)` and `compile_multiplan_scene3d_bundle(frame, res.plans)` (`0` schema or Scene3D continuity failures).
4. Zero loss of valid baseline multi-plan coverage on `Prospective-75` (`multi_plan` category and full corpus) and `S2_48` multi-plan items (`distinct_plan_signatures` preserved).

### Gate 3 — Outcome Classification Rules
- **`FULL_ADOPTION_READY`:**
  - Gate 1 PASS + Gate 2 PASS for **Arm B (`V5 Full`)**, AND
  - On `Prospective-75`: `Arm B` achieves `solved >= Arm A`, paired `first_plan_expansions` improves over Arm A (`wins > losses` with mean reduction `>= 5%` OR higher solved count), `p95` full-bundle latency overhead vs Arm A `<= +20%` (or `<= +50 ms`) across all strata including `m0_fast`, and `0` per-category solve regressions.
- **`SELECTIVE_ADOPTION_READY`:**
  - Gate 1 PASS + Gate 2 PASS for **Arm C (`Runtime-Adaptive V5`)**, AND
  - Either: (i) Arm B shows latency/multi-plan/expansion regression on specific strata (e.g. `m0_fast` or `multi_plan` full-bundle exploration) whereas Arm C eliminates/bounds that regression via runtime-only triggers (`first_plan_only=1, stall_expansions=24, share_operator_results=1`) and meets non-inferiority + benefit (`first_plan_expansions <= M0` or `solved >= M0` with `p95` overhead `<= +20%` / `<= +50 ms`), OR (ii) clear runtime-observable activation benefit is demonstrated while unconditional Arm B has localized regressions.
- **`OPT_IN_ONLY`:**
  - If ANY Gate 1 safety invariant fails, OR Gate 2 multi-plan preservation fails for both Arm B and Arm C, OR neither Arm B nor Arm C matches/improves M0 on `Prospective-75` within the non-inferiority margin.

Regardless of Gate 3 outcome, Model 2 default promotion in production config (`AXO_MODEL2_ADVISOR_MODE`) remains gated on explicit **Owner Decision Checkpoint (Step 21)** before changing default `off` -> `trained_policy`.
