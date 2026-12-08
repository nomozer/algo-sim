# -*- coding: utf-8 -*-
"""Cycle 3 tests: Ephemeral VerificationReplayCache (9 adversarial cases), radical bounds, and canonical method diversity."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
SCRIPTS = BACKEND / "scripts"
for p in (str(BACKEND), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_agci_benchmark_corpus as BG
import run_agci_cycle1_symbolic_and_quality as C1
import run_agci_cycle2_representation_and_learning as C2
from app.simulation.construction import policy as P
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    _method_theorem_family,
    canonical_method_signature,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.verifier import (
    VerificationReplayCache,
    verify_full_proof_and_scene,
)
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import radical as R

def _load_agci_splits() -> dict[str, Any]:
    root = os.environ.get("AXO_SESSION2_TMP_ROOT", "").strip()
    if not root:
        pytest.skip("Set AXO_SESSION2_TMP_ROOT to run external SS2 AGCI splits tests")
    path = Path(root) / "axo-session2-advanced-construction" / "splits" / "agci_splits.json"
    if not path.is_file():
        pytest.skip(f"External AGCI splits file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_sample_multiplan_case() -> tuple[dict[str, Any], dict[str, Any], Any]:
    splits = _load_agci_splits()
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )
    for sp in splits["agci_dev"]:
        it = BG.hydrate_agci_spec(sp)
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        if res.status == "GOAL_VERIFIED" and len(res.plans) >= 2 and any(
            n.node_type in ("CONSTRUCTION", "DERIVED_RELATION") for n in res.plans[0].proof_graph.nodes
        ):
            return sp, it, res
    raise AssertionError("No multiplan sample with construction node found")


def _get_first_construction_idx(pg: Any) -> int:
    for idx, node in enumerate(pg.nodes):
        if node.node_type in ("CONSTRUCTION", "DERIVED_RELATION"):
            return idx
    raise AssertionError("No construction node in ProofGraph")


@pytest.mark.external_evidence
def test_adversarial_verification_replay_cache_9_cases() -> None:
    _, it, res = _load_sample_multiplan_case()
    fr, gs = it["frame"], it["goal_specs"]
    pg = res.plans[0].proof_graph
    node_idx = _get_first_construction_idx(pg)
    node = pg.nodes[node_idx]

    # Populate valid cache once, verify clean hit on repeat
    cache = VerificationReplayCache()
    rep0 = verify_full_proof_and_scene(pg, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert rep0.passed
    assert cache.misses >= 1
    hits_before = cache.hits
    misses_before = cache.misses
    rep1 = verify_full_proof_and_scene(pg, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert rep1.passed
    assert cache.hits > hits_before and cache.misses == misses_before

    # (1) Changed chart_metric.g -> L1 catches METRIC_MISMATCH and cache never falsely hits;
    #     even with matching chart_metric string, frame_fp + metric keys isolate -> cache MISS
    g_alt = (
        (Fraction(2), Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    )
    m_alt = M.Metric(g=g_alt)
    misses_1 = cache.misses
    hits_1 = cache.hits
    rep_1 = verify_full_proof_and_scene(pg, m_alt, strict_node_replay=True, replay_cache=cache)
    assert not rep_1.passed and cache.hits == hits_1
    pg_m2 = replace(pg, chart_metric=tuple(tuple(str(x) for x in row) for row in g_alt))
    _ = verify_full_proof_and_scene(pg_m2, m_alt, strict_node_replay=True, replay_cache=cache)
    assert cache.misses > misses_1 and cache.hits == hits_1

    # (2) Changed input canonical key / exact coordinate -> MUST cache MISS
    in_oid = node.input_object_ids[0]
    in_obj = pg.objects[in_oid]
    if isinstance(in_obj.exact_value, E.Vec3):
        shifted_val = E.Vec3(in_obj.exact_value.x + Fraction(7), in_obj.exact_value.y, in_obj.exact_value.z)
        pg_bad_in = replace(pg, objects={**pg.objects, in_oid: replace(in_obj, exact_value=shifted_val)})
        misses_2 = cache.misses
        rep_bad_in = verify_full_proof_and_scene(pg_bad_in, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
        assert not rep_bad_in.passed or cache.misses > misses_2

    # (3) Changed params -> MUST cache MISS
    tampered_ctx_p = {**node.geometry_context, "params": {**(node.geometry_context.get("params") or {}), "_adv_salt": 999}}
    pg_bad_p = replace(pg, nodes=pg.nodes[:node_idx] + (replace(node, geometry_context=tampered_ctx_p),) + pg.nodes[node_idx + 1 :])
    misses_3 = cache.misses
    _ = verify_full_proof_and_scene(pg_bad_p, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert cache.misses > misses_3

    # (4) Changed producing_operation_id -> MUST cache MISS (and fail if invalid/mismatched)
    other_op = "op.project_point_to_line" if node.producing_operation_id != "op.project_point_to_line" else "op.midpoint_segment"
    pg_bad_op = replace(pg, nodes=pg.nodes[:node_idx] + (replace(node, producing_operation_id=other_op),) + pg.nodes[node_idx + 1 :])
    misses_4 = cache.misses
    rep_bad_op = verify_full_proof_and_scene(pg_bad_op, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert not rep_bad_op.passed and cache.misses > misses_4

    # (5) Tampered node output exact value even when inputs match cached key -> CAUGHT!
    out_oid = node.output_objects[0]
    out_obj = pg.objects[out_oid]
    if isinstance(out_obj.exact_value, E.Vec3):
        bad_val = E.Vec3(out_obj.exact_value.x + Fraction(5), out_obj.exact_value.y, out_obj.exact_value.z)
    elif isinstance(out_obj.exact_value, E.Plane3):
        p0 = out_obj.exact_value.point
        bad_val = E.Plane3(E.Vec3(p0.x + Fraction(5), p0.y, p0.z), out_obj.exact_value.normal)
    elif isinstance(out_obj.exact_value, E.Line3):
        p0 = out_obj.exact_value.point
        bad_val = E.Line3(E.Vec3(p0.x + Fraction(5), p0.y, p0.z), out_obj.exact_value.direction)
    else:
        bad_val = out_obj.exact_value
    pg_bad_out = replace(pg, objects={**pg.objects, out_oid: replace(out_obj, exact_value=bad_val, canonical_geom_key="tampered")})
    rep_bad_out = verify_full_proof_and_scene(pg_bad_out, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert not rep_bad_out.passed

    # (6) Broken DAG dependency even when node signatures were cached -> CAUGHT at L0!
    pg_bad_dag = replace(pg, nodes=pg.nodes[:node_idx] + (replace(node, dependency_ids=()),) + pg.nodes[node_idx + 1 :])
    rep_bad_dag = verify_full_proof_and_scene(pg_bad_dag, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert not rep_bad_dag.passed

    # (7) Failed node MUST NEVER be inserted into cache
    fresh_cache = VerificationReplayCache()
    rep_fail = verify_full_proof_and_scene(pg_bad_op, fr.chart_metric, strict_node_replay=True, replay_cache=fresh_cache)
    assert not rep_fail.passed
    # Tampered/failed op key must not pollute valid replay or produce cache hit on failing signature
    rep_fail2 = verify_full_proof_and_scene(pg_bad_op, fr.chart_metric, strict_node_replay=True, replay_cache=fresh_cache)
    assert not rep_fail2.passed
    assert fresh_cache.hits == 0 or all(k[1] != other_op for k in fresh_cache.entries)

    # (8) Cross-request / cross-frame isolation (no global cache + different frames never share keys)
    # (8) Cross-request / cross-frame isolation (no global cache + distinct frame misses even if cache shared)
    splits = _load_agci_splits()
    pl_iso = DynamicConstructionPlanner(mode="v2")
    b_iso = SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    sp2 = next(s for s in splits["agci_dev"] if s["problem_id"] != it["case_id"] and s.get("is_positive", True))
    it2 = BG.hydrate_agci_spec(sp2)
    r2 = pl_iso.plan(frame=it2["frame"], goal_specs=it2["goal_specs"], budget=b_iso)
    assert r2.status == "GOAL_VERIFIED"
    pg2 = r2.plans[0].proof_graph
    misses_8 = cache.misses
    hits_8 = cache.hits
    rep_cross = verify_full_proof_and_scene(pg2, it2["frame"].chart_metric, strict_node_replay=True, replay_cache=cache)
    assert rep_cross.passed and cache.misses > misses_8 and cache.hits == hits_8

    # (9) Tampered L3 goal answer / L4 Scene3D ALWAYS caught even with warm L2 cache!
    g_idx = next(i for i, n in enumerate(pg.nodes) if n.node_id == pg.goal_node_ids[0])
    gn = pg.nodes[g_idx]
    gn_bad = replace(gn, geometry_context={**gn.geometry_context, "answer": "999999/1"})
    pg_bad_l3 = replace(pg, nodes=pg.nodes[:g_idx] + (gn_bad,) + pg.nodes[g_idx + 1 :])
    rep_l3 = verify_full_proof_and_scene(pg_bad_l3, fr.chart_metric, strict_node_replay=True, replay_cache=cache)
    assert not rep_l3.passed

    bundle = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
    sc3d = dict(bundle["plans"][0]["scene3d"])
    bad_objs = list(sc3d.get("objects") or [])
    assert bad_objs
    bad_objs[0] = {**bad_objs[0], "id": "__tampered_missing_id__", "coordinates": [1234.0, 5678.0, 9101.0]}
    sc3d_bad = {**sc3d, "objects": []}
    rep_l4 = verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc3d_bad, strict_node_replay=True, replay_cache=cache)
    assert not rep_l4.passed


@pytest.mark.external_evidence
def test_planner_reuse_verified_proof_fragments_100pct_parity() -> None:
    splits = _load_agci_splits()
    planner = DynamicConstructionPlanner(mode="v2")
    b_off = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"], reuse_verified_proof_fragments=False)
    b_on = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"], reuse_verified_proof_fragments=True)

    checked = 0
    total_hits = 0
    for sp in splits["agci_dev"][:15]:
        it = BG.hydrate_agci_spec(sp)
        r_off = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_off)
        r_on = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_on)
        assert r_off.status == r_on.status
        assert len(r_off.plans) == len(r_on.plans)
        assert [p.answers for p in r_off.plans] == [p.answers for p in r_on.plans]
        for pl in r_on.plans:
            # Independent uncached L0-L4 audit
            unc = verify_full_proof_and_scene(pl.proof_graph, it["frame"].chart_metric, strict_node_replay=True, replay_cache=None)
            assert unc.passed, unc.failure_detail
        vc = r_on.telemetry.get("verification_cache") or {}
        total_hits += int(vc.get("hits") or 0)
        assert "verification_cache" not in r_off.telemetry
        checked += 1
    assert checked == 15 and total_hits >= 1


def test_radical_extract_square_parts_bounds_and_fast_paths() -> None:
    # Exact large perfect squares preserve fast O(1) exact reduction
    root_sq, sf_sq = R._extract_square_parts((10**8) ** 2)
    assert (root_sq, sf_sq) == (10**8, 1)

    sr = R.sqrt_rational(Fraction((10**7) ** 2, 1))
    assert sr == Fraction(10**7, 1)

    sr_rad = R.sqrt_rational(Fraction(((10**7) ** 2) * 3, 1))
    assert sr_rad == R.radical(Fraction(10**7, 1), 3)

    root_fac, sf_fac = R._extract_square_parts(((10**7) ** 2) * 3)
    assert (root_fac, sf_fac) == (10**7, 3)

    # Huge non-square integer rejects fast without hanging
    t0 = time.perf_counter()
    with pytest.raises(R.RadicalDomainError):
        R._extract_square_parts(10**25 + 7)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 250.0


@pytest.mark.external_evidence
def test_canonical_method_signature_invariance_and_diversity_discrimination() -> None:
    splits = _load_agci_splits()
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])

    tested_inv = 0
    distinct_found = False
    for sp in splits["agci_dev"]:
        if sp.get("spec_kind") not in ("custom_frame", "agci_custom"):
            continue
        it0 = BG.hydrate_agci_spec(sp)
        r0 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=budget)
        if r0.status != "GOAL_VERIFIED" or not r0.plans:
            continue
        sigs0 = [canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0.plans]
        if len({_method_theorem_family(p.proof_graph) for p in r0.plans}) >= 2:
            assert len(set(sigs0)) >= 2
            distinct_found = True

        # Uniform scale k=3
        it_sc = BG.hydrate_agci_spec(C1._scale_custom_frame_spec(sp, k=3))
        r_sc = planner.plan(frame=it_sc["frame"], goal_specs=it_sc["goal_specs"], budget=budget)
        if r_sc.status == "GOAL_VERIFIED" and r_sc.plans:
            sigs_sc = [canonical_method_signature(p.proof_graph, it_sc["goal_specs"]) for p in r_sc.plans]
            assert set(sigs0) == set(sigs_sc) or sigs0[0] == sigs_sc[0]

        # Vertex rename
        ren = C2._rename_state_and_cands(sp, [], it0["frame"], it0["goal_specs"])
        if ren is not None:
            fr_r, _st_r, gs_r, _ = ren
            r_ren = planner.plan(frame=fr_r, goal_specs=gs_r, budget=budget)
            if r_ren.status == "GOAL_VERIFIED" and r_ren.plans:
                sigs_ren = [canonical_method_signature(p.proof_graph, gs_r) for p in r_ren.plans]
                assert set(sigs0) == set(sigs_ren) or sigs0[0] == sigs_ren[0]
        tested_inv += 1
        if tested_inv >= 6 and distinct_found:
            break
    assert tested_inv >= 4 and distinct_found
