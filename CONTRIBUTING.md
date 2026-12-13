# Contributing to AlgoSim

Welcome! AlgoSim is an interactive 3D spatial geometry simulation system for Vietnamese high-school mathematics (Grades 11–12).

## Mandatory Reading Order

Before making non-trivial changes, follow the short reading order in [`AGENTS.md`](AGENTS.md) and [`docs/RULES.md`](docs/RULES.md):

1. [`AGENTS.md`](AGENTS.md) and [`docs/RULES.md`](docs/RULES.md) — hard architecture rules, scope guard, and documentation lifecycle.
2. [`docs/AI_CONTEXT_BUNDLE.md`](docs/AI_CONTEXT_BUNDLE.md) and [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) — active codebase state and frozen boundaries.
3. [`docs/architecture/overview.md`](docs/architecture/overview.md) and [`docs/CODE_INDEX.md`](docs/CODE_INDEX.md) — architecture flow and existing modules (avoid duplicate code).
4. Relevant source and test files (`CODE/TESTS WIN` if documentation conflicts).

## Reuse-First Policy (Documentation, Tests & Code)

- **Code:** Search `docs/CODE_INDEX.md` and `backend/` / `frontend/src/` before creating new functions, schemas, or UI controls. Extend existing modules instead of creating parallel wrappers.
- **Documentation:** Update the canonical living document for the domain instead of creating session reports (`REPORT.md`, `HANDOFF.md`, `run.json`) for routine work. See [`docs/RULES.md`](docs/RULES.md) for the 7-step documentation lifecycle.
- **Tests & Harnesses:** Add regression cases directly to existing domain suites rather than creating task-named test files. Keep `0` live AI calls in default test runs; keep research/freeze boundaries intact.

## Development Workflow

- **Setup:** See [`docs/development/setup.md`](docs/development/setup.md).
- **Testing & CI gates:** See [`docs/development/testing.md`](docs/development/testing.md).
- **Storage & safe cleanup:** See [`docs/development/storage.md`](docs/development/storage.md).
- **Pre-commit / pre-push safety:** Never commit secrets, personal paths, raw Python tracebacks, or unapproved exceptions (`python backend/scripts/check_publication_safety.py --head`). Stage files explicitly with `git add <file>` rather than `git add .`.
