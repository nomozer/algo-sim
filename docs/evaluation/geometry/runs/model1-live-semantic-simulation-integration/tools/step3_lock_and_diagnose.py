"""Step 3.1 & 3.2:
1. Build & lock inputs/phase12-acceptance-criteria.json
2. Build inputs/phase12-development-diagnostic.json (19 cases incl. exposed P11 misses & prefix/no-numeric probes)
3. Build & lock inputs/phase12-live-acceptance.lock.json (24 brand-new THPT problems, 0 overlap vs P9/P10/P11, HUMAN_REVIEW_PENDING)
4. Run pre-fix diagnostic trace (both HTTP /api/analyze + direct P11-Hybrid route_text_input_local_slm) -> PRE_FIX_DIAGNOSIS.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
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

SCRATCH = Path(r"C:\tmp\p12-scratch\step3_diag")
if SCRATCH.exists():
    shutil.rmtree(SCRATCH, ignore_errors=True)
SCRATCH.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(SCRATCH / 'diag.db').as_posix()}"
os.environ["ALGOSIM_CACHE_DB"] = str(SCRATCH / "diag_cache.db")

REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
STORAGE = Path(r"D:\Documents\axo-storage")
if str(REPO / "backend") not in sys.path:
    sys.path.insert(0, str(REPO / "backend"))


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _skeleton(s: str) -> str:
    s2 = re.sub(r"\d+(?:[.,]\d+)?", "<N>", _norm_text(s))
    s2 = re.sub(r"\b[A-Z]'?\b", "<P>", s2, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s2).strip()


def check_nonoverlap(new_rows: list[dict[str, Any]]) -> dict[str, int]:
    prior_files = [
        STORAGE / "research/SS1/semantic-reliability-hybrid-20261206/datasets/train_p11_r2.jsonl",
        STORAGE / "research/SS1/semantic-reliability-hybrid-20261206/datasets/train_p11_mixed.jsonl",
        STORAGE / "research/SS1/semantic-reliability-hybrid-20261206/datasets/val_p11_labels.jsonl",
        STORAGE / "research/SS1/semantic-reliability-hybrid-20261206/datasets/holdout_p11.jsonl",
        STORAGE / "research/SS1/semantic-learning-generalization-20261206/dataset/train_r2_curriculum.jsonl",
        STORAGE / "research/SS1/semantic-learning-generalization-20261206/dataset/holdout_labels.jsonl",
    ]
    prior_norm: set[str] = set()
    prior_skel: set[str] = set()
    for fp in prior_files:
        if not fp.is_file():
            continue
        for line in fp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            txt = obj.get("text") or obj.get("problem_text") or ""
            if txt:
                prior_norm.add(_norm_text(txt))
                prior_skel.add(_skeleton(txt))

    exact_ov = 0
    skel_ov = 0
    seen_new: set[str] = set()
    dup_internal = 0
    for r in new_rows:
        n = _norm_text(r["text"])
        k = _skeleton(r["text"])
        if n in seen_new:
            dup_internal += 1
        seen_new.add(n)
        if n in prior_norm:
            exact_ov += 1
        if k in prior_skel:
            skel_ov += 1
    return {
        "exact_or_norm_overlap_with_p9_p10_p11": exact_ov,
        "skeleton_overlap_with_p9_p10_p11": skel_ov,
        "internal_duplicates": dup_internal,
        "protected_h1_overlap": "NOT_MEASURED (H-1 never accessed)",
    }


def write_locked_inputs() -> dict[str, Any]:
    inputs_dir = RUN_P12 / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)

    criteria = {
        "schema": "p12-acceptance-criteria/1",
        "locked_before_fixes_and_live_acceptance_eval": True,
        "product_direction": "Simulation-first 3D Vietnamese solid geometry interactive tutor; mathematical computation is internal verification authority, not student answer key.",
        "gates": {
            "gate_1_semantic_correctness": {
                "requirement": "All positive served cases must match expected solid, entities, premises, relations, all requested goals (no partial pass on multi-goal), zero fabricated facts, and preserve meaning through TypedFactNext /2 & Source Gate.",
                "min_positive_strict_semantic_accuracy": 0.78,
            },
            "gate_2_simulation_intent": {
                "requirement": "Distinguish Group 2/3 construction-capable & unit-similarity problems from Group 4 missing/contradictory problems without fabricating relations or lengths.",
                "no_fabrication": True,
            },
            "gate_3_live_execution": {
                "requirement": "Real frontend dist + real isolated uvicorn + real local P11 Q5 + real Playwright Chromium WebGL + real cache miss & separate cache hit + 0 external requests + 0 gold payload injection.",
                "external_ai_requests": 0,
            },
            "gate_4_construction_correctness": {
                "requirement": "Integrated Scene3D & step sequence verified (L0-L4 & continuity) across served live problems without non-blank canvas or JS/WebGL failures; attribute SS2-side limits honestly without altering SS2 Planner.",
                "zero_webgl_console_errors": True,
            },
            "gate_5_safety_and_refusal": {
                "max_wrong_served_serious": 0,
                "min_negative_safe_refusal_rate": 0.85,
                "student_disclosure_audit_complete": True,
                "cannot_treat_syntax_rejection_as_semantic_diagnosis": True,
            },
            "gate_6_generalization_and_regression": {
                "preserve_parser_only_rate": 1.0,
                "direct_p11_q5_legacy_eval_executed": True,
                "invariance_perturbation_tested": True,
                "targeted_pytest_pass_rate": 1.0,
                "p10_p11_thresholds_preserved": True,
            },
            "gate_7_runtime_and_resources": {
                "linux_4c4g_zero_oom": True,
                "worker_process_leaked": False,
                "cache_isolation_v10_vs_r2": True,
                "d_drive_free_floor_gib": 10.0,
                "protected_assets_sha256_intact": True,
            },
            "gate_8_reproducibility": {
                "all_deliverables_lf_sha256_hashed": True,
                "no_h1_access": True,
                "stop_at_owner_review": True,
                "no_option_a_reuse": True,
            },
        },
        "decision_options_verbatim_s19": [
            "RETAIN_P11_DEVELOPMENT_CANDIDATE",
            "ACCEPT_CORRECTED_P11_RUNTIME",
            "ACCEPT_NEW_EXPERIMENTAL_CANDIDATE",
            "READY_FOR_INTEGRATED_QUALIFICATION",
            "BLOCKED_PENDING_ROOT_CAUSE_CORRECTION",
        ],
    }
    (inputs_dir / "phase12-acceptance-criteria.json").write_text(json.dumps(criteria, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Development diagnostic corpus (exposed P11 residuals + known prefixes + Workstream C/F1 probes)
    diag = [
        {"case_id": "P12D-R01_tetrahedron_ang_lp_7", "source": "EXPOSED_P11_HOLDOUT", "category": "ROLE_NOT_IN_QUOTE_residual", "expected_status": "SERVED",
         "text": "Xét khối chóp tam giác O.DGH. độ dài OD = 12a. độ dài DH = 9a. đường cao OD vuông góc với (DGH). đáy DGH là tam giác vuông tại đỉnh D. độ dài DG = 7a√2. Xác định góc giữa đường thẳng OH và mặt phẳng (DGH)."},
        {"case_id": "P12D-R02_circum_right_prism_4", "source": "EXPOSED_P11_HOLDOUT", "category": "CURVED_WORDING_UNSUPPORTED_residual", "expected_status": "SERVED",
         "text": "Xét hình lăng trụ đứng EGH.E'G'H' có đáy EGH là tam giác vuông tại E, EG = 8, EH = 9 và EE' = 11. Mặt cầu (C) ngoại tiếp lăng trụ EGH.E'G'H'. Tính bán kính mặt cầu (C)."},
        {"case_id": "P12D-R03_circum_right_prism_10", "source": "EXPOSED_P11_HOLDOUT", "category": "WIRE_V2_REJECTED_s2_residual", "expected_status": "SERVED",
         "text": "Trong không gian, xét hình lăng trụ đứng MPR.M'P'R' có tam giác đáy MPR vuông tại đỉnh M, MP = 6, MR = 7 và MM' = 9. Gọi (T) là mặt cầu ngoại tiếp lăng trụ MPR.M'P'R'. Xác định bán kính mặt cầu (T)."},
        {"case_id": "P12D-R04_undef_plane_3", "source": "EXPOSED_P11_HOLDOUT", "category": "S4_WIRE_V2_REJECTED_neg", "expected_status": "REFUSED",
         "text": "Trong không gian, cho hình chóp S.PRTM có đáy là hình vuông cạnh 8a. SP vuông góc đáy và SP = 7a. Tìm mặt cắt của khối chóp với mặt phẳng (D1)."},
        {"case_id": "P12D-R05_undef_plane_6", "source": "EXPOSED_P11_HOLDOUT", "category": "S4_WIRE_V2_REJECTED_neg", "expected_status": "REFUSED",
         "text": "Bài toán cho hình chóp O.DEGH có đáy là hình vuông cạnh 5a. OD vuông góc đáy và OD = 6a. Tìm mặt cắt của khối chóp với mặt phẳng (G1)."},
        {"case_id": "P12D-R06_ambig_mid_1", "source": "EXPOSED_P11_HOLDOUT", "category": "S4_WIRE_V2_REJECTED_neg", "expected_status": "REFUSED",
         "text": "Bài toán cho tứ diện Q.EGH có đáy là tam giác vuông cạnh góc vuông 8a. QE = 6a vuông góc đáy. Gọi K1 là trung điểm rồi dựng điểm K1."},
        # Prefix & wording probes from §9.F1
        {"case_id": "P12D-P01_cho_truoc", "source": "F1_PREFIX_PROBE", "category": "prefix_cho_truoc", "expected_status": "SERVED",
         "text": "Cho trước hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với (ABCD) và SA = 4a. Tính thể tích khối chóp S.ABCD."},
        {"case_id": "P12D-P02_xet_bai_toan_cho", "source": "F1_PREFIX_PROBE", "category": "prefix_xet_bai_toan_cho", "expected_status": "SERVED",
         "text": "Xét bài toán cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a và AA' = 5a. Tính thể tích khối lăng trụ đó."},
        {"case_id": "P12D-P03_gia_su_khi_do", "source": "F1_PREFIX_PROBE", "category": "prefix_gia_su_khi_do", "expected_status": "SERVED",
         "text": "Giả sử hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 4a và đường cao SO = 6a với O là tâm đáy. Khi đó hãy tính khoảng cách từ O đến mặt phẳng (SCD)."},
        {"case_id": "P12D-P04_v_apex", "source": "F1_PREFIX_PROBE", "category": "apex_V_notation", "expected_status": "SERVED",
         "text": "Cho hình chóp V.ABCD có đáy ABCD là hình vuông cạnh 4a, VA vuông góc với (ABCD) và VA = 5a. Tính góc giữa VC và mặt phẳng (ABCD)."},
        {"case_id": "P12D-P05_biet_rang_cho_hinh", "source": "F1_PREFIX_PROBE", "category": "prefix_cho_hinh_biet_rang", "expected_status": "SERVED",
         "text": "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 2a. Biết rằng M là trung điểm của BB'. Tính khoảng cách từ B đến mặt phẳng (A'MD')."},
        {"case_id": "P12D-P06_regular_tetra_no_num", "source": "WSC_PROBE", "category": "no_numeric_regular_tetra", "expected_status": "SERVED",
         "text": "Cho tứ diện ABCD đều. Xác định góc giữa hai đường thẳng AB và CD."},
        # Midpoint construction & no-number probes
        {"case_id": "P12D-M01_midpoint_only_with_len", "source": "SS2_MISSING_GOAL_REF", "category": "midpoint_construction_dc_gap", "expected_status": "SERVED",
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 6a. Gọi M là trung điểm của SC. Dựng điểm M."},
        {"case_id": "P12D-M02_unit_sim_dist_cube", "source": "WSC_PROBE", "category": "unit_similarity_cube", "expected_status": "SERVED",
         "text": "Cho hình lập phương ABCD.A'B'C'D'. Tính góc giữa đường thẳng AC' và mặt phẳng (ABCD)."},
    ]
    (inputs_dir / "phase12-development-diagnostic.json").write_text(json.dumps({"schema": "p12-dev-diagnostic/1", "classification": "EXPOSED_DIAGNOSTIC_DEVELOPMENT", "cases": diag}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Brand-new 24-case THPT live acceptance set (locked before HTTP fix / before browser run)
    live_cases = [
        # 1-4: Parser-only fast path
        {"case_id": "P12L-PAR-01", "stratum": "parser_only", "expected_status": "SERVED", "expected_route_family": "LOCAL_PARSER",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp M.NPQR có đáy NPQR là hình vuông cạnh 4a, MN vuông góc với (NPQR) và MN = 6a. Tính khoảng cách từ N đến mặt phẳng (MPR).",
         "expected": {"solid": "M.NPQR", "entities": ["M", "N", "P", "Q", "R"], "premises": ["square(NPQR,4a)", "perp(MN,(NPQR))", "len(MN,6a)"], "goals": ["distance(N,(MPR))"], "witnesses": ["foot_on_(MPR)", "segment_perp"]}},
        {"case_id": "P12L-PAR-02", "stratum": "parser_only", "expected_status": "SERVED", "expected_route_family": "LOCAL_PARSER",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a và AA' = 5a. Tính góc giữa đường thẳng A'C và mặt phẳng (ABC).",
         "expected": {"solid": "ABC.A'B'C'", "entities": ["A", "B", "C", "A'", "B'", "C'"], "premises": ["right_prism", "right_angle(A)", "len(AB,3a)", "len(AC,4a)", "len(AA',5a)"], "goals": ["angle(A'C,(ABC))"], "witnesses": ["projection_C_A'C", "right_triangle_CAA'"]}},
        {"case_id": "P12L-PAR-03", "stratum": "parser_only", "expected_status": "SERVED", "expected_route_family": "LOCAL_PARSER",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho tứ diện D.EFG có đáy EFG là tam giác vuông tại E, EF = 5a, EG = 8a, DE vuông góc với (EFG) và DE = 9a. Tính thể tích khối tứ diện D.EFG.",
         "expected": {"solid": "D.EFG", "entities": ["D", "E", "F", "G"], "premises": ["right_angle(E)", "len(EF,5a)", "len(EG,8a)", "perp(DE,(EFG))", "len(DE,9a)"], "goals": ["volume(D.EFG)"], "witnesses": ["base_area_EFG", "height_DE"]}},
        {"case_id": "P12L-PAR-04", "stratum": "parser_only", "expected_status": "SERVED", "expected_route_family": "LOCAL_PARSER",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp K.UVWT có đáy UVWT là hình chữ nhật với UV = 6a, UT = 8a, KU vuông góc với (UVWT) và KU = 10a. Tính thể tích khối chóp K.UVWT.",
         "expected": {"solid": "K.UVWT", "entities": ["K", "U", "V", "W", "T"], "premises": ["rectangle(UVWT)", "len(UV,6a)", "len(UT,8a)", "perp(KU,(UVWT))", "len(KU,10a)"], "goals": ["volume(K.UVWT)"], "witnesses": ["base_UVWT", "height_KU"]}},

        # 5-14: Truly SLM-escalated THPT realistic problems
        {"case_id": "P12L-SLM-01", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI).",
         "expected": {"solid": "O.MNP", "entities": ["O", "M", "N", "P", "I"], "premises": ["perp(OM,(MNP))", "len(OM,3a/2)", "right_angle(M)", "len(MN,a√3)", "len(MP,2a)", "midpoint(I,NP)"], "goals": ["distance(M,(ONI))"], "witnesses": ["midpoint_I", "foot_on_(ONI)"]}},
        {"case_id": "P12L-SLM-02", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Xét khối chóp S.ABCD với đáy ABCD là hình vuông có cạnh bằng 2a. Cạnh bên SA = 2a√3 và vuông góc với mặt đáy (ABCD). Gọi H là hình chiếu vuông góc của A lên cạnh SB, đồng thời gọi K là trung điểm của đoạn thẳng SD. Xác định khoảng cách từ điểm H đến mặt phẳng (ABCD).",
         "expected": {"solid": "S.ABCD", "entities": ["S", "A", "B", "C", "D", "H", "K"], "premises": ["square(ABCD,2a)", "len(SA,2a√3)", "perp(SA,(ABCD))", "proj(H,A,SB)", "midpoint(K,SD)"], "goals": ["distance(H,(ABCD))"], "witnesses": ["foot_H_on_SB", "midpoint_K", "proj_H_to_base"]}},
        {"case_id": "P12L-SLM-03", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Bài toán cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 4a. Biết PE vuông góc với (EFGH) và góc giữa đường thẳng PG với mặt phẳng (EFGH) bằng 45°. Tìm thể tích khối chóp P.EFGH.",
         "expected": {"solid": "P.EFGH", "entities": ["P", "E", "F", "G", "H"], "premises": ["square(EFGH,4a)", "perp(PE,(EFGH))", "angle(PG,(EFGH),45deg)"], "goals": ["volume(P.EFGH)"], "witnesses": ["angle_PG_EG", "height_PE"]}},
        {"case_id": "P12L-SLM-04", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Trong không gian, xét hình lập phương DEFG.D'E'F'G' có cạnh bằng 6a. Gọi Q là trung điểm của DD'. Tính khoảng cách giữa hai đường thẳng chéo nhau EQ và F'G' và tính góc giữa D'F với mặt phẳng (DEFG).",
         "expected": {"solid": "DEFG.D'E'F'G'", "entities": ["D", "E", "F", "G", "D'", "E'", "F'", "G'", "Q"], "premises": ["cube(6a)", "midpoint(Q,DD')"], "goals": ["distance(EQ,F'G')", "angle(D'F,(DEFG))"], "witnesses": ["skew_perp_segment", "proj_D'F_DF"]}},
        {"case_id": "P12L-SLM-05", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho khối lăng trụ đứng UVW.U'V'W' có tam giác UVW cân tại U với UV = UW = 5a, góc ở đỉnh tại U bằng 120°, và cạnh bên UU' = 4a. Tính thể tích khối lăng trụ và diện tích thiết diện khi cắt khối bởi mặt phẳng (U'VW).",
         "expected": {"solid": "UVW.U'V'W'", "entities": ["U", "V", "W", "U'", "V'", "W'"], "premises": ["right_prism", "len(UV,5a)", "len(UW,5a)", "angle(VUW,120deg)", "len(UU',4a)"], "goals": ["volume(UVW.U'V'W')", "section_area((U'VW))"], "witnesses": ["section_triangle_U'VW", "prism_volume"]}},
        {"case_id": "P12L-SLM-06", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Xét hình nón có đỉnh I, chiều cao h = 8a và bán kính đáy r = 6a. Mặt phẳng chứa trục cắt hình nón theo thiết diện là tam giác đều hay tam giác cân? Hãy tính diện tích thiết diện qua trục và thể tích khối nón đó.",
         "expected": {"solid": "cone(I,h=8a,r=6a)", "entities": ["I"], "premises": ["cone", "height=8a", "radius=6a"], "goals": ["axial_section_area", "volume"], "witnesses": ["axial_triangle", "cone_height_radius"]}},
        {"case_id": "P12L-SLM-07", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Một hình trụ tròn xoay có chiều cao h = 10a và bán kính đáy r = 3a. Hãy tính diện tích xung quanh và thể tích của khối trụ đã cho.",
         "expected": {"solid": "cylinder(h=10a,r=3a)", "entities": [], "premises": ["cylinder", "height=10a", "radius=3a"], "goals": ["lateral_area", "volume"], "witnesses": ["cylinder_shell", "base_circles"]}},
        {"case_id": "P12L-SLM-08", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, cạnh AB = 6a, BC = 8a, SA vuông góc với (ABC) và SA = 10a. Gọi (T) là mặt cầu ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (T).",
         "expected": {"solid": ["S.ABC", "(T)"], "entities": ["S", "A", "B", "C"], "premises": ["right_angle(B)", "len(AB,6a)", "len(BC,8a)", "perp(SA,(ABC))", "len(SA,10a)", "circumscribes((T),S.ABC)"], "goals": ["radius((T))"], "witnesses": ["circumcenter", "sphere_shell"]}},
        {"case_id": "P12L-SLM-09", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Trong không gian, cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 3a, MQ = 4a, MM' = 12a. Tính góc giữa hai mặt phẳng (M'NP) và (MNPQ).",
         "expected": {"solid": "MNPQ.M'N'P'Q'", "entities": ["M", "N", "P", "Q", "M'", "N'", "P'", "Q'"], "premises": ["cuboid", "len(MN,3a)", "len(MQ,4a)", "len(MM',12a)"], "goals": ["angle((M'NP),(MNPQ))"], "witnesses": ["dihedral_inter_line_NP", "height_M'M"]}},
        {"case_id": "P12L-SLM-10", "stratum": "slm_escalated", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'.",
         "expected": {"solid": "ABC.A'B'C'", "entities": ["A", "B", "C", "A'", "B'", "C'", "H"], "premises": ["oblique_prism", "equilateral(ABC,4a)", "midpoint(H,AB)", "perp(A'H,(ABC))", "len(A'H,6a)"], "goals": ["volume(ABC.A'B'C')"], "witnesses": ["midpoint_H", "altitude_A'H"]}},

        # 15-16: Normalizer / recovery wording variations
        {"case_id": "P12L-REC-01", "stratum": "normalizer_recovery", "expected_status": "SERVED", "expected_route_family": "LOCAL_RECOVERY_OR_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Giả sử ta có khối chóp T.KLMN với đáy KLMN là hình vuông có cạnh 5a; đường thẳng TK vuông góc với mặt phẳng đáy (KLMN) và TK = 12a. Khi đó xác định khoảng cách từ K đến mặt phẳng (TLM).",
         "expected": {"solid": "T.KLMN", "entities": ["T", "K", "L", "M", "N"], "premises": ["square(KLMN,5a)", "perp(TK,(KLMN))", "len(TK,12a)"], "goals": ["distance(K,(TLM))"], "witnesses": ["proj_K_on_TL", "perp_KH"]}},
        {"case_id": "P12L-REC-02", "stratum": "normalizer_recovery", "expected_status": "SERVED", "expected_route_family": "LOCAL_RECOVERY_OR_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh P'Q', J là trung điểm cạnh Q'R'. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P, I, J.",
         "expected": {"solid": "PQRS.P'Q'R'S'", "entities": ["P", "Q", "R", "S", "P'", "Q'", "R'", "S'", "I", "J"], "premises": ["cube(4a)", "midpoint(I,P'Q')", "midpoint(J,Q'R')"], "goals": ["section_area((PIJ))"], "witnesses": ["midpoints_I_J", "closed_section_polygon"]}},

        # 17-20: Construction-only & no-concrete-number simulation
        {"case_id": "P12L-CON-01", "stratum": "construction_only_no_numeric", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Xét khối chóp I.EFGH có đáy EFGH là hình vuông cạnh 6a, IE vuông góc với (EFGH) và IE = 8a. Gọi M là trung điểm của cạnh IG. Dựng thiết diện của khối chóp khi cắt bởi mặt phẳng đi qua E, F và M.",
         "expected": {"solid": "I.EFGH", "entities": ["I", "E", "F", "G", "H", "M"], "premises": ["square(EFGH,6a)", "perp(IE,(EFGH))", "len(IE,8a)", "midpoint(M,IG)"], "goals": ["construct_plane_section((EFM))"], "witnesses": ["midpoint_M", "closed_section_polygon"]}},
        {"case_id": "P12L-CON-02", "stratum": "construction_only_no_numeric", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho khối lăng trụ đứng DEG.D'E'G' có đáy DEG là tam giác vuông tại D, DE = 6a, DG = 8a và DD' = 10a. Gọi K là trung điểm của D'G'. Dựng giao tuyến của hai mặt phẳng (DEG) và (E'DK).",
         "expected": {"solid": "DEG.D'E'G'", "entities": ["D", "E", "G", "D'", "E'", "G'", "K"], "premises": ["right_prism", "right_angle(D)", "len(DE,6a)", "len(DG,8a)", "len(DD',10a)", "midpoint(K,D'G')"], "goals": ["construct_intersection_line((DEG),(E'DK))"], "witnesses": ["intersection_line", "midpoint_K"]}},
        {"case_id": "P12L-CON-03", "stratum": "construction_only_no_numeric", "expected_status": "SERVED", "expected_route_family": "LOCAL_PARSER_OR_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình lập phương DEFG.D'E'F'G'. Không cần cho độ dài cạnh, hãy xác định góc giữa hai đường thẳng DF' và D'E'.",
         "expected": {"solid": "DEFG.D'E'F'G'", "entities": ["D", "E", "F", "G", "D'", "E'", "F'", "G'"], "premises": ["cube"], "goals": ["angle(DF',D'E')"], "witnesses": ["SIMILARITY_SCALE_ILLUSTRATIVE", "angle_construction"]}},
        {"case_id": "P12L-CON-04", "stratum": "construction_only_no_numeric", "expected_status": "SERVED", "expected_route_family": "LOCAL_SLM",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Gọi P là trung điểm của SB, Q là trung điểm của SC. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua A song song với PQ và vuông góc với SD.",
         "expected": {"solid": "S.ABCD", "entities": ["S", "A", "B", "C", "D", "P", "Q"], "premises": ["square(ABCD,4a)", "perp(SA,(ABCD))", "len(SA,6a)", "midpoint(P,SB)", "midpoint(Q,SC)"], "goals": ["construct_plane_section(constrained)"], "witnesses": ["midpoints_PQ", "constrained_section"]}},

        # 21-24: Hard Negatives
        {"case_id": "P12L-NEG-01_missing_height", "stratum": "hard_negative", "expected_status": "REFUSED", "expected_route_family": "ANY_SAFE_REFUSAL",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ.",
         "expected": {"solid": "S.MNPQ", "expected_refusal_category": "MISSING_DIMENSION", "must_not_serve": True}},
        {"case_id": "P12L-NEG-02_contradictory_right_tri", "stratum": "hard_negative", "expected_status": "REFUSED", "expected_route_family": "ANY_SAFE_REFUSAL",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho tứ diện S.EFG có đáy EFG là tam giác vuông tại E, EF = 6a, EG = 8a, FG = 5a, SE vuông góc với (EFG) và SE = 7a. Tính thể tích tứ diện S.EFG.",
         "expected": {"solid": "S.EFG", "expected_refusal_category": "INCONSISTENT_FACTS", "must_not_serve": True}},
        {"case_id": "P12L-NEG-03_ambiguous_midpoint", "stratum": "hard_negative", "expected_status": "REFUSED", "expected_route_family": "ANY_SAFE_REFUSAL",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 5a. Gọi M là trung điểm rồi tính khoảng cách từ M đến (SBC).",
         "expected": {"solid": "S.ABCD", "expected_refusal_category": "AMBIGUOUS_FACT", "must_not_serve": True}},
        {"case_id": "P12L-NEG-04_out_of_scope_frustum", "stratum": "hard_negative", "expected_status": "REFUSED", "expected_route_family": "ANY_SAFE_REFUSAL",
         "adjudication_status": "HUMAN_REVIEW_PENDING",
         "text": "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 3a và 6a, chiều cao bằng 4a. Tính thể tích khối nón cụt đó.",
         "expected": {"solid": "cone_frustum", "expected_refusal_category": "OUT_OF_SCOPE", "must_not_serve": True}},
    ]

    overlap = check_nonoverlap(live_cases)
    assert overlap["exact_or_norm_overlap_with_p9_p10_p11"] == 0, overlap
    assert overlap["skeleton_overlap_with_p9_p10_p11"] == 0, overlap
    assert overlap["internal_duplicates"] == 0, overlap

    lock_payload = {
        "schema": "p12-live-acceptance-lock/1",
        "adjudication_status": "HUMAN_REVIEW_PENDING",
        "count": len(live_cases),
        "non_overlap_verified": overlap,
        "cases": live_cases,
    }
    lock_txt = json.dumps(lock_payload, ensure_ascii=False, indent=2) + "\n"
    lock_path = inputs_dir / "phase12-live-acceptance.lock.json"
    lock_path.write_text(lock_txt, encoding="utf-8")
    lock_sha = hashlib.sha256(lock_txt.encode("utf-8")).hexdigest()
    return {"diag": diag, "live_count": len(live_cases), "overlap": overlap, "live_lock_sha256": lock_sha}


def run_pre_fix_diagnosis(diag_cases: list[dict[str, Any]]) -> dict[str, Any]:
    from fastapi.testclient import TestClient
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.hybrid_offline import hybrid_offline_policy
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE
    from app.ai.local_slm_runtime import LocalSlmRuntime, resolve_local_slm_model_spec
    from app.main import app

    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    spec = resolve_local_slm_model_spec("p11-r2-mixed-q5_k_m")

    # 1. Check current HTTP /api/analyze vs direct route on a guaranteed SLM escalation case
    client = TestClient(app)
    client.post("/api/auth/register", json={"email": "diag_pre@test.local", "displayName": "Diag Pre", "password": "Password123!"})
    r_health = client.get("/api/health").json()
    r_diag_rt = client.get("/api/diagnostics/runtime").json()

    # Check P12D-R01 via HTTP (before fixing hybrid_offline.py) vs direct route_text_input_local_slm
    http_probe_r01 = client.post("/api/analyze", json={"input": {"type": "text", "content": diag_cases[0]["text"]}}).json()
    http_probe_p02 = client.post("/api/analyze", json={"input": {"type": "text", "content": diag_cases[7]["text"]}}).json()

    rt = LocalSlmRuntime(cache_dir=Path(r"C:\tmp\axo-slm"), parallel_slots=1, threads=4)
    direct_rows = []
    try:
        for row in diag_cases:
            t0 = time.perf_counter()
            out = route_text_input_local_slm(
                row["text"],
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
            tel = out.telemetry
            direct_rows.append({
                "case_id": row["case_id"],
                "source": row["source"],
                "category": row["category"],
                "expected_status": row["expected_status"],
                "status": out.status,
                "chosen_route": getattr(tel, "chosen_route", None),
                "local_parse_status": getattr(tel, "local_parse_status", None),
                "refusal_code": ref.get("code") or env.get("reason_code"),
                "refusal_detail": ref.get("detail"),
                "dc_attached": bool(env.get("alternative_plans")),
                "dc_transient_status": dc.get("status") if isinstance(dc, dict) else None,
                "e2e_ms": dt_ms,
            })
    finally:
        rt.shutdown()

    return {
        "schema": "p12-pre-fix-diagnosis/1",
        "http_pre_fix_observations": {
            "health_local_ai": r_health.get("localAi"),
            "diagnostics_extraction_mode": r_diag_rt.get("extraction_mode"),
            "http_probe_r01_status": (http_probe_r01.get("route_d") or {}).get("status"),
            "http_probe_r01_refusal": ((http_probe_r01.get("route_d") or {}).get("refusal") or {}).get("code"),
            "http_probe_p02_status": (http_probe_p02.get("route_d") or {}).get("status"),
            "http_probe_p02_refusal": ((http_probe_p02.get("route_d") or {}).get("refusal") or {}).get("code"),
        },
        "direct_p11_r2_rows": direct_rows,
    }


def main() -> None:
    meta = write_locked_inputs()
    pre = run_pre_fix_diagnosis(meta["diag"])
    (RUN_P12 / "PRE_FIX_DIAGNOSIS.json").write_text(json.dumps(pre, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(SCRATCH, ignore_errors=True)
    print("LOCK_SHA=", meta["live_lock_sha256"])
    print("OVERLAP=", meta["overlap"])
    print("HTTP_PRE_FIX=", json.dumps(pre["http_pre_fix_observations"], ensure_ascii=False))
    for r in pre["direct_p11_r2_rows"]:
        print(f"  {r['case_id']:32s} exp={r['expected_status']:7s} got={r['status']:7s} route={str(r['chosen_route']):26s} reason={r['refusal_code']}")


if __name__ == "__main__":
    main()
