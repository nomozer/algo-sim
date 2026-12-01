# Exact Arithmetic Robustness Closure Report (Phase C)

**Research Subject Commit:** `4066441fea770e5cdc5b2b2a7ff2082737f0b83a` (`tree=b2958bf18ab68d1fd774cfbfb5a0dc80df133b17`)  
**Status:** `EXACT_ARITHMETIC_ROBUSTNESS = CLOSED_VERIFIED`

---

## 1. Root Cause & Reproduction (`planner.py:1866`)

- **Location:** `backend/app/simulation/construction/planner.py` in `_goal_invalid_precondition` under `elif gk == "polygon_area":`.
- **Bug:** `area_val = MS.area_polygon([pts[pid] for pid in resolved_ids])` legitimately returns `Radical` (`a·√b`, e.g., `√3/4` for an equilateral triangle or non-orthogonal Gram metric), which intentionally disables `<`/`<=` comparison with `int` (`TypeError: '<=' not supported between instances of 'Radical' and 'int'`).
- **Historical Impact:** Caused **8** positive structured `polygon_area` problems (`F7`, `F8`, `F9`, `F13`, `F19`, `F20`, `F21`) to crash cleanly before expanding any state, producing **`8 × 3 = 24`** pre-expansion rollout-arm exceptions during Phase G2 collection.
- **Exact Fix Applied:** Uses existing exact sign utility (`app.simulation.geometry.radical as R`):
  1. Fail-closed domain check: if `not R.is_exact_number(area_val)` -> return `("UNSUPPORTED_CAPABILITY", "EXACT_SIGN_INDETERMINATE", ...)`.
  2. Exact sign check: `if R.sign(area_val) <= 0:` -> return `("DEGENERATE_CONSTRUCTION", "DEGENERATE_COLLINEAR_POINTS", ...)`.
  3. Zero `float(...)` coercion, zero global `Radical.__le__` mutation, zero silent exception catching.

---

## 2. Targeted Exact Algebraic Test & Comparison Audit (`Phase C2–C3`)

- **Number types tested:** positive/zero/negative `Fraction`, positive/zero/negative `Radical`, `π`-radical (`mu=1`), `bool` & `float` rejection, degenerate collinear vertices in equilateral Gram metric, non-orthogonal oblique Gram metric (`dot=1/3` -> `√2/3`).
- **Module-wide scan of `backend/app/simulation/construction/*.py`:** Inspected all `<= 0` / `< 0` / `area_polygon` / `Radical` call sites; confirmed remaining comparisons (`operators.py:162, 228, 237, 270, 352, 794`, `state.py:226`) strictly operate on `Fraction` (`M.dot`, `MS.distance_sq`, `M.norm_sq`) or `int`/`float` (`policy.py:484`, `invariance.py:215`).
- **Structured recovery:** All **8/8** crashed `polygon_area` cases now solve cleanly with `GOAL_VERIFIED` and pass L0–L4 strict replay (`0` implementation errors remaining across all `701` problems).
