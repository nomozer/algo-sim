# -*- coding: utf-8 -*-
"""Where a migrated evaluation file lived before the C176 docs decoupling.

Commits older than the decoupling hold these files under `docs/evaluation/geometry/`; reading them with
`git show <rev>:<new path>` fails. The mapping is the migration's own rule (see C176 fixture_migration_map).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

_MOVES = (
    ("tests/fixtures/geometry/runs/", "docs/evaluation/geometry/runs/"),
    ("backend/scripts/eval_tools/runs/", "docs/evaluation/geometry/runs/"),
    ("tests/fixtures/geometry/probes/", "docs/evaluation/geometry/"),
)


def legacy_docs_path(rel: str) -> str | None:
    rel = rel.replace("\\", "/")
    for new, old in _MOVES:
        if rel.startswith(new):
            return old + rel[len(new):]
    return None


def current_path(repo_root: Path, rel: str) -> Path:
    """Where a path recorded before the decoupling (e.g. in a frozen manifest) lives now; unchanged if it never moved."""
    rel = rel.replace("\\", "/")
    p = repo_root / rel
    if p.exists():
        return p
    for new, old in _MOVES:
        if rel.startswith(old) and (not old.endswith("geometry/") or not rel.startswith(old + "runs/")):
            cand = repo_root / (new + rel[len(old):])
            if cand.exists():
                return cand
    return p


def git_show_at(repo_root: Path, revision: str, rel: str) -> bytes:
    """`git show revision:rel`, falling back to the pre-decoupling docs/ path the file had in older trees."""
    rel = rel.replace("\\", "/")
    res = subprocess.run(["git", "-C", str(repo_root), "show", f"{revision}:{rel}"], capture_output=True, check=False)
    if res.returncode == 0:
        return res.stdout
    old = legacy_docs_path(rel)
    if old is None:
        raise subprocess.CalledProcessError(res.returncode, res.args, res.stdout, res.stderr)
    return subprocess.run(["git", "-C", str(repo_root), "show", f"{revision}:{old}"],
                          capture_output=True, check=True).stdout


if __name__ == "__main__":
    assert legacy_docs_path("tests/fixtures/geometry/probes/a/b.json") == "docs/evaluation/geometry/a/b.json"
    assert legacy_docs_path("backend/scripts/eval_tools/runs/r/x.py") == "docs/evaluation/geometry/runs/r/x.py"
    assert legacy_docs_path("tests/fixtures/geometry/runs/r/y.json") == "docs/evaluation/geometry/runs/r/y.json"
    assert legacy_docs_path("backend/app/main.py") is None
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for f in ("tests/fixtures/geometry/runs/r/a.json", "backend/scripts/eval_tools/runs/r/t.py",
                  "tests/fixtures/geometry/probes/p/b.json"):
            (root / f).parent.mkdir(parents=True, exist_ok=True); (root / f).write_text("x")
        assert current_path(root, "docs/evaluation/geometry/runs/r/a.json") == root / "tests/fixtures/geometry/runs/r/a.json"
        assert current_path(root, "docs/evaluation/geometry/runs/r/t.py") == root / "backend/scripts/eval_tools/runs/r/t.py"
        assert current_path(root, "docs/evaluation/geometry/p/b.json") == root / "tests/fixtures/geometry/probes/p/b.json"
        assert current_path(root, "docs/evaluation/geometry/runs/p/b.json") == root / "docs/evaluation/geometry/runs/p/b.json"
    print("ok")
