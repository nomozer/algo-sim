# Exact Arithmetic Domain Closure Report (`Cycle 1`)

- Generated UTC: `2026-12-04T01:51:12.042151+00:00`
- Target Fix: `backend/app/simulation/geometry/radical.py` (`_extract_square_parts` + `sqrt_rational`)
- `MAX_RADICAND`: `1000000000000` (preserved)

## Root Cause & Fix Summary

Previously `sqrt_rational(p/q)` multiplied `p * q` before extracting square factors (`radical(Fraction(1, q), p * q)`),
causing exact rationals like `702939169 / 44100 = 26513^2 / 210^2` (`p * q = 30999617352900 > 10^12`) to raise `RadicalDomainError`
despite having reduced radicand `1`. Factoring `p` and `q` independently into `(root, squarefree)` before forming `p_sf * q_sf`
reduces all large square-scaled rationals cleanly inside the exact domain while keeping genuine square-free integers `> 10^12` fail-closed.

## Exact Algebraic Verification

- `sqrt(702939169 / 44100)` -> `26513/210`
- `sqrt(7 * 100003^2 / 11^2)` -> `100003√7/11`
- `sqrt(12 / 25)` -> `2√3/5`
- `sqrt(0)` -> `0`
- Square-free `10^12 + 39` refused (`RadicalDomainError`): `True`
- Negative `-1/4` refused (`RadicalDomainError`): `True`

## `AGCI_RARE_H3_00..05` Paired Replay Results

| Case | Optimized Status | Deep-Prereq Status | Plans Valid | Expanded (Opt / Deep) |
| --- | --- | --- | --- | --- |
| `AGCI_RARE_H3_00` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `1/1` | `2 / 2` |
| `AGCI_RARE_H3_01` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `1/1` | `2 / 2` |
| `AGCI_RARE_H3_02` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `3/3` | `47 / 38` |
| `AGCI_RARE_H3_03` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `1/1` | `2 / 2` |
| `AGCI_RARE_H3_04` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `1/1` | `2 / 2` |
| `AGCI_RARE_H3_05` | `GOAL_VERIFIED` | `GOAL_VERIFIED` | `3/3` | `47 / 38` |
