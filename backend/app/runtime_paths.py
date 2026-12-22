"""Portable, stdlib-only runtime path resolution shared across product modules.

Every location comes from configuration. Nothing here looks for a folder on a particular drive, in a developer's
profile or next to the checkout, so a wrong setting stays visible instead of being hidden by a lucky find.
"""
from __future__ import annotations

import os
from pathlib import Path

STORAGE_ROOT_ENV = "AXO_STORAGE_ROOT"
MODEL1_ROOT_ENV = "LOCAL_SLM_CACHE_DIR"
MODEL1_ROOT_HINT = (
    f"Set {MODEL1_ROOT_ENV} to the Model 1 folder, or {STORAGE_ROOT_ENV} to the storage root holding models/model1."
)


def configured_storage_root() -> Path | None:
    raw = str(os.getenv(STORAGE_ROOT_ENV) or "").strip()
    return Path(raw).expanduser().resolve() if raw else None


def resolve_local_slm_cache_dir(cache_dir: str | Path | None = None) -> Path:
    """Model 1 root: argument, `LOCAL_SLM_CACHE_DIR`, `AXO_STORAGE_ROOT/models/model1`, else a per-user folder."""
    chosen = cache_dir if cache_dir is not None else str(os.getenv(MODEL1_ROOT_ENV) or "").strip()
    if chosen:
        return Path(chosen).expanduser().resolve()
    storage = configured_storage_root()
    if storage is not None:
        return storage / "models" / "model1"
    return (Path.home() / ".cache" / "axo" / "model1").resolve()
