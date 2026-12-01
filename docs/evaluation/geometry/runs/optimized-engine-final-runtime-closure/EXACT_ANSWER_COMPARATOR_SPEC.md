# Exact semantic answer comparator — `exact-answer-equivalence/1`

**Module:** `backend/app/simulation/construction/answer_equivalence.py` · **entry:** `compare_answers(hybrid_calls, hybrid_exact, planner_goals)`
· **used by:** `integration.plans_agree_with_authority`. That function serves three callers:
- the `/api/analyze` hook;
- the `analyze-text` envelope pairing;
- the experimental adapter.

## Role and authority

- **Hybrid (Registry/engine) is the answer authority.** The comparator only *reads* the two solvers' exact outputs. It
  never changes an answer, a fact, a Source Gate decision or an L0–L4 result.
- **Three states:**
  - `EQUIVALENT`: proved equal in the goal's own semantics. This is the only state that lets plans attach.
  - `NOT_EQUIVALENT`: proved different.
  - `UNKNOWN`: cannot decide.
- Both non-`EQUIVALENT` states keep attachment fail-closed: Hybrid is served without plans.
- An aggregate over several goals or plans takes the worst state: NOT_EQUIVALENT > UNKNOWN > EQUIVALENT.

## Goal identity (never position)

- Each Hybrid `ask_*` call maps to a goal family (`ASK_TO_FAMILY`).
  - Planner `segment_length` / `point_distance` map to `length`.
  - An unmapped `ask_*` makes the result `UNKNOWN`.
- **Operands are canonicalized:** a point label, or an unordered label set for a line (2 labels) or a plane (≥3 labels).
  - Labels are normalized: `′` becomes `'`.
  - Anything that is not a label becomes `raw`, which never matches.
  - For `length`, the identity is the unordered endpoint pair, whichever key spelled it.
- **Point–line distance:** Hybrid states it as `ask_length([X, F])`, where F is the `image` of its own verified
  `orthogonal_projection_line(point = X, line = two labels)`. Only that exact pair counts as `distance_point_line(X, line)`.
  - The foot of another point, the foot on another line, or a segment not starting at X all give `UNKNOWN` (tested).
- **Goal sets must be equal.** Any of the following is `UNKNOWN`:
  - a missing, extra or duplicate goal on either side;
  - an identity on one side that the other does not have.
- Numbers that line up only by position are rejected. Counterexample test: planner `[B→2, A→3]` vs Hybrid
  `[A→2, B→3]` is `NOT_EQUIVALENT`.

## Values

- **Lengths, areas, volumes:**
  - `dim` and unit symbol must be equal (`None`/`""` count as "no symbol"); otherwise `UNKNOWN`.
  - Each `coef` is parsed by the repository's dimensional exact-quantity algebra (`geometry.expression.parse_quantity_expr`
    + `evaluate_quantity`, the parser the Source Gate uses). There is no `eval` and no floats.
  - Equal `(sign, coeff², symbols)` gives `EQUIVALENT`; different gives `NOT_EQUIVALENT`. Examples: `1/2 = 2/4`,
    `√8 = 2√2`, `√2/2 = 1/√2`.
  - Outside the exact monomial domain (sums of radicals such as `2+√3`, π, more than 64 characters, unparseable input)
    the result is `UNKNOWN`.
- **Angles:**
  - Hybrid's `ask_angle_*` answer **is cos²θ** (engine: `cos²={coef}`).
  - The planner gives `cos_sq`, or on one path a degree text. Only 0°, 30°, 45°, 60°, 90° convert exactly; any other
    degree is `UNKNOWN`.
  - cos² determines θ only on [0°, 90°]: the **undirected** angle between two lines, a line and a plane, or two planes.
    These are `ANGLE_0_90_FAMILIES`, and their kernel measures are the squared `cos_sq_between_*`.
  - **cos²60° = cos²120°:**
    - A goal outside that registered domain (e.g. a dihedral angle in [0°, 180°]) is `UNKNOWN` even with equal cos².
    - A value outside the domain (120° for these goals) is malformed, so `UNKNOWN`.
    - Both cases are tested.
  - A cos² that is not an exact rational in [0, 1] is `UNKNOWN`.

## Not supported (and therefore `UNKNOWN`, never guessed)

- symbolic sums, π;
- unit conversion between different unit symbols;
- radians;
- directed angles;
- goals Hybrid states through constructions other than the point–line projection foot (e.g. a length to a foot on a plane).

## Evidence

- **Unit tests** (`backend/tests/geometry/test_answer_equivalence.py`, 46): accept3 regressions as typed data, domain,
  malformed, oversized, code-like input, identity, multi-goal, metamorphic.
- **Fault injections** each turn a test red:
  - adding a dihedral goal to the [0°, 90°] domain;
  - matching goals by position;
  - treating malformed input as equal.
- **Acceptance:** `EXACT_ANSWER_EQUIVALENCE_ACCEPTANCE` in `FINAL_MASTER_REPORT.md`, plus `receipts/comparator_acceptance_*.json`.
