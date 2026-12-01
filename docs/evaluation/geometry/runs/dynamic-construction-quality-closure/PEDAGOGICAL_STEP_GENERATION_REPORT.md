# Pedagogical Step Generation Report (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Commits:** `13a9ec621`, `4393b2a90`, `7f83e52ae`  
**Audit scope:** Internal automated pedagogical rubric (`0–32` across 8 criteria) over all `182` verified plans across the `138`-case corpus (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`).

---

## 1. Improvements Implemented

1. **Explicit Vietnamese Templates for All 29 Dynamic Operators (`graph.py`):**
   - Eliminated legacy `"và kiểm chứng điều kiện tồn tại."` fallback narration across all 29 operators (`generic_fallback_text_steps: 32 -> 0`).
   - Added causal `"để..."` / `"vì..."` explanations for projection, orthogonal transfer, dihedral linear angles, skewed-line perpendiculars, and circumsphere axis intersections.
2. **`DERIVED_RELATION` Premise Reuse Narration (`graph.py`):**
   - Added dedicated learner narration explaining *why* an already-present geometric object (midpoint, altitude foot, base center, planar perpendicular witness) satisfies the target perpendicular or projection condition without re-drawing it.
3. **Non-Scalar Goal Readout Sanitization (`4393b2a90`):**
   - `construct_section` and `construct_intersection_line` goal steps summarize the verified polygon / intersection line in Vietnamese notation instead of printing `section:...`, `intersection_line:...`, `ln(...)`, or `pt(...)`.
4. **Coordinated Continuous Narration (`construction_continuity.py` + `presentation_adapter.py`):**
   - Preserved `step_summary` metadata (`target`, `method`, `key_relation`, `next_use`, `conclusion`) alongside cleaned `learner_text` and `method_label` badges per alternative plan.

---

## 2. Internal Automated Rubric Results (Before vs After)

| Criterion / Metric | Before (`180` plans) | After (`182` plans) | Delta / Notes |
|---|---:|---:|---|
| Mean total rubric score (`/ 32`) | `30.31` | **`30.77`** | `+0.46` (with 2 extra `AUD-D03` plans) |
| Min rubric score (`/ 32`) | `28` | `27` | Honest lower bound under stricter `composite_other_single_step` & `zero_object_construction_step` checks |
| Generic fallback text steps | `32` | **`0`** | Completely eliminated |
| Non-scalar goal readout leaks | Present | **`0`** | Completely eliminated |
| Doubled Vietnamese nouns | Present | **`0`** | Completely eliminated |
| Doubled projection prefixes (`SSM`) | Present in `EXP-B1b` | **`0`** | Fixed in `7f83e52ae` |
| Undecomposed `section`/`circumsphere` black-box | Merged in `67` total composite smells | **`0`** | All `section` & `circumsphere` plans decomposed; `6` plans remain on `op.common_perpendicular_skew_lines` / `op.project_line_to_plane` |
| `missing_why_rationale` (plan count / step count) | `84` plans | `68` plans (`119` steps) | Reduced; remaining steps mostly concise relation citations (`ESTABLISH_RELATION` / helper segments) without explicit lexical markers (`vì`/`để`) |
| `generic_init_bundle` | `43` plans | `43` plans | `INIT_GIVEN` still bundles all initial solid objects when solid has `> 8` initial entities |

---

## 3. Threats to Validity & Boundary Statement

- **`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`:** The `30.77 / 32` score is produced solely by an automated rule-based internal rubric inside `run_post_fix_evaluation.py`; no human high-school mathematics teacher panel, classroom comprehension study, or external student evaluation was conducted in this campaign.
