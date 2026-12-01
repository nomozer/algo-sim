# -*- coding: utf-8 -*-
"""Local-native model identity verification — `GEMINI_MODEL` is ignored in runtime identity."""
from __future__ import annotations

import importlib

import pytest

from app.ai import hybrid_offline
from app.runtime_identity import runtime_identity


def test_local_native_runtime_identity_replaces_gemini_model():
    ident = runtime_identity()
    assert "local_slm_model" in ident
    assert "gemini_model" not in ident
    assert "gemini_model" not in (ident.get("hybrid_route") or {})


def test_gemini_model_env_has_no_effect_on_runtime_identity(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.7-flash")
    ident = runtime_identity()
    status = hybrid_offline.local_slm_ready_status({}, "local-only-scoped")
    assert "gemini_model" not in ident
    assert "gemini_model" not in status
    assert hybrid_offline.hybrid_route_identity("local-only-scoped", {}).get("mode") in {
        "local-slm",
        "staging-replay",
        "offline-lab",
        "local-only-scoped",
        "local-only-general",
    }


def test_legacy_gemini_module_cannot_be_imported():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.ai.gemini")
