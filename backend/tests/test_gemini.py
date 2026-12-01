# -*- coding: utf-8 -*-
"""Local-native decommissioning verification for the retired `app.ai.gemini` module.

Ensures `app.ai.gemini` and `function_calling.live_transport` are removed while
`app.ai.api_budget` and `app.ai.skill_loader` preserve offline budget and prompt
loading semantics.
"""
from __future__ import annotations

import importlib

import pytest

from app.ai import api_budget, function_calling, skill_loader


def test_gemini_module_and_live_transport_are_removed():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.ai.gemini")
    assert not hasattr(function_calling, "live_transport")
    assert not hasattr(function_calling, "ProviderHTTPError")


def test_api_budget_counts_logical_calls_http_and_retries():
    budget = api_budget.ApiBudget(max_api_calls=3, max_logical_calls=2)
    api_budget.set_budget(budget)
    try:
        assert api_budget.BUDGET is budget
        budget.note_call()
        budget.note_request(is_retry=False)
        budget.note_request(is_retry=True)
        assert budget.logical_calls == 1
        assert budget.http_requests == 2
        assert budget.retry_requests == 1

        budget.note_call()
        with pytest.raises(api_budget.BudgetExceeded):
            budget.note_call()
        assert budget.aborted is True
    finally:
        api_budget.set_budget(None)
    assert api_budget.BUDGET is None


def test_api_budget_enforces_http_request_cap():
    budget = api_budget.ApiBudget(max_api_calls=1)
    budget.note_request(is_retry=False)
    with pytest.raises(api_budget.BudgetExceeded, match="lượt thử"):
        budget.note_request(is_retry=False)


def test_skill_loader_loads_transcribe_prompt_offline():
    skill_loader._skill_cache.clear()
    text = skill_loader.load_skill("transcribe")
    assert text.strip()
    assert "transcribe" in skill_loader._skill_cache


def test_run_ai_function_route_without_mock_fails_closed():
    with pytest.raises(function_calling.LiveAIDisabled):
        function_calling.run_ai_function_route("Cho hình chóp S.ABCD.")
