# Geometric Symbol Contract (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Commits:** `13a9ec621`, `4393b2a90`, `7f83e52ae`  
**Primary implementation:** `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/planner.py`, `backend/app/simulation/construction/presentation_adapter.py`

---

## 1. Symbol Naming Defects Before Closure

The prior pedagogical/symbol audit identified four concrete issues in symbol assignment and Vietnamese text projection:

1. **Duplicate / Non-causal fallback symbols (`generic_fallback_symbol = 66` plans):** Multiple auxiliary objects could collide on fallback names (`H`, `O`, `(P)`, `d`) depending on unordered dict iteration rather than proof construction order.
2. **Given plane `(P)` collision:** Problems explicitly naming `"mặt phẳng (P)"` had auxiliary planes auto-assigned `(P)`, creating ambiguous two-plane notation.
3. **Concatenated/raw ID leaks & non-scalar goal readouts (`4393b2a90`):** Some hints contained concatenated primed labels (`A'B'C'`) without separators, raw machine IDs (`ln(...)`, `pt(...)`), or raw technical strings (`section:...`, `intersection_line:...`) inside `MEASURE_GOAL` text.
4. **Hardcoded / wrong base labels & doubled Vietnamese nouns:** Fallback prose hardcoded `"O"`, `"Δ"`, `"M"` or used `"đáy ABCD"` on triangular pyramids/prisms (`S.ABC`, `ABC.A'B'C'`), and template substitution occasionally produced doubled phrases (`"mặt phẳng mặt phẳng"`, `"đường thẳng đường thẳng"`, `"đoạn vuông góc SSM"`).

---

## 2. Causal Symbol Ownership Rules (`graph.py`)

`learner_display_names(proof_graph)` now assigns deterministic symbols ordered by **topological proof `birth_rank`** (`_compute_birth_ranks`):

1. **Given textbook symbol reservation:**
   - All `GIVEN_OBJECT` point labels and explicit premise points in the problem text are locked in the reserved point namespace before auxiliary allocation.
   - Single-letter given plane symbols such as `(P)`, `(Q)`, `(R)` extracted from `GIVEN_OBJECT` labels/facts are reserved before assigning auxiliary plane symbols, so auxiliary planes fall forward to Greek notation `(α)`, `(β)`, `(γ)` instead of colliding with given `(P)`.
2. **Typed per-object Pools & Uniqueness:**
   - Auxiliary points draw deterministically outside reserved points without reusing any existing point symbol (`duplicate_display_symbol_plans = 0 / 182`).
   - Auxiliary lines, planes, segments, sections, and spheres resolve through canonical geometric descriptions (`SM`, `(MNP)`, `(α)`) rather than hardcoded `"O"` or `"M"` assumptions.
3. **Vietnamese Mathematical Prose Normalization (`_normalize_vi_math_prose` & `4393b2a90` & `7f83e52ae`):**
   - Deduplicates adjacent mathematical noun prefixes (`"mặt phẳng mặt phẳng (α)"` -> `"mặt phẳng (α)"`).
   - Replaces raw `ln(...)`, `pt(...)`, `section:...`, and `intersection_line:...` strings in `MEASURE_GOAL` / hints with human-readable geometric descriptions.
   - Resolves projection feet strictly to `point3` objects (falling back to segment symbols without `point+segment` concatenation like `"SSM"`).

---

## 3. Verified Metrics (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`)

| Metric (Across 182 Evaluated Plans) | Baseline (`180` plans) | Post-Fix (`182` plans) |
|---|---:|---:|
| Duplicate display symbols across distinct objects | Not separately isolated; collided with `(P)` / `H` in symbol audit | **`0 / 182` plans** |
| Doubled Vietnamese nouns (`mặt phẳng mặt phẳng`, etc.) | Observed in `graph.py` template hints | **`0 / 182` plans** |
| Doubled projection segment prefix (`SSM`, etc.) | Observed in `EXP-B1b` Plan 1 | **`0 / 182` plans** |
| Wrong `"đáy ABCD"` on triangular base solids | Observed in `planner.py` hints | **`0 / 182` plans** |
| Non-scalar goal readout leaks (`section:`, `ln(`, `pt(`) | Observed in non-scalar goals | **`0 / 182` plans** |
| Generic fallback symbols (`(P)`, `(α)`, `d`, etc.) | `66` plans | **`59` plans** |

**Note on remaining `generic_fallback_symbol = 59`:** Auxiliary construction planes genuinely introduced as synthetic helper planes (without a three-point vertex triple) intentionally receive canonical Greek notation such as `(α)` or `(β)`. Unlike colliding `(P)` or raw machine IDs, `(α)`/`(β)` are valid Vietnamese THPT auxiliary plane names; the rubric still flags them under `generic_fallback_symbol` solely because the audit regex checks `(P), (Q), (R), (α), (β), d, d′, d″`.
