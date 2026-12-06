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

Production defaults remain untouched (`AXO_VACL_MODE` defaults to `"off"`).
"""
from __future__ import annotations

import os

VACL_CORE_VERSION = "vacl-core/1"
DEFAULT_VACL_MODE = "off"
VALID_VACL_MODES = frozenset({"off", "isolated_test"})


def resolve_vacl_mode(explicit_mode: str | None = None) -> str:
    """Resolve VACL runtime mode (fail-closed to `"off"` in production)."""
    raw = (os.environ.get("AXO_VACL_MODE") if explicit_mode is None else explicit_mode) or DEFAULT_VACL_MODE
    mode = raw.strip().lower()
    return mode if mode in VALID_VACL_MODES else DEFAULT_VACL_MODE


__all__ = [
    "DEFAULT_VACL_MODE",
    "VACL_CORE_VERSION",
    "VALID_VACL_MODES",
    "resolve_vacl_mode",
]
