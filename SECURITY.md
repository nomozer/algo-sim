# Security Policy

## Supported Scope

AlgoSim (**Axo**) is currently preparing for its `v1.0.0` local-first release candidate (`HYBRID_ROUTE_MODE = local-only-scoped`, `0` outbound cloud LLM calls by default).

Security fixes are maintained on the active `main` branch.

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Instead, report suspected vulnerabilities privately to the repository maintainer with:

1. A concise description of the issue and affected component (`backend/app/accounts/`, `backend/app/sharing/`, `backend/app/library/`, `backend/app/ai/`, `frontend/src/`, or deployment configuration).
2. Minimal reproduction steps or proof-of-concept request payload (redacting any real credentials or session tokens).
3. Potential impact (e.g., RBAC bypass, student answer leakage, XSS/HTML injection, SSRF, path traversal, or secret disclosure).

## Built-In Security Boundaries

- **Fail-Closed Routing (`local-only-scoped`):** Unrecognized or retired cloud route modes fail closed with HTTP `503 INVALID_HYBRID_ROUTE_MODE`; automated tests enforce `0` outbound network/LLM calls.
- **Role-Based Access Control & Student Answer Projection:** Public read-only shares (`/s/<share_id>`) and student views pass through `backend/app/ai/response_projection.py`, stripping derived final answers and worked solutions while enforcing server-verified ownership on share creation, revocation, and step editing.
- **Publication Safety & Secret Hygiene:** Automated guards (`backend/scripts/check_publication_safety.py`, `backend/tests/test_finalization_hygiene.py`, `backend/scripts/audit_docs_information_architecture.py`) block API keys, bearer tokens, private paths, and raw tracebacks from entering Git history or API responses.
- **Safe Extraction & Bounded Inputs:** Local SLM archives verify pinned SHA-256 checksums and reject path traversal/symlinks (`backend/app/ai/local_slm_runtime.py`); share snapshots and uploads enforce strict schema and byte limits.
