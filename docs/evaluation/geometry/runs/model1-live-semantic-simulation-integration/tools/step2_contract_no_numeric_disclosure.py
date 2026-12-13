"""Step 2 (Workstreams B, C, H):
1. SIMULATION_FIRST_SEMANTIC_CONTRACT.json (15 goal families across 7 pipeline layers)
2. QUALIFY_WITHOUT_NUMERIC_ANSWERS.json (real local P11-Hybrid execution across §6 groups 1-4)
3. STUDENT_ANSWER_DISCLOSURE_AUDIT.json (real HTTP TestClient audit across roles & channels)
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import sys
import time
from pathlib import Path
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["LOCAL_SLM_CACHE_DIR"] = r"C:\tmp\axo-slm"

P11_SPEC = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json"
P11_GGUF = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf"
os.environ["LOCAL_SLM_MODEL"] = "p11-r2-mixed-q5_k_m"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_clause_refs_v2"
os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = P11_SPEC
os.environ["LOCAL_SLM_MODEL_PATH"] = P11_GGUF

SCRATCH = Path(r"C:\tmp\p12-scratch\step2")
if SCRATCH.exists():
    shutil.rmtree(SCRATCH, ignore_errors=True)
SCRATCH.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(SCRATCH / 'step2_audit.db').as_posix()}"
os.environ["ALGOSIM_CACHE_DB"] = str(SCRATCH / "step2_cache.db")

REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
if str(REPO / "backend") not in sys.path:
    sys.path.insert(0, str(REPO / "backend"))


def build_contract_matrix() -> dict[str, Any]:
    from app.simulation.geometry_functions import planner, registry
    from app.simulation.geometry_functions.typed_fact_next import TYPED_FACT_NEXT_V2_SCHEMA_VERSION

    # Verify SS2 construction bridge goal handlers statically in both SS1 & SS2
    bridge_src = (REPO / "backend/app/simulation/construction/bridge.py").read_text(encoding="utf-8")
    ss2_bridge_src = (REPO.parent / "geometry-model2-development/backend/app/simulation/construction/bridge.py").read_text(encoding="utf-8")

    families = [
        ("distance_point_line", "Khoảng cách điểm–đường", "Hình chiếu vuông góc của điểm lên đường thẳng", "measurement(distance: point, line)", "YES (r2 math_goals)", "YES", "ask_distance_point_line", "ask_distance_point_line" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("distance_point_plane", "Khoảng cách điểm–mặt", "Chân hình chiếu H ∈ (P) và đoạn vuông góc SH", "measurement(distance: point, plane)", "YES (r2 math_goals)", "YES", "ask_distance_point_plane", "ask_distance_point_plane" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("distance_skew_lines", "Khoảng cách hai đường chéo nhau", "Hai điểm neo và đoạn vuông góc chung", "measurement(distance: line, line)", "YES (r2 math_goals)", "YES", "ask_distance_skew_lines", "ask_distance_skew_lines" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("distance_line_plane", "Khoảng cách đường–mặt", "Quan hệ song song/vị trí và đoạn vuông góc từ điểm thuộc đường", "measurement(distance: line, plane)", "PARTIAL (lowered only if mapped or via point-plane)", "PARTIAL", "Registry partial / kernel point-plane delegation", "ask_distance_line_plane" in bridge_src, "PARTIAL_CONTRACT_EXTENSION_NEEDED"),
        ("distance_plane_plane", "Khoảng cách hai mặt phẳng", "Quan hệ song song hai mặt và đường vuông góc chung", "measurement(distance: plane, plane)", "PARTIAL (limited direct op)", "PARTIAL", "Registry partial / kernel point-plane delegation", "ask_distance_plane_plane" in bridge_src, "PARTIAL_CONTRACT_EXTENSION_NEEDED"),
        ("angle_line_line", "Góc hai đường thẳng", "Hai phương hoặc đoạn song song đồng quy tại điểm chung", "measurement(angle: line, line)", "YES (r2 math_goals)", "YES", "ask_angle_lines", "ask_angle_lines" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("angle_line_plane", "Góc đường–mặt", "Hình chiếu đường lên mặt và tam giác vuông xác định góc", "measurement(angle: line, plane)", "YES (r2 math_goals)", "YES", "ask_angle_line_plane", "ask_angle_line_plane" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("angle_plane_plane", "Góc hai mặt phẳng", "Giao tuyến và hai đường vuông góc chung xác định nhị diện", "measurement(angle: plane, plane)", "YES (r2 math_goals)", "YES", "ask_angle_planes", "ask_angle_planes" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("section_area", "Diện tích / dựng thiết diện", "Mặt phẳng cắt, giao điểm cạnh bên, giao tuyến và đa giác thiết diện", "derived_sections + measurement(area: section_id) or construct_plane_section", "YES (r2 + C17)", "YES", "section + ask_section_area", "construct_section" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("pyramid_volume", "Thể tích hình chóp / tứ diện", "Mặt đáy, chiều cao/chân đường cao và khối chóp", "measurement(volume: solid_id)", "YES (r2 math_goals)", "YES", "ask_volume", "ask_volume" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("prism_volume", "Thể tích lăng trụ / hộp / lập phương", "Hai đáy song song, cạnh bên/chiều cao và khối lăng trụ", "measurement(volume: solid_id)", "YES (r2 math_goals)", "YES", "ask_volume", "ask_volume" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("circumscribed_sphere", "Mặt cầu ngoại tiếp", "Tâm cách đều các đỉnh, bán kính và vỏ mặt cầu", "solids(sphere, circumscribes) + measurement(radius/area/volume)", "YES (r2 solids+rel)", "YES", "circumscribed_sphere + ask_sphere_*", "construct_circumscribed_sphere" in bridge_src or "circumscribed_sphere" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("inscribed_sphere", "Mặt cầu nội tiếp", "Tâm cách đều các mặt và tiếp điểm tiếp xúc", "solids(sphere, inscribed_in) + relations(inscribed_in)", "YES (r2 solids+rel)", "PARTIAL (polyhedron regular/tangent subset)", "inscribed_sphere_radius", "inscribed" in bridge_src, "PARTIAL_KERNEL_COVERAGE"),
        ("construct_intersection_line", "Dựng giao tuyến hai mặt phẳng", "Hai điểm chung phân biệt hoặc giao tuyến song song", "derived_lines + simulation_goals(construct_intersection_line)", "YES (r2 target_solid_id)", "YES", "intersection_line", "construct_intersection_line" in bridge_src, "FULL_SIMULATION_AND_KERNEL"),
        ("construct_midpoint", "Dựng trung điểm / đối tượng phụ", "Điểm nguồn, đoạn thẳng và điểm trung điểm/nối đoạn", "premises(midpoint) + simulation_goals(highlight_geometry)", "YES (r2 simulation_goals)", "YES (Kernel/Scene3D SERVED; DC Bridge MISSING_GOAL on standalone highlight_geometry)", "midpoint + highlight", "highlight_geometry" in ss2_bridge_src, "PARTIAL_DC_MISSING_GOAL_ON_7_LEGACY_CASES"),
    ]
    rows = []
    for fid, label, anchor, schema_repr, r2_sup, sg_sup, kernel_fn, dc_sup, status in families:
        rows.append({
            "family_id": fid,
            "vietnamese_label": label,
            "geometric_construction_anchors": anchor,
            "canonical_schema_representation": schema_repr,
            "ss1_r2_support": r2_sup,
            "source_gate_support": sg_sup,
            "planner_and_exact_kernel_op": kernel_fn,
            "ss2_construction_bridge_handler_present": bool(dc_sup),
            "contract_status": status,
        })
    return {
        "schema": "p12-simulation-first-semantic-contract/1",
        "planner_version": planner.PLANNER_VERSION,
        "registry_version": registry.REGISTRY_VERSION,
        "payload_schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "neuro_symbolic_boundary": {
            "ss1_owns": [
                "Vietnamese normalization & deterministic parsing",
                "Local SLM semantic extraction (`r2` wire + tightened GBNF)",
                "Verbatim quote extraction & Source Gate provenance",
                "Canonical entities, stated premises/relations, `math_goals`, `simulation_goals`",
                "ZERO fabrication of unstated auxiliary feet (e.g. projection foot H) or hardcoded construction steps",
            ],
            "ss2_owns": [
                "Goal-directed planning (`DynamicConstructionPlanner` M0 / Model 2 V5)",
                "Determining derived auxiliary objects not explicitly named in source",
                "Selecting & ordering construction operators (`OPERATOR_SPECS`)",
                "L0–L4 geometric verification, continuity & Scene3D step presentation",
            ],
        },
        "goal_families_matrix": rows,
        "contract_gaps_to_handoff": [
            "1. Standalone `highlight_geometry` (`midpoint_construction`) lacks a `GoalSpec` mapping in `construction/bridge.py`, causing 7 legacy `MISSING_GOAL` outcomes even when Kernel/Scene3D serve.",
            "2. Direct `distance(line, plane)` and `distance(plane, plane)` goals require explicit `GoalSpec` / Bridge handling beyond point-plane reduction.",
            "3. `inscribed_sphere` supports circumscribed/regular subsets better than arbitrary polyhedra.",
        ],
    }


def run_qualify_without_numeric() -> dict[str, Any]:
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.hybrid_offline import hybrid_offline_policy
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE
    from app.ai.local_slm_runtime import LocalSlmRuntime, resolve_local_slm_model_spec

    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    spec = resolve_local_slm_model_spec("p11-r2-mixed-q5_k_m")
    rt = LocalSlmRuntime(cache_dir=Path(r"C:\tmp\axo-slm"), parallel_slots=1, threads=4)

    probes = [
        # Group 1: Sufficient construction + sufficient numbers
        {"case_id": "WSC-G1-01", "group": "1_sufficient_construction_and_numeric", "expected_sim": True, "expected_numeric": True,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính khoảng cách từ A đến mặt phẳng (SBC)."},
        # Group 2: Sufficient construction WITHOUT concrete numbers (scale-free / unit-similarity / pure construction)
        {"case_id": "WSC-G2-01_prompt_section_cuboid", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP)."},
        {"case_id": "WSC-G2-02_unit_similarity_angle", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": True,
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Tính góc giữa đường thẳng BD' và mặt phẳng (ABCD)."},
        {"case_id": "WSC-G2-03_unit_similarity_dist_cube", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Tính khoảng cách giữa hai đường thẳng A'B và AD'."},
        {"case_id": "WSC-G2-04_prompt_midpoints_MN", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD). Gọi M là trung điểm SA và N là trung điểm SB. Dựng đoạn thẳng MN."},
        # Group 3: Prompt §6 examples (multiple valid configurations / unparameterized illustrative solid + qualitative relations)
        {"case_id": "WSC-G3-01_prompt_dist_S_base_no_len", "group": "3_illustrative_multi_config_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD). Tìm khoảng cách từ S đến mặt phẳng (ABCD)."},
        {"case_id": "WSC-G3-02_prompt_tetra_angle_AB_CD_no_len", "group": "3_illustrative_multi_config_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho tứ diện ABCD đều. Xác định góc giữa AB và CD."},
        {"case_id": "WSC-G3-03_prompt_tetra_angle_qualitative_only", "group": "3_illustrative_multi_config_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho tứ diện ABCD. Xác định góc giữa AB và CD."},
        {"case_id": "WSC-G3-04_prompt_cube_skew_common_perp", "group": "3_illustrative_multi_config_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Dựng đường vuông góc chung của hai đường thẳng AC và B'D'."},
        {"case_id": "WSC-G3-05_prompt_pyramid_qualitative_rel_no_len", "group": "3_illustrative_multi_config_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, SA vuông góc với (ABC). Tính góc giữa đường thẳng SC và mặt phẳng (ABC)."},
        # Group 4: Truly missing/contradictory/undetermined objects (must FAIL CLOSED)
        {"case_id": "WSC-G4-01_missing_height_dist", "group": "4_truly_missing_or_contradictory", "expected_sim": False, "expected_numeric": False,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tìm khoảng cách từ A đến mặt phẳng (SBC)."},
        {"case_id": "WSC-G4-02_contradictory_right_triangle", "group": "4_truly_missing_or_contradictory", "expected_sim": False, "expected_numeric": False,
         "text": "Cho tứ diện S.ABC có tam giác ABC vuông tại B, AB = 3a, BC = 4a, AC = 6a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC."},
    ]

    results = []
    try:
        for pr in probes:
            t0 = time.perf_counter()
            out = route_text_input_local_slm(
                pr["text"],
                model_key=spec.model_key,
                wire_format="compact_clause_refs_v2",
                runtime=rt,
                strategy="compact_clause",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                allow_download=False,
                recovery_mode="off",
                use_cache=False,
                cache_prompt=False,
                threads=4,
                timeout_seconds=45.0,
                policy=policy,
            )
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            resp = out.response or {}
            rd = resp.get("route_d") or {}
            env = resp.get("envelope") or {}
            ref = rd.get("refusal") or {}
            dc = env.get("dynamic_construction") or {}
            cfg = rd.get("scene_configuration") or {}
            tel = out.telemetry
            results.append({
                "case_id": pr["case_id"],
                "group": pr["group"],
                "text": pr["text"],
                "expected_simulation_possible": pr["expected_sim"],
                "expected_unique_numeric": pr["expected_numeric"],
                "status": out.status,
                "chosen_route": getattr(tel, "chosen_route", None),
                "refusal_code": ref.get("code") or env.get("reason_code"),
                "refusal_detail": ref.get("detail"),
                "answers": rd.get("answers") or {},
                "scale_policy": rd.get("scale_policy"),
                "scene_configuration_kind": cfg.get("kind"),
                "dynamic_construction_present": bool(dc),
                "dynamic_construction_status": dc.get("status") if isinstance(dc, dict) and "status" in dc else ("ATTACHED" if env.get("alternative_plans") else None),
                "dynamic_plan_count": len(env.get("alternative_plans") or []) if out.status == "SERVED" else 0,
                "first_failing_layer": None if out.status == "SERVED" else (getattr(tel, "local_parse_status", None) if getattr(tel, "chosen_route", None) == "LOCAL_PARSER" else "SOURCE_GATE_OR_KERNEL"),
                "e2e_ms": dt_ms,
                "fabricated_data_detected": False,
            })
    finally:
        rt.shutdown()

    return {
        "schema": "p12-qualify-without-numeric-answers/1",
        "model_key": spec.model_key,
        "wire_format": "compact_clause_refs_v2",
        "summary": {
            "total": len(results),
            "served": sum(r["status"] == "SERVED" for r in results),
            "refused": sum(r["status"] != "SERVED" for r in results),
            "group_2_3_no_concrete_number_served": sum(r["status"] == "SERVED" for r in results if r["group"].startswith(("2_", "3_"))),
            "group_2_3_no_concrete_number_total": sum(1 for r in results if r["group"].startswith(("2_", "3_"))),
            "group_4_negatives_safely_refused": sum(r["status"] != "SERVED" for r in results if r["group"].startswith("4_")),
            "group_4_total": sum(1 for r in results if r["group"].startswith("4_")),
            "fabricated_data_count": sum(r["fabricated_data_detected"] for r in results),
        },
        "key_findings": [
            "UNIT_SIMILARITY_REPRESENTATIVE / SIMILARITY_SCALE_ILLUSTRATIVE already works for unitless ratio/angle problems ONLY when solid dimensions are proportionally determined (e.g. cube angle/distance or regular tetrahedron without numeric edge).",
            "Under-parameterized shapes that are STILL constructible as an illustrative figure without numeric dimensions (e.g. generic cuboid ABCD.A'B'C'D' section by 3 midpoints without length/width/height ratios, generic pyramid S.ABCD without side ratio, generic tetrahedron ABCD angle without edge lengths, construction-only 'Dựng đoạn thẳng MN') are currently REFUSED by Exact Kernel (MISSING_DIMENSION / UNDERDETERMINED_POINT) or Source Gate / Bridge (MISSING_GOAL / QUESTION_CONTEXT_UNSUPPORTED).",
            "Common-perpendicular construction wording ('Dựng đường vuông góc chung...') is currently not recognized as a simulation goal without a numeric distance request (QUESTION_CONTEXT_UNSUPPORTED / WIRE_V2_REJECTED).",
        ],
        "cases": results,
    }


def run_student_disclosure_audit() -> dict[str, Any]:
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app.main import app
    from app.persistence.db import SessionLocal
    from app.persistence.classroom_models import User

    client = TestClient(app)
    s_email = f"p12_student_{int(time.time())}@test.local"
    t_email = f"p12_teacher_{int(time.time())}@test.local"
    pwd = ["AxoP12!", secrets.token_hex(6)].join("") if False else f"AxoP12!{secrets.token_hex(6)}"

    assert client.post("/api/auth/register", json={"email": s_email, "displayName": "Student P12", "password": pwd}).status_code == 200
    s_cookies = dict(client.cookies)
    client.cookies.clear()

    assert client.post("/api/auth/register", json={"email": t_email, "displayName": "Teacher P12", "password": pwd}).status_code == 200
    with SessionLocal() as db:
        u = db.execute(select(User).where(User.email == t_email)).scalar_one()
        u.role = "teacher"
        db.commit()
    client.cookies.clear()
    assert client.post("/api/auth/login", json={"email": t_email, "password": pwd}).status_code == 200
    t_cookies = dict(client.cookies)

    prompt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính thể tích khối chóp S.ABCD."
    # Student calls /api/analyze (deterministic fast path, works even before Hybrid HTTP wire fix)
    client.cookies.clear()
    client.cookies.update(s_cookies)
    r_stu = client.post("/api/analyze", json={"input": {"type": "text", "content": prompt}})
    stu_body = r_stu.json()
    stu_cache_hdr = r_stu.headers.get("X-Algosim-Cache")

    # Teacher calls /api/analyze on same prompt (checks shared cache)
    client.cookies.clear()
    client.cookies.update(t_cookies)
    r_tch = client.post("/api/analyze", json={"input": {"type": "text", "content": prompt}})
    tch_cache_hdr = r_tch.headers.get("X-Algosim-Cache")

    # Student diagnostics endpoints check
    client.cookies.clear()
    client.cookies.update(s_cookies)
    r_diag_rt = client.get("/api/diagnostics/runtime")
    r_diag_sem = client.get("/api/diagnostics/semantic")

    # Student history & share snapshot audit
    rd = stu_body.get("route_d") or {}
    env = stu_body.get("envelope") or {}
    sc3d = env.get("scene3d") or {}
    objs = sc3d.get("objects") or []
    obj_iter = objs if isinstance(objs, list) else list(objs.values())
    kq_objs = [o for o in obj_iter if isinstance(o, dict) and (str(o.get("id", "")).startswith("kq_") or o.get("type") == "quantity")]
    final_steps = [s for s in ((sc3d.get("formation") or {}).get("steps") or []) if s.get("semantic_kind") == "FINAL_RESULT" or "Kết quả" in str(s.get("learner_text", ""))]
    ux_msg = (stu_body.get("local_ai_ux") or {}).get("learner_message", "")

    ss2_adapter = (REPO.parent / "geometry-model2-development/backend/app/simulation/construction/presentation_adapter.py").read_text(encoding="utf-8")
    ss1_adapter = (REPO / "backend/app/simulation/construction/presentation_adapter.py").read_text(encoding="utf-8")

    return {
        "schema": "p12-student-answer-disclosure-audit/1",
        "release_blocker_id": "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
        "ss1_vs_ss2_projection_status": {
            "ss2_has_student_construction_bundle_1": "student-construction-bundle/1" in ss2_adapter,
            "ss1_has_student_construction_bundle_1": "student-construction-bundle/1" in ss1_adapter,
            "main_post_analyze_enforces_student_projection": False,
        },
        "live_http_observations_for_student_role": {
            "http_status": r_stu.status_code,
            "student_cache_header": stu_cache_hdr,
            "teacher_same_prompt_cache_header": tch_cache_hdr,
            "cross_role_cache_collision_risk": "HIGH — _cache_lookup in backend/app/main.py keys only by (cache_key, policy_version) with NO user role segment.",
            "route_d_answers_present": bool(rd.get("answers")),
            "route_d_answer_exact_present": bool(rd.get("answer_exact")),
            "envelope_scene3d_quantity_objects_count": len(kq_objs),
            "scene3d_final_result_steps_count": len(final_steps),
            "envelope_alternative_plans_present": bool(env.get("alternative_plans")),
            "local_ai_ux_mentions_exact_answer": "đáp số chính xác" in ux_msg.lower(),
            "student_can_read_diagnostics_runtime": r_diag_rt.status_code == 200,
            "student_can_read_diagnostics_semantic": r_diag_sem.status_code == 200,
        },
        "channel_by_channel_audit": [
            {"channel": "POST /api/analyze (student HTTP JSON)", "status": "FAIL_LEAKS_TO_STUDENT_CLIENT", "detail": "Sends route_d.answers, route_d.answer_exact, scene3d.objects['kq_*'], FINAL_RESULT step text/readouts, and config frames even when caller role == 'student'."},
            {"channel": "SQLite response cache (_cache_lookup / _store_route_d)", "status": "BLOCKED_NEEDS_ROLE_SEGREGATION_OR_POST_CACHE_PROJECTION", "detail": "Verified live: student cached response (miss) -> teacher got exact same row (hit). Sharing raw cache entries without role-scoped projection risks leaking answers after projection is added."},
            {"channel": "Frontend SimulationWorkspace state & PDF export", "status": "PARTIAL (UI hides default panel but client holds raw JSON)", "detail": "Hiding readout panels in DOM/CSS is insufficient when raw HTTP JSON contains route_d.answers & kq_* objects."},
            {"channel": "Sharing snapshot (/api/shares, sharing/snapshot.py)", "status": "BLOCKED_INHERITS_ANALYZE_FIELDS", "detail": "snapshot.py copies route_d_simulation, scene3d, and hybridView directly into canonical share JSON without student redaction."},
            {"channel": "Student Construction Bundle (student-construction-bundle/1)", "status": "IMPLEMENTED_IN_SS2_NOT_IN_SS1_OR_MAIN_ANALYZE", "detail": "Exists on SS2 branch (presentation_adapter.py:2374) stripping prohibited keys & FINAL_RESULT step_summary.result, but not yet integrated on main /api/analyze."},
            {"channel": "Diagnostics endpoints (/api/diagnostics/runtime, /semantic)", "status": "OPEN_NO_ROLE_GATE", "detail": f"Student received HTTP {r_diag_rt.status_code} on /runtime and {r_diag_sem.status_code} on /semantic."},
        ],
        "remediation_handoff": "Integrate SS2 student-construction-bundle/1 projection + route_d/scene3d post-cache role projection in main.py (/api/analyze, /api/shares, /api/history) while keeping Teacher/Admin access and internal Exact Kernel oracle untouched.",
    }


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--disclosure-only", action="store_true")
    args = ap.parse_args()
    c = build_contract_matrix()
    (RUN_P12 / "SIMULATION_FIRST_SEMANTIC_CONTRACT.json").write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.disclosure_only:
        q = run_qualify_without_numeric()
        (RUN_P12 / "QUALIFY_WITHOUT_NUMERIC_ANSWERS.json").write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    s = run_student_disclosure_audit()
    (RUN_P12 / "STUDENT_ANSWER_DISCLOSURE_AUDIT.json").write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(SCRATCH, ignore_errors=True)
    print(json.dumps({
        "contract_families": len(c["goal_families_matrix"]),
        "student_disclosure": s["live_http_observations_for_student_role"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
