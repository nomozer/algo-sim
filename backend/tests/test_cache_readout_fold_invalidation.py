# -*- coding: utf-8 -*-
"""Rows served before a goal readout could fold onto the step completing the given solid MISS.

An oblique prism volume reads the whole solid, finished only after the height was built; no constructed step showed
everything it reads, the quantity-only final step blocked the plan, and the static presentation was served instead
(`tests/geometry/test_construction_presentation_quality.py::test_oblique_prism_volume_is_served_by_the_dynamic_construction`).
A row written under the previous policy would replay that payload, so it must not be served. 180 narrowed the fold to
goals resting on a construction (a goal read off the given solid alone keeps its observation step), so 179 rows MISS too.
"""
from __future__ import annotations

from app import main as M
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


def test_rows_from_before_readout_fold_fix_miss():
    assert_cache_policy_at_least(179)
    assert_route_d_row_misses(f"178:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses("178:route-d")


def test_rows_from_the_unnarrowed_readout_fold_miss():
    assert_cache_policy_at_least(180)
    assert_route_d_row_misses(f"179:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses("179:route-d")
