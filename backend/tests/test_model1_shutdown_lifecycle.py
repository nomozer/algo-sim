# -*- coding: utf-8 -*-
"""Model 1 (llama-server) must be stopped by the app's lifespan shutdown, not only by `atexit`.

uvicorn >= 0.29 re-raises the captured SIGTERM/SIGINT after a graceful shutdown (`Server.capture_signals` →
`signal.raise_signal`), so the process dies by signal and `atexit` hooks never run: every container stop and every
restarted dev server left an orphaned llama-server (run production-runtime-default-cutover, Linux probe; the nine
Windows orphans of semantic-grounding-adaptive-construction Phase 1).
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app import main as M
from app.ai import local_slm_runtime as R


class _FakeRuntime:
    def __init__(self):
        self.stopped = 0

    def shutdown(self):
        self.stopped += 1


def test_lifespan_shutdown_stops_the_shared_model1_runtime(monkeypatch):
    fake = _FakeRuntime()
    monkeypatch.setattr(R, "_GLOBAL_RUNTIME", fake)
    with TestClient(M.app):
        assert fake.stopped == 0  # startup does not touch a running model
    assert fake.stopped == 1 and R._GLOBAL_RUNTIME is None


def test_lifespan_shutdown_without_a_model1_runtime_is_a_no_op(monkeypatch):
    monkeypatch.setattr(R, "_GLOBAL_RUNTIME", None)
    with TestClient(M.app):
        pass
    assert R._GLOBAL_RUNTIME is None
