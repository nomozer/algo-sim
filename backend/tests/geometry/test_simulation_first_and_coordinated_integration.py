# -*- coding: utf-8 -*-
"""Coordinated Integration Verification Suite: F1–F6, Workstream B, Workstream G & CPPFV_IH_09."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys

import pytest
from sqlalchemy import select

BACKEND = Path(__file__).resolve().parents[2]
ROOT = BACKEND.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app import main as M  # noqa: E402
from app.accounts import router as accounts_router  # noqa: E402
from app.accounts import service as accounts_service  # noqa: E402
from app.accounts.policy import Role, can_view_internal_answers  # noqa: E402
from app.ai import adapter4_route  # noqa: E402
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid  # noqa: E402
from app.ai.response_projection import (  # noqa: E402
    ANSWER_DISCLOSURE_POLICY_STUDENT,
    STUDENT_PROJECTION_VERSION,
    project_api_response_for_role,
    resolve_audience_for_role,
    resolve_audience_for_session,
)
from app.persistence.classroom_models import User, UserAccountMeta  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.policy import operator_contract_hash, operator_contract_hash_v2  # noqa: E402
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: E402, F401
from tests.geometry.test_cgvis_cross_session_integration_fixtures import _eval_http_audit  # noqa: E402


NUMERIC_DIST_PROMPT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
    "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
)
TARGET_ANSWER_TOKENS = ("2a√5/5", "2√5/5", "√5/5")


@pytest.fixture(autouse=True)
def _offline_experimental_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    monkeypatch.setenv("HYBRID_LOCAL_FIRST", "1")
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION_MODE", "inline")
    monkeypatch.setenv("AXO_SIMULATION_FIRST_MODE", "on")


def _find_token_hits(node, tokens: tuple[str, ...], path: str = "root") -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for k, v in node.items():
            hits.extend(_find_token_hits(v, tokens, f"{path}.{k}"))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            hits.extend(_find_token_hits(v, tokens, f"{path}[{i}]"))
    elif isinstance(node, str):
        for tok in tokens:
            if tok in node:
                hits.append((path, node[:120]))
                break
    return hits


def _set_account_meta(email: str, *, status: str, role: str | None = None, must_change: bool = False) -> None:
    with accounts_router.SessionLocal() as db:
        u = db.execute(select(User).where(User.email == email)).scalar_one()
        if role is not None:
            u.role = role
        u.must_change_password = must_change
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is None:
            meta = UserAccountMeta(user_id=u.id, status=status, email_verified=True, custom_daily_limit=1000)
            db.add(meta)
        else:
            meta.status = status
            meta.email_verified = True
            meta.custom_daily_limit = 1000
        db.commit()


def test_f1_f5_integrated_cross_layer_capabilities() -> None:
    assert operator_contract_hash() == "a6dd514b48a50638"
    assert operator_contract_hash_v2() == "be5d09cbf387319c"

    cases = [
        # F1: Pure construction goals
        (
            "F1_MIDPOINT",
            "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SC. Dựng điểm M.",
            "SERVED",
            True,
        ),
        (
            "WSC-G3-04",
            "Cho hình lập phương ABCD.A'B'C'D'. Dựng đường vuông góc chung của hai đường thẳng AC và B'D'.",
            "SERVED",
            True,
        ),
        # F2: Oblique prism (P12L-SLM-10)
        (
            "F2_OBLIQUE_PRISM",
            "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'.",
            "SERVED",
            False,
        ),
        # F3: Primed section labels
        (
            "F3_PRIMED_SECTION",
            "Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh PQ. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P', Q', I.",
            "SERVED",
            False,
        ),
        # F5: Unnamed curved solids + frustum fail-closed
        (
            "F5_CYL",
            "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 4a. Tính thể tích khối trụ.",
            "SERVED",
            False,
        ),
        (
            "F5_CONE",
            "Cho hình nón có bán kính đáy r = 3a và chiều cao h = 4a. Tính thể tích khối nón.",
            "SERVED",
            False,
        ),
        (
            "F5_SPHERE",
            "Cho mặt cầu có bán kính R = 3a. Tính diện tích mặt cầu.",
            "SERVED",
            False,
        ),
        (
            "F5_FRUSTUM_REFUSED",
            "Cho hình nón cụt có bán kính hai đáy r1 = 2a, r2 = 5a và chiều cao h = 4a. Tính thể tích khối nón cụt.",
            "REFUSED",
            False,
        ),
    ]
    for cid, text, exp_status, require_dc in cases:
        res = prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped").run()
        resp = res.response or {}
        rd = resp.get("route_d") or {}
        env = resp.get("envelope") or {}
        assert rd.get("status") == exp_status, f"{cid}: {resp}"
        if exp_status == "SERVED":
            assert (env.get("scene3d") or {}).get("objects"), f"{cid}: empty Scene3D"
            if require_dc:
                dc = env.get("dynamic_construction") or {}
                assert dc.get("answer_agreement") == "EQUIVALENT", f"{cid}: {dc}"
                assert env.get("alternative_plans"), f"{cid}: missing alternative_plans"


def test_f4_simulation_first_illustrative_without_fabricated_answers() -> None:
    constructible = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', "
        "N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP)."
    )
    res_ok = prepare_local_slm_v9_hybrid(constructible, mode_tag="local-only-scoped").run()
    resp_ok = res_ok.response or {}
    rd_ok = resp_ok.get("route_d") or {}
    assert rd_ok.get("status") == "SERVED", resp_ok
    assert not rd_ok.get("answers"), "Illustrative construction must not fabricate answers"
    assert not rd_ok.get("answer_exact"), "Illustrative construction must not fabricate exact answers"
    assert (rd_ok.get("scene_configuration") or {}).get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE"
    objs = (resp_ok.get("envelope") or {}).get("scene3d", {}).get("objects") or []
    assert not any(o.get("type") == "quantity" and ("value" in o or "exact" in o) for o in objs)

    invalid_solid = "Cho tam giác ABC có AB = 2a, AC = 3a, BC = 10a. Tính diện tích tam giác ABC."
    res_bad = prepare_local_slm_v9_hybrid(invalid_solid, mode_tag="local-only-scoped").run()
    assert (res_bad.response or {}).get("route_d", {}).get("status") == "REFUSED"


def test_f6_policy_fail_closed_matrix() -> None:
    assert can_view_internal_answers("admin", account_status="active") is True
    assert can_view_internal_answers("teacher", account_status="verified") is True
    assert can_view_internal_answers("teacher", account_status="active") is True
    for role, status in [
        (None, None),
        ("student", "active"),
        ("teacher", "pending_teacher"),
        ("teacher", "pending_activation"),
        ("teacher", "suspended"),
        ("admin", "suspended"),
        ("share_viewer", "active"),
        ("unknown", "active"),
    ]:
        assert can_view_internal_answers(role, account_status=status) is False
        assert resolve_audience_for_role(role, account_status=status) == "student"
    assert resolve_audience_for_role("admin", account_status="active", must_change_password=True) == "student"
    assert resolve_audience_for_session(None) == "student"
    assert resolve_audience_for_session("nonexistent-token") == "student"


def test_f6_cross_role_http_analyze_miss_and_hit_isolation(api) -> None:  # noqa: F811
    guest = api
    student = new_client(api)
    pending_t = new_client(api)
    teacher = new_client(api)
    suspended_t = new_client(api)
    admin = new_client(api)

    assert register(student, email="f6.student@axo.edu.vn", name="Student F6").status_code == 200
    assert register(
        pending_t,
        email="f6.pending@axo.edu.vn",
        name="Pending Teacher",
        role="teacher",
        teacher_code="MA-GIAO-VIEN-TEST",
    ).status_code == 200
    assert register(
        teacher,
        email="f6.teacher@axo.edu.vn",
        name="Active Teacher",
        role="teacher",
        teacher_code="MA-GIAO-VIEN-TEST",
    ).status_code == 200
    assert register(
        suspended_t,
        email="f6.suspended@axo.edu.vn",
        name="Suspended Teacher",
        role="teacher",
        teacher_code="MA-GIAO-VIEN-TEST",
    ).status_code == 200

    _set_account_meta("f6.pending@axo.edu.vn", status="pending_teacher")
    _set_account_meta("f6.teacher@axo.edu.vn", status="active")
    _set_account_meta("f6.student@axo.edu.vn", status="active")
    _set_account_meta("f6.suspended@axo.edu.vn", status="suspended")
    with accounts_router.SessionLocal() as db:
        accounts_service.upsert_or_rotate_admin_credentials(
            db,
            password=TEST_PASSWORD,
            email="f6.admin@axo.edu.vn",
            display_name="Active Admin",
            create_if_missing=True,
        )
        db.commit()
    assert login(admin, email="f6.admin@axo.edu.vn", password=TEST_PASSWORD).status_code == 200

    # 1. Active teacher cold MISS -> full canonical internal answers
    r_teacher_miss = teacher.post("/api/analyze", json={"input": {"type": "text", "content": NUMERIC_DIST_PROMPT}})
    assert r_teacher_miss.status_code == 200, r_teacher_miss.text
    assert r_teacher_miss.headers.get("X-Algosim-Cache") == "miss"
    assert "no-store" in r_teacher_miss.headers.get("Cache-Control", "")
    assert "Vary" in r_teacher_miss.headers and "Cookie" in r_teacher_miss.headers["Vary"]
    b_t = r_teacher_miss.json()
    assert b_t["route_d"]["status"] == "SERVED"
    assert b_t["route_d"]["answers"] == {"q1": "2a√5/5"}
    assert b_t["route_d"]["answer_exact"]["q1"]["coef"] == "2√5/5"
    assert b_t["envelope"].get("audience") != "student"

    # 2. Warm cache HIT as guest, student, pending_teacher, and suspended -> MUST NOT receive teacher answers!
    r_guest_init = guest.post("/api/analyze", json={"input": {"type": "text", "content": NUMERIC_DIST_PROMPT}})
    assert r_guest_init.status_code == 401
    assert r_guest_init.json().get("reason_code") == "session_required"
    for label, client in [
        ("guest", guest),
        ("student", student),
        ("pending_teacher", pending_t),
    ]:
        r = client.post("/api/analyze", json={"input": {"type": "text", "content": NUMERIC_DIST_PROMPT}})
        assert r.status_code == 200, f"{label}: {r.text}"
        assert r.headers.get("X-Algosim-Cache") == "hit", label
        assert "private" in r.headers.get("Cache-Control", "")
        assert "Cookie" in r.headers.get("Vary", "")
        body = r.json()
        assert body["audience"] == "student", label
        assert body["student_projection_version"] == STUDENT_PROJECTION_VERSION, label
        assert body["answer_disclosure_policy"] == ANSWER_DISCLOSURE_POLICY_STUDENT, label
        assert body["route_d"]["status"] == "SERVED", label
        assert _eval_http_audit(body, ("2a√5/5", "2√5/5"), (NUMERIC_DIST_PROMPT,)) == [], label
        assert _find_token_hits(body, TARGET_ANSWER_TOKENS) == [], f"{label} leaked tokens"

    # Suspended teacher is blocked upfront (403 account_suspended) AND projection policy resolves fail-closed to 'student'
    r_susp = suspended_t.post("/api/analyze", json={"input": {"type": "text", "content": NUMERIC_DIST_PROMPT}})
    assert r_susp.status_code == 403 and r_susp.json().get("reason_code") == "account_suspended"
    assert resolve_audience_for_session(suspended_t.cookies.get(accounts_service.SESSION_COOKIE), session_factory=M.SessionLocal) == "student"

    # 3. Active admin warm HIT STILL gets internal answers (cache stores canonical unprojected row)
    r_admin_hit = admin.post("/api/analyze", json={"input": {"type": "text", "content": NUMERIC_DIST_PROMPT}})
    assert r_admin_hit.status_code == 200
    assert r_admin_hit.headers.get("X-Algosim-Cache") == "hit"
    assert r_admin_hit.json()["route_d"]["answers"] == {"q1": "2a√5/5"}

    # 3b. Reverse order: Student cold MISS first -> must NOT strip answers from subsequent Teacher warm HIT
    reverse_prompt = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    r_rev_stu = student.post("/api/analyze", json={"input": {"type": "text", "content": reverse_prompt}})
    assert r_rev_stu.status_code == 200
    assert r_rev_stu.headers.get("X-Algosim-Cache") == "miss"
    assert r_rev_stu.json()["audience"] == "student"
    assert "answers" not in r_rev_stu.json()["route_d"]

    r_rev_tch = teacher.post("/api/analyze", json={"input": {"type": "text", "content": reverse_prompt}})
    assert r_rev_tch.status_code == 200
    assert r_rev_tch.headers.get("X-Algosim-Cache") == "hit"
    assert r_rev_tch.json()["route_d"]["answers"] == {"q1": "2a√5/5"}

    # 4. Also test F4 illustrative prompt over HTTP for student
    r_stud_f4 = student.post(
        "/api/analyze",
        json={
            "input": {
                "type": "text",
                "content": "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP).",
            }
        },
    )
    assert r_stud_f4.status_code == 200
    b_f4 = r_stud_f4.json()
    assert b_f4["route_d"]["status"] == "SERVED"
    assert (b_f4["route_d"].get("scene_configuration") or {}).get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE"
    assert _eval_http_audit(b_f4, (), ("Cho hình chóp S.ABCD",)) == []

    # 5. Sphere & primed section student projection: 0 leaks in construction_trace & node_verification
    for prompt_s, toks_s in [
        ("Cho mặt cầu có bán kính R = 3a. Tính diện tích mặt cầu.", ("36πa²", "36a²π", "36π")),
        (
            "Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh PQ. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P', Q', I.",
            ("16a²",),
        ),
    ]:
        rs = student.post("/api/analyze", json={"input": {"type": "text", "content": prompt_s}})
        assert rs.status_code == 200
        bs = rs.json()
        assert bs["route_d"]["status"] == "SERVED"
        assert _find_token_hits(bs["route_d"].get("construction_trace"), toks_s) == []
        assert _find_token_hits(bs["envelope"].get("alternative_plans"), toks_s) == []
        assert _eval_http_audit(bs, toks_s, (prompt_s,)) == []


def test_workstream_g_history_library_shares_and_diagnostics_rbac(api) -> None:  # noqa: F811
    guest = api
    student = new_client(api)
    teacher = new_client(api)
    admin = new_client(api)

    assert register(student, email="wg.student@axo.edu.vn", name="WG Student").status_code == 200
    assert register(
        teacher,
        email="wg.teacher@axo.edu.vn",
        name="WG Teacher",
        role="teacher",
        teacher_code="MA-GIAO-VIEN-TEST",
    ).status_code == 200
    _set_account_meta("wg.student@axo.edu.vn", status="active")
    _set_account_meta("wg.teacher@axo.edu.vn", status="active")
    with accounts_router.SessionLocal() as db:
        accounts_service.upsert_or_rotate_admin_credentials(
            db,
            password=TEST_PASSWORD,
            email="wg.admin@axo.edu.vn",
            display_name="WG Admin",
            create_if_missing=True,
        )
        db.commit()
    assert login(admin, email="wg.admin@axo.edu.vn", password=TEST_PASSWORD).status_code == 200

    # Generate canonical unprojected envelope
    raw_resp = adapter4_route.build_adapter4_response(
        prepare_local_slm_v9_hybrid(NUMERIC_DIST_PROMPT, mode_tag="local-only-scoped").res_v2
        if hasattr(prepare_local_slm_v9_hybrid(NUMERIC_DIST_PROMPT, mode_tag="local-only-scoped"), "res_v2")
        else adapter4_route.run_typed_fact_next_v2_route(
            __import__("app.ai.local_geometry_parser", fromlist=["parse_geometry_problem_locally"])
            .parse_geometry_problem_locally(NUMERIC_DIST_PROMPT)
            .payload
        ),
        NUMERIC_DIST_PROMPT,
    )
    canonical_env = raw_resp["envelope"]

    # Student history & library: stored envelope returns cleanly WITHOUT answers!
    r_h_s = student.post(
        "/api/history",
        json={
            "id": "wg-stu-1",
            "title": "Bài chóp S.ABC",
            "simulationId": "generic.semantic_program",
            "domain": "geometry",
            "envelope": canonical_env,
            "originalInput": NUMERIC_DIST_PROMPT,
            "stepCount": 6,
        },
    )
    assert r_h_s.status_code == 200, r_h_s.text
    assert _find_token_hits(r_h_s.json()["item"]["envelope"], TARGET_ANSWER_TOKENS) == []
    assert _eval_http_audit({"envelope": r_h_s.json()["item"]["envelope"]}, ("2a√5/5", "2√5/5"), (NUMERIC_DIST_PROMPT,)) == []

    r_hl_s = student.get("/api/history")
    assert r_hl_s.status_code == 200
    assert _find_token_hits(r_hl_s.json(), TARGET_ANSWER_TOKENS) == []

    r_save_s = student.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "wg-stu-1"})
    assert r_save_s.status_code in (200, 201), r_save_s.text
    saved_s_id = r_save_s.json()["item"]["id"]
    r_open_s = student.get(f"/api/library/saved/{saved_s_id}/open")
    assert r_open_s.status_code == 200
    assert _find_token_hits(r_open_s.json(), TARGET_ANSWER_TOKENS) == []

    r_ill_s = student.post("/api/library/saved/illustrations", json={"savedIds": [saved_s_id]})
    assert r_ill_s.status_code == 200
    assert _find_token_hits(r_ill_s.json(), TARGET_ANSWER_TOKENS) == []

    # Teacher history & library retain internal answers, while Teacher-created Share MUST strip answers!
    r_h_t = teacher.post(
        "/api/history",
        json={
            "id": "wg-tch-1",
            "title": "Bài chóp S.ABC GV",
            "simulationId": "generic.semantic_program",
            "domain": "geometry",
            "envelope": canonical_env,
            "originalInput": NUMERIC_DIST_PROMPT,
            "stepCount": 6,
        },
    )
    assert r_h_t.status_code == 200
    assert r_h_t.json()["item"]["envelope"]["dynamic_construction"]["answers"]["q1"] == "2a√5/5"

    r_save_t = teacher.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "wg-tch-1"})
    assert r_save_t.status_code in (200, 201)
    saved_t_id = r_save_t.json()["item"]["id"]
    r_open_t = teacher.get(f"/api/library/saved/{saved_t_id}/open")
    assert r_open_t.status_code == 200
    assert r_open_t.json()["item"]["envelope"]["dynamic_construction"]["answers"]["q1"] == "2a√5/5"

    r_share = teacher.post(
        "/api/shares",
        json={
            "sourceKey": "wg:share:1",
            "sourceHistoryKey": "wg-tch-1",
            "snapshot": {
                "title": "Bài chóp chia sẻ",
                "problemStatement": NUMERIC_DIST_PROMPT,
                "scene3d": canonical_env["scene3d"],
                "routeDSimulation": raw_resp["route_d"],
            },
        },
    )
    assert r_share.status_code in (200, 201), r_share.text
    share_id = r_share.json()["shareId"]

    r_pub = guest.get(f"/api/shares/{share_id}")
    assert r_pub.status_code == 200
    pub_snap = r_pub.json()["snapshot"]
    assert pub_snap["audience"] == "student"
    assert pub_snap["student_projection_version"] == STUDENT_PROJECTION_VERSION
    assert _eval_http_audit({"route_d": pub_snap.get("routeDSimulation") or {}}, ("2a√5/5", "2√5/5"), (NUMERIC_DIST_PROMPT,)) == []
    assert _find_token_hits(pub_snap, TARGET_ANSWER_TOKENS) == []

    # Diagnostics RBAC
    assert guest.get("/api/diagnostics/semantic").status_code == 401
    assert student.get("/api/diagnostics/semantic").status_code == 403
    assert teacher.get("/api/diagnostics/semantic").status_code == 403
    assert admin.get("/api/diagnostics/semantic").status_code == 200
    r_rt = guest.get("/api/diagnostics/runtime")
    assert r_rt.status_code == 200
    assert _find_token_hits(r_rt.json(), TARGET_ANSWER_TOKENS + ("@axo.edu.vn", NUMERIC_DIST_PROMPT)) == []


def test_cppfv_ih_09_step0_given_collision_and_negative_leak_controls() -> None:
    holdout_path = (
        ROOT
        / "tests/fixtures/geometry/runs/construction-presentation-policy-final-validation/preregistered/internal_holdout_set.json"
    )
    data = json.loads(holdout_path.read_text(encoding="utf-8"))
    records = data["cases"] if isinstance(data, dict) and "cases" in data else data
    ih09 = next(c for c in records if c.get("case_id") == "CPPFV_IH_09_SKEW_MULTIPLAN")

    from app.simulation.construction import bridge as B, planner as PL

    raw_facts = copy.deepcopy(ih09["payload"])
    pt = ih09["problem_text"]
    br = B.bridge_verified_facts_to_construction_input(case_id="ih09_test", problem_text=pt, raw_facts_payload=raw_facts)
    assert br.accepted and br.frame is not None
    res = PL.DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs)
    assert res.plans
    bundle = PA.compile_multiplan_scene3d_bundle(br.frame, res.plans)
    projected = PA.project_student_facing_construction_bundle(bundle)

    gnodes = [n for n in res.plans[0].proof_graph.nodes if n.node_type == "GOAL"]
    ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
    assert "4a" in ans_toks
    rep = PA.validate_projected_student_bundle(projected, target_answers=ans_toks, given_texts=(pt,))
    assert rep["valid"] is True, rep

    # Step 1 answer leak MUST still fail
    bad_step1 = copy.deepcopy(projected)
    bad_step1["plans"][0]["scene3d"]["events"][-1]["learner_text"] = "Khoảng cách bằng 4a."
    assert PA.validate_projected_student_bundle(bad_step1, target_answers=ans_toks, given_texts=(pt,))["valid"] is False

    # Step 0 solution phrasing leak MUST still fail
    bad_step0_sol = copy.deepcopy(projected)
    bad_step0_sol["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Dựng hình chữ nhật MNPQ, đáp số: 4a."
    assert PA.validate_projected_student_bundle(bad_step0_sol, target_answers=ans_toks, given_texts=(pt,))["valid"] is False


def test_final_readiness_defects_2_3_4_presentation_and_projection(monkeypatch) -> None:
    """Verify Defects #2 (qualitative student measure copy), #3 (sphere & skew copy), #4 (target distance witness badge)."""
    import asyncio
    import app.main as M
    from app.ai.response_projection import _safe_qualitative_measure_copy, project_api_response_for_role

    # 1. Fail-closed unit guard on _safe_qualitative_measure_copy: keeps clean qualitative titles, strips answers
    clean_vol = "Khối hình chóp S.ABCD có đáy ABCD và đường cao hạ từ đỉnh S xác định thể tích."
    assert _safe_qualitative_measure_copy(clean_vol, None, []) == clean_vol
    assert _safe_qualitative_measure_copy("Thể tích bằng 16/3.", None, []) == "Quan sát đối tượng mục tiêu trên mô hình 3D."
    assert _safe_qualitative_measure_copy("Tính V: 4πR^3/3", None, []) == "Quan sát đối tượng mục tiêu trên mô hình 3D."
    assert _safe_qualitative_measure_copy("Kết quả là a√2.", None, []) == "Quan sát đối tượng mục tiêu trên mô hình 3D."

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")
    monkeypatch.setattr(M, "_cache_lookup", lambda *a, **k: None)
    monkeypatch.setattr(M, "_store_route_d", lambda *a, **k: None)

    async def _run_cases():
        out = {}
        cases = {
            "pyr_dist": "Cho hình chóp S.ABC có SA vuông góc với mặt phẳng đáy (ABC), tam giác ABC vuông tại B, SA = 3, AB = 4, BC = 5. Tính khoảng cách từ A đến mặt phẳng (SBC).",
            "skew_dist": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với đáy và SA = 2. Tính khoảng cách giữa hai đường thẳng chéo nhau SA và BD.",
            "pyr_vol": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với mặt phẳng đáy và SA = 4. Tính thể tích khối chóp S.ABCD.",
            "sphere_vol": "Cho hình cầu có bán kính R = 3. Tính thể tích khối cầu đó.",
        }
        for k, txt in cases.items():
            raw = await M._analyze_hybrid_route(txt, "local-only-scoped", None, None)
            out[k] = project_api_response_for_role(json.loads(raw.body), audience="student")
        return out

    results = asyncio.run(_run_cases())

    # Defect #2: PYR_VOL preserves meaningful qualitative title (not generic filler) & drops dangling kq_goal focus
    pyr_vol_steps = results["pyr_vol"]["envelope"]["alternative_plans"][0]["scene3d"]["formation"]["steps"]
    # The volume is read off the completed solid, so it folds onto the completion step — no closing step restating it.
    assert "hoàn thiện hình chóp S.ABCD" in pyr_vol_steps[-1]["learner_text"]
    assert "Quan sát đối tượng mục tiêu" not in pyr_vol_steps[-1]["learner_text"]
    assert "kq_goal" not in pyr_vol_steps[-1].get("focus_ids", [])

    # Defect #3 (Sphere): NO cone/cylinder words ("đáy", "chiều cao", "đường sinh") anywhere in sphere steps
    sph_sc = results["sphere_vol"]["envelope"]["alternative_plans"][0]["scene3d"]
    sph_text = " ".join(
        f"{st.get('learner_text') or ''} {st.get('pedagogical_subtitle') or ''}"
        for st in sph_sc["formation"]["steps"]
    ).lower()
    for bad in ("bán kính đáy", "chiều cao", "đường sinh", "đáy,"):
        assert bad not in sph_text, f"Found non-sphere copy {bad!r} in {sph_text!r}"
    assert "mặt cầu" in sph_text

    # Defect #3 (Skew lines): NO "tái sử dụng", NO "Hệ kiểm chứng", non-empty segment justification
    skew_sc = results["skew_dist"]["envelope"]["alternative_plans"][0]["scene3d"]
    skew_steps = skew_sc["formation"]["steps"]
    skew_all = " ".join(
        f"{st.get('learner_text') or ''} {st.get('pedagogical_subtitle') or ''} {st.get('justification_text') or ''}"
        for st in skew_steps
    )
    assert "tái sử dụng" not in skew_all
    assert "Hệ kiểm chứng" not in skew_all
    assert skew_steps[-1].get("justification_text")
    assert skew_steps[-1]["pedagogical_category"] == "constructed"

    # Defect #4: Target distance witness segments have target + distance_witness & constructed category (never Hình phụ)
    pyr_dist_sc = results["pyr_dist"]["envelope"]["alternative_plans"][0]["scene3d"]
    assert pyr_dist_sc["formation"]["steps"][-1]["pedagogical_category"] == "constructed"
    ah_obj = next(o for o in pyr_dist_sc["objects"] if o["id"] == "seg_A_H")
    assert "auxiliary" not in (ah_obj.get("display_group") or [])
    assert "distance_witness" in (ah_obj.get("display_group") or [])
    perp_obj = next(o for o in skew_sc["objects"] if o["id"] == "seg_common_perp")
    assert "auxiliary" not in (perp_obj.get("display_group") or [])
    assert "distance_witness" in (perp_obj.get("display_group") or [])

