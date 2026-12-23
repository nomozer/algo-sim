# -*- coding: utf-8 -*-
"""Consolidated cache-policy invalidation guard across CACHE_VERSION bumps (130 -> 184).

Consolidates the individual single-bump invalidation modules so every policy transition and its
substantive Route D / Scene3D contract stays locked without maintaining one 40-80 line file per bump:
- 130 -> 131: certified section-edge justifications.
- 132 -> 133: `angle_construction` metadata on served angles.
- 133 -> 134: acute dihedral angles `[0°, 90°]` and `altitude_construction`.
- 134 -> 135: tightened semantic guard refusal invalidating prior served rows.
- 135 -> 136: target-invariant regular-solid semantics.
- 136 -> 137: `target-invariance-certificate/2` recomputation.
- 137 -> 138: goal intersection line never flagged in `unused_auxiliary_ids`.
- 138 -> 139: grounded Vietnamese geometry understanding refusals.
- 145 -> 146: simulate-only intent recomputation without stale marker replay.
- 159 -> 161: local-first cutover + student answer projection on cached hits.
- 176 -> 181: step explanations, non-collinear plane naming, readout folding, and section/dihedral order.
"""
from __future__ import annotations

import copy
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main as M
from app.ai.adaptive_input_router import route_text_input
from app.ai.compositional_clause_analysis import COMPOSITIONAL_CLAUSE_ANALYZER_VERSION
from app.ai.hybrid_offline import (
    LOCAL_REPLAY_SCHEMA,
    prepare_local_slm_hybrid,
    prepare_local_slm_v9_hybrid,
    prepare_staging_replay,
)
from app.ai.local_geometry_parser import LOCAL_GEOMETRY_PARSER_VERSION, parse_geometry_problem_locally
from app.ai.local_slm_extractor import (
    LOCAL_SLM_EXTRACTOR_V9_VERSION,
    SLM_GROUNDING_VALIDATOR_V9_VERSION,
    compute_local_slm_capability_identity,
)
from app.ai.local_slm_runtime import (
    LOCAL_SLM_CACHE_NAMESPACE,
    LOCAL_SLM_RUNTIME_VERSION,
    build_local_slm_cache_identity,
)
from app.persistence.db import SessionLocal, SimulationCache, init_db
from app.simulation.construction import SCENE3D_BRIDGE_VERSION
from app.simulation.construction.integration import (
    dynamic_cache_policy_suffix,
    resolve_dynamic_construction_mode,
)
from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import (
    DEFAULT_MODEL2_POLICY_PATH,
    DEFAULT_MODEL2_POLICY_SHA256,
    DEFAULT_SEARCH_ENGINE,
    effective_trained_policy_config,
    plan_for_advisor_mode,
    policy_guide_from_env,
    trained_policy_cache_identity,
)
from app.simulation.construction.router import routes_mode
from app.simulation.construction.state import PendingConstruction, build_initial_frame
from app.simulation.construction.worker_pool import execution_mode
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses

REPO_ROOT = Path(__file__).resolve().parents[2]
P75_PATH = (
    REPO_ROOT
    / "backend" / "tests" / "fixtures" / "integration" / "local-native-policy-adoption"
    / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
)
_CONFIG_ENV_KEYS = (
    "HYBRID_ROUTE_MODE",
    "AXO_DYNAMIC_CONSTRUCTION_MODE",
    "AXO_CONSTRUCTION_SEARCH_ENGINE",
    "AXO_CONSTRUCTION_EXECUTION",
    "AXO_MODEL2_ADVISOR_MODE",
    "AXO_MODEL2_POLICY_PATH",
    "AXO_MODEL2_POLICY_SHA256",
    "AXO_MODEL2_POLICY_BETA",
    "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
    "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
    "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS",
    "AXO_MODEL2_POLICY_RESTART",
    "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
    "AXO_CONSTRUCTION_ROUTES",
    "GEMINI_API_KEY",
)


def _clear_config_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in _CONFIG_ENV_KEYS:
        monkeypatch.delenv(k, raising=False)


@pytest.mark.parametrize(
    ("min_version", "superseded_version"),
    [
        pytest.param(131, 130, id="section-justification-130-to-131"),
        pytest.param(133, 132, id="angle-construction-132-to-133"),
        pytest.param(134, 133, id="dihedral-altitude-133-to-134"),
        pytest.param(135, 134, id="semantic-guard-134-to-135"),
        pytest.param(136, 135, id="target-invariance-135-to-136"),
        pytest.param(137, 136, id="proof-soundness-v2-136-to-137"),
        pytest.param(138, 137, id="causal-pedagogical-137-to-138"),
        pytest.param(139, 138, id="grounded-understanding-138-to-139"),
        pytest.param(146, 145, id="simulation-intent-145-to-146"),
        pytest.param(147, 146, id="compositional-parser-v12-146-to-147"),
        pytest.param(160, 159, id="local-first-cutover-159-to-160"),
        pytest.param(161, 160, id="semantic-grounding-v4-160-to-161"),
        pytest.param(162, 161, id="production-runtime-cutover-161-to-162"),
        pytest.param(163, 162, id="local-native-default-162-to-163"),
        pytest.param(164, 163, id="coordinated-policy-v5-163-to-164"),
        pytest.param(165, 164, id="adaptive-v5-default-164-to-165"),
        pytest.param(166, 165, id="integrated-release-gate-165-to-166"),
        pytest.param(167, 166, id="release-gate-closure-166-to-167"),
        pytest.param(168, 167, id="construction-quality-c168-167-to-168"),
        pytest.param(169, 168, id="system-finalization-168-to-169"),
        pytest.param(170, 169, id="semantic-visibility-169-to-170"),
        pytest.param(171, 170, id="quality-closure-170-to-171"),
        pytest.param(176, 175, id="witness-marker-arms-175-to-176"),
        pytest.param(177, 176, id="step-explanation-change-176-to-177"),
        pytest.param(178, 177, id="plane-naming-fix-177-to-178"),
        pytest.param(179, 178, id="readout-fold-fix-178-to-179"),
        pytest.param(180, 179, id="narrowed-readout-fold-179-to-180"),
        pytest.param(181, 180, id="section-and-dihedral-step-order-180-to-181"),
        pytest.param(182, 181, id="pedagogy-lifecycle-ranking-parity-181-to-182"),
        pytest.param(183, 182, id="step-retention-and-color-parity-182-to-183"),
        pytest.param(184, 183, id="construction-step-reasons-183-to-184"),
    ],
)
def test_superseded_route_d_cache_rows_miss(min_version: int, superseded_version: int) -> None:
    assert_cache_policy_at_least(min_version)
    assert_route_d_row_misses(f"{superseded_version}:route-d{M._dynamic_cache_policy_suffix()}")
    assert_route_d_row_misses(f"{superseded_version}:route-d")
    assert_route_d_row_misses(str(superseded_version))


def test_fresh_envelopes_carry_angle_construction_acute_dihedral_and_altitude() -> None:
    line_plane_txt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. "
        "Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."
    )
    fresh_lp = route_text_input(line_plane_txt, allow_live_ai=False).response
    qty_lp = next(o for o in fresh_lp["envelope"]["scene3d"]["objects"] if o["type"] == "quantity")
    assert qty_lp["angle_construction"]["relation"] == "line_plane"

    dihedral_txt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. "
        "Tính góc giữa mặt phẳng (SBC) và mặt phẳng (SCD)."
    )
    sc_dh = route_text_input(dihedral_txt, allow_live_ai=False).response["envelope"]["scene3d"]
    ac = next(o for o in sc_dh["objects"] if o.get("angle_construction"))["angle_construction"]
    v = [Fraction(x) for x in ac["vertex"]]
    a_vec, b_vec = ([Fraction(x) - y for x, y in zip(arm["to"], v)] for arm in ac["arms"])
    assert sum(x * y for x, y in zip(a_vec, b_vec)) >= 0 and ac["angle_domain"] == "[0°, 90°]"

    vol_txt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, tam giác SAB đều và nằm trong mặt phẳng "
        "vuông góc với mặt phẳng đáy. Tính thể tích khối chóp S.ABCD."
    )
    sc_vol = route_text_input(vol_txt, allow_live_ai=False).response["envelope"]["scene3d"]
    assert any(o.get("altitude_construction") for o in sc_vol["objects"])


def _put_cache_row(key: str, text: str, body: dict, policy: str) -> None:
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(
            SimulationCache(
                key=key,
                problem_text=text,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(body, ensure_ascii=False),
                dsl_version=next(iter(M.SUPPORTED_VERSIONS)),
                policy_version=policy,
            )
        )
        s.commit()


def _del_cache_row(key: str) -> None:
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()


def test_superseded_policy_rows_recompute_certificates_guards_and_student_projection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    from app.accounts.policy import Role
    from tests.route_client import route_client, sign_in

    init_db()
    with TestClient(M.app) as client:
        sign_in(client, role=Role.TEACHER)

        # 1. Stale 136 v1 invariance certificate misses and recomputes v2
        inv_text = (
            "Cho hình chóp S.ABC có đáy là tam giác vuông tại B, SA vuông góc với đáy và SA = AB. "
            "Tính góc giữa hai mặt phẳng (SBC) và (ABC)."
        )
        inv_key = prepare_local_slm_v9_hybrid(inv_text, mode_tag="local-only-scoped").cache_key
        _del_cache_row(inv_key)
        fresh_inv = client.post("/api/analyze", json={"input": {"type": "text", "content": inv_text}}).json()
        assert fresh_inv["route_d"]["status"] == "SERVED"
        assert fresh_inv["route_d"]["scene_configuration"]["invariance_certificate"]["schema_version"] == "target-invariance-certificate/2"
        stale_inv = copy.deepcopy(fresh_inv)
        stale_inv["route_d"]["scene_configuration"]["invariance_certificate"]["schema_version"] = "target-invariance-certificate/1"
        try:
            _put_cache_row(inv_key, inv_text, stale_inv, "136:route-d")
            recomputed = client.post("/api/analyze", json={"input": {"type": "text", "content": inv_text}}).json()
            assert recomputed["route_d"]["scene_configuration"]["invariance_certificate"]["schema_version"] == "target-invariance-certificate/2"
        finally:
            _del_cache_row(inv_key)

        # 2. Stale 137 row flagging asked intersection line unused misses and recomputes clean unused_auxiliary_ids
        inter_text = (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. "
            "Tìm giao tuyến của hai mặt phẳng (SAB) và (SCD)."
        )
        inter_key = prepare_local_slm_v9_hybrid(inter_text, mode_tag="local-only-scoped").cache_key
        _del_cache_row(inter_key)
        fresh_inter = client.post("/api/analyze", json={"input": {"type": "text", "content": inter_text}}).json()
        assert fresh_inter["route_d"]["status"] == "SERVED"
        assert fresh_inter["envelope"]["scene3d"].get("unused_auxiliary_ids") == []
        stale_inter = copy.deepcopy(fresh_inter)
        stale_inter["envelope"]["scene3d"]["unused_auxiliary_ids"] = ["gt_g_il2"]
        try:
            _put_cache_row(inter_key, inter_text, stale_inter, "137:route-d")
            again_inter = client.post("/api/analyze", json={"input": {"type": "text", "content": inter_text}}).json()
            assert again_inter["envelope"]["scene3d"].get("unused_auxiliary_ids") == []
        finally:
            _del_cache_row(inter_key)

        # 3. Stale 134/138 served rows never bypass tightened semantic-guard / grounded-understanding refusals
        for old_pol, refused_txt in (
            (
                "134:route-d",
                "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a, "
                "M là trung điểm của SA, N thuộc cạnh SB, mặt phẳng (P) đi qua M và song song với mặt đáy. "
                "Xác định thiết diện của hình chóp bởi (P).",
            ),
            (
                "138:route-d",
                "Cho hình chóp tứ giác đều S.ABCD có cạnh bên bằng 3 và chu vi đáy bằng 8. "
                "Tính thể tích khối chóp S.ABCD.",
            ),
        ):
            r_key = prepare_local_slm_v9_hybrid(refused_txt, mode_tag="local-only-scoped").cache_key
            try:
                _put_cache_row(r_key, refused_txt, fresh_inv, old_pol)
                r_resp = client.post("/api/analyze", json={"input": {"type": "text", "content": refused_txt}})
                r_body = r_resp.json()
                assert (r_resp.status_code, (r_body.get("route_d") or {}).get("status")) != (200, "SERVED")
            finally:
                _del_cache_row(r_key)

        # 4. Stale 145 simulate-only marker misses; 159/160 cube row recomputes & preserves student answer projection
        sim_text = (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. "
            "Hãy mô phỏng hình chóp S.ABCD."
        )
        sim_key = prepare_local_slm_v9_hybrid(sim_text, mode_tag="local-only-scoped").cache_key
        stale_sim = {
            "schema_version": next(iter(M.SUPPORTED_VERSIONS)),
            "envelope": {"status": "ok", "simulation_id": "generic.semantic_program", "domain": "solid_geometry",
                         "visual_mode": "3d", "scene3d": {"objects": [{"id": "STALE_145_MARKER", "type": "point3"}], "events": []}},
            "route_d": {"status": "SERVED", "planner": {"calls": []}},
        }
        try:
            _put_cache_row(sim_key, sim_text, stale_sim, "145:route-d")
            sim_resp = client.post("/api/analyze", json={"input": {"type": "text", "content": sim_text}}).json()
            sim_ids = {o["id"] for o in sim_resp["envelope"]["scene3d"]["objects"]}
            assert "STALE_145_MARKER" not in sim_ids and {"S", "A", "B", "C", "D"} <= sim_ids
        finally:
            _del_cache_row(sim_key)

        cube_text = "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
        cube_key = prepare_local_slm_v9_hybrid(cube_text, mode_tag="local-only-scoped").cache_key
        _del_cache_row(cube_key)
        fresh_cube = client.post("/api/analyze", json={"input": {"type": "text", "content": cube_text}}).json()
        assert fresh_cube["route_d"]["answers"] == {"q1": "27"}
        marked_cube = copy.deepcopy(fresh_cube)
        marked_cube["route_d"]["answers"] = {"q1": "MARKER-ROW-NOT-COMPUTED"}
        try:
            for stale_pol in ("159:route-d", "160:route-d"):
                _put_cache_row(cube_key, cube_text, marked_cube, stale_pol)
                c_resp = client.post("/api/analyze", json={"input": {"type": "text", "content": cube_text}}).json()
                assert c_resp["route_d"]["answers"] == {"q1": "27"}
            _put_cache_row(cube_key, cube_text, marked_cube, M.ROUTE_D_CACHE_POLICY)
            with route_client(M.app, role=Role.STUDENT) as stu_client:
                rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": cube_text}})
                assert rs.status_code == 200
                sb = rs.json()
                assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
                assert "answers" not in sb["route_d"]
        finally:
            _del_cache_row(cube_key)


def test_zero_manual_env_source_defaults_cwd_resolution_and_zero_gemini_modules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(169)
    assert SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert DEFAULT_SEARCH_ENGINE == "optimized"
    assert execution_mode() == "process"
    assert resolve_model2_advisor_mode() == "trained_policy"
    assert resolve_model2_advisor_mode("off") == "off"
    assert routes_mode() == "off"

    cfg = effective_trained_policy_config()
    assert cfg["configured"] is True
    assert cfg["raw_path"] == DEFAULT_MODEL2_POLICY_PATH
    assert (
        cfg["sha256"]
        == DEFAULT_MODEL2_POLICY_SHA256
        == "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
    )
    assert cfg["beta_str"] == "0.5"
    assert cfg["first_plan_only"] is True
    assert cfg["stall_expansions"] == 24
    assert cfg["share_operator_results"] is True
    assert cfg["restart_on_exhaustion"] is True

    guide, reason = policy_guide_from_env()
    assert reason is None and guide is not None
    assert guide.policy.file_sha256 == DEFAULT_MODEL2_POLICY_SHA256
    assert guide.beta == 0.5

    for forbidden in ("google.generativeai", "google.genai", "app.ai.gemini"):
        assert forbidden not in sys.modules


def test_dynamic_advisor_cache_isolation_and_checksum_mismatch_fail_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_config_env(monkeypatch)
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 3a, "
        "SA vuông góc với (ABC), SA = 4a. Tính thể tích khối chóp S.ABC."
    )
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    corpus = tmp_path / "replay_modes.json"
    corpus.write_text(
        json.dumps({"schema": LOCAL_REPLAY_SCHEMA, "outputs": {text: parsed.payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    assert len({
        prepare_local_slm_hybrid(text).cache_key,
        prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped").cache_key,
        prepare_staging_replay(text, str(corpus)).cache_key,
    }) == 3

    s_default = dynamic_cache_policy_suffix()
    id_default = trained_policy_cache_identity()

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", DEFAULT_MODEL2_POLICY_PATH)
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", DEFAULT_MODEL2_POLICY_SHA256)
    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "24")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1")
    assert dynamic_cache_policy_suffix() == s_default
    assert trained_policy_cache_identity() == id_default

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    s_m0 = dynamic_cache_policy_suffix()
    assert trained_policy_cache_identity() == ""

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "0")
    s_no_fp = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "0")
    s_no_stall = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "24")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "0")
    s_no_share = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "a" * 64)
    s_other_pin = dynamic_cache_policy_suffix()
    assert len({s_default, s_m0, s_no_fp, s_no_stall, s_no_share, s_other_pin}) == 6

    guide, reason = policy_guide_from_env()
    assert guide is None and reason == "CHECKSUM_MISMATCH"


def test_local_slm_cache_identity_bumps_on_parser_and_grounding_versions() -> None:
    assert LOCAL_GEOMETRY_PARSER_VERSION == "local-geometry-parser/3"
    assert LOCAL_SLM_EXTRACTOR_V9_VERSION == "local-slm-extractor/6"
    assert SLM_GROUNDING_VALIDATOR_V9_VERSION == "slm-grounding-validator/6"
    assert COMPOSITIONAL_CLAUSE_ANALYZER_VERSION == "compositional-clause-analyzer/1"

    prompt = (
        "Hãy mô phỏng hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
        "SA vuông góc với (ABCD) và SA = a."
    )
    common = dict(
        exact_input_text=prompt,
        model_key="qwen3-0.6b-axov9",
        model_sha256="0" * 64,
        runtime_version=LOCAL_SLM_RUNTIME_VERSION,
        strategy="compact_clause",
        schema_version="slm-compact-clause/2",
        schema_sha256="1" * 64,
        capability_identity=compute_local_slm_capability_identity(),
        namespace=LOCAL_SLM_CACHE_NAMESPACE,
    )
    k_v11, meta_v11 = build_local_slm_cache_identity(
        **common,
        grounding_policy_version="slm-grounding-validator/5",
        parser_version="local-geometry-parser/2",
    )
    k_v12_parser, _ = build_local_slm_cache_identity(
        **common,
        grounding_policy_version="slm-grounding-validator/5",
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
    )
    k_v12_both, meta_v12 = build_local_slm_cache_identity(
        **common,
        grounding_policy_version=SLM_GROUNDING_VALIDATOR_V9_VERSION,
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
    )
    assert len(k_v11) == 64 and len(k_v12_both) == 64
    assert k_v11 != k_v12_parser != k_v12_both
    assert meta_v11["parser_version"] == "local-geometry-parser/2"
    assert meta_v12["parser_version"] == "local-geometry-parser/3"
    assert meta_v12["grounding_policy_version"] == "slm-grounding-validator/6"


def test_adaptive_v5_multiplan_dedup_skew_methods_sphere_shell_and_stall_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    from app.accounts.policy import Role
    from tests.route_client import sign_in

    multiplan_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    skew_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
        "SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai đường thẳng SA và BC."
    )
    circumsphere_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    keys = [
        prepare_local_slm_v9_hybrid(t, mode_tag="local-only-scoped").cache_key
        for t in (multiplan_text, skew_text, circumsphere_text)
    ]
    for k in keys:
        _del_cache_row(k)

    try:
        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            assert client.post("/api/simulation/construction/plan", json={}).status_code == 404

            r_mp = client.post("/api/analyze", json={"input": {"type": "text", "content": multiplan_text}})
            assert r_mp.status_code == 200
            b_mp = r_mp.json()
            assert b_mp["route_d"]["status"] == "SERVED"
            assert b_mp["route_d"]["answers"] == {"q1": "2a√5/5"}
            assert b_mp["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0
            dc = b_mp["envelope"]["dynamic_construction"]
            assert dc["answer_agreement"] == "EQUIVALENT"
            assert dc["plans_count"] == 1 and len(b_mp["envelope"]["alternative_plans"]) == 1
            assert dc.get("deduplicated_isomorphic_count", 0) >= 1 and dc.get("raw_plans_count", 0) >= 2
            m2 = dc["model2_policy"]
            assert m2["mode"] == "trained_policy" and m2["loaded"] is True and m2["load_failure"] is None
            assert m2["artifact_sha256"] == DEFAULT_MODEL2_POLICY_SHA256
            assert m2["policy_calls"] > 0 and m2["switch_or_fallback"] == "SWITCH_TO_M0_AFTER_FIRST_PLAN"

            r_sk = client.post("/api/analyze", json={"input": {"type": "text", "content": skew_text}})
            assert r_sk.status_code == 200
            b_sk = r_sk.json()
            assert b_sk["route_d"]["status"] == "SERVED" and b_sk["route_d"]["answers"] == {"q1": "a"}
            plans_sk = b_sk["envelope"]["alternative_plans"]
            assert len(plans_sk) >= 2
            assert not any("chứa" in pl.get("method_label", "") and "∥" in pl.get("method_label", "") for pl in plans_sk)

            r_sp = client.post("/api/analyze", json={"input": {"type": "text", "content": circumsphere_text}})
            assert r_sp.status_code == 200
            b_sp = r_sp.json()
            assert b_sp["route_d"]["status"] == "SERVED" and b_sp["route_d"]["answers"] == {"q1": "a√3"}
            by_id = {o["id"]: o for o in b_sp["envelope"]["alternative_plans"][0]["scene3d"]["objects"]}
            assert "sph_out" in by_id and by_id["sph_out"].get("curved_kind") == "ball"
            assert by_id["sph_out"].get("sphere_kind") == "circumscribed"
            assert "circ_great_circle_sph_out" not in by_id

            # Retired live mode fails closed with 503 INVALID_HYBRID_ROUTE_MODE and no-store
            monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
            monkeypatch.delenv("ALLOW_LIVE_AI", raising=False)
            r_live = client.post("/api/analyze", json={"input": {"type": "text", "content": multiplan_text}})
            assert r_live.status_code == 503
            assert r_live.json()["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
            assert "no-store" in r_live.headers.get("cache-control", "")
            monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
            monkeypatch.setenv("ALLOW_LIVE_AI", "0")

            # AXO_DYNAMIC_CONSTRUCTION_MODE=off serves without alternative_plans under `{CACHE_VERSION}:route-d`
            monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
            assert M._effective_route_d_cache_policy() == f"{M.CACHE_VERSION}:route-d"
            r_off = client.post("/api/analyze", json={"input": {"type": "text", "content": multiplan_text}})
            assert r_off.status_code == 200 and "alternative_plans" not in r_off.json()["envelope"]
            monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)

        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": multiplan_text}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        for k in keys:
            _del_cache_row(k)

    # SearchBudget defaults & actual SWITCH_TO_M0_ON_STALL execution
    b = SearchBudget()
    assert (b.max_depth, b.max_expanded_states, b.max_plans, b.max_wall_clock_ms) == (8, 250, 3, 2000.0)
    cases = json.loads(P75_PATH.read_text(encoding="utf-8"))["cases"]
    stall_case = next(c for c in cases if c["case_id"] == "P75_47_mg_rtri")
    pend = [
        PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {})
        for p in stall_case["pending"]
    ]
    fr = build_initial_frame(
        case_id=stall_case["case_id"],
        problem_text=stall_case["problem_text"],
        solid_spec=stall_case["solid_spec"],
        chart_premises=stall_case["chart_premises"],
        pending_constructions=pend,
        length_unit="a",
    )
    goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in stall_case["goal_specs"])
    res = plan_for_advisor_mode(
        DynamicConstructionPlanner(mode="v2"),
        resolve_model2_advisor_mode(),
        frame=fr,
        goal_specs=goals,
        budget=SearchBudget(max_plans=3),
    )
    m2_stall = res.telemetry["model2_policy"]
    assert m2_stall["loaded"] is True
    assert m2_stall["switch_or_fallback"] == "SWITCH_TO_M0_ON_STALL"
    assert m2_stall["policy_calls"] == 24
    assert (
        m2_stall["m0_restart"] is True
        or (m2_stall["fallback_classification"] == "PER_STATE_M0_FALLBACK" and res.status == "GOAL_VERIFIED")
    )


def test_deployment_and_docker_config_parity() -> None:
    dockerfile = (REPO_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    env_ex = (REPO_ROOT / "backend" / ".env.example").read_text(encoding="utf-8")
    ops_doc = (REPO_ROOT / "docs" / "reference" / "configuration.md").read_text(encoding="utf-8")

    assert "libgomp1" in dockerfile
    assert "docker-compose.yml" in env_ex
    assert "docs/reference/configuration.md" in env_ex
    for needle in (
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_CONSTRUCTION_SEARCH_ENGINE",
        "AXO_CONSTRUCTION_EXECUTION",
        "AXO_MODEL2_ADVISOR_MODE",
        "trained_policy",
        "axo-construction-policy-v5.json",
        DEFAULT_MODEL2_POLICY_SHA256,
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
        "AXO_CONSTRUCTION_ROUTES",
    ):
        assert needle in compose, f"Missing {needle} in docker-compose.yml"
        assert needle in ops_doc, f"Missing {needle} in docs/reference/configuration.md"
