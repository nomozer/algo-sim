# -*- coding: utf-8 -*-
"""Rows served before planes stopped being named after three collinear points MISS.

A mediator plane through the diagonal AC of a square base and the midpoint M of a lateral edge used to be named "(ACO)",
O being the midpoint of AC: three collinear points name no plane. Step text and labels now name it "(ACM)"
(`tests/geometry/test_construction_presentation_quality.py::test_plane_is_never_named_after_three_collinear_points`).
A row written under the previous policy would replay the old label, so it must not be served.
"""
from __future__ import annotations

from app import main as M
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


def test_rows_from_before_plane_naming_fix_miss():
    assert_cache_policy_at_least(178)
    assert_route_d_row_misses(f"177:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses("177:route-d")
