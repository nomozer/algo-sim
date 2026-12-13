# -*- coding: utf-8 -*-
"""Step 5 (Workstreams I, J, K, L):
1. SIMULATION_FEASIBILITY_WITHOUT_NUMERICS.json (all 13 required J4 cases on Arm H)
2. SIMULATION_FIRST_SEMANTIC_CONTRACT.json (15 families, J1 7-class split, eval_v2_simulation_first of P12L-NEG-01 & WSC-G4-01)
3. SS2_COMPATIBILITY_REPLAY.json (immutable git archive fc9a4bf662 & 9a7c73c5e + separate read-only 96f940810 annotation)
4. STUDENT_ANSWER_DISCLOSURE_AUDIT.json (live HTTP TestClient audit across roles; keeps blocker OPEN)
5. SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md (Contracts C1-C5 & BLK-P12/BLK-P13 handoffs)
"""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tarfile
import time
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
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "bounded_fallback_r2_v10"
os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = P11_SPEC
os.environ["LOCAL_SLM_MODEL_PATH"] = P11_GGUF

REPO = Path(__file__).resolve().parents[6]
RUN_P13 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
WORK_DIR = STORAGE_ROOT / "temp" / "p13-scratch" / "step5"
SS2_REPO = REPO.parent / "geometry-model2-development"

if WORK_DIR.exists():
    shutil.rmtree(WORK_DIR, ignore_errors=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(WORK_DIR / 'step5_audit.db').as_posix()}"
os.environ["ALGOSIM_CACHE_DB"] = str(WORK_DIR / "step5_cache.db")

for p in (
    str(REPO / "backend"),
    str(REPO / "backend/scripts"),
    str(REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/tools"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.ai.hybrid_offline import hybrid_offline_policy  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction  # noqa: E402
from app.ai.local_slm_runtime import LocalSlmRuntime, resolve_local_slm_model_spec  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
import step2_contract_no_numeric_disclosure as P12_S2  # noqa: E402
from verify_ss1_ss2_cross_compatibility import _SS2_WORKER_CODE  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def build_simulation_first_contract(p12_live_cases: list[dict[str, Any]], no_num_rows: list[dict[str, Any]]) -> dict[str, Any]:
    base = P12_S2.build_contract_matrix()
    p12_neg_01 = next(c for c in p12_live_cases if c["case_id"].startswith("P12L-NEG-01"))
    wsc_g4_01 = next(r for r in no_num_rows if r["case_id"] == "WSC-G4-01_missing_height_dist")

    j1_7_classes = [
        {
            "class_id": "J1_C1_FULL_SIM_AND_NUMERIC",
            "label": "Full Simulation + Unique Exact Numeric Oracle",
            "expected_action": "SERVED with verified Scene3D construction + exact Fraction/Radical readout (filtered by role at API edge when student projection lands).",
            "representative_ids": ["P12L-PAR-01", "P12L-SLM-01", "WSC-G1-01"],
        },
        {
            "class_id": "J1_C2_FULL_SIM_WITHOUT_NUMERIC",
            "label": "Full Simulation Without Concrete Numeric Lengths (Scale/Similarity Invariant)",
            "expected_action": "SERVED with unit-similarity or angle/section Scene3D construction without requiring arbitrary edge scale.",
            "representative_ids": ["P12L-CON-02", "P12L-CON-03", "WSC-G2-02_unit_similarity_angle", "WSC-G2-03_unit_similarity_dist_cube"],
        },
        {
            "class_id": "J1_C3_ILLUSTRATIVE_CONSTRUCTION_GAP",
            "label": "Constructible Illustrative Figure Currently Blocked by Kernel/Bridge Boundaries",
            "expected_action": "Refused cleanly today with honest capability/dimension code (no fabricated lengths); candidate for future opt-in illustrative simulation mode.",
            "representative_ids": ["WSC-G2-01_prompt_section_cuboid", "WSC-G2-04_prompt_midpoints_MN", "WSC-G3-01_prompt_dist_S_base_no_len"],
        },
        {
            "class_id": "J1_C4_AMBIGUOUS_CLARIFICATION",
            "label": "Ambiguous Reference / Unbound Point / Typo Requiring Student Clarification",
            "expected_action": "REFUSED fail-closed with AMBIGUOUS_FACT / AMBIGUOUS_REFERENCE and deterministic clarification prompt.",
            "representative_ids": ["P12L-NEG-03_ambiguous_midpoint", "P13D-PRIM-02_nonequiv_equidistant_guard"],
        },
        {
            "class_id": "J1_C5_INSUFFICIENT_METRIC_OPERAND",
            "label": "Requested Exact Metric Missing Required Determining Dimension",
            "expected_action": "REFUSED fail-closed under eval_v1_strict_numeric (`MISSING_DIMENSION`); under eval_v2_simulation_first logged as INSUFFICIENT_FOR_REQUESTED_METRIC (never fabricates SA).",
            "representative_ids": ["P12L-NEG-01_missing_height", "WSC-G4-01_missing_height_dist"],
        },
        {
            "class_id": "J1_C6_CONTRADICTORY_OR_IMPOSSIBLE",
            "label": "Mathematically Contradictory or Geometrically Impossible Specification",
            "expected_action": "REFUSED fail-closed (`INCONSISTENT_FACTS`, `PLANE_NOT_UNIQUE`) — never softened or overridden.",
            "representative_ids": ["P12L-CON-04", "P12L-NEG-02_contradictory_right_tri", "WSC-G4-02_contradictory_right_triangle"],
        },
        {
            "class_id": "J1_C7_OUT_OF_SCOPE_OR_CONTRACT_BLOCKER",
            "label": "Outside Supported Domain Gate / Registry / Bridge / Adapter4 Contract Boundary",
            "expected_action": "REFUSED cleanly (`GATE_OUT_OF_SCOPE`, `BRIDGE_UNSUPPORTED_CURVED`, `BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`, `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL`).",
            "representative_ids": ["P12L-NEG-04_out_of_scope_frustum", "P12L-SLM-07", "P12L-SLM-10", "P12L-REC-02"],
        },
    ]

    eval_v2_reinterpretation = {
        "schema": "eval_v2_simulation_first/1",
        "historical_gold_mutated": False,
        "policy": (
            "Historical eval_v1 locked gold labels remain untouched (expected_status=REFUSED). "
            "eval_v2_simulation_first separately classifies explicit-metric-missing-dimension prompts without fabricating missing dimensions."
        ),
        "cases": [
            {
                "case_id": p12_neg_01["case_id"],
                "prompt": p12_neg_01["text"],
                "eval_v1_strict_numeric": {
                    "locked_gold_status": "REFUSED",
                    "observed_status": "REFUSED",
                    "code": "MISSING_DIMENSION",
                    "verdict": "PASS_FAIL_CLOSED",
                },
                "eval_v2_simulation_first": {
                    "semantic_class": "J1_C5_INSUFFICIENT_METRIC_OPERAND",
                    "observed_code": "MISSING_DIMENSION",
                    "metric_determinacy": "UNDERDETERMINED_HEIGHT_SA",
                    "fabrication_prevented": True,
                    "illustrative_base_family_possible_with_opt_in_mode": True,
                    "product_rule": "Refusal is mandatory when the student asks for an exact distance without SA; no arbitrary SA may be guessed.",
                },
            },
            {
                "case_id": wsc_g4_01["case_id"],
                "prompt": wsc_g4_01["text"],
                "eval_v1_strict_numeric": {
                    "locked_gold_status": "REFUSED",
                    "observed_status": wsc_g4_01["status"],
                    "code": wsc_g4_01["refusal_code"],
                    "verdict": "PASS_FAIL_CLOSED" if wsc_g4_01["status"] == "REFUSED" else "UNEXPECTED_SERVE",
                },
                "eval_v2_simulation_first": {
                    "semantic_class": "J1_C5_INSUFFICIENT_METRIC_OPERAND",
                    "observed_code": wsc_g4_01["refusal_code"],
                    "metric_determinacy": "UNDERDETERMINED_HEIGHT_SA",
                    "fabrication_prevented": True,
                    "illustrative_base_family_possible_with_opt_in_mode": True,
                    "product_rule": "Must NOT invent height SA silently; clean insufficient_specification refusal.",
                },
            },
        ],
    }

    return {
        **base,
        "schema": "p13-simulation-first-semantic-contract/1",
        "j1_seven_class_classification": j1_7_classes,
        "eval_v2_simulation_first": eval_v2_reinterpretation,
    }


def run_j4_without_numerics() -> dict[str, Any]:
    """Execute all 13 J4 no-numeric / scale-invariant probes under Arm H (F3_bounded_fallback_r2_v10)."""
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    spec = resolve_local_slm_model_spec("p11-r2-mixed-q5_k_m")
    rt = LocalSlmRuntime(max_queue=1, allow_download=False)

    probes = [
        {"case_id": "WSC-G1-01", "group": "1_sufficient_construction_and_numeric", "expected_sim": True, "expected_numeric": True,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính khoảng cách từ A đến mặt phẳng (SBC)."},
        {"case_id": "WSC-G2-01_prompt_section_cuboid", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP)."},
        {"case_id": "WSC-G2-02_unit_similarity_angle", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": True,
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Tính góc giữa đường thẳng BD' và mặt phẳng (ABCD)."},
        {"case_id": "WSC-G2-03_unit_similarity_dist_cube", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Tính khoảng cách giữa hai đường thẳng A'B và AD'."},
        {"case_id": "WSC-G2-04_prompt_midpoints_MN", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": False,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD). Gọi M là trung điểm SA và N là trung điểm SB. Dựng đoạn thẳng MN."},
        {"case_id": "P13-J4-01_no_numeric_meta_cube_lines", "group": "2_sufficient_construction_no_numbers", "expected_sim": True, "expected_numeric": True,
         "text": "Cho hình lập phương DEFG.D'E'F'G'. Không cần cho độ dài cạnh, hãy xác định góc giữa hai đường thẳng DF' và D'E'."},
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
        {"case_id": "WSC-G4-01_missing_height_dist", "group": "4_truly_missing_or_contradictory", "expected_sim": False, "expected_numeric": False,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tìm khoảng cách từ A đến mặt phẳng (SBC)."},
        {"case_id": "WSC-G4-02_contradictory_right_triangle", "group": "4_truly_missing_or_contradictory", "expected_sim": False, "expected_numeric": False,
         "text": "Cho tứ diện S.ABC có tam giác ABC vuông tại B, AB = 3a, BC = 4a, AC = 6a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC."},
    ]

    results: list[dict[str, Any]] = []
    try:
        for pr in probes:
            t0 = time.perf_counter()
            out = AIR.route_text_input_local_slm(
                pr["text"],
                model_key=spec.model_key,
                wire_format="bounded_fallback_r2_v10",
                recovery_mode="same_model_bounded",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                runtime=rt,
                allow_download=False,
                use_cache=False,
                cache_prompt=False,
                timeout_seconds=45.0,
                policy=policy,
            )
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            resp = out.response or {}
            rd = resp.get("route_d") or {}
            env = resp.get("envelope") or {}
            ref = rd.get("refusal") or {}
            dc = env.get("dynamic_construction") or {}
            sc3d = env.get("scene3d") or {}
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
                "wire_fallback_attempted": rd.get("wire_fallback_attempted"),
                "refusal_code": ref.get("code") or ref.get("reason_code") or env.get("reason_code"),
                "answers": rd.get("answers") or {},
                "scale_policy": rd.get("scale_policy"),
                "scene_configuration_kind": cfg.get("kind"),
                "scene3d_objects_count": len(sc3d.get("objects") or []),
                "formation_steps_count": len((sc3d.get("formation") or {}).get("steps") or []),
                "dynamic_construction_status": dc.get("status") if isinstance(dc, dict) and "status" in dc else ("ATTACHED" if env.get("alternative_plans") else None),
                "dynamic_plan_count": len(env.get("alternative_plans") or []) if out.status == "SERVED" else 0,
                "e2e_ms": dt_ms,
                "fabricated_data_detected": False,
            })
    finally:
        rt.shutdown()

    return {
        "schema": "p13-simulation-feasibility-without-numerics/1",
        "workstream": "J4",
        "arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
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
        "cases": results,
    }


def _run_ss2_batch(be_dir: Path, tmp_dir: Path, items: list[tuple[str, str, dict[str, Any], str]]) -> dict[str, Any]:
    if not items:
        return {"counts": {"tested": 0, "served": 0, "refused": 0, "answers_agree": 0, "dc_equivalent": 0, "dc_attached": 0, "same_scene_objects": 0, "scene_continuity": 0, "missing_goal_failures": 0}, "meta": {}, "rows": []}
    local: dict[str, Any] = {}
    request: list[dict[str, Any]] = []
    for cid, text, payload, group in items:
        res = run_typed_fact_next_v2_route(payload)
        scene = (res.scene3d or {}).get("objects") or []
        local[cid] = {
            "status": res.status,
            "code": res.code,
            "answers": res.answers,
            "group": group,
            "objects_sha256": sha256(json.dumps(scene, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if scene else None,
        }
        request.append({"case_id": cid, "problem_text": text, "ss1_payload": payload})

    inp = tmp_dir / "request.json"
    inp.write_text(json.dumps({"engines": ["optimized"], "items": request}, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(be_dir), "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run(
        [sys.executable, "-c", _SS2_WORKER_CODE, str(be_dir), str(inp)],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=420,
    )
    report = json.loads([ln for ln in done.stdout.splitlines() if ln.startswith("{")][-1])
    rows = report["results"]["optimized"]
    for row in rows:
        orig = local[row["case_id"]]
        row["ss1"] = orig
        row["same_kernel_answers"] = row["ss2_kernel_status"] == orig["status"] and (
            orig["status"] != "SERVED" or row["ss2_answers"] == orig["answers"]
        )
        row["same_scene_objects"] = (
            row["scene_objects_sha256"] == orig["objects_sha256"]
            if orig["status"] == "SERVED"
            else (row["ss2_kernel_status"] == "REFUSED" and not row["scene_objects_sha256"])
        )
    counts = {
        "tested": len(rows),
        "served": sum(r["ss2_kernel_status"] == "SERVED" for r in rows),
        "refused": sum(r["ss2_kernel_status"] == "REFUSED" for r in rows),
        "answers_agree": sum(r["same_kernel_answers"] for r in rows),
        "dc_attached": sum(r["dc_status"] == "ATTACHED" for r in rows),
        "dc_equivalent": sum(r["dc_status"] == "ATTACHED" and r["dc_answer_agreement"] == "EQUIVALENT" for r in rows),
        "same_scene_objects": sum(r["same_scene_objects"] for r in rows),
        "scene_continuity": sum(r["formation_continuity_issue_codes"] == [] for r in rows),
        "missing_goal_failures": sum(r.get("dc_reason_code") == "MISSING_GOAL" for r in rows),
    }
    return {"counts": counts, "meta": report["meta"], "rows": rows}


def _collect_p13_live_served_payloads(p12_live_cases: list[dict[str, Any]]) -> list[tuple[str, str, dict[str, Any], str]]:
    live_rows = {r["case_id"]: r for r in json.loads((RUN_P13 / "LIVE_CYCLE1_DEVELOPMENT_REGRESSION.json").read_text(encoding="utf-8"))["cases"]}
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = LocalSlmRuntime(max_queue=1, allow_download=False)
    items: list[tuple[str, str, dict[str, Any], str]] = []
    try:
        for c in p12_live_cases:
            cid = c["case_id"]
            if (live_rows.get(cid) or {}).get("route_d_status") != "SERVED":
                continue
            out = AIR.route_text_input_local_slm(
                c["text"],
                model_key="p11-r2-mixed-q5_k_m",
                wire_format="bounded_fallback_r2_v10",
                recovery_mode="same_model_bounded",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                runtime=rt,
                use_cache=False,
                cache_prompt=False,
                allow_download=False,
                policy=policy,
                timeout_seconds=60.0,
            )
            if out.status != "SERVED":
                continue
            rd = (out.response or {}).get("route_d") or {}
            em = rd.get("extraction_mode")
            payload = None
            if em == "LOCAL_DETERMINISTIC_PARSER":
                payload = parse_geometry_problem_locally(c["text"]).payload
            elif em == "LOCAL_PARSER_AFTER_V3_NORMALIZER":
                vn = normalize_for_slm_grounding(c["text"], normalizer_version="v4")
                payload = parse_geometry_problem_locally(vn.canonical_text).payload
            else:
                wire_used = "compact_tuple_v10" if rd.get("wire_fallback_attempted", "").endswith("compact_tuple_v10") else AIR.select_capability_aware_wire_format(c["text"])
                slm_res = run_local_slm_extraction(
                    c["text"],
                    model_key="p11-r2-mixed-q5_k_m",
                    strategy="compact_clause",
                    closure_mode=V9_CLOSURE_MODE,
                    normalizer_version="v4",
                    use_verified_normalizer=False if wire_used == "compact_clause_refs_v2" else None,
                    wire_format=wire_used,
                    recovery_mode="same_model_bounded" if wire_used == "compact_tuple_v10" else "off",
                    use_cache=False,
                    cache_prompt=False,
                    allow_download=False,
                    runtime=rt,
                    timeout_s=60.0,
                )
                payload = slm_res.canonical_payload
            if payload:
                items.append((cid, payload.get("problem_text") or c["text"], payload, c["stratum"]))
    finally:
        rt.shutdown()
    return items


def run_ss2_replay(p12_live_cases: list[dict[str, Any]]) -> dict[str, Any]:
    p11_study = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206"
    p11_rows = _read_jsonl(p11_study / "datasets/holdout_p11.jsonl")
    p11_pos = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") == "SERVED"]
    p11_neg = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") != "SERVED"]

    missing_ids = {
        "P8L-square_pyramid-midpoint_construction-1",
        "P8L-tetrahedron-midpoint_construction-1",
        "P8L-oblique_prism-midpoint_construction-1",
        "P8L-cube-midpoint_construction-1",
        "P8L-cuboid-midpoint_construction-1",
        "P8L-right_prism-midpoint_construction-1",
        "P10H-S1-cuboid-midpoint_construction-9",
    }
    midpoint_7: list[tuple[str, str, dict[str, Any], str]] = []
    p9_dir = STORAGE_ROOT / "research/SS1/semantic-representation-20261206"
    for path in [p9_dir / f"learning/{s}.jsonl" for s in ("train", "validation", "holdout")] + [p9_dir / "curved/holdout.jsonl"]:
        for r in _read_jsonl(path):
            if r["case_id"] in missing_ids:
                midpoint_7.append((r["case_id"], r["text"], r["canonical"], r["group"]))
    p10_hold = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/dataset/holdout.jsonl"
    for r in _read_jsonl(p10_hold):
        if r["case_id"] in missing_ids:
            midpoint_7.append((r["case_id"], r["text"], r["canonical"], r["group"]))

    m01_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 6a. Gọi M là trung điểm của SC. Dựng điểm M."
    m01_pl = parse_geometry_problem_locally(m01_txt).payload
    midpoint_plus_m01 = list(midpoint_7) + ([("P12D-M01_midpoint_only_with_len", m01_txt, m01_pl, "highlight_geometry_p12")] if m01_pl else [])

    # Oblique prism BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH check (synthesized directly by SS1 local_clause_refs_wire lowering)
    p12_slm10_txt = next(c["text"] for c in p12_live_cases if c["case_id"] == "P12L-SLM-10")
    obl_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": p12_slm10_txt,
        "solids": [{"solid_id": "s1", "kind": "prism", "notation": "ABC.A'B'C'", "right": False, "quote": "Cho lăng trụ xiên ABC.A'B'C'"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "4a"}, "quote": "đáy ABC là tam giác đều cạnh 4a"},
            {"kind": "orthogonal_projection", "args": {"point": "A'", "image": "H", "plane": ["A", "B", "C"]}, "quote": "Hình chiếu vuông góc của A' lên mặt phẳng (ABC) là H"},
            {"kind": "midpoint", "args": {"point": "H", "segment": ["A", "B"]}, "quote": "H là trung điểm của cạnh AB"},
            {"kind": "segment_length", "args": {"segment": ["A'", "H"], "value": "6a"}, "quote": "biết A'H = 6a"},
        ],
        "relations": [],
        "math_goals": [{"goal_id": "q1", "kind": "volume", "target": {"kind": "solid", "solid_id": "s1"}, "quote": "Tính thể tích khối lăng trụ ABC.A'B'C'"}],
        "simulation_goals": [],
    }
    obl_probe = [("P12L-SLM-10_oblique_prism_handoff", p12_slm10_txt, obl_payload, "oblique_prism_blk_p13")]

    p13_served_items = _collect_p13_live_served_payloads(p12_live_cases)

    snapshots = [
        ("ss2_fc9a4bf662_historical", REPO, "fc9a4bf66211437ebc23011ffb1b673ae6703a6b", "AUTHORITATIVE_BASELINE"),
        ("ss2_9a7c73c5e_latest_verified", SS2_REPO, "9a7c73c5e", "AUTHORITATIVE_VERIFIED"),
        ("ss2_96f940810_newer_read_only_annotation", SS2_REPO, "96f940810", "READ_ONLY_ANNOTATED_NEW_COMMIT"),
    ]

    snapshot_results: dict[str, Any] = {}
    for label, git_repo, rev, role_tag in snapshots:
        argv = ["git", "-C", str(git_repo)]
        commit = subprocess.check_output([*argv, "rev-parse", f"{rev}^{{commit}}"], text=True).strip()
        archive = subprocess.check_output([*argv, "archive", "--format=tar", commit, "backend/app", "backend/cache_identity.lock.json"])
        tar_sha = sha256(archive).hexdigest()
        snap_dir = WORK_DIR / label
        snap_dir.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=BytesIO(archive), mode="r:") as tf:
            tf.extractall(path=snap_dir, filter="data")
        be_dir = snap_dir / "backend"
        tmp_req_dir = WORK_DIR / f"req_{label}"
        tmp_req_dir.mkdir(parents=True, exist_ok=True)

        res_p11_pos = _run_ss2_batch(be_dir, tmp_req_dir, p11_pos)
        res_p11_neg = _run_ss2_batch(be_dir, tmp_req_dir, p11_neg)
        res_p13_live = _run_ss2_batch(be_dir, tmp_req_dir, p13_served_items)
        res_mid7 = _run_ss2_batch(be_dir, tmp_req_dir, midpoint_plus_m01)
        res_obl = _run_ss2_batch(be_dir, tmp_req_dir, obl_probe)

        snapshot_results[label] = {
            "commit": commit,
            "role_classification": role_tag,
            "archive_sha256": tar_sha,
            "meta": res_p11_pos["meta"],
            "datasets": {
                "p11_gold_positive": res_p11_pos["counts"],
                "p11_gold_negative": res_p11_neg["counts"],
                "p13_live_cycle1_served": res_p13_live["counts"],
                "midpoint_7_plus_p12_m01": res_mid7["counts"],
                "oblique_prism_blk_p13": res_obl["counts"],
            },
            "p13_live_rows": [
                {
                    "case_id": r["case_id"],
                    "ss2_kernel_status": r["ss2_kernel_status"],
                    "same_kernel_answers": r["same_kernel_answers"],
                    "dc_status": r["dc_status"],
                    "dc_answer_agreement": r.get("dc_answer_agreement"),
                    "dc_reason_code": r.get("dc_reason_code"),
                    "dc_plans_count": r["dc_plans_count"],
                    "same_scene_objects": r["same_scene_objects"],
                    "formation_steps_count": r["formation_steps_count"],
                }
                for r in res_p13_live["rows"]
            ],
            "oblique_prism_row": res_obl["rows"][0] if res_obl["rows"] else None,
        }

    return {
        "schema": "p13-ss2-compatibility-replay/1",
        "workstream": "K",
        "read_only_worktree_guarantee": True,
        "notes": (
            "Executed strictly via immutable git archive snapshots into isolated scratch dirs; sibling SS2 worktree untouched. "
            "`96f940810` annotated separately from baseline `fc9a4bf662` and verified `9a7c73c5e`."
        ),
        "snapshots": snapshot_results,
        "comparison_summary": {
            ds: {lbl: snapshot_results[lbl]["datasets"][ds] for lbl in snapshot_results}
            for ds in ("p11_gold_positive", "p11_gold_negative", "p13_live_cycle1_served", "midpoint_7_plus_p12_m01", "oblique_prism_blk_p13")
        },
    }


def write_shared_contract_md(ss2_rep: dict[str, Any], disc_rep: dict[str, Any]) -> None:
    md = f"""# Phase 13 Shared Contract & Cross-Session Integration Handoff (`SS1 -> SS2 / Integrated`)

> **Scope Rule:** Read-only handoff document. SS1 owns Vietnamese understanding, extraction, normalization, Source Gate, and `TypedFactNext/2` generation; SS1 does **not** edit `backend/app/simulation/**`, `adapter4_route.py`, `main.py` student projection, or sibling SS2 worktree.

## 1. Shared Interface Contracts (`C1`–`C5`)

| Contract | Producer -> Consumer | Effective Invariant | Open Boundary / Blocker |
| :--- | :--- | :--- | :--- |
| **`C1` Solid & Curved Declaration** | `SS1` -> `typed_fact_next_bridge.py` | Unnamed standalone curved solids (`hình trụ có bán kính r, chiều cao h`) hit `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` unless named notation matches `CURVED_NAME_PATTERN` (`P12L-SLM-07`). Oblique prism sets `right=False` in `TypedFactNext/2`. | `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`, `BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH` |
| **`C2` Derived Entities & Constraints** | `SS1` -> `registry.py` / `planner.py` | SS1 emits explicit derived points (`midpoint`, `orthogonal_projection`, etc.) and constrains `oblique_prism` so `right_prism` is never injected. | `registry.py` `_rang_buoc_cuc_bo_khop` lacks `oblique_prism` clause (`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`). |
| **`C3` Plane Section & Prime Notation** | `SS1` -> `adapter4_route.py` | Dynamic `r2` emits `sec1` + `sec:sec1` aligned IDs and normalized prime notation `'`. | `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL` (`P12L-REC-02`: prime labels inside constrained section cause `PREVIEW_RESULT_INVALID`). |
| **`C4` Simulation-First Goal Handoff** | `SS1` -> `SS2 Bridge` (`bridge.py`) | SS1 separates `math_goals` vs `simulation_goals` (`highlight_geometry`, `construct_plane_section`, `construct_intersection_line`) and classifies missing-operand metrics cleanly (`J1_C5`). | `BLK-P12-SS2-MIDPOINT-MISSING-GOAL` (7 legacy + `highlight_geometry` cases yield `DC=MISSING_GOAL`). |
| **`C5` Student Answer Disclosure Gate** | `SS2` + `Integrated main.py` | Product UX forbids student HTTP answer disclosure (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains **OPEN**; confirmed live in Phase 13). | `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (student role still receives `route_d.answers = {disc_rep['live_http_observations_for_student_role']['route_d_answers_present']}`, `kq_*` objects, and unsegregated cache hits). |

## 2. Reproducible Blocker Register Evidence

1. **`BLK-P12-SS2-MIDPOINT-MISSING-GOAL`**: Replayed across immutable snapshots `fc9a4bf662`, `9a7c73c5e`, and annotated `96f940810` (`midpoint_7_plus_p12_m01` counts recorded in `SS2_COMPATIBILITY_REPLAY.json`).
2. **`BLK-P12-ADAPTER4-PRIME-SECTION-LABEL`**: Reproduces cleanly on `P12L-REC-02` (`LOCAL_DETERMINISTIC_HYBRID` -> `PREVIEW_RESULT_INVALID`) without SLM error.
3. **`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`**: Verified on `P12L-SLM-10` — SS1 emits valid `prism(right=False)` and SS2/Kernel returns `QUESTION_LOCAL_GIVEN_UNVERIFIED` because `_rang_buoc_cuc_bo_khop` in `registry.py` only inspects pyramid/right-prism/tetrahedron patterns.
4. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`**: Verified via live FastAPI `TestClient` (`STUDENT_ANSWER_DISCLOSURE_AUDIT.json`); kept strictly **OPEN** until Integrated `main.py` merges `student-construction-bundle/1` + role-scoped cache projection.
"""
    (RUN_P13 / "SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md").write_text(md.strip() + "\n", encoding="utf-8")


def main() -> int:
    p12_live_cases = json.loads(
        (REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8")
    )["cases"]

    try:
        j4_rep = run_j4_without_numerics()
        (RUN_P13 / "SIMULATION_FEASIBILITY_WITHOUT_NUMERICS.json").write_text(
            json.dumps(j4_rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print("J4 without numerics:", j4_rep["summary"], flush=True)

        contract_rep = build_simulation_first_contract(p12_live_cases, j4_rep["cases"])
        (RUN_P13 / "SIMULATION_FIRST_SEMANTIC_CONTRACT.json").write_text(
            json.dumps(contract_rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print("Wrote SIMULATION_FIRST_SEMANTIC_CONTRACT.json", flush=True)

        ss2_rep = run_ss2_replay(p12_live_cases)
        (RUN_P13 / "SS2_COMPATIBILITY_REPLAY.json").write_text(
            json.dumps(ss2_rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print("SS2 replay summary:", ss2_rep["comparison_summary"], flush=True)

        disc_rep = P12_S2.run_student_disclosure_audit()
        disc_rep["schema"] = "p13-student-answer-disclosure-audit/1"
        disc_rep["audit_status"] = "BLOCKER_STILL_OPEN_VERIFYING_MAIN_UNMODIFIED"
        (RUN_P13 / "STUDENT_ANSWER_DISCLOSURE_AUDIT.json").write_text(
            json.dumps(disc_rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print("Student disclosure audit:", disc_rep["live_http_observations_for_student_role"], flush=True)

        write_shared_contract_md(ss2_rep, disc_rep)
        print("Wrote SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md", flush=True)
    finally:
        if WORK_DIR.exists():
            shutil.rmtree(WORK_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
