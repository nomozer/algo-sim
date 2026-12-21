# -*- coding: utf-8 -*-
"""Consolidated cache-policy invalidation guard across CACHE_VERSION bumps (130 -> 181).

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
from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from app import main as M
from app.ai.adaptive_input_router import route_text_input
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.persistence.db import SessionLocal, SimulationCache, init_db
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses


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
        pytest.param(160, 159, id="local-first-cutover-159-to-160"),
        pytest.param(161, 160, id="semantic-grounding-v4-160-to-161"),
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
