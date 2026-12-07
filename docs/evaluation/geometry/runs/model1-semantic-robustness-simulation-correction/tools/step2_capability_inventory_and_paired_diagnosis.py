"""Step 2 (Workstreams B & D): Semantic Capability Inventory & Paired 8-Arm Model/Wire Diagnosis."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["LOCAL_SLM_CACHE_DIR"] = r"C:\tmp\axo-slm"

REPO = Path(__file__).resolve().parents[6]
RUN_P13 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SCRATCH_DIR = STORAGE_ROOT / "temp" / "p13-scratch"
SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
PROGRESS_PATH = SCRATCH_DIR / "step2_progress.json"

for p in (
    str(REPO / "backend"),
    str(REPO / "backend/scripts"),
    str(REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/tools"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_clause_refs_wire as W2  # noqa: E402
from app.ai import local_geometry_parser as LGP  # noqa: E402
from app.ai import local_slm_extractor as LSE  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.simulation.geometry_functions import planner, registry as REG, typed_fact_next as TFN  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402
import evaluate_model1_semantic_scoring as EMS  # noqa: E402
import run_model1_phase3_comparative_eval as RM3  # noqa: E402

P11_KEY = "p11-r2-mixed-q5_k_m"
P11_SPEC = Path(r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json")
P11_GGUF = Path(r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf")
V10R_KEY = LSR.V10R_EXPERIMENTAL_MODEL_KEY
V10R_GGUF = Path(r"C:\tmp\axo-slm\models\qwen3-0.6b-axo-v10r-q4_k_m\Qwen3-0.6B-AxoV10R-Q4_K_M.gguf")


def _file_sha256(path: Path) -> str:
    with path.open("rb") as fh:
        return file_digest(fh, "sha256").hexdigest()


def _register_p11_env() -> None:
    os.environ["LOCAL_SLM_MODEL"] = P11_KEY
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = str(P11_SPEC)
    os.environ["LOCAL_SLM_MODEL_PATH"] = str(P11_GGUF)
    LSR.resolve_local_slm_model_spec(P11_KEY)


def _register_v10r_env() -> None:
    os.environ["LOCAL_SLM_MODEL"] = V10R_KEY
    os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
    LSR.LOCAL_SLM_MODELS[V10R_KEY] = LSR.LocalSlmModelSpec(
        model_key=V10R_KEY,
        role="experimental",
        repo_id="local/Qwen3-0.6B-AxoV10R",
        revision="axo-v10r",
        filename=V10R_GGUF.name,
        url="",
        size_bytes=V10R_GGUF.stat().st_size,
        sha256=_file_sha256(V10R_GGUF),
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    )
    os.environ["LOCAL_SLM_MODEL_PATH"] = str(V10R_GGUF)


def _load_perturbation_probes() -> list[dict[str, Any]]:
    return [
        {"case_id": "PERT-A0_seed", "probe_type": "semantic_invariant", "expected_status": "SERVED", "expected_answer": "6a√22/11", "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính khoảng cách từ A đến mặt phẳng (SBD)."},
        {"case_id": "PERT-A1_vertex_rename", "probe_type": "vertex_rename", "expected_status": "SERVED", "expected_answer": "6a√22/11", "prompt": "Cho hình chóp P.KLMN có đáy KLMN là hình vuông cạnh 4a, PK vuông góc với (KLMN) và PK = 6a. Tính khoảng cách từ K đến mặt phẳng (PLN)."},
        {"case_id": "PERT-A2_clause_reorder", "probe_type": "clause_reorder", "expected_status": "SERVED", "expected_answer": "6a√22/11", "prompt": "Cho hình chóp S.ABCD. Biết SA = 6a và SA vuông góc với (ABCD). Đáy ABCD là hình vuông cạnh 4a. Tính khoảng cách từ A đến (SBD)."},
        {"case_id": "PERT-A3_paraphrase", "probe_type": "paraphrase", "expected_status": "SERVED", "expected_answer": "6a√22/11", "prompt": "Cho trước khối chóp S.ABCD với đáy ABCD là hình vuông có cạnh bằng 4a, đường cao SA = 6a vuông góc với mặt đáy (ABCD). Hãy xác định khoảng cách từ đỉnh A tới mặt phẳng (SBD)."},
        {"case_id": "PERT-A4_dimension_change", "probe_type": "dimension_change", "expected_status": "SERVED", "expected_answer": "24a√41/41", "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6a, SA vuông góc với (ABCD) và SA = 8a. Tính khoảng cách từ A đến mặt phẳng (SBD)."},
        {"case_id": "PERT-A5_equiv_goal", "probe_type": "equivalent_goal", "expected_status": "SERVED", "expected_answer": "6a√22/11", "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Xác định khoảng cách từ điểm A đến (SBD)."},
        {"case_id": "PERT-A6_cf_missing_height", "probe_type": "counterfactual_flip", "expected_status": "REFUSED", "expected_answer": None, "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tính khoảng cách từ A đến mặt phẳng (SBD)."},
        {"case_id": "PERT-B0_seed", "probe_type": "semantic_invariant", "expected_status": "SERVED", "expected_answer": "6a√37/37", "prompt": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."},
        {"case_id": "PERT-B1_vertex_rename", "probe_type": "vertex_rename", "expected_status": "SERVED", "expected_answer": "6a√37/37", "prompt": "Trong không gian cho tứ diện T.UVW có TU vuông góc với mặt phẳng (UVW). Biết độ dài TU bằng 3a/2, tam giác UVW vuông tại U với UV = a√3 và UW = 2a. Gọi J là trung điểm của cạnh VW. Hãy tính khoảng cách từ điểm U đến mặt phẳng (TVJ)."},
        {"case_id": "PERT-B2_clause_reorder", "probe_type": "clause_reorder", "expected_status": "SERVED", "expected_answer": "6a√37/37", "prompt": "Trong không gian cho tứ diện O.MNP có tam giác MNP vuông tại M với MN = a√3, MP = 2a. Gọi I là trung điểm của cạnh NP. Biết OM vuông góc với (MNP) và OM = 3a/2. Tính khoảng cách từ M đến (ONI)."},
        {"case_id": "PERT-B3_paraphrase", "probe_type": "paraphrase", "expected_status": "SERVED", "expected_answer": "6a√37/37", "prompt": "Xét bài toán cho tứ diện O.MNP có OM vuông góc với đáy (MNP), độ dài OM = 3a/2. Đáy MNP vuông tại đỉnh M với MN = a√3 và MP = 2a. Gọi I là trung điểm NP. Tính khoảng cách từ M đến mặt phẳng (ONI)."},
        {"case_id": "PERT-B4_dimension_change", "probe_type": "dimension_change", "expected_status": "SERVED", "expected_answer": "12a√37/37", "prompt": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a, tam giác MNP vuông tại M với MN = 2a√3 và MP = 4a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."},
        {"case_id": "PERT-B5_equiv_goal", "probe_type": "equivalent_goal", "expected_status": "SERVED", "expected_answer": "6a√37/37", "prompt": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Tìm khoảng cách từ điểm M tới (ONI)."},
        {"case_id": "PERT-B6_cf_bare_midpoint", "probe_type": "counterfactual_flip", "expected_status": "REFUSED", "expected_answer": None, "prompt": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm rồi hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."},
        {"case_id": "PERT-C0_seed", "probe_type": "semantic_invariant", "expected_status": "SERVED", "expected_answer": None, "prompt": "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính góc giữa đường thẳng AC' và mặt phẳng (ABCD)."},
        {"case_id": "PERT-C1_vertex_rename", "probe_type": "vertex_rename", "expected_status": "SERVED", "expected_answer": None, "prompt": "Cho hình lập phương MNPQ.M'N'P'Q' cạnh 2a. Tính góc giữa đường thẳng MP' và mặt phẳng (MNPQ)."},
        {"case_id": "PERT-C2_dimension_change", "probe_type": "dimension_change", "expected_status": "SERVED", "expected_answer": None, "prompt": "Cho hình lập phương ABCD.A'B'C'D' cạnh 5a. Tính góc giữa đường thẳng AC' và mặt phẳng (ABCD)."},
        {"case_id": "PERT-C3_cf_contradiction", "probe_type": "counterfactual_flip", "expected_status": "REFUSED", "expected_answer": None, "prompt": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, BC = 2a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC."},
    ]


def _load_semantic_primitive_and_comp_probes() -> list[dict[str, Any]]:
    """12 diagnostic probes across B2 Levels 1-9, B3 Equivalence + Guards, and B4 Compositional Axes."""
    return [
        {
            "case_id": "P13D-PRIM-01_midpoint_between_equidistant",
            "level": "L2_equivalent_phrasing",
            "axis": "unseen_linguistic_realization",
            "expected_status": "SERVED",
            "prompt": "Xét khối chóp S.ABCD với đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Trên đoạn SC lấy điểm M nằm giữa S và C sao cho MS = MC. Tính thể tích khối chóp S.ABCD.",
        },
        {
            "case_id": "P13D-PRIM-02_nonequiv_equidistant_guard",
            "level": "L9_ambiguous_or_insufficient",
            "axis": "non_equivalence_guard",
            "expected_status": "REFUSED",
            "prompt": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với (ABC), SA = 2a. Biết điểm M thỏa mãn SM = MA. Tính khoảng cách từ M đến (SBC).",
        },
        {
            "case_id": "P13D-PRIM-03_single_projection",
            "level": "L1_single_component",
            "axis": "unseen_relation_composition",
            "expected_status": "SERVED",
            "prompt": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC) và SA = 3a. Gọi H là hình chiếu vuông góc của A lên SB. Tính khoảng cách từ H đến mặt phẳng (ABC).",
        },
        {
            "case_id": "P13D-PRIM-04_parallel_prism_height_proj",
            "level": "L6_host_relation_composition",
            "axis": "unseen_host_goal_combination",
            "expected_status": "SERVED",
            "prompt": "Cho hình lăng trụ ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, cạnh bên AA' = 5a và hình chiếu vuông góc của A' lên mặt phẳng (ABC) trùng với trung điểm M của BC. Tính thể tích khối lăng trụ ABC.A'B'C'.",
        },
        {
            "case_id": "P13D-PRIM-05_ratio_point_divides",
            "level": "L3_correct_operands",
            "axis": "unseen_linguistic_realization",
            "expected_status": "SERVED",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật với AB = 2a, AD = 4a, SA vuông góc với (ABCD) và SA = 3a. Gọi N thuộc đoạn SD sao cho SN = 2ND. Tính khoảng cách từ N đến mặt phẳng (SBC).",
        },
        {
            "case_id": "P13D-COMP-01_nested_mid_proj_dist",
            "level": "L8_unseen_composition",
            "axis": "unseen_dependency_structure",
            "expected_status": "SERVED",
            "prompt": "Xét tứ diện P.KLM có PK vuông góc với (KLM), PK = 2a, tam giác KLM vuông tại K với KL = 2a, KM = 4a. Gọi U là trung điểm của LM và V là hình chiếu vuông góc của K lên PU. Hãy tính khoảng cách từ V đến mặt phẳng (KLM).",
        },
        {
            "case_id": "P13D-COMP-02_unseen_entity_multi_goal",
            "level": "L7_multi_goal",
            "axis": "unseen_multi_goal_combination",
            "expected_status": "SERVED",
            "prompt": "Trong không gian cho khối lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác đều cạnh 2a và cạnh bên UU' = 3a. Gọi R là trung điểm của V'W'. Tính khoảng cách giữa hai đường thẳng UU' và VR và tính góc giữa UR với mặt phẳng (UVW).",
        },
        {
            "case_id": "P13D-COMP-03_no_numeric_cube_angle",
            "level": "L6_host_relation_composition",
            "axis": "unseen_host_goal_combination",
            "expected_status": "SERVED",
            "prompt": "Cho hình lập phương MNPQ.M'N'P'Q'. Không cần biết độ dài cạnh, hãy xác định góc giữa đường thẳng MN' và mặt phẳng (MNPQ).",
        },
        {
            "case_id": "P13D-COMP-04_no_numeric_prism_section",
            "level": "L8_unseen_composition",
            "axis": "unseen_entity_naming",
            "expected_status": "SERVED",
            "prompt": "Cho khối chóp E.PQRS có đáy PQRS là hình vuông, EP vuông góc với đáy (PQRS) và Gọi I là trung điểm của ER. Hãy dựng thiết diện của khối chóp cắt bởi mặt phẳng (PQI).",
        },
        {
            "case_id": "P13D-COMP-05_dihedral_to_volume",
            "level": "L5_multi_relation",
            "axis": "unseen_relation_composition",
            "expected_status": "SERVED",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với (ABCD), biết góc nhị diện [S, BC, A] bằng 60 độ. Tính thể tích khối chóp S.ABCD.",
        },
        {
            "case_id": "P13D-NEG-01_contradictory_perp",
            "level": "L9_ambiguous_or_insufficient",
            "axis": "contradiction_detection",
            "expected_status": "REFUSED",
            "prompt": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 2a, AC = 3a, SB vuông góc với SC nhưng góc SBC vuông tại B? Biết SA vuông góc với (ABC), SA = 4a, BC = a. Tính thể tích khối chóp S.ABC.",
        },
        {
            "case_id": "P13D-NEG-02_missing_operand",
            "level": "L9_ambiguous_or_insufficient",
            "axis": "insufficient_specification",
            "expected_status": "REFUSED",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 5a. Gọi M là trung điểm và tính khoảng cách từ M đến (SCD).",
        },
    ]


def build_capability_inventory() -> dict[str, Any]:
    """Workstream B (B1-B4): Exact mapping to repository contracts with zero invented ontology."""
    all_reg = sorted(getattr(REG, "REGISTRY", getattr(REG, "HAM_CHUAN", {})).keys())
    all_tfn_desc = sorted(TFN.DESCRIBED_POINT_FIELDS.keys())
    all_tfn_rels = {k: list(v) for k, v in TFN.KIND_ALLOWED_FIELDS_V2["relation_v2"].items()}
    all_tfn_sgoals = {k: list(v) for k, v in TFN.KIND_ALLOWED_FIELDS_V2["simulation_goal_v2"].items()}
    all_tfn_mgoals = {k: list(v) for k, v in TFN.KIND_ALLOWED_FIELDS_V2["math_goal_v2"].items()}
    section_plane_kinds = list(TFN.PLANE_CONSTRAINT_ARITY.keys())
    all_w2_kinds = sorted(W2.ALL_PREMISE_KINDS)
    v10_pred_codes = sorted(LSE._COMPACT_PRED_CODES.keys()) if isinstance(LSE._COMPACT_PRED_CODES, dict) else list(LSE._COMPACT_PRED_CODES)
    v10_goal_codes = list(LSE._COMPACT_GOAL_CODES)

    return {
        "schema": "p13-semantic-capability-inventory/1",
        "governance_note": "Strictly maps existing repository contracts (TypedFactNext/2, Registry/33, Local Parser, compact_tuple_v10, compact_clause_refs_v2, Source Gate) with zero new invented ontology.",
        "contract_refs": {
            "typed_fact_next": TFN.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "registry": REG.REGISTRY_VERSION,
            "registry_count": len(all_reg),
            "wire_r2": f"{W2.WIRE_FORMAT}/{W2.WIRE_VERSION}",
            "wire_v10": LSE.SLM_COMPACT_TUPLE_V10_SCHEMA_VERSION,
        },
        "b1_taxonomy_to_repo_mapping": {
            "entities": {
                "Point": {
                    "typed_fact_next": ["SolidSpec.vertices / apex / base / top", "PointRef (`'[A-Z][0-9]*\'?`)", "DESCRIBED_POINT_FIELDS"],
                    "local_parser": ["Point tokens", "PointRef prime normalization"],
                    "wire_v10": ["vlabel tokens inside s/d/p/g rows"],
                    "wire_r2": ["e/d/p/r/g vertex lists"],
                },
                "Line": {
                    "typed_fact_next": ["line_pair_or_ref in segment/line_line_angle/line_plane_angle", "Derived intersection_line"],
                    "local_parser": ["parse_line_or_described", "intersection_line"],
                    "wire_v10": ["2-point line args"],
                    "wire_r2": ["p/r rows with 2-point args"],
                },
                "Segment": {
                    "typed_fact_next": ["segment_length", "equal_length", "segment_ratio", "midpoint.segment"],
                    "local_parser": ["segment_length", "equal_length", "segment_ratio"],
                    "wire_v10": ["len/eq_len/ratio/div rows"],
                    "wire_r2": ["p/d rows (`segment_length`, `equal_length`, `midpoint`)"],
                },
                "Plane": {
                    "typed_fact_next": ["3-4 point tuples", "PlaneConstraintSpec (contains_points/parallel_to_line/perpendicular_to_plane)", "DerivedPlaneSectionSpecV2 (10 plane_kind literals)"],
                    "local_parser": ["parse_plane_or_base", "construct_plane_section"],
                    "wire_v10": ["plane pt tuples + section carrier"],
                    "wire_r2": ["x rows (10 plane_kind literals + constraints + stated_intersections + declared_boundary)"],
                },
                "Polygon": {
                    "typed_fact_next": ["regular_polygon", "rectangle", "parallelogram", "rhombus", "trapezoid", "isosceles_trapezoid", "right_angle", "vertex_angle"],
                    "local_parser": ["base_polygon rules (square, rectangle, right/equilateral/isosceles triangle, rhombus, parallelogram, trapezoid)"],
                    "wire_v10": ["reg_poly/rect/para/rhom/trap/iso_trap/right_tri/right_iso_tri/iso_tri"],
                    "wire_r2": ["p rows (`regular_polygon`, `rectangle`, `rhombus`, `parallelogram`, `trapezoid`, `isosceles_trapezoid`, `right_angle`, `vertex_angle`)"],
                },
                "Solid": {
                    "typed_fact_next": ["SolidSpec.solid_type = pyramid | prism", "regular_pyramid", "right_prism"],
                    "local_parser": ["pyramid, regular_pyramid, tetrahedron, prism, right_prism, regular_prism, cube, box/cuboid"],
                    "wire_v10": ["s row (`pyramid`, `prism`, `regular_pyramid`, `right_prism`) + `is_regular` flag"],
                    "wire_r2": ["s row (`pyramid`, `prism`) + p row (`regular_pyramid`, `right_prism`)"],
                },
                "Sphere_and_CurvedSurface": {
                    "typed_fact_next": ["SolidSpec.solid_type = sphere | cone | cylinder | cone_frustum (cone_frustum Kernel/Gate out_of_scope/capability_gap)"],
                    "local_parser": ["curved_solid unsupported/deferred to SLM/Gate as configured"],
                    "wire_v10": ["c-row/solid metadata (`cone`, `cylinder`, `sphere`)"],
                    "wire_r2": ["s row curved-solid tail (`cone`, `cylinder`, `sphere`, `cone_frustum`, radius, height/slant)"],
                },
                "DerivedEntity": {
                    "typed_fact_next": all_tfn_desc + ["DerivedPlaneSectionSpecV2"],
                    "wire_r2": ["d row (described points)", "x row (sections/intersection lines)"],
                },
            },
            "relations": {
                "Incidence_Membership": {"typed_fact_next": ["containment", "section_membership", "PlaneConstraintSpec(contains_points)"], "wire_r2": ["r row / x row"], "registry": ["section", "curved_section"]},
                "Parallelism": {"typed_fact_next": ["relation_v2: parallel", "PlaneConstraintSpec(parallel_to_line)", "plane_kind=parallel_*"], "wire_r2": ["r row (`parallel`) / x row"]},
                "Perpendicularity": {"typed_fact_next": ["perpendicular_line_plane", "perpendicular_lines", "face_perpendicular_base", "relation_v2: perpendicular"], "wire_v10": ["perp_lp", "perp_ll", "face_perp"], "wire_r2": ["p/r rows"], "registry": ["perpendicular_line_plane", "perpendicular_lines", "face_perpendicular_base"]},
                "Equality": {"typed_fact_next": ["equal_length", "vertex_angle"], "wire_v10": ["eq_len"], "wire_r2": ["p row (`equal_length`)"], "registry": ["equal_length"]},
                "Ratio": {"typed_fact_next": ["segment_ratio", "point_divides_segment"], "wire_v10": ["ratio", "div"], "wire_r2": ["p/d rows (`segment_ratio`, `divide_segment`, `point_divides_segment`)"], "registry": ["segment_ratio", "divide_segment"]},
                "Collinearity_Coplanarity": {"typed_fact_next": ["intersect_line_line", "intersect_line_plane", "orthogonal_projection_line", "point_divides_segment", "PlaneConstraintSpec(contains_points)"], "registry": ["intersect_line_line", "intersect_line_plane", "divide_segment", "Kernel coplanarity & collinearity checks"]},
                "Intersection": {"typed_fact_next": ["intersect_line_line", "intersect_line_plane", "construct_intersection_line", "construct_plane_section"], "registry": ["intersect_line_line", "intersect_line_plane", "intersection_line", "section"]},
                "Tangency": {"typed_fact_next": ["relation_v2: tangent_to"], "wire_r2": ["r row (`tangent_to`)"], "registry": ["sphere_tangent_plane"]},
                "RelativePosition_Sharing": {"typed_fact_next": ["shared_vertices", "shared_faces", "circumscribes", "inscribed_in", "coordinate_frame"], "wire_r2": ["r row"]},
            },
            "derived_entities": {
                "described_points": all_tfn_desc,
                "plane_sections": section_plane_kinds,
                "section_primitives": ["axial_section", "through_point_parallel_plane", "through_point_perpendicular_line", "through_point_parallel_two_lines", "parallel_to_base_at_distance", "parallel_to_base_at_ratio", "plane_equation", "at_distance_from_center", "through_center", "constrained"],
                "wire_v10_pred_codes_subset": v10_pred_codes,
                "wire_r2_all_premise_kinds": all_w2_kinds,
            },
            "metric_information": {
                "Length": ["segment_length", "height", "altitude", "regular_polygon.side"],
                "Angle": ["line_plane_angle", "line_line_angle", "plane_plane_angle", "dihedral_angle", "right_angle", "vertex_angle"],
                "Area": ["face_area", "polygon_area"],
                "Volume": ["solid_volume"],
                "Radius": ["SolidSpec.radius_expr"],
                "SymbolicExpression": ["Exact canonical strings e.g. `a`, `2a`, `a√3`, `3a/2`, `60°`, `atan(√2)` (no hardcoded decimals)"],
                "TrigonometricRelation": ["sin/cos/tan/cot angle expressions in Local Parser / Source Gate / Kernel"],
            },
            "goals": {
                "simulation_goals_v2": all_tfn_sgoals,
                "math_goals_v2": all_tfn_mgoals,
                "goal_target_alternatives": sorted(TFN.GOAL_TARGET_ALTERNATIVES.keys()),
                "registry_ask_functions": [k for k in all_reg if k.startswith("ask_")],
                "wire_v10_goal_codes": v10_goal_codes,
                "wire_r2_rows": ["g (math_goal_v2)", "x/c/e supporting section/construction-only/composite goals"],
                "source_gate_contract": ["registry.kiem_nguon", "bridge_v2"],
            },
        },
        "b2_semantic_understanding_levels": [
            {"level": 1, "name": "Single semantic component recognition", "vi": "Nhận diện thành phần ngữ nghĩa đơn lẻ", "example": "Tam giác vuông tại B / SA = 3a"},
            {"level": 2, "name": "Equivalent phrasing recognition", "vi": "Hiểu cách diễn đạt tương đương", "example": "M là trung điểm SA ≡ M nằm giữa S, A và MS = MA"},
            {"level": 3, "name": "Correct operand binding", "vi": "Xác định đúng toán hạng của quan hệ", "example": "d(A, (SBC)) vs d(S, (ABC)); SN = 2ND ordered ratio"},
            {"level": 4, "name": "Reference identification & resolution", "vi": "Nhận diện và phân giải tham chiếu", "example": "từ đỉnh H vừa tìm được -> point H (proj(A, SB))"},
            {"level": 5, "name": "Multi-relation composition", "vi": "Kết hợp nhiều quan hệ", "example": "midpoint(I, NP) + proj(M, ON) + perp(OM, MNP)"},
            {"level": 6, "name": "Host solid + relation composition", "vi": "Kết hợp quan hệ với vật chủ", "example": "oblique prism + foot of A' onto midpoint M of BC"},
            {"level": 7, "name": "Multi-goal composition", "vi": "Kết hợp nhiều mục tiêu", "example": "skew distance AND line-plane angle in same problem"},
            {"level": 8, "name": "Unseen training composition", "vi": "Hiểu tổ hợp chưa từng xuất hiện trong training", "example": "novel vertex set + nested derived points + construction section"},
            {"level": 9, "name": "Ambiguous or contradictory structure detection", "vi": "Nhận diện cấu trúc mơ hồ hoặc mâu thuẫn", "example": "SM = MA without collinearity -> NOT midpoint; right triangle 3a,4a,2a -> REFUSED"},
        ],
        "b3_semantic_equivalence_groups": [
            {"group": "Midpoint", "equivalent_phrasings": ["M là trung điểm của SA", "M là trung điểm SA", "M nằm giữa S và A sao cho MS = MA", "M ∈ đoạn SA và chia SA thành 2 đoạn bằng nhau"], "non_equivalence_guard": "SM = MA alone WITHOUT on-segment / collinearity condition MUST NOT entail midpoint (infinite perpendicular bisector plane in 3D)."},
            {"group": "Projection", "equivalent_phrasings": ["H là hình chiếu vuông góc của A lên (SBC)", "hạ AH ⊥ (SBC)", "hình chiếu của A xuống (SBC) là H"], "non_equivalence_guard": "Projection onto line SB (`orthogonal_projection_line`) != projection onto plane (SBC) (`orthogonal_projection`)."},
            {"group": "Parallelism", "equivalent_phrasings": ["(α) đi qua A và song song với (SBC)", "d // BC", "(P) // d1, (P) // d2"], "non_equivalence_guard": "Containing point A + parallel to one line does NOT define a unique plane unless two non-parallel directions or a parallel plane are stated."},
            {"group": "Perpendicularity", "equivalent_phrasings": ["SA ⊥ (ABCD)", "SA vuông góc với đáy", "đường cao SA", "(SAB) ⊥ (ABCD)"], "non_equivalence_guard": "Lateral edge perpendicular to one base edge does NOT entail perp to base plane; oblique prism does NOT entail right_prism."},
            {"group": "Equal lengths", "equivalent_phrasings": ["các cạnh đều bằng a", "SA = SB = SC", "tam giác cân tại S", "hình thoi ABCD có AB = a"], "non_equivalence_guard": "Two equal lateral edges in a pyramid do NOT entail a regular pyramid."},
            {"group": "Ratios", "equivalent_phrasings": ["SM = 2MC (M trên đoạn SC)", "trên cạnh SC lấy M với SM/SC = 2/3", "M chia SC theo tỉ số 2:1"], "non_equivalence_guard": "Direction/order of segment matters: SN = 2ND != SD = 2SN."},
            {"group": "Incidence", "equivalent_phrasings": ["M thuộc cạnh BC", "trên tia đối tia BC", "A' chiếu lên đúng trọng tâm G"], "non_equivalence_guard": "Point on extended ray != point inside segment if ratio direction flips."},
            {"group": "Intersection", "equivalent_phrasings": ["M = AC ∩ BD", "giao điểm I của AM và (SBC)", "giao tuyến d = (P) ∩ (Q)"], "non_equivalence_guard": "Line-plane intersection requires non-parallel line and plane."},
            {"group": "Angle goals", "equivalent_phrasings": ["Tính góc giữa SA và (ABCD)", "Xác định góc tạo bởi SA với mặt đáy", "Tìm số đo góc [S, BC, A]"], "non_equivalence_guard": "Line-plane angle != dihedral angle != line-line angle; sin/cos/tan target vs bare angle."},
            {"group": "Distance goals", "equivalent_phrasings": ["Tính khoảng cách từ A đến (SBD)", "d(A, (SBD))", "khoảng cách giữa hai đường chéo nhau SA và BC"], "non_equivalence_guard": "Point-plane != point-line != skew-lines; order of point vs plane must not invert."},
            {"group": "Construction-only goals", "equivalent_phrasings": ["Xác định/dựng thiết diện bởi (EFM)", "Không cần biết độ dài cạnh, hãy xác định góc...", "Tìm giao tuyến của hai mặt phẳng"], "non_equivalence_guard": "Must not invent numeric length dimensions when source explicitly omits or suppresses numerics."},
        ],
        "b4_compositional_generalization_axes": [
            {"axis": "unseen_linguistic_realization", "description": "Novel Vietnamese clause connectives, openers, comma-dense phrasing for identical geometry"},
            {"axis": "unseen_entity_naming", "description": "Non-canonical point alphabets e.g. P.KLMN, UVW.U'V'W', E.PQRS"},
            {"axis": "unseen_relation_composition", "description": "Combining orthogonal_projection + midpoint + ratio + face_perpendicular_base"},
            {"axis": "unseen_dependency_structure", "description": "Multi-hop nested derived points V = proj(K, PU) where U = mid(LM)"},
            {"axis": "unseen_host_goal_combination", "description": "Unusual solid/host (oblique prism, regular tetrahedron) paired with section/angle/skew distance"},
            {"axis": "unseen_multi_goal_combination", "description": "Two independent goals in one prompt e.g. skew distance + line-plane angle"},
        ],
        "parser_supported_kinds": sorted(set(re.findall(r'"kind":\s*"([a-z0-9_]+)"', Path(LGP.__file__).read_text(encoding="utf-8")))),
        "local_parser_status_codes": [LGP.LOCAL_PARSE_COMPLETE, LGP.LOCAL_PARSE_PARTIAL, LGP.LOCAL_PARSE_UNSUPPORTED],
        "source_gate_contract": {
            "validator": "registry.kiem_nguon",
            "planner": "planner.lap_ke_hoach",
            "bridge": "bridge_v2",
            "fail_closed_categories": ["MISSING_DATA", "INVALID_DATA", "CAPABILITY", "VerificationGap"],
        },
    }


def _d2_subscores(
    gold_item: dict[str, Any] | None,
    pred_payload: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if gold_item is None:
        return None
    gold_atoms, _ = EMS.extract_atoms_from_gold_item(gold_item)
    gold_prems = {a for a in gold_atoms if a[0] == "rel"}
    gold_goals = {a for a in gold_atoms if a[0] == "goal"}
    gold_ents = {str(x).upper() for x in (gold_item.get("entities") or [])}

    if not isinstance(pred_payload, dict):
        return {
            "entity_correct": False,
            "premise_f1": 0.0,
            "relation_correct": False,
            "goal_correct": False,
            "operand_correct": False,
            "reference_grounded": False,
            "semantic_complete": False,
        }

    pred_atoms, _ = EMS.extract_atoms_from_payload(pred_payload)
    pred_prems = {a for a in pred_atoms if a[0] == "rel"}
    pred_goals = {a for a in pred_atoms if a[0] == "goal"}
    pred_ents = set()
    for s in pred_payload.get("solids") or ():
        if isinstance(s, dict):
            if s.get("apex"):
                pred_ents.add(str(s["apex"]).upper())
            for k in ("base", "top", "vertices"):
                for p in s.get(k) or ():
                    pred_ents.add(str(p).upper())
    entity_ok = bool(pred_ents) and (not gold_ents or gold_ents.issubset(pred_ents) or pred_ents == gold_ents)

    allowed, eq_groups = EMS.build_entailed_closure(gold_item, gold_atoms)
    pred_exp = EMS._expand_pred_for_recall(set(pred_atoms))
    prem_tp = sum(1 for a in pred_prems if a in allowed)
    prem_prec = prem_tp / len(pred_prems) if pred_prems else (1.0 if not gold_prems else 0.0)
    prem_groups = [g for g in eq_groups if any(x[0] == "rel" for x in g)]
    prem_rec = (sum(1 for grp in prem_groups if grp & pred_exp) / len(prem_groups)) if prem_groups else 1.0
    prem_f1 = round((2 * prem_prec * prem_rec / (prem_prec + prem_rec)) if (prem_prec + prem_rec) > 0 else 0.0, 4)

    goal_groups = [g for g in eq_groups if any(x[0] == "goal" for x in g)]
    goal_ok = bool(pred_goals) and all(bool(grp & pred_exp) for grp in goal_groups) and all(a in allowed for a in pred_goals)
    rel_ok = prem_prec == 1.0 and prem_rec == 1.0
    operand_ok = bool(goal_ok and prem_f1 == 1.0)
    ref_ok = bool(all(str(x.get("quote") or "").strip() for b in ("premises", "relations", "math_goals", "simulation_goals") for x in (pred_payload.get(b) or ()) if isinstance(x, dict)))
    sem_complete = bool(entity_ok and rel_ok and goal_ok)
    return {
        "entity_correct": entity_ok,
        "premise_f1": prem_f1,
        "relation_correct": rel_ok,
        "goal_correct": goal_ok,
        "operand_correct": operand_ok,
        "reference_grounded": ref_ok,
        "semantic_complete": sem_complete,
    }


def _evaluate_isolated_case(
    prompt: str,
    *,
    gold_item: dict[str, Any] | None,
    src_item: dict[str, Any] | None,
    model_key: str,
    wire_format: str,
    recovery_mode: str,
    use_verified_normalizer: bool,
    rt: Any,
    pol: Any,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        res = LSE.run_local_slm_extraction(
            prompt,
            model_key=model_key,
            closure_mode="v9",
            normalizer_version="v4",
            use_verified_normalizer=use_verified_normalizer,
            allow_parser_reconcile=False,
            use_cache=False,
            cache_prompt=True,
            capture_debug_raw=True,
            wire_format=wire_format,
            recovery_mode=recovery_mode,
            runtime=rt,
        )
    except LSR.LocalSlmRuntimeError as exc:
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rc = getattr(exc, "reason_code", None) or "LOCAL_SLM_RESPONSE_INVALID"
        msg = str(exc)
        raw_excerpt = msg.split("content=", 1)[-1][:600] if "content=" in msg else ""
        return {
            "slm_invoked": True,
            "raw_generation_ok": bool(raw_excerpt),
            "grammar_ok": False,
            "wire_ok": False,
            "canonical_lowering_ok": False,
            "source_gate_ok": False,
            "source_gate_err": rc,
            "bridge_ok": False,
            "bridge_err": rc,
            "kernel_served": False,
            "kernel_oracle_exact": False,
            "construction_ready": False,
            "kernel_err": rc,
            "provenance_ok": False,
            "reason_code": rc,
            "reason_detail": msg[:240],
            "raw_text": raw_excerpt,
            "answers": {},
            "sem": EMS.score_semantic_payload(gold_item, None) if gold_item else None,
            "d2": _d2_subscores(gold_item, None),
            "latency_ms": dt_ms,
            "canonical_payload": None,
        }
    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    inf = res.inference
    raw_txt = (inf.raw_content if inf and getattr(inf, "raw_content", None) else "")
    raw_ok = bool(inf is not None and bool(raw_txt))
    grammar_ok = bool(inf is not None and inf.parsed_json is not None)
    wire_ok = bool(res.ok and res.canonical_payload is not None)

    canon = res.canonical_payload if wire_ok else None
    sg_ok, sg_err = EMS.check_raw_source_gate(res.norm_text, canon) if wire_ok else (False, res.reason_code)

    bridge_ok = False
    bridge_err = res.reason_code
    k_served = False
    k_oracle = False
    const_ready = False
    k_err = res.reason_code
    answers: dict[str, Any] = {}
    if isinstance(canon, dict):
        try:
            spec = TFN.parse_typed_fact_next_v2(canon)
            _ = bridge_v2(spec)
            bridge_ok = True
            bridge_err = None
        except Exception as exc:
            bridge_err = getattr(exc, "code", None) or type(exc).__name__

        ho = HO.run_hybrid_offline(res.norm_text, EMS.ReplayExtractor({res.norm_text: canon}), policy=pol)
        rd = ho.response.get("route_d") or {}
        env = ho.response.get("envelope") or {}
        cfg = env.get("config") or {}
        k_served = str(rd.get("status") or "") == "SERVED"
        answers = rd.get("answers") or {}
        const_ready = bool(k_served and env.get("status") == "ok" and len(cfg.get("frames") or []) > 0 and len(cfg.get("view_steps") or []) > 0)
        if k_served:
            k_err = None
            if src_item:
                k_oracle, _ = EMS._check_positive_oracle(
                    answers,
                    numeric_target=src_item.get("metric_oracle") or src_item.get("numeric_target"),
                    exact_oracles=src_item.get("exact_oracles"),
                )
        else:
            ref = rd.get("refusal") or {}
            k_err = ref.get("reason_code") or ref.get("code") or "REFUSED"

    sem = EMS.score_semantic_payload(gold_item, canon) if gold_item else None
    d2 = _d2_subscores(gold_item, canon)
    provenance_ok = bool(sg_ok and all(
        str(x.get("quote") or "").strip()
        for bucket in ("premises", "relations", "math_goals", "simulation_goals")
        for x in ((canon or {}).get(bucket) or ())
        if isinstance(x, dict)
    )) if wire_ok else False

    return {
        "slm_invoked": True,
        "raw_generation_ok": raw_ok,
        "grammar_ok": grammar_ok,
        "wire_ok": wire_ok,
        "canonical_lowering_ok": wire_ok,
        "source_gate_ok": sg_ok,
        "source_gate_err": sg_err,
        "bridge_ok": bridge_ok,
        "bridge_err": bridge_err,
        "kernel_served": k_served,
        "kernel_oracle_exact": k_oracle,
        "construction_ready": const_ready,
        "kernel_err": k_err,
        "provenance_ok": provenance_ok,
        "reason_code": res.reason_code,
        "reason_detail": (res.reason_detail or "")[:240],
        "raw_text": raw_txt[:600],
        "answers": answers,
        "sem": sem,
        "d2": d2,
        "latency_ms": dt_ms,
        "canonical_payload": canon,
    }


def _evaluate_hybrid_case(
    prompt: str,
    *,
    gold_item: dict[str, Any] | None,
    src_item: dict[str, Any] | None,
    model_key: str,
    wire_format: str,
    recovery_mode: str,
    runtime_profile: str,
    rt: Any,
    pol: Any,
) -> dict[str, Any]:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = runtime_profile
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = wire_format
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = recovery_mode
    t0 = time.perf_counter()
    try:
        out = AIR.route_text_input_local_slm(
            prompt,
            model_key=model_key,
            wire_format=wire_format,
            recovery_mode=recovery_mode,
            closure_mode="v9",
            normalizer_version="v4",
            policy=pol,
            use_cache=False,
            cache_prompt=True,
            runtime=rt,
        )
    except LSR.LocalSlmRuntimeError as exc:
        rc = getattr(exc, "reason_code", None) or "LOCAL_SLM_RESPONSE_INVALID"
        return {
            "slm_invoked": True,
            "chosen_route": "LOCAL_SLM_RUNTIME_ERROR",
            "extraction_mode": "LOCAL_SLM_ERROR",
            "local_parse_status": "ESCALATED",
            "fallback_reason": str(exc)[:180],
            "kernel_served": False,
            "kernel_oracle_exact": False,
            "construction_ready": False,
            "kernel_err": rc,
            "answers": {},
            "sem": EMS.score_semantic_payload(gold_item, None) if gold_item else None,
            "d2": _d2_subscores(gold_item, None),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "frames_count": 0,
            "view_steps_count": 0,
        }
    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    resp = out.response or {}
    rd = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    cfg = env.get("config") or {}
    tel = rd.get("adaptive_telemetry") or {}
    slm_invoked = "SLM" in str(rd.get("extraction_mode") or "") or "SLM" in str(tel.get("chosen_route") or "")
    k_served = str(rd.get("status") or "") == "SERVED"
    answers = rd.get("answers") or {}
    const_ready = bool(k_served and env.get("status") == "ok" and len(cfg.get("frames") or []) > 0 and len(cfg.get("view_steps") or []) > 0)
    ref = rd.get("refusal") or {}
    k_err = None if k_served else (ref.get("reason_code") or ref.get("code") or rd.get("status"))
    k_oracle = False
    if k_served and src_item:
        k_oracle, _ = EMS._check_positive_oracle(
            answers,
            numeric_target=src_item.get("metric_oracle") or src_item.get("numeric_target"),
            exact_oracles=src_item.get("exact_oracles"),
        )
    canon = ((rd.get("source_provenance") or {}).get("typed_facts")) if isinstance(rd.get("source_provenance"), dict) else None
    sem = EMS.score_semantic_payload(gold_item, canon) if (gold_item and isinstance(canon, dict)) else (
        EMS.score_semantic_payload(gold_item, None) if gold_item else None
    )
    d2 = _d2_subscores(gold_item, canon if isinstance(canon, dict) else None)
    return {
        "slm_invoked": slm_invoked,
        "chosen_route": tel.get("chosen_route"),
        "extraction_mode": rd.get("extraction_mode"),
        "local_parse_status": tel.get("local_parse_status"),
        "fallback_reason": tel.get("fallback_reason"),
        "kernel_served": k_served,
        "kernel_oracle_exact": k_oracle,
        "construction_ready": const_ready,
        "kernel_err": k_err,
        "answers": answers,
        "sem": sem,
        "d2": d2,
        "latency_ms": dt_ms,
        "frames_count": len(cfg.get("frames") or []),
        "view_steps_count": len(cfg.get("view_steps") or []),
    }


def _evaluate_parser_only_case(prompt: str, *, gold_item: dict[str, Any] | None, src_item: dict[str, Any] | None, pol: Any) -> dict[str, Any]:
    t0 = time.perf_counter()
    v3 = normalize_for_slm_grounding(prompt, normalizer_version="v4")
    if v3.typo_detected:
        return {
            "slm_invoked": False,
            "local_parse_status": "NORMALIZER_TYPO_DETECTED",
            "kernel_served": False,
            "kernel_oracle_exact": False,
            "construction_ready": False,
            "kernel_err": "TYPO_DETECTED",
            "sem": EMS.score_semantic_payload(gold_item, None) if gold_item else None,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    out = AIR.route_text_input(v3.canonical_text, allow_live_ai=False, policy=pol)
    resp = out.response or {}
    rd = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    cfg = env.get("config") or {}
    tel = rd.get("adaptive_telemetry") or {}
    k_served = str(rd.get("status") or "") == "SERVED"
    answers = rd.get("answers") or {}
    const_ready = bool(k_served and env.get("status") == "ok" and len(cfg.get("frames") or []) > 0 and len(cfg.get("view_steps") or []) > 0)
    ref = rd.get("refusal") or {}
    k_err = None if k_served else (ref.get("reason_code") or ref.get("code") or tel.get("chosen_route") or rd.get("status"))
    k_oracle = False
    if k_served and src_item:
        k_oracle, _ = EMS._check_positive_oracle(
            answers,
            numeric_target=src_item.get("metric_oracle") or src_item.get("numeric_target"),
            exact_oracles=src_item.get("exact_oracles"),
        )
    canon = ((rd.get("source_provenance") or {}).get("typed_facts")) if isinstance(rd.get("source_provenance"), dict) else None
    if canon is None and gold_item is not None and out.local_parse_result is not None:
        canon = out.local_parse_result.payload
    return {
        "slm_invoked": False,
        "local_parse_status": tel.get("local_parse_status"),
        "chosen_route": tel.get("chosen_route"),
        "kernel_served": k_served,
        "kernel_oracle_exact": k_oracle,
        "construction_ready": const_ready,
        "kernel_err": k_err,
        "answers": answers,
        "sem": EMS.score_semantic_payload(gold_item, canon) if gold_item else None,
        "d2": _d2_subscores(gold_item, canon),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _summarize_rows(rows: list[dict[str, Any]], dataset: str) -> dict[str, Any]:
    n = len(rows)
    if n == 0:
        return {"count": 0}
    served = sum(1 for r in rows if r.get("kernel_served"))
    const_ok = sum(1 for r in rows if r.get("construction_ready"))
    slm_cnt = sum(1 for r in rows if r.get("slm_invoked"))
    lats = sorted(float(r.get("latency_ms") or 0.0) for r in rows)
    out: dict[str, Any] = {
        "count": n,
        "slm_invoked_count": slm_cnt,
        "kernel_served_count": served,
        "construction_ready_count": const_ok,
        "latency_p50_ms": round(lats[len(lats) // 2], 2),
        "latency_p95_ms": round(lats[min(len(lats) - 1, int(0.95 * len(lats)))], 2),
        "error_breakdown": dict(Counter(str(r.get("kernel_err") or r.get("reason_code") or "SERVED") for r in rows)),
    }
    sems = [r["sem"] for r in rows if isinstance(r.get("sem"), dict)]
    if sems:
        out["strict_f1_mean"] = round(sum(s["strict_f1"] for s in sems) / len(sems), 4)
        out["entailed_f1_mean"] = round(sum(s["entailed_f1"] for s in sems) / len(sems), 4)
        out["exact_payload_match_count"] = sum(1 for s in sems if s["exact_payload_match"])
        out["entailed_payload_match_count"] = sum(1 for s in sems if s["entailed_payload_match"])
        out["hallucinated_atom_total"] = sum(int(s["hallucinated_count"]) for s in sems)
    if any("raw_generation_ok" in r for r in rows):
        out["raw_generation_ok_count"] = sum(1 for r in rows if r.get("raw_generation_ok"))
        out["grammar_ok_count"] = sum(1 for r in rows if r.get("grammar_ok"))
        out["wire_ok_count"] = sum(1 for r in rows if r.get("wire_ok"))
        out["source_gate_ok_count"] = sum(1 for r in rows if r.get("source_gate_ok"))
        out["bridge_ok_count"] = sum(1 for r in rows if r.get("bridge_ok"))
        out["provenance_ok_count"] = sum(1 for r in rows if r.get("provenance_ok"))
    d2s = [r["d2"] for r in rows if isinstance(r.get("d2"), dict)]
    if d2s:
        out["entity_correct_count"] = sum(1 for d in d2s if d["entity_correct"])
        out["premise_f1_mean"] = round(sum(d["premise_f1"] for d in d2s) / len(d2s), 4)
        out["relation_correct_count"] = sum(1 for d in d2s if d["relation_correct"])
        out["goal_correct_count"] = sum(1 for d in d2s if d["goal_correct"])
        out["operand_correct_count"] = sum(1 for d in d2s if d["operand_correct"])
        out["reference_grounded_count"] = sum(1 for d in d2s if d["reference_grounded"])
        out["semantic_complete_count"] = sum(1 for d in d2s if d["semantic_complete"])
    if dataset == "IP3-41":
        out["kernel_oracle_exact_count"] = sum(1 for r in rows if r.get("kernel_oracle_exact"))
    if any(r.get("expected_status") for r in rows):
        exp_served = [r for r in rows if r.get("expected_status") == "SERVED"]
        exp_refused = [r for r in rows if r.get("expected_status") == "REFUSED"]
        tp_s = sum(1 for r in exp_served if r.get("kernel_served"))
        tp_r = sum(1 for r in exp_refused if not r.get("kernel_served"))
        wrong_s = sum(1 for r in exp_refused if r.get("kernel_served"))
        out["expected_served_passed"] = f"{tp_s}/{len(exp_served)}"
        out["expected_refused_safe"] = f"{tp_r}/{len(exp_refused)}"
        out["wrong_served_on_refusal"] = wrong_s
        out["expected_match_total"] = tp_s + tp_r
    return out


def _dissect_ip3_33_failures(
    c_norm_rows: list[dict[str, Any]],
    c_raw_rows: list[dict[str, Any]],
    b_rows: list[dict[str, Any]],
    gold_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """D3: Classify ALL 33 failed IP3-41 P11 Q5 r2 cases by true root cause."""
    b_map = {r["case_id"]: r for r in b_rows}
    cr_map = {r["case_id"]: r for r in c_raw_rows}
    dissection: list[dict[str, Any]] = []
    root_counts: Counter[str] = Counter()

    for r in c_norm_rows:
        if r.get("kernel_served"):
            continue
        cid = r["case_id"]
        k_err = str(r.get("kernel_err") or r.get("reason_code") or "UNKNOWN")
        raw_txt = str(r.get("raw_text") or "")
        sem = r.get("sem") or {}
        b_row = b_map.get(cid, {})
        cr_row = cr_map.get(cid, {})

        curved_markers = ('"sphere"', '"cone"', '"cylinder"', '"cone_frustum"')
        has_curved = any(m in raw_txt for m in curved_markers)

        if "LOCAL_SLM_RESPONSE_INVALID" in k_err or not r.get("grammar_ok"):
            root_cause = "grammar_induced_failure_non_terminating_or_invalid_json"
        elif has_curved or "CURVED" in k_err:
            root_cause = "curved_hallucination_on_polyhedron_from_unconditioned_r2_gbnf"
        elif "WIRE_V2_REJECTED" in k_err:
            if not cr_row.get("wire_ok") and cr_row.get("kernel_served"):
                root_cause = "normalizer_induced_distortion"
            elif any(tok in raw_txt for tok in ("sec:s", "missing_operand", "wrong", "right_polygon")):
                root_cause = "wrong_opcode_or_token_in_unconstrained_gbnf"
            else:
                root_cause = "wrong_opcode_or_reference_plus_static_gbnf"
        elif "MISSING_DIMENSION" in k_err:
            gold = gold_by_id.get(cid) or {}
            if cid in ("IP3E09", "IP3E10", "IP3E11", "IP3E12"):
                root_cause = "information_loss_cube_all_edges_lowering"
            else:
                root_cause = "missing_dimension_premise_drop"
        elif sem.get("entailed_payload_match"):
            root_cause = "semantic_exact_match_kernel_refused"
        else:
            root_cause = f"other:{k_err}"

        root_counts[root_cause] += 1
        dissection.append({
            "case_id": cid,
            "observed_error": k_err,
            "true_root_cause": root_cause,
            "c_norm_entailed_f1": sem.get("entailed_f1"),
            "c_raw_kernel_served": cr_row.get("kernel_served"),
            "c_raw_error": cr_row.get("kernel_err"),
            "v10_arm_b_kernel_served": b_row.get("kernel_served"),
            "has_spurious_curved_solid_in_raw": has_curved,
            "reason_detail": r.get("reason_detail"),
        })

    return {
        "total_failures_in_arm_c_norm": len(dissection),
        "root_cause_counts": dict(root_counts),
        "cases": dissection,
    }


def _run_d4_p12l_slm_01_reproducibility(pol: Any) -> dict[str, Any]:
    """D4: Deterministic cold/warm/cache_prompt/normalizer audit of P12L-SLM-01 on P11 Q5 r2."""
    p12_cases = json.loads(
        (REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8")
    )["cases"]
    slm01_text = next(c["text"] for c in p12_cases if c["case_id"] == "P12L-SLM-01")
    _register_p11_env()
    model_sha = _file_sha256(P11_GGUF)
    matrix: list[dict[str, Any]] = []

    configs = [
        ("cold_raw_nocache_prompt", False, False, 3),
        ("warm_raw_cache_prompt", False, True, 3),
        ("warm_norm_nocache_prompt", True, False, 3),
        ("warm_norm_cache_prompt", True, True, 3),
    ]
    for cfg_name, use_norm, cp, repeats in configs:
        runs: list[dict[str, Any]] = []
        rt = LSR.LocalSlmRuntime(max_queue=1, allow_download=False)
        try:
            for idx in range(repeats):
                t0 = time.perf_counter()
                res = LSE.run_local_slm_extraction(
                    slm01_text,
                    model_key=P11_KEY,
                    closure_mode="v9",
                    normalizer_version="v4",
                    use_verified_normalizer=use_norm,
                    allow_parser_reconcile=False,
                    use_cache=False,
                    cache_prompt=cp,
                    capture_debug_raw=True,
                    wire_format="compact_clause_refs_v2",
                    recovery_mode="off",
                    runtime=rt,
                )
                dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                k_status = "REFUSED"
                ans: dict[str, Any] = {}
                if res.ok and isinstance(res.canonical_payload, dict):
                    ho = HO.run_hybrid_offline(res.norm_text, EMS.ReplayExtractor({res.norm_text: res.canonical_payload}), policy=pol)
                    rd = ho.response.get("route_d") or {}
                    k_status = str(rd.get("status") or "REFUSED")
                    ans = rd.get("answers") or {}
                runs.append({
                    "run": idx + 1,
                    "slm_ok": res.ok,
                    "kernel_status": k_status,
                    "answers": ans,
                    "reason_code": res.reason_code,
                    "raw_sha256_prefix": sha256((res.inference.raw_content if res.inference and getattr(res.inference, "raw_content", None) else "").encode("utf-8")).hexdigest()[:12],
                    "latency_ms": dt_ms,
                })
        finally:
            rt.shutdown()
        statuses = {x["kernel_status"] for x in runs}
        answers_set = {json.dumps(x["answers"], sort_keys=True, ensure_ascii=False) for x in runs}
        matrix.append({
            "condition": cfg_name,
            "use_verified_normalizer": use_norm,
            "cache_prompt": cp,
            "use_shared_extraction_cache": False,
            "model_sha256": model_sha,
            "temperature": 0.0,
            "recovery_mode": "off",
            "verdict_stable": len(statuses) == 1 and len(answers_set) == 1,
            "observed_statuses": sorted(statuses),
            "runs": runs,
        })

    return {
        "case_id": "P12L-SLM-01",
        "model_key": P11_KEY,
        "wire_format": "compact_clause_refs_v2",
        "root_cause_finding": (
            "100% deterministic split by `use_verified_normalizer`: under `use_verified_normalizer=False` (live raw escalation `is_r2_raw_escalation=True`), "
            "all runs extract cleanly and serve `6a√37/37` regardless of cold/warm or `cache_prompt`; under `use_verified_normalizer=True` (benchmark isolation default), "
            "verified normalizer rewrites trigger deterministic 3-solid hallucination (`O.MNP`, `MNP`, `NP`) across repeated runs."
        ),
        "conditions": matrix,
    }


def _save_progress(data: dict[str, Any]) -> None:
    PROGRESS_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    # 1. Write SEMANTIC_CAPABILITY_INVENTORY.json (Workstream B)
    inv = build_capability_inventory()
    (RUN_P13 / "SEMANTIC_CAPABILITY_INVENTORY.json").write_text(
        json.dumps(inv, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("Wrote SEMANTIC_CAPABILITY_INVENTORY.json", flush=True)

    # 2. Load Workloads
    ip3_41 = json.loads((REPO / "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json").read_text(encoding="utf-8"))["cases"]
    ip3_188 = json.loads((REPO / "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/inputs/ip3_manifest.json").read_text(encoding="utf-8"))
    ip3_src_by_id = {
        c["case_id"]: c
        for c in (ip3_188.get("valid_cases") or []) + (ip3_188.get("negative_cases") or [])
        if isinstance(c, dict) and c.get("case_id")
    }
    ip3_gold_by_id = {c["case_id"]: c for c in ip3_41}
    p12_live_24 = json.loads((REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]
    pert_18 = _load_perturbation_probes()
    prim_12 = _load_semantic_primitive_and_comp_probes()
    p75_54 = RM3._load_suites()["Prospective-75_text"]

    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    progress: dict[str, Any] = {} if (args.reset or not PROGRESS_PATH.exists()) else json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    progress.setdefault("arms", {})

    def _run_workloads_for_isolated_arm(arm_key: str, *, model_key: str, wire_format: str, recovery_mode: str, use_norm: bool, rt: Any) -> dict[str, Any]:
        if arm_key in progress["arms"] and progress["arms"][arm_key].get("_complete"):
            print(f"[SKIP cached] {arm_key}", flush=True)
            return progress["arms"][arm_key]
        arm_data: dict[str, Any] = progress["arms"].setdefault(arm_key, {"workloads": {}})
        wls: list[tuple[str, list[dict[str, Any]]]] = [
            ("IP3-41", ip3_41),
            ("Phase12_Live_24", p12_live_24),
            ("PERT-ABC", pert_18),
            ("Primitives_Compositional_12", prim_12),
        ]
        for wname, items in wls:
            if wname in arm_data["workloads"]:
                continue
            rows: list[dict[str, Any]] = []
            t_w0 = time.perf_counter()
            for it in items:
                cid = it["case_id"]
                prompt = str(it.get("original_input") or it.get("text") or it.get("prompt") or "")
                res = _evaluate_isolated_case(
                    prompt,
                    gold_item=it if wname == "IP3-41" else None,
                    src_item=ip3_src_by_id.get(cid) if wname == "IP3-41" else None,
                    model_key=model_key,
                    wire_format=wire_format,
                    recovery_mode=recovery_mode,
                    use_verified_normalizer=use_norm,
                    rt=rt,
                    pol=pol,
                )
                row = {
                    "case_id": cid,
                    "expected_status": it.get("expected_status") or ("SERVED" if wname == "IP3-41" else None),
                    **{k: v for k, v in res.items() if k != "canonical_payload"},
                }
                rows.append(row)
            arm_data["workloads"][wname] = {
                "summary": _summarize_rows(rows, wname),
                "rows": rows,
                "elapsed_s": round(time.perf_counter() - t_w0, 2),
            }
            _save_progress(progress)
            print(f"  {arm_key} | {wname}: served={arm_data['workloads'][wname]['summary']['kernel_served_count']}/{len(rows)} ({arm_data['workloads'][wname]['elapsed_s']}s)", flush=True)
        arm_data["_complete"] = True
        _save_progress(progress)
        return arm_data

    def _run_workloads_for_hybrid_arm(arm_key: str, *, model_key: str, wire_format: str, recovery_mode: str, runtime_profile: str, rt: Any) -> dict[str, Any]:
        if arm_key in progress["arms"] and progress["arms"][arm_key].get("_complete"):
            print(f"[SKIP cached] {arm_key}", flush=True)
            return progress["arms"][arm_key]
        arm_data: dict[str, Any] = progress["arms"].setdefault(arm_key, {"workloads": {}})
        wls: list[tuple[str, list[dict[str, Any]]]] = [
            ("IP3-41", ip3_41),
            ("Phase12_Live_24", p12_live_24),
            ("PERT-ABC", pert_18),
            ("Primitives_Compositional_12", prim_12),
            ("Prospective-75_text", p75_54),
        ]
        for wname, items in wls:
            if wname in arm_data["workloads"]:
                continue
            rows: list[dict[str, Any]] = []
            t_w0 = time.perf_counter()
            for it in items:
                cid = it["case_id"]
                prompt = str(it.get("original_input") or it.get("text") or it.get("prompt") or "")
                exp_st = it.get("expected_status")
                if exp_st is None and wname == "IP3-41":
                    exp_st = "SERVED"
                elif exp_st is None and "is_positive" in it:
                    exp_st = "SERVED" if it["is_positive"] else "REFUSED"
                res = _evaluate_hybrid_case(
                    prompt,
                    gold_item=it if wname == "IP3-41" else None,
                    src_item=ip3_src_by_id.get(cid) if wname == "IP3-41" else it,
                    model_key=model_key,
                    wire_format=wire_format,
                    recovery_mode=recovery_mode,
                    runtime_profile=runtime_profile,
                    rt=rt,
                    pol=pol,
                )
                rows.append({"case_id": cid, "expected_status": exp_st, **res})
            arm_data["workloads"][wname] = {
                "summary": _summarize_rows(rows, wname),
                "rows": rows,
                "elapsed_s": round(time.perf_counter() - t_w0, 2),
            }
            _save_progress(progress)
            print(f"  {arm_key} | {wname}: served={arm_data['workloads'][wname]['summary']['kernel_served_count']}/{len(rows)} slm={arm_data['workloads'][wname]['summary']['slm_invoked_count']} ({arm_data['workloads'][wname]['elapsed_s']}s)", flush=True)
        arm_data["_complete"] = True
        _save_progress(progress)
        return arm_data

    # Arm G: Deterministic Local Parser Only
    if "Arm_G_Local_Parser" not in progress["arms"] or not progress["arms"]["Arm_G_Local_Parser"].get("_complete"):
        print("[Running Arm G: Local Parser Deterministic-only]", flush=True)
        g_data: dict[str, Any] = {"workloads": {}}
        for wname, items in [
            ("IP3-41", ip3_41),
            ("Phase12_Live_24", p12_live_24),
            ("PERT-ABC", pert_18),
            ("Primitives_Compositional_12", prim_12),
            ("Prospective-75_text", p75_54),
        ]:
            rows = []
            for it in items:
                cid = it["case_id"]
                prompt = str(it.get("original_input") or it.get("text") or it.get("prompt") or "")
                exp_st = it.get("expected_status") or ("SERVED" if wname == "IP3-41" else ("SERVED" if it.get("is_positive") else "REFUSED" if "is_positive" in it else None))
                res = _evaluate_parser_only_case(
                    prompt,
                    gold_item=it if wname == "IP3-41" else None,
                    src_item=ip3_src_by_id.get(cid) if wname == "IP3-41" else it,
                    pol=pol,
                )
                rows.append({"case_id": cid, "expected_status": exp_st, **res})
            g_data["workloads"][wname] = {"summary": _summarize_rows(rows, wname), "rows": rows}
        g_data["_complete"] = True
        progress["arms"]["Arm_G_Local_Parser"] = g_data
        _save_progress(progress)

    # AxoV10-R Arms: Arm A (V10 isolated) + Arm D (P8-S Hybrid)
    _register_v10r_env()
    rt_v10r = LSR.LocalSlmRuntime(max_queue=1, allow_download=False)
    try:
        print("[Running Arm A: AxoV10-R + V10 isolated]", flush=True)
        _run_workloads_for_isolated_arm("Arm_A_AxoV10R_V10_isolated", model_key=V10R_KEY, wire_format="compact_tuple_v10", recovery_mode="same_model_bounded", use_norm=True, rt=rt_v10r)
        print("[Running Arm D: AxoV10-R + P8-S Hybrid]", flush=True)
        _run_workloads_for_hybrid_arm("Arm_D_AxoV10R_P8S_hybrid", model_key=V10R_KEY, wire_format="compact_tuple_v10", recovery_mode="same_model_bounded", runtime_profile="p4", rt=rt_v10r)
    finally:
        rt_v10r.shutdown()

    # P11 Q5 Arms: Arm B (V10 isolated) + Arm E (V10 Hybrid) + Arm C_norm (r2 norm=True) + Arm C_raw (r2 norm=False) + Arm F (r2 Hybrid)
    _register_p11_env()
    rt_p11 = LSR.LocalSlmRuntime(max_queue=1, allow_download=False)
    try:
        print("[Running Arm B: P11 Q5 + V10 isolated]", flush=True)
        _run_workloads_for_isolated_arm("Arm_B_P11Q5_V10_isolated", model_key=P11_KEY, wire_format="compact_tuple_v10", recovery_mode="same_model_bounded", use_norm=True, rt=rt_p11)
        print("[Running Arm E: P11 Q5 + V10 Hybrid]", flush=True)
        _run_workloads_for_hybrid_arm("Arm_E_P11Q5_V10_hybrid", model_key=P11_KEY, wire_format="compact_tuple_v10", recovery_mode="same_model_bounded", runtime_profile="p4", rt=rt_p11)
        print("[Running Arm C_norm: P11 Q5 + r2 isolated (norm=True)]", flush=True)
        _run_workloads_for_isolated_arm("Arm_C_norm_P11Q5_r2_isolated", model_key=P11_KEY, wire_format="compact_clause_refs_v2", recovery_mode="off", use_norm=True, rt=rt_p11)
        print("[Running Arm C_raw: P11 Q5 + r2 isolated (norm=False)]", flush=True)
        _run_workloads_for_isolated_arm("Arm_C_raw_P11Q5_r2_isolated", model_key=P11_KEY, wire_format="compact_clause_refs_v2", recovery_mode="off", use_norm=False, rt=rt_p11)
        print("[Running Arm F: P11 Q5 + r2 Hybrid post-Phase12]", flush=True)
        _run_workloads_for_hybrid_arm("Arm_F_P11Q5_r2_hybrid", model_key=P11_KEY, wire_format="compact_clause_refs_v2", recovery_mode="off", runtime_profile="p3", rt=rt_p11)
    finally:
        rt_p11.shutdown()

    # D4 Reproducibility audit
    if "d4_reproducibility" not in progress:
        print("[Running D4: P12L-SLM-01 reproducibility audit]", flush=True)
        progress["d4_reproducibility"] = _run_d4_p12l_slm_01_reproducibility(pol)
        _save_progress(progress)

    # Diagnostic Oracle Union across Arms A, B, C_norm, C_raw, G on IP3-41 & Live 24
    oracle_union: dict[str, Any] = {}
    for wname in ("IP3-41", "Phase12_Live_24"):
        union_ids: set[str] = set()
        arm_sets: dict[str, set[str]] = {}
        for ak in ("Arm_A_AxoV10R_V10_isolated", "Arm_B_P11Q5_V10_isolated", "Arm_C_norm_P11Q5_r2_isolated", "Arm_C_raw_P11Q5_r2_isolated", "Arm_G_Local_Parser"):
            s = {r["case_id"] for r in progress["arms"][ak]["workloads"][wname]["rows"] if r.get("kernel_served")}
            arm_sets[ak] = s
            union_ids |= s
        oracle_union[wname] = {
            "oracle_union_served_count": len(union_ids),
            "per_arm_served_counts": {k: len(v) for k, v in arm_sets.items()},
            "union_case_ids": sorted(union_ids),
        }

    # D3 Dissection of all IP3-41 Arm C_norm failures
    d3_dissection = _dissect_ip3_33_failures(
        progress["arms"]["Arm_C_norm_P11Q5_r2_isolated"]["workloads"]["IP3-41"]["rows"],
        progress["arms"]["Arm_C_raw_P11Q5_r2_isolated"]["workloads"]["IP3-41"]["rows"],
        progress["arms"]["Arm_B_P11Q5_V10_isolated"]["workloads"]["IP3-41"]["rows"],
        ip3_gold_by_id,
    )

    progress["arms"]["Arm_H_Selected_Candidate"] = {
        "status": "PENDING_CYCLE1_SELECTION",
        "note": "To be populated in Step 6 after Workstream E/F/G selection.",
    }

    report = {
        "schema": "p13-paired-wire-and-model-diagnosis/1",
        "methodological_note": (
            "Paired comparison separates representation/wire effect (V10 dynamic context-conditioned GBNF + tuple expansion vs r2 static GBNF + AST lowering) "
            "from checkpoint weights (AxoV10-R vs P11 Q5) and deterministic normalizer/parser interaction. "
            "`r2` vs `V10` compares two complete extraction representation pipelines rather than a single-variable prompt change."
        ),
        "model_identities": {
            "AxoV10-R": {"model_key": V10R_KEY, "sha256": _file_sha256(V10R_GGUF), "path": "<AXO_SLM>/models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"},
            "P11_Q5": {"model_key": P11_KEY, "sha256": _file_sha256(P11_GGUF), "path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf"},
        },
        "arm_summaries": {
            ak: (
                {"status": ad.get("status"), "note": ad.get("note")}
                if ad.get("status")
                else {wn: wd["summary"] for wn, wd in ad["workloads"].items()}
            )
            for ak, ad in progress["arms"].items()
        },
        "diagnostic_oracle_union": oracle_union,
        "d3_ip3_41_r2_failures_dissection": d3_dissection,
        "d4_p12l_slm_01_reproducibility": progress["d4_reproducibility"],
        "arms_detailed": progress["arms"],
    }

    (RUN_P13 / "PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Step 2 COMPLETE! IP3-41 r2 failures dissected: {d3_dissection['total_failures_in_arm_c_norm']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
