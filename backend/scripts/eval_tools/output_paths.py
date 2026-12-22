# -*- coding: utf-8 -*-
"""Storage root, default output directory and frozen fixture input resolver (never writes into the checkout)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "backend") not in sys.path:  # `python scripts/x.py` puts only backend/scripts there
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.runtime_paths import configured_storage_root  # noqa: E402
from scripts.eval_tools.legacy_paths import LEGACY_FIXTURE_RUN_MAP  # noqa: E402


def resolve_storage_root(repo_root: Path | None = None) -> Path | None:
    """`AXO_STORAGE_ROOT`, else the nearest `storage/` with a manifest beside an ancestor of the checkout, else None.

    The search is a convenience for tests and scripts only; the product reads configuration and nothing else."""
    configured = configured_storage_root()
    if configured is not None:
        return configured
    for parent in (repo_root or REPO_ROOT).parents:
        if (parent / "storage" / "storage-manifest.json").is_file():
            return parent / "storage"
    return None


def model1_training_dir() -> Path:
    """Model 1 training material (adapters, base weights, datasets, conversion tools). The runtime reads none of it."""
    return (resolve_storage_root() or Path(tempfile.gettempdir()) / "axo-script-runs") / "training" / "model1"


def model2_training_dir() -> Path:
    """Model 2 training material (problems, experience, datasets, trained policies). The shipped policy lives in `app/`."""
    return model1_training_dir().with_name("model2")


def model2_experiment_dir(name: str) -> Path:
    """Data, splits and checkpoints of one earlier Model 2 experiment."""
    return model2_training_dir() / "experiments" / name


def resolve_script_out_dir(run_name: str, *, repo_root: Path | None = None) -> Path:
    root = resolve_storage_root(repo_root)
    if root is not None:
        return root / "evidence" / "script-runs" / run_name
    return Path(tempfile.gettempdir()) / "axo-script-runs" / run_name


def resolve_script_input(run_name: str, rel: str, out_dir: Path, *, repo_root: Path) -> Path:
    """A pre-registered input of `run_name`: the frozen copy under `backend/tests/fixtures/<domain>/`
    when the repo holds one, else the script's own output dir. Inputs are never read from an output dir
    while a frozen fixture exists."""
    mapped = LEGACY_FIXTURE_RUN_MAP.get(run_name, run_name)
    frozen = repo_root / "backend" / "tests" / "fixtures" / mapped / rel
    return frozen if frozen.exists() else out_dir / rel
