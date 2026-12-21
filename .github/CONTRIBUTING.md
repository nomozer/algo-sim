# Contributing to AlgoSim

Welcome! AlgoSim is an interactive 3D spatial geometry simulation system for Vietnamese high-school mathematics (Grades 11–12).

## Repository conventions

Follow the reading order and scope rules in [`AGENTS.md`](../AGENTS.md). The repository-wide policies for code, documentation and test reuse live in [`docs/RULES.md`](../docs/RULES.md), with naming conventions in [`docs/evaluation/RUN_NAMING.md`](../docs/evaluation/RUN_NAMING.md). Consult [`docs/CURRENT_STATE.md`](../docs/CURRENT_STATE.md) for the current handoff.

## Development Workflow

- **Setup:** [`docs/development/setup.md`](../docs/development/setup.md)
- **Testing & CI gates:** [`docs/development/testing.md`](../docs/development/testing.md)
- **Storage & link-safe cleanup:** [`docs/development/storage.md`](../docs/development/storage.md)
- **Pre-commit / pre-push safety:** Never commit secrets, personal home paths, raw tracebacks, or `frontend/public/favicon.svg` (`python backend/scripts/check_publication_safety.py --head`). Stage files explicitly with `git add <file>` rather than `git add .`.
