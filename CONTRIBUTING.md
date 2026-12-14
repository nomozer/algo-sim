# Contributing to AlgoSim

Welcome! AlgoSim is an interactive 3D spatial geometry simulation system for Vietnamese high-school mathematics (Grades 11–12).

## Mandatory Reading Order

Before making non-trivial changes, follow the canonical reading path in [`AGENTS.md`](AGENTS.md) and [`docs/RULES.md`](docs/RULES.md):

1. [`AGENTS.md`](AGENTS.md) and [`docs/RULES.md`](docs/RULES.md) — hard architecture rules (`R0`), scope guard, permanent engineering contract, and documentation lifecycle.
2. [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) — single authoritative handoff & current version snapshot (update in place after each task).
3. [`docs/README.md`](docs/README.md) and [`docs/architecture/overview.md`](docs/architecture/overview.md) — `Hybrid /4` pipeline and layer ownership.
4. [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md) and [`docs/evaluation/results.md`](docs/evaluation/results.md) — active issues and current verified evaluation baseline.
5. Query local Graphify index (`graphify query` / `path` / `explain`) and inspect the relevant source and test files directly (`CODE/TESTS WIN` if documentation conflicts).

## Reuse-First Policy (Documentation, Tests & Code)

- **Code:** Use Graphify and `git grep` across `backend/` and `frontend/src/` before creating new functions, schemas, or UI controls. Extend existing modules rather than building parallel wrappers or case-specific patches.
- **Documentation:** Update the canonical living document managing the domain (including [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md)) in place instead of creating wave reports (`REPORT.md`, `HANDOFF.md`, `CURRENT_STATE_V2.md`, `run.json`) for routine work. See [`docs/RULES.md`](docs/RULES.md) §4.
- **Tests & Harnesses:** Add regression cases directly into existing domain suites rather than creating session-named test files. Keep `0` external AI calls in default test runs; keep independent evaluation boundaries (`H-1`) and frozen candidate tags intact.

## Development Workflow

- **Setup:** [`docs/development/setup.md`](docs/development/setup.md)
- **Testing & CI gates:** [`docs/development/testing.md`](docs/development/testing.md)
- **Storage & link-safe cleanup:** [`docs/development/storage.md`](docs/development/storage.md)
- **Pre-commit / pre-push safety:** Never commit secrets, personal home paths, raw tracebacks, or `frontend/public/favicon.svg` (`python backend/scripts/check_publication_safety.py --head`). Stage files explicitly with `git add <file>` rather than `git add .`.
