# -*- coding: utf-8 -*-
"""Rows served before the live construction order fix MISS.

A `180` row replays a section whose intersection points all appear in one step before any trace uses them, a dihedral
whose foot and rays ⊥ edge arrive in the angle step, no arc for a stated base angle, and refusals of three wordings the
Source Gate now reads (C178). Serving it would show the old step sequence, so it must not be served.
"""
from __future__ import annotations

from app import main as M
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


def test_rows_from_before_the_section_and_dihedral_step_order_miss():
    assert_cache_policy_at_least(181)
    assert_route_d_row_misses(f"180:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses("180:route-d")
