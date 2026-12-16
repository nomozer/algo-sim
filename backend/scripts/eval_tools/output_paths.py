# -*- coding: utf-8 -*-
"""Default output directory resolver for maintenance & benchmark scripts (never writes into docs/)."""
from __future__ import annotations

import os
from pathlib import Path


def resolve_script_out_dir(run_name: str, *, repo_root: Path | None = None) -> Path:
    env_root = str(os.environ.get("AXO_STORAGE_ROOT") or "").strip()
    if env_root:
        return Path(env_root).expanduser() / "evidence" / "script-runs" / run_name
    if repo_root is not None and (repo_root.parent / "axo-storage").is_dir():
        return repo_root.parent / "axo-storage" / "evidence" / "script-runs" / run_name
    if repo_root is not None:
        return repo_root / ".tmp-script-outputs" / run_name
    return Path.cwd() / ".tmp-script-outputs" / run_name
