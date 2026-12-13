"""Portable, stdlib-only runtime path resolution shared across product modules."""
from __future__ import annotations

import os
from pathlib import Path


def resolve_local_slm_cache_dir(cache_dir: str | Path | None = None) -> Path:
    if cache_dir is not None:
        return Path(cache_dir).expanduser().resolve()
    env_dir = str(os.getenv("LOCAL_SLM_CACHE_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    if os.name == "nt":
        sys_drive = (str(os.getenv("SystemDrive") or "C:").strip() or "C:").rstrip("\\/") + os.sep
        portable_win = Path(sys_drive) / "tmp" / "axo-slm"
        try:
            if (
                portable_win.is_dir()
                and not portable_win.is_symlink()
                and ((portable_win / "models").is_dir() or (portable_win / "active_model.json").is_file())
            ):
                return portable_win.resolve()
        except OSError:
            pass
    local_app_data = str(os.getenv("LOCALAPPDATA") or "").strip()
    if local_app_data:
        return (Path(local_app_data) / "axo-slm").resolve()
    return (Path.home() / ".cache" / "axo-slm").resolve()
