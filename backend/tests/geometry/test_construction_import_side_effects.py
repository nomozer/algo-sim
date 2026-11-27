# -*- coding: utf-8 -*-
"""Importing the construction package must not rewrite the product's live-AI switches.

`ALLOW_LIVE_AI` unset means live extraction is allowed (`main.py`); `"0"` is the operator's emergency stop.
`main.py` mounts the construction router at startup, so an import-time `os.environ.setdefault("ALLOW_LIVE_AI", "0")`
anywhere in that import chain silently turns `/api/analyze` into 503 LIVE_AI_DISABLED for the whole process.
pytest's autouse fixture deletes the variable per test, which hid this in-process; a child process shows it.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]

_CHILD = r"""
import json, os
import app.persistence.db  # loads backend/.env exactly as main.py does
before = {k: os.environ.get(k) for k in ("ALLOW_LIVE_AI", "GEMINI_API_KEY")}
import app.main  # mounts step_edit_router -> construction router -> bridge/state/planner
import app.simulation.construction.integration, app.simulation.construction.policy  # lazily imported by routes
after = {k: os.environ.get(k) for k in ("ALLOW_LIVE_AI", "GEMINI_API_KEY")}
print(json.dumps({"before": before, "after": after}))
"""


def test_app_startup_does_not_flip_live_ai_switches():
    env = {k: v for k, v in os.environ.items() if k != "ALLOW_LIVE_AI"}
    env["PYTHONIOENCODING"] = "utf-8"
    out = subprocess.run([sys.executable, "-c", _CHILD], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    assert got["after"] == got["before"], got
