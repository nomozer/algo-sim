# -*- coding: utf-8 -*-
"""Local-native route timeout & retired cloud `live` mode verification (0 cloud calls)."""
from __future__ import annotations

import pytest

from app import main as M
from app.ai import api_budget
from app.ai import hybrid_offline as H
from app.ai.local_slm_runtime import resolve_default_local_route_deadline_s
from tests.test_hybrid_product_integration import (  # noqa: F401
    SECRET_KEY, _post, isolated_sqlite_db, staging_env,
)


def test_retired_live_mode_fails_closed_even_with_key_and_flag(staging_env, monkeypatch):
    prism, _, _ = staging_env
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
    monkeypatch.setenv("ALLOW_LIVE_AI", "1")
    monkeypatch.setenv("GEMINI_API_KEY", SECRET_KEY)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    res = _post(prism["problem_text"])
    assert res.status_code == 503
    assert res.headers["cache-control"] == "no-store"
    body = res.json()
    assert body["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert SECRET_KEY not in res.text


def test_local_route_deadline_positive_and_no_live_transport_remains():
    deadline_s = resolve_default_local_route_deadline_s()
    assert deadline_s > 0.0
    assert not hasattr(H, "_live_provider_transport")
    assert api_budget.MAX_ATTEMPTS == 4


@pytest.mark.parametrize(
    "reason_code,expected_status",
    [
        ("HYBRID_DEADLINE_EXCEEDED", 504),
        ("LOCAL_SLM_TIMEOUT", 504),
        ("LOCAL_SLM_BUSY", 503),
    ],
)
def test_infra_timeout_and_busy_codes_map_cleanly_without_secret_leak(reason_code, expected_status):
    resp = M._hybrid_infra_error(reason_code, local_only=True)
    assert resp.status_code == expected_status
    assert resp.headers["cache-control"] == "no-store"
    assert SECRET_KEY not in resp.body.decode("utf-8")
