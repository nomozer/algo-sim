# -*- coding: utf-8 -*-
"""Provider-independent prompt skill loader (`app/ai/skills/*.md`).

Preserves process-level `_skill_cache` so `runtime_identity.skill_fingerprint()` continues
detecting stale in-process skill templates without coupling to any cloud transport.
"""
from __future__ import annotations

from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent / "skills"

_skill_cache: dict[str, str] = {}


def load_skill(name: str) -> str:
    """Load skill markdown by stem (without `.md`), cached in process memory."""
    if name not in _skill_cache:
        _skill_cache[name] = (SKILLS_DIR / f"{name}.md").read_text(encoding="utf-8")
    return _skill_cache[name]
