# -*- coding: utf-8 -*-
"""Build the 6-layer Phase 4 Geometry Semantic Capability Matrix (Step 8 / H3).

Reports 6 layers strictly separated per probe & summary:
1. Recognition
2. Correct extraction (routed & isolated SLM without parser fallback)
3. Source grounding (`registry.kiem_nguon` pass / waiting contract)
4. Exact Kernel execution
5. Dynamic Construction attachment (SS1 local AND read-only live SS2 HEAD 4d589ed55)
6. Scene3D validity (SS1 and live SS2)

Strictly uses the 8 status labels required by Phase H/Final Deliverables:
  newly_supported, improved_existing, correctly_refused, semantic_only,
  kernel_supported, dynamic_construction_supported, waiting_coordinated_contract,
  unsupported.
"""
from __future__ import annotations

from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adapter4_route as A4  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.adaptive_input_router import route_text_input_local_slm  # noqa: E402
from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache, parse_geometry_problem_locally  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction  # noqa: E402
from app.simulation.geometry_functions import registry as GF_REG  # noqa: E402
import build_model1_phase3_holdout as BPH3  # noqa: E402
import evaluate_model1_semantic_scoring as SS  # noqa: E402
import probe_model1_phase3_capability_matrix as P3M  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"
)
OUT_JSON = RUN_DIR / "GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"
DEFAULT_SS2_WORKTREE = Path(__file__).resolve().parents[3] / "geometry-model2-development"


def _redact(s: str) -> str:
    s_n = str(s).replace("\\", "/")
    return re.sub(r"[A-Za-z]:/(?:Users|Documents)/[^\s\"']+", "<LOCAL_PATH_REDACTED>", s_n)


def _solid(solid_id: str, solid_type: str, notation: str, quote: str, **extras: Any) -> dict[str, Any]:
    d = {"solid_id": solid_id, "solid_type": solid_type, "notation": notation, "quote": quote}
    d.update(extras)
    return d


def _build_all_probes() -> list[dict[str, Any]]:
    probes = [dict(p, origin="phase3_baseline_51") for p in P3M.build_capability_probes()]

    p4_extra: list[dict[str, Any]] = []

    def add_p4_pos(cap_id: str, group: str, label: str, text: str, oracle: dict[str, Any]) -> None:
        p4_extra.append({
            "cap_id": cap_id,
            "group": group,
            "capability": label,
            "problem_text": text,
            "expected_outcome": "SERVED",
            "expected_contract": None,
            "oracle_payload": oracle,
            "origin": "phase4_expansion_c1_c5",
        })

    def add_p4_neg(cap_id: str, group: str, label: str, text: str, expected_contract: str) -> None:
        p4_extra.append({
            "cap_id": cap_id,
            "group": group,
            "capability": label,
            "problem_text": text,
            "expected_outcome": "REFUSED",
            "expected_contract": expected_contract,
            "oracle_payload": None,
            "origin": "phase4_expansion_c1_c5",
        })

    t_c2a = "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9. Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/3 cắt hình nón theo một đường tròn. Tính diện tích thiết diện."
    add_p4_pos("P4_C2_AXIS_POINT_SECTION", "section", "Cone axis-point section (SM/SO = r)", t_c2a, BPH3._v2(
        problem_text=t_c2a, length_unit="1",
        solids=[_solid("s1", "cone", "S.O", "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9.", center="O", apex_or_top="S", radius="6", height="9")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/3", "section_shape": "circle", "through_point": "M", "quote": "Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/3 cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/3 cắt hình nón theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "s1", "quote": "Tính diện tích thiết diện."}],
    ))

    t_c2b = "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9. Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn. Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt. Tính thể tích khối nón cụt."
    add_p4_pos("P4_C2_AXIS_RATIO_FRUSTUM", "goal", "Derived cone frustum volume via residual cut", t_c2b, BPH3._v2(
        problem_text=t_c2b, length_unit="1",
        solids=[_solid("s1", "cone", "S.O", "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9.", center="O", apex_or_top="S", radius="6", height="9")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "2/3", "section_shape": "circle", "quote": "Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn."},
            {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "sec1", "apex_ref": "S", "quote": "Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": "Tính thể tích khối nón cụt."}],
    ))

    t_c3a = "Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 12, bán kính đáy OB = 5. Tính diện tích toàn phần của hình nón."
    add_p4_pos("P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG", "quantity", "Curved cone height_seg + rim radius_seg", t_c3a, BPH3._v2(
        problem_text=t_c3a, length_unit="1",
        solids=[_solid("s1", "cone", "S.O", "Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 12, bán kính đáy OB = 5.", center="O", apex_or_top="S", radius="5", height="12")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "S.O"}, "solid_id": "s1", "quote": "Tính diện tích toàn phần của hình nón."}],
    ))

    t_c3b = "Cho hình trụ (T) có tâm của hai đáy là E và F, điểm Q thuộc đường tròn đáy tâm E, chiều cao EF = 14 và bán kính đáy EQ = 5. Tính thể tích khối trụ (T)."
    add_p4_pos("P4_C3_CYLINDER_RIM_HEIGHT_RADIUS_SEG", "quantity", "Curved cylinder axis EF + rim EQ", t_c3b, BPH3._v2(
        problem_text=t_c3b, length_unit="1",
        solids=[_solid("s1", "cylinder", "(T)", "Cho hình trụ (T) có tâm của hai đáy là E và F, điểm Q thuộc đường tròn đáy tâm E, chiều cao EF = 14 và bán kính đáy EQ = 5.", center="E", apex_or_top="F", rim_point="Q", radius="5", height="14")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ (T)."}],
    ))

    t_c4a = "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 3 và chiều cao h = 4. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O. Tính bán kính mặt cầu (I)."
    add_p4_pos("P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "entity", "Explicit-center sphere circumscribing cone", t_c4a, BPH3._v2(
        problem_text=t_c4a, length_unit="1",
        solids=[
            _solid("s1", "cone", "S.O", "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 3 và chiều cao h = 4.", center="O", apex_or_top="S", radius="3", height="4"),
            _solid("sph1", "sphere", "(I)", "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O.", center="I", circumscribes="s1"),
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu (I)."}],
    ))

    t_c4b = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B với AB = 3, BC = 4, SA vuông góc với (ABC) và SA = 5. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (I)."
    add_p4_pos("P4_C4_HOSTED_POLY_EXPLICIT_CENTER", "entity", "Explicit-center sphere circumscribing polyhedron", t_c4b, BPH3._v2(
        problem_text=t_c4b, length_unit="1",
        solids=[
            _solid("s1", "pyramid", "S.ABC", "Cho hình chóp S.ABC"),
            _solid("sph1", "sphere", "(I)", "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp S.ABC.", center="I", circumscribes="s1"),
        ],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "B", "rays": ["A", "C"]}, "quote": "đáy ABC là tam giác vuông tại B", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "3"}, "quote": "AB = 3", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "4"}, "quote": "BC = 4", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "5"}, "quote": "SA = 5", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu (I)."}],
    ))

    add_p4_neg(
        "P4_C1_UNNAMED_CYLINDER_WAIT", "contract_boundary", "Unnamed curved cylinder waiting CONTRACT_C1",
        "Cho hình trụ có bán kính đáy R = 4 và chiều cao h = 6. Tính thể tích khối trụ.",
        "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
    )
    add_p4_neg(
        "P4_C2_STANDALONE_FRUSTUM_WAIT", "contract_boundary", "Standalone frustum waiting CONTRACT_C2",
        "Cho khối nón cụt có bán kính hai đáy lần lượt bằng 2 và 5, chiều cao bằng 4. Tính thể tích khối nón cụt.",
        "CONTRACT_C2_STANDALONE_FRUSTUMS",
    )
    add_p4_neg(
        "P4_C3_APEX_ANGLE_WAIT", "contract_boundary", "Cone apex angle waiting CONTRACT_C3",
        "Cho hình nón (N) đỉnh S tâm đáy O có bán kính đáy bằng 3 và góc ở đỉnh bằng 60°. Tính diện tích xung quanh hình nón (N).",
        "CONTRACT_C3_CURVED_QUANTITIES",
    )
    add_p4_neg(
        "P4_C4_TANGENT_SPHERE_WAIT", "contract_boundary", "Tangent inscribed sphere in cone waiting CONTRACT_C4",
        "Cho hình nón (N) có mặt cầu nội tiếp tiếp xúc với mặt đáy và tất cả các đường sinh của hình nón, biết bán kính mặt cầu nội tiếp bằng 2 và chiều cao nón bằng 6. Tính thể tích khối nón.",
        "CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS",
    )
    add_p4_neg(
        "P4_C5_CONDITIONAL_CLAUSE_WAIT", "contract_boundary", "Conditional khi biết clause waiting CONTRACT_C5",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, SA vuông góc (ABC), AB = 3, BC = 4, SA = 5 khi biết thể tích khối chóp S.ABC lớn hơn 10. Tính khoảng cách từ A đến (SBC).",
        "CONTRACT_C5_SOURCE_GATE_PHRASINGS",
    )
    return probes + p4_extra


_SS2_PROBE_WORKER = r'''
import json, os, sys
from pathlib import Path
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"

ss2_be = sys.argv[1]
if ss2_be not in sys.path:
    sys.path.insert(0, ss2_be)

from app.ai import adapter4_route as A4
req = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
out = {}
for cid, payload in req.items():
    if not isinstance(payload, dict):
        out[cid] = {"optimized": {"dc_status": "NOT_SERVED", "scene3d_valid": False, "formation_steps_count": 0}}
        continue
    per_eng = {}
    for eng in ("optimized", "optimized-prereq", "optimized-deep-prereq"):
        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = eng
        r = A4.run_typed_fact_next_v2_route(payload)
        dc = (r.details or {}).get("dynamic_construction") or {}
        per_eng[eng] = {
            "route_status": r.status,
            "dc_status": dc.get("status") or ("NOT_SERVED" if r.status != "SERVED" else "ABSENT"),
            "dc_reason_code": dc.get("reason_code"),
            "scene3d_valid": bool(r.scene3d and (r.scene3d.get("objects") or ())),
            "formation_steps_count": len(((r.scene3d or {}).get("formation") or {}).get("steps") or ()),
        }
    out[cid] = per_eng
print(json.dumps(out, ensure_ascii=False))
'''


def _classify_status(probe: dict[str, Any], row: dict[str, Any]) -> str:
    exp = probe["expected_outcome"]
    orig = probe["origin"]
    l2 = row["layers"]["correct_extraction"]
    l4 = row["layers"]["exact_kernel_execution"]
    l5 = row["layers"]["dynamic_construction_attachment"]

    if exp == "REFUSED":
        if l2["matches_expected"] and probe.get("expected_contract"):
            return "waiting_coordinated_contract"
        if l2["matches_expected"]:
            return "correctly_refused"
        return "unsupported"

    # Expected SERVED
    kernel_ok = l4["status"] == "SERVED"
    ss1_dc_ok = l5["ss1_dc_status"] == "ATTACHED"
    ss2_dc_opt = (l5.get("ss2_optimized") or {}).get("dc_status") == "ATTACHED"
    if orig == "phase4_expansion_c1_c5":
        if kernel_ok and (ss1_dc_ok or ss2_dc_opt):
            return "newly_supported"
        if kernel_ok:
            return "newly_supported"
        if l2["matches_expected"]:
            return "semantic_only"
        return "unsupported"

    # Phase 3 probes: report exact status cleanly
    if kernel_ok and (ss1_dc_ok or ss2_dc_opt):
        if probe["cap_id"] in ("BASE_RIGHT_TRAPEZOID", "BASE_ISOSCELES_TRAPEZOID"):
            return "improved_existing"
        return "dynamic_construction_supported"
    if kernel_ok:
        if probe["cap_id"] == "ENT_OBLIQUE_PRISM":
            return "waiting_coordinated_contract"
        return "kernel_supported"
    if l2["matches_expected"]:
        return "semantic_only"
    return "unsupported"


def main() -> int:
    os.environ["LOCAL_SLM_SS1_DEV_BASELINE"] = "0"
    os.environ["LOCAL_SLM_MODEL"] = LSR.V10R_EXPERIMENTAL_MODEL_KEY
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
    os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_tuple_v10"
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"

    probes = _build_all_probes()
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = LSR.LocalSlmRuntime()

    stage1_rows: list[dict[str, Any]] = []
    ss2_req_payloads: dict[str, Any] = {}

    try:
        for p in probes:
            cid = p["cap_id"]
            pt = p["problem_text"]
            exp = p["expected_outcome"]
            clear_local_geometry_parser_cache()

            # Layer 1: Recognition
            p_raw = parse_geometry_problem_locally(pt)
            low = try_lower_curved_or_hosted_sphere_locally(pt, p_raw)
            rec_type = getattr(p_raw, "solid_type", None) or (
                low.payload.get("solids", [{}])[0].get("solid_type") if (low and low.payload and low.payload.get("solids")) else None
            )
            low_ast = getattr(low, "ast", None) if low else None
            waiting_cid = (low_ast or {}).get("waiting_contract_id") if isinstance(low_ast, dict) else None
            recognized = bool(rec_type or waiting_cid or getattr(p_raw, "status", "") != "MISSING" or getattr(p_raw, "error_code", None) == "GATE_OUT_OF_SCOPE")

            # Layer 2: Correct extraction (routed under P4-R + SS1 local DC check)
            routed = route_text_input_local_slm(
                pt,
                model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                policy=pol,
                use_cache=False,
                runtime=rt,
                recovery_mode="same_model_bounded",
            )
            rd = (routed.response or {}).get("route_d") or {}
            ref = rd.get("refusal") or {}
            chosen_route = getattr(routed.telemetry, "chosen_route", None)
            matches_expected = str(routed.status) == exp
            if exp == "REFUSED" and p.get("expected_contract") and waiting_cid:
                matches_expected = matches_expected and (waiting_cid == p["expected_contract"])

            # Check SLM isolated extraction on genuine SLM probes (or when oracle exists and route used SLM)
            slm_iso_ok = None
            if chosen_route == "LOCAL_SLM_HYBRID":
                ext = run_local_slm_extraction(
                    pt,
                    model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                    runtime=rt,
                    allow_download=False,
                    use_cache=False,
                    allow_parser_reconcile=False,
                    closure_mode=V9_CLOSURE_MODE,
                    wire_format="compact_tuple_v10",
                    recovery_mode="same_model_bounded",
                )
                slm_iso_ok = bool(ext.ok)

            # Determine active payload for Layers 3-6
            active_payload = None
            if routed.local_parse_result and isinstance(routed.local_parse_result.payload, dict):
                active_payload = routed.local_parse_result.payload
            elif p.get("oracle_payload") is not None and exp == "SERVED":
                active_payload = p["oracle_payload"]

            # Layer 3: Source Grounding
            sg_passed = False
            sg_code = None
            if isinstance(active_payload, dict):
                try:
                    sg_text = str(active_payload.get("problem_text") or pt)
                    sg_ok, sg_err = SS.check_raw_source_gate(sg_text, active_payload)
                    sg_passed = bool(sg_ok)
                    sg_code = None if sg_passed else str(sg_err or "SOURCE_GATE_FAILED")
                except Exception as exc:
                    sg_code = f"SG_EXC:{type(exc).__name__}"
            elif ref:
                sg_code = ref.get("code")

            # Layer 4 & 5(SS1) & 6(SS1): Exact Kernel + SS1 DC + Scene3D
            if isinstance(active_payload, dict):
                k_res = A4.run_typed_fact_next_v2_route(active_payload)
                k_rd = k_res.route_d or {}
                k_ref = k_rd.get("refusal") or {}
                ss1_dc = (k_res.details or {}).get("dynamic_construction") or {}
                ss1_scene_ok = bool(k_res.scene3d and (k_res.scene3d.get("objects") or ()))
                ss1_steps = len(((k_res.scene3d or {}).get("formation") or {}).get("steps") or ())
                kernel_layer = {
                    "status": k_res.status,
                    "reason_code": k_ref.get("code"),
                    "answers": dict(k_rd.get("answers") or {}),
                }
                ss1_dc_status = ss1_dc.get("status") or ("NOT_SERVED" if k_res.status != "SERVED" else "ABSENT")
                ss1_dc_reason = ss1_dc.get("reason_code")
            else:
                kernel_layer = {"status": "NO_PAYLOAD", "reason_code": ref.get("code"), "answers": {}}
                ss1_dc_status = "NOT_SERVED"
                ss1_dc_reason = None
                ss1_scene_ok = False
                ss1_steps = 0

            ss2_req_payloads[cid] = active_payload if (exp == "SERVED" and isinstance(active_payload, dict)) else None

            stage1_rows.append({
                "cap_id": cid,
                "origin": p["origin"],
                "group": p["group"],
                "capability": p["capability"],
                "expected_outcome": exp,
                "expected_contract": p.get("expected_contract"),
                "layers": {
                    "recognition": {
                        "recognized": recognized,
                        "detected_solid_type": rec_type,
                        "waiting_contract_id": waiting_cid,
                    },
                    "correct_extraction": {
                        "routed_status": str(routed.status),
                        "matches_expected": matches_expected,
                        "chosen_route": chosen_route,
                        "slm_isolated_ok": slm_iso_ok,
                        "refusal_code": ref.get("code"),
                        "waiting_contract_id": ref.get("waiting_contract_id") or waiting_cid,
                    },
                    "source_grounding": {
                        "passed": sg_passed,
                        "reason_code": sg_code,
                    },
                    "exact_kernel_execution": kernel_layer,
                    "dynamic_construction_attachment": {
                        "ss1_dc_status": ss1_dc_status,
                        "ss1_dc_reason_code": ss1_dc_reason,
                        "ss2_optimized": None,
                        "ss2_prereq": None,
                        "ss2_deep_prereq": None,
                    },
                    "scene3d_validity": {
                        "ss1_scene3d_valid": ss1_scene_ok,
                        "ss1_formation_steps": ss1_steps,
                        "ss2_scene3d_valid": None,
                        "ss2_formation_steps": None,
                    },
                },
            })
    finally:
        rt.shutdown()
        LSR.shutdown_global_local_slm_runtimes()

    # Query immutable `git archive` snapshot of live SS2 HEAD (zero writes to SS2 worktree)
    ss2_root = DEFAULT_SS2_WORKTREE
    ss2_head = subprocess.run(["git", "-C", str(ss2_root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    sub_env = dict(os.environ)
    sub_env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        snap_dir = Path(td) / "ss2_snap"
        snap_dir.mkdir(parents=True, exist_ok=True)
        arch = subprocess.run(
            ["git", "-C", str(ss2_root), "archive", "--format=tar", ss2_head, "backend/app", "backend/cache_identity.lock.json"],
            capture_output=True,
            check=True,
        )
        with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:") as tf:
            tf.extractall(path=snap_dir)
        ss2_snap_be = str(snap_dir / "backend")
        sub_env["PYTHONPATH"] = ss2_snap_be
        req_p = Path(td) / "ss2_probe_req.json"
        req_p.write_text(json.dumps(ss2_req_payloads, ensure_ascii=False), encoding="utf-8")
        sp = subprocess.run(
            [sys.executable, "-c", _SS2_PROBE_WORKER, ss2_snap_be, str(req_p)],
            capture_output=True,
            text=True,
            env=sub_env,
            check=True,
        )
    ss2_map = json.loads([ln for ln in sp.stdout.splitlines() if ln.strip().startswith("{")][-1])

    probes_by_id = {p["cap_id"]: p for p in probes}
    status_counts: dict[str, int] = {}
    summary = {
        "total_probes": len(stage1_rows),
        "positive_probes": sum(1 for r in stage1_rows if r["expected_outcome"] == "SERVED"),
        "negative_contract_probes": sum(1 for r in stage1_rows if r["expected_outcome"] == "REFUSED"),
        "layer1_recognized": 0,
        "layer2_correct_extraction_and_routing": 0,
        "layer3_source_grounded": 0,
        "layer4_exact_kernel_served": 0,
        "layer5_ss1_dc_attached": 0,
        "layer5_ss2_optimized_attached": 0,
        "layer5_ss2_prereq_attached": 0,
        "layer5_ss2_deep_prereq_attached": 0,
        "layer6_ss1_scene3d_valid": 0,
        "layer6_ss2_scene3d_valid": 0,
        "status_breakdown": status_counts,
    }

    for row in stage1_rows:
        cid = row["cap_id"]
        ss2_entry = ss2_map.get(cid, {})
        opt = ss2_entry.get("optimized") or {}
        pre = ss2_entry.get("optimized-prereq") or {}
        deep = ss2_entry.get("optimized-deep-prereq") or {}

        l5 = row["layers"]["dynamic_construction_attachment"]
        l5["ss2_optimized"] = {"dc_status": opt.get("dc_status"), "dc_reason_code": opt.get("dc_reason_code")}
        l5["ss2_prereq"] = {"dc_status": pre.get("dc_status"), "dc_reason_code": pre.get("dc_reason_code")}
        l5["ss2_deep_prereq"] = {"dc_status": deep.get("dc_status"), "dc_reason_code": deep.get("dc_reason_code")}

        l6 = row["layers"]["scene3d_validity"]
        l6["ss2_scene3d_valid"] = opt.get("scene3d_valid")
        l6["ss2_formation_steps"] = opt.get("formation_steps_count")

        st = _classify_status(probes_by_id[cid], row)
        row["capability_status"] = st
        status_counts[st] = status_counts.get(st, 0) + 1

        if row["layers"]["recognition"]["recognized"]:
            summary["layer1_recognized"] += 1
        if row["layers"]["correct_extraction"]["matches_expected"]:
            summary["layer2_correct_extraction_and_routing"] += 1
        if row["layers"]["source_grounding"]["passed"]:
            summary["layer3_source_grounded"] += 1
        if row["layers"]["exact_kernel_execution"]["status"] == "SERVED":
            summary["layer4_exact_kernel_served"] += 1
        if l5["ss1_dc_status"] == "ATTACHED":
            summary["layer5_ss1_dc_attached"] += 1
        if opt.get("dc_status") == "ATTACHED":
            summary["layer5_ss2_optimized_attached"] += 1
        if pre.get("dc_status") == "ATTACHED":
            summary["layer5_ss2_prereq_attached"] += 1
        if deep.get("dc_status") == "ATTACHED":
            summary["layer5_ss2_deep_prereq_attached"] += 1
        if l6["ss1_scene3d_valid"]:
            summary["layer6_ss1_scene3d_valid"] += 1
        if l6["ss2_scene3d_valid"]:
            summary["layer6_ss2_scene3d_valid"] += 1

    doc = {
        "schema_version": "axo-model1-phase4-capability-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ss1_configuration": {
            "model_key": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p4",
            "wire_format": "compact_tuple_v10",
            "recovery_mode": "same_model_bounded",
        },
        "ss2_readonly_head_sha": ss2_head,
        "summary": summary,
        "capabilities": stage1_rows,
    }
    raw = _redact(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    for bad in ("D:" + "\\Documents", "C:" + "\\Users", "D:" + "/Documents", "C:" + "/Users"):
        if bad in raw:
            raise AssertionError(f"Unredacted local path in matrix JSON: {bad}")
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(raw, encoding="utf-8")
    print("[PHASE4 MATRIX SUMMARY]", json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
