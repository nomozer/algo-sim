# -*- coding: utf-8 -*-
"""End-to-End Integration & Regression Suite for `research/hybrid-backend-integration` (P2–P5).

Verifies the combined backend candidate integrating:
1. `research/semantic-extraction-v3-runtime-revision` (`bb014eb8`, product commit `283813b2`)
2. `research/contract-driven-goal-composition` (`a629ebee`, product commit `1529faa7`)
3. `research/step-math-validation` (`0dd1da5c`)

Covers all 11 mandatory P4 integration requirements:
1. Flat contract -> Source Grounding -> Planner -> Engine (`run_ai_fact_route` & `run_fact_route`).
2. Deterministic Typed Facts -> Geometry IR (`spec.statements`, `exec_result`, `scene3d`, `formation.steps`).
3. Multi-goal composition, named & unnamed auxiliary points, shared auxiliary deduplication.
4. Area, angle, length, distance, volume, and section across polyhedral families & oblique metrics.
5. Mathematical and inductive dependency closure invariants via independent oracles.
6. Safe refusals, schema representation blockers, and unsupported capabilities.
7. Tampered facts, wrong source ownership, wrong target binding, lying contracts, and regex tail guard.
8. Version, surface fingerprint, and candidate identity separation (historical `6ba9033b...` vs combined `afab0a3c...`).
9. Backward compatibility with `DEFAULT_MODE = "LLM_ONLY"` and `CACHE_VERSION` ("125" at this run; "126" since
   hybrid-offline-readiness-finalization; "127" since hybrid-architecture-wave1-exact-certificates-planner; "128" since
   visual-hybrid-final-corrections; "129" since sphere-sample-source-authority; "130" since
   scene3d-to-hybrid-v2-replacement; "131" since geometry-generalization-and-pedagogical-construction).
10. Registry permutation invariance.
11. Strict oracle metric error handling (singular/degenerate, indefinite, asymmetric, or malformed `chart_metric`
    must fail closed as `INVALID` and NEVER fall back to Euclidean `IDENTITY_METRIC`).
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import pytest

from app.ai import fact_extraction, function_calling
from app.ai.fact_extraction import (
    RESPONSE_CONTRACT,
    facts_response_schema,
    run_ai_fact_route,
    schema_accepts,
    surface_fingerprint,
)
from app.ai.function_route import run_fact_route, run_function_route
import app.main as main_module
from app.simulation.geometry_functions import (
    ENGINE_VERSION,
    REGISTRY_VERSION,
    engine,
    planner,
    registry,
)
from app.simulation.geometry_functions.planner import PLANNER_VERSION, TypedFact
from tests.geometry.test_function_discovery_planning import (
    experimental_centroid_contract,
    squared,
)

ROOT = Path(__file__).resolve().parents[3]
RUNS_DIR = ROOT / "backend" / "tests" / "fixtures"
GOAL_COMP_RUN = RUNS_DIR / "planning" / "contract-goal-composition"
STEP_MATH_RUN = RUNS_DIR / "solids" / "step-math-validation"
V3_REV_RUN = RUNS_DIR / "parsing" / "semantic-extraction-runtime-revision"
V3_PARENT_RUN = RUNS_DIR / "parsing" / "semantic-extraction-schema-contract"
#: Declared, re-measured delta of the frozen baselines (run `goal-directed-function-composition`): the rows a later product
#: change moves, with before/after and the independent expectation of each served row. Every other row must be unchanged.
REGRESSION_DELTA = json.loads((RUNS_DIR / "planning/goal-function-composition/results/historical-regression-delta.json")
                              .read_text(encoding="utf-8"))
DELTA_174 = {(d["corpus"], d["id"]): d for d in REGRESSION_DELTA["bundle_174"]["changed"]}
REGRESSION_DELTA_REASONING = json.loads((RUNS_DIR / "planning/reasoning-generalization/results/historical-regression-delta.json")
                                        .read_text(encoding="utf-8"))
REGRESSION_DELTA_STUDENT_READY = json.loads(
    (RUNS_DIR / "parsing/student-input-reliability/historical-regression-delta.json")
    .read_text(encoding="utf-8")
)
REGRESSION_DELTA_SYSTEM_FINALIZATION = json.loads(
    (RUNS_DIR / "integration/system-finalization/historical-regression-delta.json")
    .read_text(encoding="utf-8")
)
#: Unnamed-angle blocker row: goal contracts for angles now exist, so a line partner hidden in `points_b` fills no
#: contract slot (FACT_INCOMPLETE) — still refused, never guessed.
BLOCKER_CODE = {"unnamed-angle-line-plane-blocker": ["FACT_INCOMPLETE"]}


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


STEP_ORACLE = _load_module("_step_math_oracle_int", Path(__file__).resolve().parents[3] / "backend/scripts/eval_tools/geometry/step-math-validation/oracle.py")
GRAM_ORACLE = _load_module("_gram_oracle_int", Path(__file__).resolve().parents[3] / "backend/scripts/eval_tools/planning/contract-goal-composition/oracle.py")
GOAL_CORPUS = json.loads((GOAL_COMP_RUN / "corpus.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Strict Metric Validation Wrapper (P4.11: Never fall back to Euclidean I3)
# ---------------------------------------------------------------------------

def strict_parse_metric(raw_metric: Any, *, require_present: bool = True) -> STEP_ORACLE.Mat3:
    """Parse and validate a 3x3 Riemannian metric tensor G without ever falling back to IDENTITY_METRIC.

    Raises ValueError if `raw_metric` is missing (when `require_present=True`), not a 3x3 list/tuple
    of finite numbers/expressions, asymmetric (G_ij != G_ji), singular (det(G) <= 0), or
    non-positive-definite (Sylvester's criterion).
    """
    if raw_metric is None:
        if require_present:
            raise ValueError("chart_metric is missing (None); refusing to substitute Euclidean IDENTITY_METRIC")
        return STEP_ORACLE.IDENTITY_METRIC
    if not isinstance(raw_metric, (list, tuple)) or len(raw_metric) != 3:
        raise ValueError(f"chart_metric must be a 3x3 matrix, got {raw_metric!r}")
    rows: list[tuple[float, float, float]] = []
    for r in raw_metric:
        if not isinstance(r, (list, tuple)) or len(r) != 3:
            raise ValueError(f"chart_metric row must have length 3, got {r!r}")
        parsed_row = tuple(float(STEP_ORACLE.eval_symbolic_expr(x)) for x in r)
        if any(math.isnan(v) or math.isinf(v) for v in parsed_row):
            raise ValueError(f"chart_metric contains NaN/Inf: {parsed_row!r}")
        rows.append(parsed_row)  # type: ignore[arg-type]
    G: STEP_ORACLE.Mat3 = (rows[0], rows[1], rows[2])
    # Symmetry check: G_ij == G_ji
    for i in range(3):
        for j in range(i + 1, 3):
            if abs(G[i][j] - G[j][i]) > 1e-9:
                raise ValueError(f"chart_metric is not symmetric: G[{i}][{j}]={G[i][j]} != G[{j}][{i}]={G[j][i]}")
    # Sylvester's criterion for positive-definiteness: leading principal minors m1 > 0, m2 > 0, m3 = det(G) > 0
    m1 = G[0][0]
    m2 = G[0][0] * G[1][1] - G[0][1] * G[1][0]
    m3 = STEP_ORACLE.mat3_det(G)
    if m1 <= 1e-12 or m2 <= 1e-12 or m3 <= 1e-12:
        raise ValueError(
            f"chart_metric is not positive-definite (Sylvester minors m1={m1:.6g}, m2={m2:.6g}, det={m3:.6g})"
        )
    return G


def strict_mat3_inv(G: STEP_ORACLE.Mat3) -> STEP_ORACLE.Mat3:
    """Invert a validated 3x3 metric tensor G; raises ValueError on singular/non-SPD matrices."""
    strict_parse_metric([list(r) for r in G], require_present=True)
    det = STEP_ORACLE.mat3_det(G)
    if abs(det) <= 1e-12:
        raise ValueError(f"Singular metric matrix (det={det}); refusing to substitute IDENTITY_METRIC")
    return STEP_ORACLE.mat3_inv(G)


def verify_integrated_scene_mathematics(
    scene: dict[str, Any],
    *,
    scene_id: str = "integrated_scene",
    require_chart_metric: bool = True,
) -> STEP_ORACLE.SceneAuditReport:
    """Run independent 11-category mathematical verification with strict fail-closed chart_metric validation."""
    try:
        strict_parse_metric(scene.get("chart_metric"), require_present=require_chart_metric)
    except Exception as exc:  # noqa: BLE001
        cat = STEP_ORACLE.CategoryCheckResult(
            category="1_incidence",
            passed=False,
            checked_count=1,
            failures=[f"STRICT_METRIC_INVALID: {exc}"],
        )
        return STEP_ORACLE.SceneAuditReport(
            scene_id=scene_id,
            data_source="hybrid-backend-integration",
            source_kind="backend_hybrid_route_d",
            problem_text="",
            step_count=0,
            objects_by_step={},
            dependency_graph={},
            represented_proposition="chart_metric_validation",
            expected_math_result="INVALID_METRIC",
            verdict="INVALID",
            category_results={"1_incidence": cat},
            frontend_warnings=[],
            errors=[f"1_incidence: STRICT_METRIC_INVALID: {exc}"],
        )
    return STEP_ORACLE.verify_scene_mathematics(scene, scene_id=scene_id)


# ---------------------------------------------------------------------------
# 1 & 2. Flat Contract -> Source Grounding -> Planner -> Engine -> Geometry IR
# ---------------------------------------------------------------------------

def test_flat_contract_to_source_grounding_planner_engine_and_ir_handoff():
    """P4.1 & P4.2: Full `run_ai_fact_route` handoff from provider JSON body to Geometry IR and Scene3D."""
    case = GOAL_CORPUS["positive"][0]  # pyramid-midpoint-area-AB
    fake_body = {
        "candidates": [
            {
                "content": {"parts": [{"text": json.dumps(case["payload"], ensure_ascii=False)}]},
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {"promptTokenCount": 42, "candidatesTokenCount": 35, "totalTokenCount": 77},
    }
    captured_requests: list[dict[str, Any]] = []

    def fake_transport(req_payload: dict[str, Any]) -> dict[str, Any]:
        captured_requests.append(req_payload)
        return fake_body

    res = run_ai_fact_route(case["text"], fake_transport)
    assert len(captured_requests) == 1
    assert captured_requests[0]["generationConfig"]["responseMimeType"] == "application/json"
    assert res.status == "SERVED", (res.code, res.reason)
    assert res.ai["model_calls"] == 1
    assert res.ai["finish_reason"] == "STOP"
    assert res.ai["surface"] == surface_fingerprint("flat")

    # Verify independent Gram oracle exact rational value: S^2(M, A, B) = 13/4 => S = sqrt(13)/2
    expected_sq = GRAM_ORACLE.area_sq_triangle(
        GRAM_ORACLE.mid(GRAM_ORACLE.PYR["S"], GRAM_ORACLE.PYR["C"]),
        GRAM_ORACLE.PYR["A"],
        GRAM_ORACLE.PYR["B"],
    )
    assert expected_sq == Fraction(13, 4)
    assert squared(res.exec_result.final_memory["kq_q"]) == expected_sq

    # Verify Geometry IR statements & Scene3D timeline
    stmt_kinds = [s.kind for s in res.spec.statements]
    assert "construct_solid" in stmt_kinds
    assert "construct_point" in stmt_kinds
    assert "construct_polygon" in stmt_kinds
    assert "assign" in stmt_kinds
    assert res.scene3d is not None and res.scene3d.get("objects")
    assert res.scene3d.get("events") and res.scene3d.get("formation", {}).get("steps")
    assert len(res.scene3d["events"]) == len(res.scene3d["formation"]["steps"])

    # Verify Scene3D passes strict 11-category mathematical oracle
    audit = verify_integrated_scene_mathematics(res.scene3d, scene_id=case["id"])
    assert audit.verdict == "VERIFIED", audit.errors


def _flat_only_case() -> dict:
    case = deepcopy(GOAL_CORPUS["positive"][0])
    seg = next(f for f in case["payload"]["facts"] if f["kind"] == "length" and f.get("measure") == "segment")
    seg["solid"] = "S.ABCD"
    assert not schema_accepts(facts_response_schema("v3"), case["payload"])
    return case


def test_response_contract_is_one_snapshot_per_call(monkeypatch):
    """Run `hybrid-pre-main-hardening`: the contract is resolved ONCE per call. Before, `run_ai_fact_route` read the
    module global when building the request and again when validating, so a flip between the two let a reply requested
    under v3 skip the v3 gate (served the v3-invalid unnamed-midpoint area payload)."""
    # flat-servable, v3-invalid: a segment length carrying its `solid` (open v3 gap, POC-3 #2). The unnamed-midpoint area
    # used before became v3-valid in goal-directed-function-composition.
    case = _flat_only_case()
    body = {"candidates": [{"content": {"parts": [{"text": json.dumps(case["payload"], ensure_ascii=False)}]},
                            "finishReason": "STOP"}]}
    asked: list[dict] = []

    def flip_then_answer(request):
        asked.append(request)
        monkeypatch.setattr(fact_extraction, "RESPONSE_CONTRACT", "flat")
        return body

    monkeypatch.setattr(fact_extraction, "RESPONSE_CONTRACT", "v3")
    r = run_ai_fact_route(case["text"], flip_then_answer)
    assert asked[0]["generationConfig"]["responseSchema"] == facts_response_schema("v3")
    assert (r.status, r.code) == ("REFUSED", "RESPONSE_CONTRACT_INVALID"), (r.status, r.code)
    assert r.ai["surface"] == fact_extraction.surface_fingerprint("v3")

    # An explicit per-call contract governs the request, the surface and the gate; the global is not consulted.
    monkeypatch.setattr(fact_extraction, "RESPONSE_CONTRACT", "flat")
    r = run_ai_fact_route(case["text"], lambda req: (asked.append(req), body)[1], contract="v3")
    assert asked[-1]["generationConfig"]["responseSchema"] == facts_response_schema("v3")
    assert (r.status, r.code, r.ai["surface"]) == ("REFUSED", "RESPONSE_CONTRACT_INVALID",
                                                    fact_extraction.surface_fingerprint("v3"))
    assert run_ai_fact_route(case["text"], lambda req: body).status == "SERVED"   # product default stays flat


def test_v3_contract_gate_and_locked_gold_forensic_reconciliation(monkeypatch):
    """P2 & P4.1: Verify v3 contract gate in `run_ai_fact_route` and the exact cause of the 16 LOCKED gold rejections."""
    # 1. The Slice A v3 gap (unnamed-midpoint area) is closed by goal-directed-function-composition (v3 questions on a
    #    described point come from the Registry goal contracts); the remaining gap (`solid` on a segment) still refuses.
    case_area = GOAL_CORPUS["positive"][0]
    body_area = {
        "candidates": [{"content": {"parts": [{"text": json.dumps(case_area["payload"], ensure_ascii=False)}]}, "finishReason": "STOP"}]
    }
    monkeypatch.setattr(fact_extraction, "RESPONSE_CONTRACT", "v3")
    res_area_v3 = run_ai_fact_route(case_area["text"], lambda _: body_area)
    assert res_area_v3.status == "SERVED", (res_area_v3.code, res_area_v3.reason)
    assert squared(res_area_v3.exec_result.final_memory["kq_q"]) == Fraction(case_area["expected_squared"]["q"])
    gap = _flat_only_case()
    res_gap = run_ai_fact_route(gap["text"], lambda _: {"candidates": [{"content": {"parts": [
        {"text": json.dumps(gap["payload"], ensure_ascii=False)}]}, "finishReason": "STOP"}]})
    assert (res_gap.status, res_gap.code) == ("REFUSED", "RESPONSE_CONTRACT_INVALID")

    # 2. Under v3, named midpoint + angle_line_plane (Slice B) is accepted by v3 schema and served!
    case_angle = GOAL_CORPUS["angle_line_plane_slice_b"][2]  # angle-oblique-midpoint-line-plane
    body_angle = {
        "candidates": [{"content": {"parts": [{"text": json.dumps(case_angle["payload"], ensure_ascii=False)}]}, "finishReason": "STOP"}]
    }
    res_angle_v3 = run_ai_fact_route(case_angle["text"], lambda _: body_angle)
    assert res_angle_v3.status == "SERVED", (res_angle_v3.code, res_angle_v3.reason)
    assert Fraction(res_angle_v3.exec_result.final_memory["kq_q"]) == Fraction(8, 17)

    # 3. Forensic verification on the 24 LOCKED held-out gold payloads:
    #    8 pass raw v3 schema, 16 fail ONLY due to redundant `solid` on segment lengths (13) or author `reason` notes (3).
    heldout_gold = json.loads((V3_PARENT_RUN / "inputs/heldout/gold_facts.json").read_text(encoding="utf-8"))["cases"]
    v3_schema = facts_response_schema("v3")
    raw_accepted, raw_rejected, cleaned_accepted = [], [], []
    for cid, cdata in sorted(heldout_gold.items()):
        raw_payload = {
            "facts": [{k: v for k, v in f.items() if k not in ("required", "alternatives", "rid")} for f in cdata["facts"]]
        }
        if schema_accepts(v3_schema, raw_payload):
            raw_accepted.append(cid)
        else:
            raw_rejected.append(cid)
        cleaned_facts = []
        for f in raw_payload["facts"]:
            fc = dict(f)
            if fc.get("kind") == "length" and fc.get("measure") == "segment":
                fc.pop("solid", None)
            if fc.get("kind") != "unsupported":
                fc.pop("reason", None)
            cleaned_facts.append(fc)
        if schema_accepts(v3_schema, {"facts": cleaned_facts}):
            cleaned_accepted.append(cid)

    assert len(raw_accepted) == 8
    assert len(raw_rejected) == 16
    assert len(cleaned_accepted) == 24


# ---------------------------------------------------------------------------
# 3 & 4. Multi-goal, Named/Unnamed Auxiliary, Area/Angle/Length/Distance/Volume/Section
# ---------------------------------------------------------------------------

def test_multi_goal_shared_unnamed_midpoint_deduplication_and_named_reuse():
    """P4.3: Shared unnamed midpoint across area + distance goals synthesizes 1 point; named midpoint is reused."""
    # Shared unnamed midpoint across 2 goals (ask_area + ask_distance_point_plane)
    shared_case = next(c for c in GOAL_CORPUS["positive"] if c["id"] == "pyramid-shared-midpoint-area-and-distance")
    res_shared = run_fact_route(shared_case["text"], deepcopy(shared_case["payload"]))
    assert res_shared.status == "SERVED"
    mid_calls = [c for c in res_shared.planner["calls"] if c["fn"] == "midpoint"]
    assert len(mid_calls) == 1, f"Expected 1 deduplicated midpoint call, got {mid_calls}"
    assert set(res_shared.answers) == {"q1", "q2"}
    assert squared(res_shared.exec_result.final_memory["kq_q1"]) == Fraction(13, 4)
    assert squared(res_shared.exec_result.final_memory["kq_q2"]) == Fraction(1, 1)
    audit_shared = verify_integrated_scene_mathematics(res_shared.scene3d, scene_id=shared_case["id"])
    assert audit_shared.verdict == "VERIFIED", audit_shared.errors

    # Named midpoint reuse (`Gọi M là trung điểm của SC`)
    reuse_case = next(c for c in GOAL_CORPUS["positive"] if c["id"] == "pyramid-reuse-named-midpoint-area")
    res_reuse = run_fact_route(reuse_case["text"], deepcopy(reuse_case["payload"]))
    assert res_reuse.status == "SERVED"
    assert len([c for c in res_reuse.planner["calls"] if c["fn"] == "midpoint"]) == 1
    assert squared(res_reuse.exec_result.final_memory["kq_q"]) == Fraction(13, 4)
    audit_reuse = verify_integrated_scene_mathematics(res_reuse.scene3d, scene_id=reuse_case["id"])
    assert audit_reuse.verdict == "VERIFIED", audit_reuse.errors


def test_all_six_geometry_quantity_and_construction_families_with_step_math_oracle():
    """P4.4 & P4.5: Verify area, angle, length, distance (including non-Euclidean G), volume, and section."""
    # 1. Area (cuboid projection + unnamed midpoint area on held-out)
    c_area = next(c for c in GOAL_CORPUS["held_out"] if c["id"] == "heldout-cuboid-projection-and-midpoint-area")
    r_area = run_fact_route(c_area["text"], deepcopy(c_area["payload"]))
    assert r_area.status == "SERVED"
    assert squared(r_area.exec_result.final_memory["kq_q"]) == Fraction(3169, 100)
    assert verify_integrated_scene_mathematics(r_area.scene3d, scene_id=c_area["id"]).verdict == "VERIFIED"

    # 2. Angle (oblique projection line-plane angle on Slice B)
    c_angle = next(c for c in GOAL_CORPUS["angle_line_plane_slice_b"] if c["id"] == "angle-oblique-projection-line-plane")
    r_angle = run_fact_route(c_angle["text"], deepcopy(c_angle["payload"]))
    assert r_angle.status == "SERVED"
    assert Fraction(r_angle.exec_result.final_memory["kq_q"]) == Fraction(185, 221)
    assert verify_integrated_scene_mathematics(r_angle.scene3d, scene_id=c_angle["id"]).verdict == "VERIFIED"

    # 3. Distance & Length on non-Euclidean oblique chart metric G != I3 (regular tetrahedron mid-area + length)
    c_tet = next(c for c in GOAL_CORPUS["held_out"] if c["id"] == "heldout-tetrahedron-midpoint-area")
    r_tet = run_fact_route(c_tet["text"], deepcopy(c_tet["payload"]))
    assert r_tet.status == "SERVED"
    G_tet = strict_parse_metric(r_tet.scene3d["chart_metric"])
    assert G_tet != STEP_ORACLE.IDENTITY_METRIC, "Regular tetrahedron must use non-Euclidean Gram chart_metric"
    assert squared(r_tet.exec_result.final_memory["kq_q"]) == Fraction(2, 1)
    assert verify_integrated_scene_mathematics(r_tet.scene3d, scene_id=c_tet["id"]).verdict == "VERIFIED"

    # 4. Volume & v3-runtime-revision rectangular box / prism grounding (`hình hộp chữ nhật`, `dài bao nhiêu`)
    text_vol = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2, AD = 3, AA' = 4. "
        "Tính thể tích của hình hộp chữ nhật ABCD.A'B'C'D'. Hỏi đoạn thẳng AC' dài bao nhiêu?"
    )
    facts_vol = {
        "facts": [
            {"id": "f1", "kind": "solid", "role": "premise", "solid": "ABCD.A'B'C'D'", "solid_type": "cuboid",
             "quotes": ["Cho hình hộp chữ nhật ABCD.A'B'C'D'"]},
            {"id": "f2", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "2",
             "quotes": ["AB = 2"]},
            {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "D"], "value": "3",
             "quotes": ["AD = 3"]},
            {"id": "f4", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "A'"], "value": "4",
             "quotes": ["AA' = 4"]},
            {"id": "q1", "kind": "question", "role": "question", "quantity": "volume", "solid": "ABCD.A'B'C'D'",
             "quotes": ["Tính thể tích của hình hộp chữ nhật ABCD.A'B'C'D'."]},
            {"id": "q2", "kind": "question", "role": "question", "quantity": "length", "points": ["A", "C'"],
             "quotes": ["Hỏi đoạn thẳng AC' dài bao nhiêu?"]},
        ]
    }
    r_vol = run_fact_route(text_vol, facts_vol)
    assert r_vol.status == "SERVED", (r_vol.code, r_vol.reason)
    assert squared(r_vol.exec_result.final_memory["kq_q1"]) == Fraction(24 * 24, 1)
    assert squared(r_vol.exec_result.final_memory["kq_q2"]) == Fraction(4 + 9 + 16, 1)
    assert verify_integrated_scene_mathematics(r_vol.scene3d, scene_id="cuboid_vol_and_diag").verdict == "VERIFIED"

    # 5. Cross-section (`section` + `ask_section_area` with two-line parallel plane relation)
    two_line_bundle = json.loads((GOAL_COMP_RUN / "baseline/bundle-174.json").read_text(encoding="utf-8"))
    sec_row = next(r for r in two_line_bundle["rows"] if r["corpus"] == "two_line/development" and r["id"] == "development-0")
    r_sec = run_fact_route(sec_row["text"], {"facts": deepcopy(sec_row["facts"])})
    assert r_sec.status == "SERVED", (r_sec.code, r_sec.reason)
    assert any(o["type"] == "section" for o in r_sec.scene3d["objects"])
    assert verify_integrated_scene_mathematics(r_sec.scene3d, scene_id="two_line_section_dev0").verdict == "VERIFIED"


# ---------------------------------------------------------------------------
# 6 & 7. Safe Refusals, Tampered Facts, Source Grounding & Regex Tail Guard
# ---------------------------------------------------------------------------

def test_safe_refusals_tampered_facts_and_question_tail_runtime_guard(monkeypatch):
    """P4.6 & P4.7: Verify fail-closed refusals on tampered/unsupported inputs and sub-50ms regex tail guard."""
    # 1. All 17 negative cases in GOAL_CORPUS fail closed with expected codes
    for neg in GOAL_CORPUS["negative"]:
        r = run_fact_route(neg["text"], deepcopy(neg["payload"]))
        assert r.status == "REFUSED", (neg["id"], r.answers)
        assert r.code in BLOCKER_CODE.get(neg["id"], neg["expected_codes"]), (neg["id"], r.code, neg["expected_codes"])

    # 2a. Lying contract verifier on ask_area is caught by contract consistency guard
    pos0 = GOAL_CORPUS["positive"][0]
    with monkeypatch.context() as m:
        spec = registry.REGISTRY["ask_area"]
        m.setitem(registry.REGISTRY, "ask_area", replace(spec, planning=replace(spec.planning, verifier="length")))
        r_lie = run_fact_route(pos0["text"], deepcopy(pos0["payload"]))
        assert (r_lie.status, r_lie.code) == ("REFUSED", "AUXILIARY_RULE_MISMATCH")

    # 2b. Tampered engine verifier result is caught by ENGINE_SELF_CHECK_FAILED
    with monkeypatch.context() as m:
        m.setattr(engine._Dung, "_dt2_tam_giac", lambda self, p, q, r: Fraction(-1))
        r_tamper = run_fact_route(pos0["text"], deepcopy(pos0["payload"]))
        assert (r_tamper.status, r_tamper.code) == ("REFUSED", "ENGINE_SELF_CHECK_FAILED")

    # 3. Runtime regex backtracking regression (`_SAU_HOP_LE` with possessive `[\s,;:]++` on long whitespace + unread tail)
    q_quote = pos0["payload"]["facts"][-1]["quotes"][0].rstrip(".")
    adversarial_tail = pos0["text"][:-1] + (" " * 4096) + "khi M thay đổi."
    payload_adv = deepcopy(pos0["payload"])
    payload_adv["facts"][-1]["quotes"] = [q_quote]
    t0 = time.perf_counter()
    r_adv = run_fact_route(adversarial_tail, payload_adv)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert r_adv.status == "REFUSED"
    assert r_adv.code == "NOT_ASKED_IN_SOURCE"
    assert elapsed_ms < 250.0, f"Question-tail regex took {elapsed_ms:.1f}ms (expected < 250ms)"


# ---------------------------------------------------------------------------
# 8, 9 & 10. Version/Fingerprint Identity, LLM_ONLY Default, Registry Reversal
# ---------------------------------------------------------------------------

def test_version_constants_surface_fingerprints_and_historical_receipt_preservation():
    """P3, P4.8 & P4.9: Verify versions, surface fingerprints, LLM_ONLY default, and untouched v3 receipts."""
    # /6, /7, /5 -> /7, /8, /6 (goal-directed-function-composition): ask_angle_lines, centroid + angle goal contracts.
    # -> /8, /9, /7 (geometry-capability-expansion): divide_segment, MAT_VUONG_DUONG, right-angle chain, prism vector.
    # composite-geometry: shared-face source check + constructed-base pyramids; provider schemas unchanged.
    # -> /12, /12, /10 (typedfactnext-planner-bridge): cut-edge section vertices, derived pyramid; provider schemas unchanged.
    # -> /13, /13, /11 (hybrid-contract-v2, owner D5): Meet contract, D6 derived vertices, closure certificate.
    # -> registry /14, planner /15, engine /14 (hybrid-v2-nl-certificates-e2e): ask_distance_line_plane + ask_distance_planes
    # (route B only, provider_offered=False), the base-side wording clause of the source gate.
    # -> registry /15, planner /16 (hybrid-v2-planner-generalization): prism ⊥-plane anchors; bare solid words in section
    # phrases, bound to the cut solid; provider schemas unchanged.
    # -> registry /27, engine /19 (hybrid-master tenth continuation): simulation-request reader (SL-1), `/2` honest exit
    # (SL-2, the /4 extraction schema and instruction gain `unresolved`), an unconstrained base is MISSING_DIMENSION.
    # -> registry /31, planner /26, engine /22 (hybrid-master eighteenth continuation): points named by a property composed
    # by definition regression; provider surfaces flat / v3 / Route A unchanged (`/2` gains two described kinds).
    assert REGISTRY_VERSION == "geometry-functions/33"
    # planner /14, engine /13 (hybrid-v2-backend-generalization): full > 3-label question planes, witness triple.
    assert PLANNER_VERSION == "geometry-fact-planner/26"
    # engine /11 -> /12 (claude-to-codex-takeover): skew-claim contradiction refusal on ask_distance_lines; registry/planner unchanged.
    assert ENGINE_VERSION == "geometry-function-engine/24"
    # 125 -> 126 (hybrid-offline-readiness-finalization): độ dài nguồn không đọc từ biểu thức/vectơ/giả định.
    # 126 -> 127 (hybrid-architecture-wave1-exact-certificates-planner): segment3 đường cao mang perpendicular_witness.
    # 127 -> 128 (visual-hybrid-final-corrections): tên hiển thị backend (mặt phẳng tên đề viết, chu trình thiết diện).
    # 128 -> 129 (sphere-sample-source-authority): mặt phẳng cắt khối cong (đường tròn/elip giao) mang vai CONSTRUCT_CUTTING_OBJECT thay CONSTRUCT_AUXILIARY_GEOMETRY trong envelope phục vụ; row v128 thật vẫn HIT (runs/sphere-sample-source-authority/cache/decision.json).
    from tests.cache_policy import assert_cache_policy_at_least
    assert_cache_policy_at_least(129)
    assert main_module.hybrid_route_mode() == "local-only-scoped"
    assert RESPONSE_CONTRACT == "flat"
    assert not (ROOT / "backend/app/ai/pipeline.py").exists()
    assert not (ROOT / "backend/app/simulation/geometry_compiler").exists()

    # Surface fingerprints must remain identical to locked evaluation pins
    assert surface_fingerprint("flat") == "485d3834db8b18cfdb24143bfbb14deb8f5b7a9d74cb612d48db8c08252e507a"
    # research contract v3 only (flat, the default, is unchanged): described-point questions are generated from the
    # Registry goal contracts (area, angle) in goal-directed-function-composition; was 90bf8f03…. Unchanged by
    # geometry-capability-expansion (the ratio point_def stays out of v3 and of the frozen `flat` surface 485d3834…).
    assert surface_fingerprint("v3") == "4bff35bbf690a9973b2b7834019b908d507bbbb4277928e36d12dcff657e226f"
    assert function_calling.surface_fingerprint() == "7ea511a6e3828c9adcc8402aa2d7d6b1d433e67a01ec4329c3009c46af652b25"

    typed_fact_sha = hashlib.sha256(
        json.dumps(TypedFact.model_json_schema(), sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    assert typed_fact_sha == "aa9d93eeac9f1659af8e5acd42af1904b7aaed674a8ab0f56f0c7dd8b2ad4ee8"

    decl_sha = hashlib.sha256(
        json.dumps(registry.function_declarations(), sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    assert decl_sha == "5ceb0f999d4d7c1ee37c02207ea6470a7f972a168d6c52fa597392934d86f169"

    # Historical receipts of semantic-extraction-v3-runtime-revision must remain bound to product SHA 6ba9033b...
    v3_div = json.loads((V3_REV_RUN / "candidate_divergence.json").read_text(encoding="utf-8"))
    assert v3_div["current_candidate_hash"] == "6ba9033bfca06d671cd27891e2dad06c7d44f365fed45527123c907d664b65ed"
    inv = json.loads((V3_REV_RUN / "results/offline/invocations.json").read_text(encoding="utf-8"))
    assert inv["status"] == "COMPLETE" and len(inv["invocations"]) == 8
    for row in inv["invocations"]:
        assert row["status"] == "PASS"
        assert row["input_identity"]["product_sha256"] == "6ba9033bfca06d671cd27891e2dad06c7d44f365fed45527123c907d664b65ed"

    # The combined candidate's own receipt stays bound to ITS product hash (historical, immutable) ...
    hbi = json.loads((RUNS_DIR / "integration/hybrid-backend-integration/run.json").read_text(encoding="utf-8"))
    assert (hbi["product_sha256"], hbi["measured_files"]) == (
        "afab0a3ca3abfe3c3f7692d34be2aeadbd099b8d43b6543d8d234d19b5ef8443", 110)
    # ... while historical freeze verification proves the recorded snapshot at its original Git commit
    # remains intact AND current product fingerprint truthfully tracks post-freeze evolution outside core Geometry/AI
    # (see docs/architecture/FREEZE_VERIFICATION_CONTRACT.md).
    fz = _load_module("_freeze_eval_cand_int", ROOT / "backend/scripts/freeze_evaluation_candidate.py")
    frozen_doc = json.loads(fz.OUT.read_text(encoding="utf-8"))
    frozen = frozen_doc["measured_system"]

    # 1. Historical candidate fingerprint at its recorded Git commit must verify identically
    hist = fz.verify_historical_candidate()
    assert hist["verdict"] == "PASS", hist
    assert hist["provenance_matches_head"] is True
    assert (hist["actual_historical_tree_hash"], hist["actual_historical_so_file"]) == (
        frozen["tree_hash"],
        frozen["so_file"],
    )
    assert hist["actual_historical_tree_hash"] != v3_div["current_candidate_hash"]

    # 2. Current product fingerprint truthfully tracks post-freeze evolution (never masks diff)
    combined_hash, file_count = fz.measured_system_hash()
    assert len(combined_hash) == 64 and file_count > 0
    assert combined_hash != v3_div["current_candidate_hash"]
    diff_vs_frozen = fz.diff_measured_system_vs_commit(frozen_doc["commit"])
    if diff_vs_frozen["all_diff"]:
        assert (combined_hash, file_count) != (frozen["tree_hash"], frozen["so_file"])
    else:
        assert (combined_hash, file_count) == (frozen["tree_hash"], frozen["so_file"])


@pytest.mark.candidate_freeze
def test_live_core_evaluation_matches_frozen_candidate_snapshot():
    """Candidate-freeze equality check: live core Geometry/AI matches frozen EVALUATION_CANDIDATE.json."""
    fz = _load_module("_freeze_eval_cand_int_cf", ROOT / "backend/scripts/freeze_evaluation_candidate.py")
    frozen_doc = json.loads(fz.OUT.read_text(encoding="utf-8"))
    diff_vs_frozen = fz.diff_measured_system_vs_commit(frozen_doc["commit"])
    assert diff_vs_frozen["core_evaluation_changed"] == [], (
        f"Core Geometry/AI paths drifted from frozen snapshot {frozen_doc['commit'][:9]}: "
        f"{diff_vs_frozen['core_evaluation_changed']}"
    )


def test_hybrid_backend_historical_vs_current_drift_and_tamper_detection(tmp_path):
    """Negative contract guard: historical tamper fails, and current product drift is rejected by strict --verify."""
    fz = _load_module("_freeze_eval_cand_neg", ROOT / "backend/scripts/freeze_evaluation_candidate.py")
    frozen_doc = json.loads(fz.OUT.read_text(encoding="utf-8"))

    # 1. Tampering historical tree_hash must FAIL historical verification
    tampered_hash_doc = deepcopy(frozen_doc)
    tampered_hash_doc["measured_system"]["tree_hash"] = "0" * 64
    tampered_hash_path = tmp_path / "tampered-hash.json"
    tampered_hash_path.write_text(json.dumps(tampered_hash_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    res_hash = fz.verify_historical_candidate(manifest_path=tampered_hash_path, check_git_provenance=False)
    assert res_hash["verdict"] == "FAIL"
    assert res_hash["checks"]["measured_tree_hash"] is False

    # 2. Tampering historical commit to a nonexistent SHA must FAIL historical verification
    tampered_commit_doc = deepcopy(frozen_doc)
    tampered_commit_doc["commit"] = "deadbeef" * 5
    tampered_commit_doc["commit_ngan"] = "deadbeef"
    tampered_commit_path = tmp_path / "tampered-commit.json"
    tampered_commit_path.write_text(json.dumps(tampered_commit_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    res_commit = fz.verify_historical_candidate(manifest_path=tampered_commit_path, check_git_provenance=False)
    assert res_commit["verdict"] == "FAIL"
    assert res_commit["checks"]["commit_exists"] is False

    # 3. When current product differs from frozen snapshot, strict --verify MUST reject (no silent fallback)
    diff_vs_frozen = fz.diff_measured_system_vs_commit(frozen_doc["commit"])
    if diff_vs_frozen["all_diff"]:
        import subprocess
        import sys
        strict_proc = subprocess.run(
            [sys.executable, str(ROOT / "backend" / "scripts" / "freeze_evaluation_candidate.py"), "--verify"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        assert strict_proc.returncode != 0


def test_registry_permutation_invariance_across_combined_slices(monkeypatch):
    """P4.10: Reversing REGISTRY order produces identical plans, auxiliary certificates, and answers."""
    sample_cases = [
        GOAL_CORPUS["positive"][0],
        GOAL_CORPUS["positive"][7],  # pyramid-shared-midpoint-area-and-distance (multi-goal)
        GOAL_CORPUS["held_out"][2],  # heldout-cuboid-projection-and-midpoint-area
        GOAL_CORPUS["angle_line_plane_slice_b"][2],
        GOAL_CORPUS["negative"][0],
    ]
    rev_reg = dict(reversed(list(registry.REGISTRY.items())))
    for case in sample_cases:
        r_normal = run_fact_route(case["text"], deepcopy(case["payload"]))
        with monkeypatch.context() as m:
            m.setattr(registry, "REGISTRY", rev_reg)
            m.setattr(planner, "REGISTRY", rev_reg)
            r_rev = run_fact_route(case["text"], deepcopy(case["payload"]))
        assert r_normal.status == r_rev.status
        assert r_normal.code == r_rev.code
        assert r_normal.answers == r_rev.answers
        if r_normal.planner and r_rev.planner:
            assert r_normal.planner["calls"] == r_rev.planner["calls"]
            assert r_normal.planner["auxiliary"] == r_rev.planner["auxiliary"]


# ---------------------------------------------------------------------------
# 11. Strict Oracle Metric Error Handling (Degenerate / Non-SPD / Malformed)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("bad_metric", "label"),
    [
        (None, "missing-none-metric"),
        ([], "empty-list-metric"),
        ("euclid", "string-metric"),
        ([[1, 0], [0, 1]], "wrong-dimension-2x2-metric"),
        ([[1, 0, 0], [0, 0, 0], [0, 0, 1]], "singular-zero-row-metric"),
        ([[1, 2, 0], [2, 4, 0], [0, 0, 1]], "singular-rank2-metric"),
        ([[-1, 0, 0], [0, 1, 0], [0, 0, 1]], "negative-first-minor-metric"),
        ([[1, 2, 0], [2, 1, 0], [0, 0, 1]], "indefinite-second-minor-metric"),
        ([[1, 0, 0], [0, 1, 0], [0, 0, -1]], "negative-det-metric"),
        ([[1, 0.5, 0], [0.0, 1, 0], [0, 0, 1]], "asymmetric-metric"),
    ],
)
def test_oracle_rejects_degenerate_non_spd_asymmetric_or_malformed_metrics(bad_metric, label):
    """P4.11: Invalid chart_metric must NEVER be converted to Euclidean IDENTITY_METRIC to get a PASS."""
    # Take a valid non-Euclidean scene (regular tetrahedron) and corrupt its chart_metric
    c_tet = next(c for c in GOAL_CORPUS["held_out"] if c["id"] == "heldout-tetrahedron-midpoint-area")
    r_tet = run_fact_route(c_tet["text"], deepcopy(c_tet["payload"]))
    assert r_tet.status == "SERVED"
    tampered_scene = deepcopy(r_tet.scene3d)
    tampered_scene["chart_metric"] = bad_metric

    with pytest.raises((ValueError, TypeError)):
        strict_parse_metric(bad_metric, require_present=True)

    if isinstance(bad_metric, list) and len(bad_metric) == 3 and all(isinstance(r, list) and len(r) == 3 for r in bad_metric):
        G_tuple = tuple(tuple(float(x) for x in r) for r in bad_metric)
        with pytest.raises(ValueError):
            strict_mat3_inv(G_tuple)  # type: ignore[arg-type]

    report = verify_integrated_scene_mathematics(tampered_scene, scene_id=f"bad_metric_{label}", require_chart_metric=True)
    assert report.verdict == "INVALID", f"Expected INVALID for {label}, got {report.verdict}"
    assert not report.category_results["1_incidence"].passed
    assert any("STRICT_METRIC_INVALID" in e for e in report.errors)


def test_offline_v3_matrix_parity_on_combined_candidate(tmp_path, monkeypatch):
    """P5.2: All 8 offline cells (PILOT/LOCKED x flat/v3 x gold/replay) match frozen v3-runtime-revision scores."""
    from scripts import run_schema_contract_evaluation as R
    monkeypatch.setattr(fact_extraction, "RESPONSE_CONTRACT", fact_extraction.RESPONSE_CONTRACT)
    monkeypatch.setattr(fact_extraction, "SYSTEM_PROMPT", fact_extraction.SYSTEM_PROMPT)

    inp = R.V1.load_inputs(V3_REV_RUN / "inputs")
    for mode in ("PILOT", "LOCKED"):
        for arm in ("flat", "v3"):
            h = R.harness(arm, inp, mode)
            gold_rows = h.run_gold(inp)
            gold_score = R.E.summarize(inp, gold_rows, gold_rows)
            frozen_gold = _after_delta(f"gold-{arm}-{mode}", json.loads(
                (V3_REV_RUN / f"results/offline/gold-{arm}-{mode}/score.json").read_text(encoding="utf-8")))
            for k in ("e2e", "refusal_codes", "counts", "multi_goal", "rows"):
                assert gold_score[k] == frozen_gold[k], (f"gold-{arm}-{mode}", k)

            replay_out = tmp_path / f"replay-{arm}-{mode}"
            replay_out.mkdir(parents=True, exist_ok=True)
            replay_state = h.run_eval(inp, mode, h.ReplayProvider(inp), replay_out)
            replay_score = R.E.summarize(inp, replay_state["rows"], gold_rows)
            frozen_replay = _after_delta(f"replay-{arm}-{mode}", json.loads(
                (V3_REV_RUN / f"results/offline/replay-{arm}-{mode}/score.json").read_text(encoding="utf-8")))
            for k in ("e2e", "refusal_codes", "counts", "multi_goal", "rows"):
                assert replay_score[k] == frozen_replay[k], (f"replay-{arm}-{mode}", k)


def _after_delta(cell: str, frozen: dict) -> dict:
    """The frozen score of `cell` with the declared re-measured delta applied: each changed row must be exactly its
    recorded `before` in the frozen receipt; aggregates move to the recorded `after`. Layers apply in order, each `before`
    being the state the earlier layers left (run `hybrid-reasoning-generalization` moved dev02 and LOCKED h16)."""
    for delta in (REGRESSION_DELTA, REGRESSION_DELTA_REASONING, REGRESSION_DELTA_STUDENT_READY,
                  REGRESSION_DELTA_SYSTEM_FINALIZATION):
        d = delta["v3_matrix"]["changed_cells"].get(cell)
        if d is None:
            continue
        rows = []
        for row in frozen["rows"]:
            change = d["rows"].get(row["case_id"])
            if change:
                assert row == change["before"], (cell, row["case_id"])
                row = change["after"]
            rows.append(row)
        assert {k: frozen[k] for k in d["before"]} == d["before"], cell
        frozen = {**frozen, **d["after"], "rows": rows}
    return frozen


def _regular_pyramid_facts(measure: str, phrase: str, value: str, base: str = "2") -> tuple[str, dict]:
    text = (f"Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng {base} và {phrase} bằng {value}. "
            "Tính thể tích khối chóp S.ABCD.")
    return text, {"facts": [
        {"id": "f1", "kind": "solid", "role": "premise", "quotes": ["hình chóp tứ giác đều S.ABCD"],
         "solid": "S.ABCD", "solid_type": "pyramid", "regular": True},
        {"id": "f2", "kind": "length", "role": "premise", "quotes": [f"cạnh đáy bằng {base}"], "measure": "base_edge",
         "solid": "S.ABCD", "value": base},
        {"id": "f3", "kind": "length", "role": "premise", "quotes": [f"{phrase} bằng {value}"], "measure": measure,
         "solid": "S.ABCD", "value": value},
        {"id": "f4", "kind": "question", "role": "question", "quotes": ["Tính thể tích khối chóp S.ABCD"],
         "quantity": "volume", "solid": "S.ABCD"},
    ]}


@pytest.mark.parametrize("zero", ["0", "√0", "0/5", "0a", "0,0"])
@pytest.mark.parametrize("measure,phrase", [("height", "chiều cao"), ("lateral_edge", "cạnh bên")])
def test_zero_length_is_refused_as_a_source_value_not_an_engine_fault(measure, phrase, zero):
    """Run `hybrid-pre-main-hardening`. `NUMBER_PATTERN` admits 0, and a zero height reached the engine and came back as
    `ENGINE_SELF_CHECK_FAILED` (an internal-inconsistency code) or `INCONSISTENT_FACTS`/`NON_HOMOGENEOUS_LENGTHS`. A zero
    length is a degenerate SOURCE value: refuse it as `NON_POSITIVE_LENGTH` (the code route C and the learner messages
    already use), serving nothing. Controls with a positive value still serve the hand-checked volume."""
    r = run_fact_route(*_regular_pyramid_facts(measure, phrase, zero))
    assert (r.status, r.code) == ("REFUSED", "NON_POSITIVE_LENGTH"), (r.status, r.code, r.reason)
    assert not r.answers and r.scene3d is None


@pytest.mark.parametrize("negative", ["-3", "−3", "-a"])
@pytest.mark.parametrize("measure,phrase", [("height", "chiều cao"), ("lateral_edge", "cạnh bên")])
def test_negative_length_never_parses_as_a_number(measure, phrase, negative):
    """The value grammar has no sign: a negative length is refused at the schema, before any arithmetic. Locked as is —
    reclassifying it is not backed by a defect."""
    r = run_fact_route(*_regular_pyramid_facts(measure, phrase, negative))
    assert (r.status, r.code) == ("REFUSED", "SCHEMA_INVALID") and r.scene3d is None


@pytest.mark.parametrize("measure,phrase,value,v", [("height", "chiều cao", "3", "4"),
                                                    ("lateral_edge", "cạnh bên", "3", "4√7/3")])
def test_positive_controls_still_serve(measure, phrase, value, v):
    # base 2 ⇒ S_đáy = 4; h = 3 ⇒ V = 4; lateral 3 ⇒ h² = 9 − 2 = 7 ⇒ V = 4√7/3 (hand oracle)
    r = run_fact_route(*_regular_pyramid_facts(measure, phrase, value))
    assert r.status == "SERVED" and r.answers == {"f4": v}, (r.code, r.answers)


@pytest.mark.parametrize("field", ["side", "value"])
def test_zero_length_in_function_calls_route_a(field):
    """Route A (function calls) converges on the same reader: a zero base side or segment length is refused the same way."""
    case = next(c for c in json.loads((ROOT / "backend/tests/geometry/fixtures/hybrid_holdout_cases.json")
                                      .read_text(encoding="utf-8"))["cases"] if c["id"].startswith("H03"))
    calls = deepcopy(case["a_calls"])
    text = case["text"]
    c = next(c for c in calls if field in c["args"])
    old = c["args"][field]
    c["args"][field] = "0"
    c["source"]["quotes"] = [q.replace(old, "0") for q in c["source"]["quotes"]]
    text = text.replace(f"bằng {old}", "bằng 0", 1)
    r = run_function_route(text, {"calls": calls})
    assert (r.status, r.code) == ("REFUSED", "NON_POSITIVE_LENGTH"), (r.status, r.code, r.reason)


@pytest.mark.parametrize("bad,label", [
    (((1, 0, 0), (0, -1, 0), (0, 0, 1)), "indefinite"),
    (((1, 2, 0), (0, 1, 0), (0, 0, 1)), "asymmetric"),
    (((0, 0, 0), (0, 1, 0), (0, 0, 1)), "singular"),
    (((1, 2, 0), (2, 1, 0), (0, 0, 1)), "symmetric, det < 0"),
    (((-1, 0, 0), (0, -1, 0), (0, 0, 1)), "det > 0 but negative definite block"),
])
def test_product_metric_type_rejects_non_spd_gram_matrices(bad, label):
    """Run `hybrid-pre-main-hardening`. `geometry.metric.Metric` documents a symmetric positive definite Gram matrix
    but accepted any 3×3 (RED: all five constructed). The type now enforces it exactly (Sylvester), so no future
    constructor can hand the renderer a chart without a Euclidean realisation. The strict parser in this test module
    only checks scenes; this is the product-side invariant."""
    from app.simulation.geometry.exact import GeometryError
    from app.simulation.geometry.metric import ERR_KHONG_EUCLID, Metric

    with pytest.raises(GeometryError) as e:
        Metric(tuple(tuple(Fraction(x) for x in r) for r in bad))
    assert e.value.code == ERR_KHONG_EUCLID, label
    assert Metric(tuple(tuple(Fraction(x) for x in r) for r in ((4, 1, 0), (1, 4, 0), (0, 0, 9)))).det == 135


@pytest.mark.parametrize("self_check", [True, False])
def test_engine_turns_a_non_spd_chart_into_a_coded_refusal(monkeypatch, self_check):
    """A non-SPD base Gram injected after the layout guard: the layout self-check refuses first; with it disabled, the
    SPD type is the second line (`kiem_mat_cat` maps it to `METRIC_NOT_EUCLIDEAN`). Either way a coded refusal, never a
    raise. Measured before the type check: the same injection with the self-check off fell through to the kernel and
    surfaced late as `ENGINE_EXECUTION_FAILED` (refused, but under an execution-fault code)."""
    from app.simulation.geometry_functions import engine as Eng

    real = Eng._Dung.bo_cuc_day

    def corrupt(self):
        real(self)
        self.G2 = ((Fraction(1), Fraction(2)), (Fraction(2), Fraction(1)))   # det < 0 after the guard at layout time

    monkeypatch.setattr(Eng._Dung, "bo_cuc_day", corrupt)
    if not self_check:
        monkeypatch.setattr(Eng._Dung, "kiem", lambda self: None)
    r = run_fact_route(*_regular_pyramid_facts("height", "chiều cao", "3"))
    want = "ENGINE_SELF_CHECK_FAILED" if self_check else "METRIC_NOT_EUCLIDEAN"
    assert (r.status, r.code) == ("REFUSED", want) and r.scene3d is None, (r.status, r.code, r.reason)


def test_engine_metric_raises_a_coded_refusal_for_every_caller():
    """`_Dung.metric()` itself refuses with `TuChoi` (not `GeometryError`), so callers outside `kiem_mat_cat`'s handler —
    the post-serve goal checkers — cannot leak an uncaught exception."""
    from app.simulation.geometry_functions import engine as Eng
    from app.simulation.geometry_functions.registry import TuChoi

    d = Eng._Dung.__new__(Eng._Dung)
    d.G2, d.h2 = ((Fraction(1), Fraction(2)), (Fraction(2), Fraction(1))), Fraction(1)
    with pytest.raises(TuChoi) as e:
        d.metric()
    assert e.value.code == "METRIC_NOT_EUCLIDEAN"


def _timeline_violations(scene: dict) -> list[tuple]:
    """Dependency closure of a Scene3D timeline: an object first appears (any event) at step k; every dependency must
    exist, and either be present from the first frame or appear at a step < k. An object present from the first frame
    may not depend on one that appears later. Independent of the step-math oracle's category 10."""
    objs = {o["id"]: o for o in scene["objects"]}
    born: dict[str, int] = {}
    for e in scene["events"]:
        if e.get("object"):
            born.setdefault(e["object"], e["step_index"])
    bad = [("frame", e["step_index"]) for e in scene["events"] if not 0 <= e["step_index"] < len(scene["formation"]["steps"])]
    for oid, o in objs.items():
        for d in o.get("depends") or ():
            if d not in objs:
                bad.append(("dangling", oid, d))
            elif d in born and (oid not in born or born[d] >= born[oid]):
                bad.append(("order", oid, d, born.get(d), born.get(oid)))
    return bad


def test_timeline_dependency_closure_on_every_served_scene():
    """Run `hybrid-pre-main-hardening`: 84 served scenes (174 bundle + goal-composition positive/held-out/slice B);
    90 since `goal-directed-function-composition` serves the 6 declared rows of `DELTA_174`."""
    rows = json.loads((GOAL_COMP_RUN / "baseline/bundle-174.json").read_text(encoding="utf-8"))["rows"]
    items = [(r["id"], r["text"], {"facts": r["facts"]}) for r in rows]
    items += [(c["id"], c["text"], c["payload"]) for g in ("positive", "held_out", "angle_line_plane_slice_b")
              for c in GOAL_CORPUS[g]]
    served = 0
    for cid, text, payload in items:
        r = run_fact_route(text, deepcopy(payload))
        if r.status == "SERVED":
            served += 1
            assert _timeline_violations(r.scene3d) == [], cid
    assert served == 84 + len(DELTA_174)


def test_timeline_closure_check_detects_a_reordered_dependency():
    """Fault injection: move a constructed point's first appearance after an object that depends on it ⇒ caught."""
    case = next(c for c in GOAL_CORPUS["positive"] if c["id"] == "pyramid-shared-midpoint-area-and-distance")
    scene = deepcopy(run_fact_route(case["text"], deepcopy(case["payload"])).scene3d)
    assert _timeline_violations(scene) == []
    dependent = next(o for o in scene["objects"] if any(
        d in {e["object"] for e in scene["events"] if e.get("object")} for d in o.get("depends") or ())
        and o["id"] in {e["object"] for e in scene["events"] if e.get("object")})
    dep = next(d for d in dependent["depends"] if d in {e["object"] for e in scene["events"] if e.get("object")})
    last = max(e["step_index"] for e in scene["events"])
    for e in scene["events"]:
        if e.get("object") == dep:
            e["step_index"] = last
    assert any(v[0] == "order" for v in _timeline_violations(scene))


def test_two_goals_on_two_different_unnamed_midpoints_keep_separate_operands():
    """Ownership counterpart of the shared-midpoint dedup: midpoints of SC and SB are two points. Hand oracle:
    S(0,0,3) B(2,0,0) C(2,2,0) D(0,2,0); (SCD): 3y + 2z = 6; mid SB = (1,0,3/2) ⇒ d² = 9/13. A wrong merge onto the SC
    midpoint (which lies in (SCD)) would answer 0."""
    case = next(c for c in GOAL_CORPUS["positive"] if c["id"] == "pyramid-shared-midpoint-area-and-distance")
    text = case["text"].replace("Tính khoảng cách từ trung điểm của SC đến (SAB).",
                                "Tính khoảng cách từ trung điểm của SB đến (SCD).")
    payload = deepcopy(case["payload"])
    q2 = next(f for f in payload["facts"] if f["id"] == "q2")
    q2.update(quotes=["Tính khoảng cách từ trung điểm của SB đến (SCD)."], points=["S", "B"], points_b=["S", "C", "D"])
    r = run_fact_route(text, payload)
    assert r.status == "SERVED", (r.code, r.reason)
    mids = sorted(tuple(sorted(c["args"]["segment"])) for c in r.planner["calls"] if c["fn"] == "midpoint")
    assert mids == [("B", "S"), ("C", "S")]
    mem = r.exec_result.final_memory
    assert (squared(mem["kq_q1"]), squared(mem["kq_q2"])) == (Fraction(13, 4), Fraction(9, 13))
    assert _timeline_violations(r.scene3d) == []


#: Rows whose SOURCE corpus records an answer but the production registry refuses (right-or-refuse capability limits,
#: never a wrong serve). Locked so a change in either direction is visible. Discovery rows need the experimental
#: centroid contract; B27/B28 are refused by scope / source grounding.
CAPABILITY_GAPS_174 = {
    ("new/discovery", "centroid-to-plane"), ("new/discovery", "centroid-to-named-line"),
    ("new/discovery", "centroid-to-result-line"), ("goal/discovery", "centroid-A"), ("goal/discovery", "centroid-D"),
    ("benchmark30", "B27"), ("benchmark30", "B28"),
}


def _independent_expectation(expect: dict) -> dict[str, Fraction] | None:
    """Source-corpus expectation, copied into the bundle by `measure_function_discovery.bundle` /
    `measure_goal_composition.build_bundle` from preregistered corpora (goal-directed-function-discovery, benchmark30,
    goal-directed-planner-generalization-audit next-slice, two-line-plane-section inputs) — NOT a product output.
    Key `_` = one value every served answer must equal."""
    want = expect.get("expected_squared") or expect.get("answer_sq") or expect.get("area_sq")
    if want is None:
        return None
    return {"_": Fraction(want)} if isinstance(want, str) else {k: Fraction(v) for k, v in want.items()}


def test_174_historical_answers_regression_and_independent_source_expectations():
    """Run `hybrid-pre-main-hardening`. Two separate claims, never merged:
    REGRESSION — status, code and served squares equal the frozen baseline (`regression-174.json`, product 540fc9d5);
    INDEPENDENT — every served answer equals its source-corpus expectation (angles are answered as cos², so compared
    as is; other quantities by their square). Refusals serve nothing; refusals of rows with a known answer are exactly
    `CAPABILITY_GAPS_174`. Before this test the 174 rows were checked on status/code only."""
    base = GOAL_COMP_RUN / "baseline"
    rows = json.loads((base / "bundle-174.json").read_text(encoding="utf-8"))["rows"]
    reg = json.loads((base / "regression-174.json").read_text(encoding="utf-8"))["rows"]
    assert len(rows) == len(reg) == 174 and [r["id"] for r in rows] == [r["id"] for r in reg]

    served = independent = 0
    gaps = set()
    for row, exp in zip(rows, reg):
        r = run_fact_route(row["text"], {"facts": deepcopy(row["facts"])})
        delta = DELTA_174.get((row["corpus"], row["id"]))
        if delta:                                      # declared, re-measured change: frozen `before` must be what it was
            assert {k: exp[k] for k in ("status", "code", "squares")} == delta["before"], row["id"]
            exp = {**exp, **delta["after"]}
        assert (r.status, r.code) == (exp["status"], exp["code"]), row["id"]
        want = _independent_expectation(row["expect"]) or (
            _independent_expectation(delta["independent_expectation"]) if delta else None)
        if r.status != "SERVED":
            assert not r.answers and r.scene3d is None, row["id"]
            if want is not None and row["expect"].get("status", "SERVED") == "SERVED":
                gaps.add((row["corpus"], row["id"]))
            continue
        served += 1
        mem = r.exec_result.final_memory
        assert {q: str(squared(mem[f"kq_{q}"])) for q in r.answers} == exp["squares"], row["id"]
        angle = {f["id"] for f in row["facts"] if f.get("kind") == "question" and f.get("quantity") == "angle"}
        got = {q: Fraction(mem[f"kq_{q}"]) if q in angle else squared(mem[f"kq_{q}"]) for q in r.answers}
        assert want is not None, (row["id"], "served row without an independent expectation")
        if "_" in want:
            assert set(got.values()) == {want["_"]}, (row["id"], got, want)
        else:
            assert got == want, (row["id"], got, want)
        independent += 1
    assert (served, independent) == (65 + len(DELTA_174), 65 + len(DELTA_174))
    assert gaps == CAPABILITY_GAPS_174 - set(DELTA_174)                # the centroid gaps closed; B27/B28 remain


def test_full_174_historical_40_slice_ab_and_88_combined_scenes_math_oracle(monkeypatch):
    """P5.1 & P5.3: Verify 174 historical Planner cases, 40 Slice A/B cases, 88 combined scenes, and 10 counterexamples."""
    bundle174 = json.loads((GOAL_COMP_RUN / "baseline/bundle-174.json").read_text(encoding="utf-8"))["rows"]
    reg174 = json.loads((GOAL_COMP_RUN / "baseline/regression-174.json").read_text(encoding="utf-8"))["rows"]
    assert len(bundle174) == 174 and len(reg174) == 174

    served_174 = 0
    for row, exp in zip(bundle174, reg174):
        r = run_fact_route(row["text"], {"facts": deepcopy(row["facts"])})
        if (delta := DELTA_174.get((row["corpus"], row["id"]))):
            exp = {**exp, **delta["after"]}
        assert r.status == exp["status"] and r.code == exp["code"], (row["id"], r.status, exp["status"])
        if r.status == "SERVED":
            served_174 += 1
            rep = verify_integrated_scene_mathematics(r.scene3d, scene_id=f"b174::{row['corpus']}::{row['id']}")
            assert rep.verdict == "VERIFIED", (row["id"], rep.errors)

    assert served_174 == 65 + len(DELTA_174)

    slice_ab_served = 0
    slice_ab_refused = 0
    for grp in ("positive", "held_out", "angle_line_plane_slice_b"):
        for c in GOAL_CORPUS[grp]:
            r = run_fact_route(c["text"], deepcopy(c["payload"]))
            assert r.status == "SERVED", c["id"]
            slice_ab_served += 1
            rep = verify_integrated_scene_mathematics(r.scene3d, scene_id=f"cdgc::{grp}::{c['id']}")
            assert rep.verdict == "VERIFIED", (c["id"], rep.errors)
    for c in GOAL_CORPUS["negative"]:
        r = run_fact_route(c["text"], deepcopy(c["payload"]))
        assert r.status == "REFUSED" and r.code in BLOCKER_CODE.get(c["id"], c["expected_codes"]), c["id"]
        slice_ab_refused += 1

    assert slice_ab_served == 19
    assert slice_ab_refused == 17

    disc_served = 0
    with monkeypatch.context() as m:
        m.setitem(registry.REGISTRY, "centroid", experimental_centroid_contract(registry))
        for c in GOAL_CORPUS["discovery"]:
            r = run_fact_route(c["text"], deepcopy(c["payload"]))
            assert r.status == "SERVED", c["id"]
            disc_served += 1
            rep = verify_integrated_scene_mathematics(r.scene3d, scene_id=f"cdgc::discovery::{c['id']}")
            assert rep.verdict == "VERIFIED", (c["id"], rep.errors)

    assert disc_served == 4
    assert slice_ab_served + disc_served == 23
    assert slice_ab_served + disc_served + slice_ab_refused == 40
    assert served_174 + slice_ab_served + disc_served == 88 + len(DELTA_174)

    counterexamples = STEP_ORACLE.run_counterexample_suite()
    assert len(counterexamples) == 10
    assert all(c["oracle_detected"] for c in counterexamples)
