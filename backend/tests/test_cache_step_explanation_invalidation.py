# -*- coding: utf-8 -*-
"""Rows served before the step-explanation / construction-witness change MISS.

The served Scene3D changed: incidence-axiom steps no longer carry a justification, line-plane constructions carry
explicit witnesses, reused segments and feet keep their goal groups, the base title keeps the given data, and step
text names only drawn points (`tests/geometry/test_construction_presentation_quality.py` holds the content checks). A row
written under the previous policy would replay the old payload, so it must not be served.
"""
from __future__ import annotations

from app import main as M
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


def test_rows_from_before_step_explanation_change_miss():
    assert_cache_policy_at_least(177)
    assert_route_d_row_misses(f"176:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses("176:route-d")
