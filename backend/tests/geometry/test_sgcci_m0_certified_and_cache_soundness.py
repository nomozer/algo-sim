# -*- coding: utf-8 -*-
"""SGCCI Cycle 3 Unit Tests: Depth-0 Certified M0 Rejection, Near-Boundary Valid Controls & ReplayCache Hardening."""
from __future__ import annotations

import copy
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_agci_benchmark_corpus as BG  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.verifier import VerificationReplayCache, verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

def _find_amocl_spec(case_id: str) -> dict:
    root = os.environ.get("AXO_SESSION2_TMP_ROOT", "").strip()
    if not root:
        pytest.skip("Set AXO_SESSION2_TMP_ROOT to run external SS2 AMOCL split tests")
    path = Path(root) / "axo-session2-amocl" / "splits" / "amocl_fresh_eval.json"
    if not path.is_file():
        pytest.skip(f"External AMOCL split not found: {path}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    for arr in doc["strata"].values():
        for sp in arr:
            if sp.get("problem_id") == case_id:
                return sp
    raise KeyError(case_id)


@pytest.mark.external_evidence
def test_certified_early_rejection_depth0_speedup_and_selector_v2():
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    planner = DynamicConstructionPlanner(mode="v2")
    for neg_id in ("AMOCL_NEG_UPEND_00", "AMOCL_NEG_UPEND_02", "AMOCL_NEG_NOCIR"):
        it = BG.hydrate_agci_spec(_find_amocl_spec(neg_id))
        b_def = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, **P.SEARCH_ENGINES["optimized-deep-prereq"])
        b_cert = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])
        r_def = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_def)
        r_cert = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_cert)
        assert r_def.status != "GOAL_VERIFIED" and r_cert.status != "GOAL_VERIFIED"
        assert r_def.failure_code == r_cert.failure_code
        assert r_def.telemetry["expanded_states"] > 0
        assert r_cert.telemetry["expanded_states"] == 0
        assert r_cert.telemetry.get("certified_early_rejection") is True
        sel_eng = P.select_adaptive_m0_engine_v2(it["frame"], it["goal_specs"], max_plans=3)
        assert sel_eng == "optimized-deep-prereq-certified"


def _build_12_near_boundary_valid_controls() -> list[dict]:
    def _reg_pyr_insph(pid: str, hv: int, azv: int, gk: str) -> dict:
        return {
            "problem_id": pid,
            "spec_kind": "cycle3",
            "split": "t",
            "family": "NB_H3",
            "stratum": "t",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk,
            "goal_specs": [{"goal_kind": gk, "operands": ({"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}), "length_unit": "a"}],
        }

    controls = [
        BG._rect_pyr("NB_01_thin_tri", "t", 197, 3, 211, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t"),
        BG._rect_pyr("NB_02_skew_pyr", "t", 157, 173, 191, 41, 59, [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "E"], "plane": ["E", "F", "G"]}, "length_unit": "a"}], "t"),
        BG._rect_pyr("NB_03_valid_circ", "t", 101, 103, 107, 0, 0, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "t"),
        BG._tri_pyr("NB_04_valid_circ_skew", "t", 113, 127, 139, 37, 43, [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}], "t"),
        BG._rect_pyr("NB_05_valid_circ_vol", "t", 131, 137, 149, 0, 0, [{"goal_kind": "circumscribed_sphere_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "t"),
        BG._tri_prism("NB_06_triprism", "t", 149, 163, 173, 7, 11, [{"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"}], "t"),
        _reg_pyr_insph("NB_07_regpyr_circ", 72, 65, "circumscribed_sphere_radius"),
        _reg_pyr_insph("NB_08_regpyr_insph", 80, 39, "inscribed_sphere_radius"),
        BG._rect_pyr("NB_09_steep_dihedral", "t", 223, 5, 229, 0, 0, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}], "t"),
        BG._rect_pyr("NB_10_valid_pending", "t", 109, 139, 151, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t", pending=[BG._pend("p1", "op.midpoint_segment", "M_EF", {"a": "E", "b": "F"})]),
        BG._rect_pyr("NB_11_valid_rel_pend", "t", 127, 149, 163, 0, 0, [{"goal_kind": "segment_length", "operands": {"a": "K", "b": "M_EF"}, "length_unit": "a"}], "t", pending=[BG._pend("p1", "op.midpoint_segment", "M_EF", {"a": "E", "b": "F"})]),
        BG._rect_pyr("NB_12_chained_pend", "t", 137, 157, 173, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t", pending=[BG._pend("p1", "op.midpoint_segment", "M_EF", {"a": "E", "b": "F"}), BG._pend("p2", "op.midpoint_segment", "N_MG", {"a": "M_EF", "b": "G"})]),
        CT._make_sphere_plane_spec("NB_13_near_tan_circ", "NB_H1", center=(11, 29, 31), r2=5041, planes={"pl_cut": [(20, 41, 67), (16, 44, 67), (32, 41, 64)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius"),
    ]
    return controls


def test_zero_false_refusals_on_12_near_boundary_valid_controls():
    planner = DynamicConstructionPlanner(mode="v2")
    controls = _build_12_near_boundary_valid_controls()
    assert len(controls) >= 12
    for sp in controls:
        it = BG.hydrate_agci_spec(sp)
        b_cert = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_cert)
        assert res.status == "GOAL_VERIFIED", f"False refusal on valid control {sp['problem_id']}: {res.status} {res.failure_code}"
        assert res.telemetry.get("certified_early_rejection") is None


def test_verification_replay_cache_hardening_eviction_isolation_and_provenance():
    c = VerificationReplayCache(max_entries=2)
    d1 = {"outputs": {"x": [1, 2]}, "canonical_keys": {"x": "k1"}}
    c.put(("k1",), d1)
    d1["outputs"]["x"].append(99)  # mutate input dict after put
    got1 = c.get(("k1",))
    assert got1 == {"outputs": {"x": [1, 2]}, "canonical_keys": {"x": "k1"}}
    got1["outputs"]["x"].append(77)  # mutate fetched snapshot
    assert c.get(("k1",))["outputs"]["x"] == [1, 2]

    c.put(("k2",), {"v": 2})
    c.put(("k3",), {"v": 3})  # triggers FIFO eviction of k1
    assert c.evictions == 1 and len(c.entries) == 2
    assert c.get(("k1",)) is None
    c.clear()
    assert len(c.entries) == 0

    # End-to-end replay parity + MAX_RADICAND / strict_node_replay provenance key isolation
    sp = BG._rect_pyr("TEST_CACHE_01", "t", 101, 127, 149, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t")
    it = BG.hydrate_agci_spec(sp)
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=1, max_depth=8, max_expanded_states=120, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])
    res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
    assert res.status == "GOAL_VERIFIED"
    pg = res.plans[0].proof_graph
    rcache = VerificationReplayCache(max_entries=16)
    rep1 = verify_full_proof_and_scene(pg, chart_metric=it["frame"].chart_metric, replay_cache=rcache)
    assert rep1.passed and rcache.misses >= 1 and rcache.hits == 0
    rep2 = verify_full_proof_and_scene(pg, chart_metric=it["frame"].chart_metric, replay_cache=rcache)
    assert rep2.passed and rcache.hits >= 1
    old_hits = rcache.hits

    # Changing strict_node_replay changes ver_id component -> guaranteed cache MISS
    rep3 = verify_full_proof_and_scene(pg, chart_metric=it["frame"].chart_metric, strict_node_replay=False, replay_cache=rcache)
    assert rep3.passed and rcache.hits == old_hits

    # Verify entries preserve MAX_RADICAND in key tuple
    assert any(R.MAX_RADICAND in k for k in rcache.entries)
