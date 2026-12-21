# -*- coding: utf-8 -*-
"""Verified Autonomous Continual Learning (VACL) SS2 Core (`vacl-core/1`).

Isolated continual learning package owned by Session 2:
- Authoritative B7b construction edit bridge (`edit_bridge`)
- Exact pre-action state & 98D Rel98-compatible preference learning bridge (`preference_bridge`)
- Immutable feedback curation, deduplication, privacy & protected-data gates (`curator`)
- Rel98-compatible pairwise continual trainer (`trainer`)
- Preregistered champion-challenger evaluator (`evaluator`)
- Isolated versioned model registry, request pinning & automatic rollback (`registry`)
- Policy-driven durable autonomous scheduler & crash recovery (`orchestrator`)

Controlled VACL activation (`VACL_MODE` defaults to `"isolated_test"`):
- `"isolated_test"` (default): actively accepts verified Teacher/Admin step-edit feedback,
  runs server-side verification, deduplication, conflict quarantine, isolated continual
  training, Champion-vs-Challenger evaluation, and atomic rollback inside `IsolatedModelRegistry`
  without mutating shipped runtime champion (`v5_shipped`) or frozen research artifacts.
- `"off"`: instant kill-switch disabling VACL ingestion and training cycles.
- Any unknown/invalid `VACL_MODE` value fails closed to `"off"`.
"""
from __future__ import annotations

import os

VACL_CORE_VERSION = "vacl-core/1"
DEFAULT_VACL_MODE = "isolated_test"
VALID_VACL_MODES = frozenset({"off", "isolated_test"})


def resolve_vacl_mode(explicit_mode: str | None = None) -> str:
    """Resolve VACL runtime mode (defaults to controlled `"isolated_test"`; unknown values fail closed to `"off"`)."""
    raw = os.environ.get("VACL_MODE") if explicit_mode is None else explicit_mode
    if raw is None or not str(raw).strip():
        return DEFAULT_VACL_MODE
    mode = str(raw).strip().lower()
    return mode if mode in VALID_VACL_MODES else "off"


__all__ = [
    "DEFAULT_VACL_MODE",
    "VACL_CORE_VERSION",
    "VALID_VACL_MODES",
    "resolve_vacl_mode",
]
