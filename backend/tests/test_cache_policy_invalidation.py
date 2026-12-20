# -*- coding: utf-8 -*-
"""Parameterized cache-policy invalidation guard across recent CACHE_VERSION bumps (176 -> 181).

Consolidates the individual single-bump invalidation modules so every policy transition stays locked
without spawning one 17-line test file per version bump:
- 176 -> 177: step-explanation & construction-witness presentation updates.
- 177 -> 178: planes never named after three collinear points (e.g. (ACM) instead of (ACO)).
- 178 -> 179: goal readout folding onto the step completing the given solid.
- 179 -> 180: narrowed readout fold (goals read off the given solid alone keep their observation step).
- 180 -> 181: live section/dihedral step ordering, base angle arcs, and Source Gate phrasing fixes.
"""
from __future__ import annotations

import pytest

from app import main as M
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


@pytest.mark.parametrize(
    ("min_version", "superseded_version"),
    [
        pytest.param(177, 176, id="step-explanation-change-176-to-177"),
        pytest.param(178, 177, id="plane-naming-fix-177-to-178"),
        pytest.param(179, 178, id="readout-fold-fix-178-to-179"),
        pytest.param(180, 179, id="narrowed-readout-fold-179-to-180"),
        pytest.param(181, 180, id="section-and-dihedral-step-order-180-to-181"),
    ],
)
def test_superseded_route_d_cache_rows_miss(min_version: int, superseded_version: int) -> None:
    assert_cache_policy_at_least(min_version)
    assert_route_d_row_misses(f"{superseded_version}:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses(f"{superseded_version}:route-d")
