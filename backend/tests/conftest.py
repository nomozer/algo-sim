# -*- coding: utf-8 -*-
"""Pytest root configuration: portable defaults without editing frozen historical run scripts."""
from __future__ import annotations

import os
from pathlib import Path


def _ensure_default_axo_storage_root() -> None:
    if os.environ.get("AXO_STORAGE_ROOT"):
        return
    repo_root = Path(__file__).resolve().parents[2]
    sibling_storage = repo_root.parents[1] / "axo-storage"
    if sibling_storage.is_dir():
        os.environ["AXO_STORAGE_ROOT"] = str(sibling_storage)


_ensure_default_axo_storage_root()
