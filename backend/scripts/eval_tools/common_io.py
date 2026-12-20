# -*- coding: utf-8 -*-
"""Shared I/O, hashing, and host-path sanitization primitives for `backend/scripts/eval_tools`."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from typing import Any, Callable, Iterable


def forbidden_host_path_regex() -> re.Pattern[str]:
    """Match absolute local host paths that must never be serialized into clean artifacts."""
    roots = [
        "".join(parts)
        for parts in (
            ("C:", "\\\\", "Users", "\\\\"),
            ("C:", "/", "Users", "/"),
            ("D:", "\\\\", "Documents", "\\\\"),
            ("D:", "/", "Documents", "/"),
            ("D:", "\\\\", "tmp", "\\\\"),
            ("D:", "/", "tmp", "/"),
            ("C:", "\\\\", "tmp", "\\\\"),
            ("C:", "/", "tmp", "/"),
        )
    ]
    return re.compile("|".join(re.escape(r) for r in roots), re.IGNORECASE)


def ensure_run_dirs(subs: dict[str, Path]) -> dict[str, Path]:
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def sanitize_with_replacements(
    txt: str,
    replacements: Iterable[tuple[str, str]] = (),
    *,
    base_sanitizer: Callable[[str], str] | None = None,
    forbidden_re: re.Pattern[str] | None = None,
    before_base: bool = True,
) -> str:
    out = txt
    if before_base:
        for src, dst in replacements:
            out = out.replace(src, dst)
        if base_sanitizer is not None:
            out = base_sanitizer(out)
    else:
        if base_sanitizer is not None:
            out = base_sanitizer(out)
        for src, dst in replacements:
            out = out.replace(src, dst)
    pat = forbidden_re or forbidden_host_path_regex()
    if pat.search(out):
        out = pat.sub("<LOCAL_PATH>/", out)
    return out


def write_json_clean(
    path: Path,
    data: Any,
    *,
    sanitize: Callable[[str], str],
    forbidden_re: re.Pattern[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize(raw)
    pat = forbidden_re or forbidden_host_path_regex()
    if pat.search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def write_text_clean(
    path: Path,
    text: str,
    *,
    sanitize: Callable[[str], str],
    forbidden_re: re.Pattern[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize(text)
    pat = forbidden_re or forbidden_host_path_regex()
    if pat.search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def norm_text_key(text: str) -> str:
    return " ".join((text or "").split()).strip().lower()


def text_sha256(text: str) -> str:
    return hashlib.sha256(norm_text_key(text).encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_size_mib(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(
        f.stat().st_size
        for f in path.rglob("*")
        if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc"
    )
    return round(total / (1024.0 * 1024.0), 3)


def tree_size_bytes(path: Path) -> tuple[int, int]:
    """Return (bytes, file_count) under `path` safely."""
    if not path.exists():
        return 0, 0
    total_b = 0
    total_f = 0
    for f in path.rglob("*"):
        try:
            if f.is_file():
                total_b += f.stat().st_size
                total_f += 1
        except OSError:
            pass
    return total_b, total_f


def free_disk_gib(path: Path) -> float:
    return round(shutil.disk_usage(str(path)).free / float(1024**3), 3)


def resolve_axo_tmp_root(subdir: str, *, repo_root: Path | None = None) -> Path:
    """Resolve optional scratch/dataset root without hardcoding a drive-specific tmp path."""
    env_tmp = os.environ.get("AXO_TMP_ROOT")
    if env_tmp:
        return Path(env_tmp) / subdir
    candidates: list[Path] = []
    storage = os.environ.get("AXO_STORAGE_ROOT")
    if storage:
        candidates.append(Path(storage) / "evidence" / "legacy-tmp" / subdir)
    anchor = (repo_root or Path(__file__).resolve()).anchor or "/"
    anchor_tmp = Path(anchor) / "tmp" / subdir
    candidates.append(anchor_tmp)
    for cand in candidates:
        if cand.exists():
            return cand
    return anchor_tmp
