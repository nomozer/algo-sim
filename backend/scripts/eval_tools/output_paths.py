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


def resolve_script_input(run_name: str, rel: str, out_dir: Path, *, repo_root: Path) -> Path:
    """A pre-registered input of `run_name`: the frozen copy under tests/fixtures when the repo holds one, else the
    run's own output dir (a fresh chain that writes it in an earlier step). Inputs are never read from an output dir
    while a frozen copy exists."""
    frozen = repo_root / "tests" / "fixtures" / "geometry" / "runs" / run_name / rel
    return frozen if frozen.exists() else out_dir / rel
