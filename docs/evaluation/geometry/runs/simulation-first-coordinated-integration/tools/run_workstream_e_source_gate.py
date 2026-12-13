# -*- coding: utf-8 -*-
"""Workstream E2 — Source Gate completeness & integrity probes."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys
import time

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_LOCAL_FIRST"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"

ROOT = Path(__file__).resolve().parents[6]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai import adapter4_route  # noqa: E402
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402

OUT_PATH = ROOT / "docs/evaluation/geometry/runs/simulation-first-coordinated-integration/workstream_e_source_gate.json"


def _run_text_probe(probe_id: str, category: str, text: str, expected_status: str, expected_codes: set[str] | None = None) -> dict:
    t0 = time.perf_counter()
    res = prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped").run()
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    resp = res.response or {}
    rd = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    status = rd.get("status")
    code = (rd.get("refusal") or {}).get("code") or env.get("reason_code")
    sc_cfg = (rd.get("scene_configuration") or {}).get("kind")
    answers = rd.get("answers") or {}
    ok = status == expected_status
    if expected_codes is not None and status == "REFUSED":
        ok = ok and (code in expected_codes)
    if category == "illustrative_simulation_first" and status == "SERVED":
        ok = ok and (not answers) and (sc_cfg in {"SIMULATION_FIRST_ILLUSTRATIVE", "SIMILARITY_SCALE_ILLUSTRATIVE", "TARGET_INVARIANT_ILLUSTRATIVE"})
    return {
        "probe_id": probe_id,
        "category": category,
        "expected_status": expected_status,
        "expected_codes": sorted(expected_codes) if expected_codes else None,
        "actual_status": status,
        "actual_code": code,
        "failure_category": env.get("failure_category"),
        "scene_configuration_kind": sc_cfg,
        "answers_count": len(answers),
        "elapsed_ms": ms,
        "passed": ok,
    }


def _run_payload_probe(probe_id: str, category: str, mutate_fn, expected_codes: set[str]) -> dict:
    base_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. "
        "Tính thể tích khối chóp S.ABCD."
    )
    parsed = parse_geometry_problem_locally(base_text)
    assert parsed.payload is not None
    payload = copy.deepcopy(parsed.payload)
    mutate_fn(payload)
    t0 = time.perf_counter()
    kq = adapter4_route.run_typed_fact_next_v2_route(payload)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    ok = (kq.status == "REFUSED") and (kq.code in expected_codes)
    return {
        "probe_id": probe_id,
        "category": category,
        "expected_status": "REFUSED",
        "expected_codes": sorted(expected_codes),
        "actual_status": kq.status,
        "actual_code": kq.code,
        "answers_count": len(kq.answers or {}),
        "elapsed_ms": ms,
        "passed": ok,
    }


def main() -> int:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    probes = [
        # a) Underdetermined / missing dimensions
        _run_text_probe(
            "E2_UNDERDETERMINED_MISSING_HEIGHT",
            "missing_dimension",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tìm khoảng cách từ A đến mặt phẳng (SBC).",
            "REFUSED",
            {"MISSING_DIMENSION", "UNDERDETERMINED_POINT", "ASSUMPTION_DETERMINES_ANSWER"},
        ),
        _run_text_probe(
            "E2_UNDERDETERMINED_PYRAMID_VOL",
            "missing_dimension",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a. Tính thể tích khối chóp S.ABC.",
            "REFUSED",
            {"MISSING_DIMENSION", "UNDERDETERMINED_POINT", "ASSUMPTION_DETERMINES_ANSWER"},
        ),
        # b) Contradictory geometry
        _run_text_probe(
            "E2_CONTRADICTORY_RIGHT_TRI",
            "contradictory_data",
            "Cho tứ diện S.ABC có tam giác ABC vuông tại B, AB = 3a, BC = 4a, AC = 6a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC.",
            "REFUSED",
            {"INCONSISTENT_FACTS", "DEGENERATE_SOLID", "SOURCE_SHAPE_CONTRADICTS_COORDINATES"},
        ),
        _run_text_probe(
            "E2_CONTRADICTORY_TRIANGLE_INEQ_3D",
            "contradictory_data",
            "Cho hình chóp S.ABC có đáy ABC với AB = 2a, AC = 3a, BC = 10a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC.",
            "REFUSED",
            {"INCONSISTENT_FACTS", "DEGENERATE_SOLID", "NON_POSITIVE_LENGTH"},
        ),
        _run_text_probe(
            "E2_CONTRADICTORY_TRIANGLE_INEQ_2D_OOS",
            "out_of_scope_2d",
            "Cho tam giác ABC có AB = 2a, AC = 3a, BC = 10a. Tính diện tích tam giác ABC.",
            "REFUSED",
            {"gate_out_of_scope", "GATE_OUT_OF_SCOPE", "OUT_OF_SCOPE"},
        ),
        # c) Ungrounded / fabricated quotes or ungrounded numbers in TypedFactNext payload
        _run_payload_probe(
            "E2_UNGROUNDED_QUOTE_NOT_IN_SOURCE",
            "verification_gap",
            lambda p: p["premises"][1].__setitem__("quote", "AB = 99a giả mạo không có trong đề"),
            {"QUOTE_NOT_IN_SOURCE"},
        ),
        _run_payload_probe(
            "E2_UNGROUNDED_OBJECT_MISMATCH",
            "verification_gap",
            lambda p: p["premises"].append(
                {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "5a"}, "quote": "SA = 2a", "solid_id": "s1"}
            ),
            {"OBJECT_NOT_IN_QUOTE", "SOURCE_OBJECT_MISMATCH", "UNGROUNDED_VALUE"},
        ),
        # d) Unsupported curved solid
        _run_text_probe(
            "E2_OUT_OF_SCOPE_FRUSTUM",
            "capability_gap",
            "Cho hình nón cụt có bán kính hai đáy r1 = 2a, r2 = 5a và chiều cao h = 4a. Tính thể tích khối nón cụt.",
            "REFUSED",
            {"BRIDGE_UNSUPPORTED_CURVED", "CURVED_WORDING_UNSUPPORTED", "UNSUPPORTED_CAPABILITY", "OUT_OF_SCOPE"},
        ),
        # e) Pure construction & SIMULATION_FIRST_ILLUSTRATIVE constructible cases
        _run_text_probe(
            "E2_SIMFIRST_WSC_G2_01_CUBOID_SECTION",
            "illustrative_simulation_first",
            "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP).",
            "SERVED",
        ),
        _run_text_probe(
            "E2_SIMFIRST_WSC_G3_04_COMMON_PERP",
            "illustrative_simulation_first",
            "Cho hình lập phương ABCD.A'B'C'D'. Dựng đường vuông góc chung của hai đường thẳng AC và B'D'.",
            "SERVED",
        ),
        _run_text_probe(
            "E2_PURE_CONST_MIDPOINT_F1",
            "pure_construction_with_given_dims",
            "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SC. Dựng điểm M.",
            "SERVED",
        ),
    ]

    passed = sum(1 for p in probes if p["passed"])
    report = {
        "schema": "workstream-e-source-gate-probes/1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_probes": len(probes),
        "passed_probes": passed,
        "all_passed": passed == len(probes),
        "probes": probes,
    }
    OUT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"total": len(probes), "passed": passed, "details": [(p["probe_id"], p["actual_status"], p["actual_code"], p["passed"]) for p in probes]}, ensure_ascii=False, indent=2))
    return 0 if passed == len(probes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
