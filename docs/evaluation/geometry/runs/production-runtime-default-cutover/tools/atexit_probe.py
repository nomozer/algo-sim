# -*- coding: utf-8 -*-
"""Diagnosis helper (inside the container): does the atexit hook stop llama-server? Prints the runtime's process and
what the hook does, then exits normally; the caller lists processes afterwards."""
import atexit
import os

from app.ai import local_slm_runtime as R

rt = R.get_shared_local_slm_runtime()
print("runtime id", id(rt))
orig = R.LocalSlmRuntime._stop_server_locked


def traced(self):
    p = self._proc
    print("atexit stop: proc", None if p is None else (p.pid, p.poll()), "self", id(self), flush=True)
    return orig(self)


R.LocalSlmRuntime._stop_server_locked = traced
from fastapi.testclient import TestClient  # noqa: E402

from app import main as M  # noqa: E402

TEXT = ("Cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 2a, mặt bên PEF là tam giác đều và nằm trong mặt phẳng "
        "vuông góc với đáy (EFGH). Tính thể tích khối chóp P.EFGH.")
with TestClient(M.app) as c:
    c.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
    r = c.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
    print("status", r.status_code, "global runtime after", id(R._GLOBAL_RUNTIME) if R._GLOBAL_RUNTIME else None,
          "proc", None if R._GLOBAL_RUNTIME is None or R._GLOBAL_RUNTIME._proc is None else R._GLOBAL_RUNTIME._proc.pid, flush=True)
print("atexit handlers registered:", atexit._ncallbacks(), "pid", os.getpid(), flush=True)
