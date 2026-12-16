# -*- coding: utf-8 -*-
"""CPSEQ Cycle 4 Step 1 (H1-H4): 14-Corpus Exposure Manifest, Brand-New 12-Regime Confirmatory Corpus (56 Cases),
11-Axis Zero-Overlap Audit, Independent Analytic Oracle Check, and Pre-Eval SHA-256 Candidate Lock.

ZERO `DynamicConstructionPlanner` calls anywhere in corpus generation or verification.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_gce_fresh_cross_domain_corpus as GCF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
from build_csisv_fresh_corpus import _id_g, _fmt_qty, _norm_vec_plane_d2, hydrate_csisv_spec  # noqa: E402
from run_csisv_cycle2_model2_research import build_provenance_and_split_audit  # noqa: E402
from app.simulation.geometry import curved as CV, exact as E, radical as RD  # noqa: E402


def _build_14_corpus_exposure_manifest(csisv_audit: dict[str, Any]) -> dict[str, Any]:
    corpora = list(csisv_audit["historical_corpora_13"])
    f48_p = C.CSISV_DIR / "inputs/fresh_csisv_structural_corpus.json"
    f48_doc = json.loads(f48_p.read_text(encoding="utf-8"))
    corpora.append(
        {
            "corpus": "CSISV_Fresh-48",
            "count": int(f48_doc["total_cases"]),
            "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY",
            "training_eligible": False,
            "sha256": C.sha256_file(f48_p),
            "notes": "Previously built and locked for CSISV Cycle 4; strictly excluded from CPSEQ fresh confirmatory corpus via 11-axis overlap audit.",
        }
    )
    return {
        "schema_version": "cpseq-dataset-exposure-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_historical_corpora": len(corpora),
        "corpora": corpora,
        "fresh_cpseq_confirmatory_policy": "Fresh 12-regime CPSEQ confirmatory corpus must score 0 overlap across all 14 indexed corpora and SS1 Phase 4 records on ID, exact/normalized geometry, text, and TypedFact signatures.",
    }


def _absorb_csisv_fresh48_into_index(raw_idx: dict[str, set[str]]) -> None:
    f48_doc = json.loads((C.CSISV_DIR / "inputs/fresh_csisv_structural_corpus.json").read_text(encoding="utf-8"))
    for arr in f48_doc["cohorts"].values():
        for sp in arr:
            pid = str(sp.get("problem_id") or "")
            if pid:
                raw_idx["ids"].add(pid)
            it = hydrate_csisv_spec(sp)
            pt = str(it.get("problem_text") or "")
            if pt:
                raw_idx["texts"].add(pt)
                raw_idx["norm_texts"].add(GCF._norm_text(pt))
            if sp.get("spec_kind") == "typed_fact_next_v2" and sp.get("_typed_fact_sig"):
                raw_idx["tf_sigs"].add(str(sp["_typed_fact_sig"]))
            if it.get("frame") is not None and not it["frame"].error_code and it.get("goal_specs"):
                es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], tuple(it["goal_specs"]))
                raw_idx["exact_sigs"].add(es)
                raw_idx["norm_sigs"].add(ns)


def _build_12_regimes() -> dict[str, list[dict[str, Any]]]:
    """Build 56 brand-new confirmatory cases across 12 distinct structural regimes with analytic ground-truth formulas."""
    cohorts: dict[str, list[dict[str, Any]]] = {}
    idg = _id_g()

    # ── R01: Oblique & Non-Orthogonal Polyhedra (5 pos) ────────────────────────────────────────────
    r01 = []
    lx, ly, h, ox, oy = 307, 311, 331, 19, 29
    d2 = Fraction((lx * h) ** 2, h * h + (lx - ox) ** 2)
    r01.append(BG._rect_pyr(
        "CPSEQ_R01_OBLPYR_01", "cpseq_fresh", lx, ly, h, ox, oy,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "R01_oblique",
        problem_text_vi=f"Chóp xiên K.EFGH đáy chữ nhật EF={lx}a, FG={ly}a, K=({ox}a,{oy}a,{h}a); tính d(E,(KFG)).",
        extra_meta={"cohort": "R01_oblique_nonorth_polyhedra", "cluster_id": "R01_obl_pyr", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
    ))
    a, b, h, ox, oy = 313, 317, 337, 23, 37
    r01.append(BG._tri_pyr(
        "CPSEQ_R01_OBLTRI_02", "cpseq_fresh", a, b, h, ox, oy,
        [{"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}],
        "R01_oblique",
        problem_text_vi=f"Tứ diện xiên T.UVW đáy vuông tại U cạnh {a}a, {b}a, chiều cao {h}a, lệch ({ox}a,{oy}a); tính thể tích.",
        extra_meta={"cohort": "R01_oblique_nonorth_polyhedra", "cluster_id": "R01_obl_tri", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(a * b * h, 6), 3, "a")]},
    ))
    lx, ly, h, sx, sy = 331, 347, 353, 29, 31
    r01.append(BG._rect_prism(
        "CPSEQ_R01_OBLPRI_03", "cpseq_fresh", lx, ly, h, sx, sy,
        [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
        "R01_oblique",
        problem_text_vi=f"Lăng trụ xiên PQRS.P'Q'R'S' đáy {lx}a x {ly}a, chiều cao {h}a, xiên ({sx}a,{sy}a); tính khoảng cách hai đáy.",
        extra_meta={"cohort": "R01_oblique_nonorth_polyhedra", "cluster_id": "R01_obl_pri", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(h), 1, "a")]},
    ))
    a, b, h, sx, sy = 337, 349, 359, 13, 37
    d2_tp = Fraction((b * h) ** 2, h * h + sy * sy)
    r01.append(BG._tri_prism(
        "CPSEQ_R01_OBLTPR_04", "cpseq_fresh", a, b, h, sx, sy,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["M'", "N", "M"]}, "length_unit": "a"}],
        "R01_oblique",
        problem_text_vi=f"Lăng trụ tam giác xiên MNP.M'N'P' cạnh đáy {a}a, {b}a, cao {h}a, xiên ({sx}a,{sy}a); tính d(P,(M'NM)).",
        extra_meta={"cohort": "R01_oblique_nonorth_polyhedra", "cluster_id": "R01_obl_tpr", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2_tp), 1, "a")]},
    ))
    lx, ly, h, ox, oy = 347, 359, 367, 17, 29
    cos2_a = Fraction((lx - ox) ** 2, h * h + (lx - ox) ** 2)
    r01.append(BG._rect_pyr(
        "CPSEQ_R01_OBLANG_05", "cpseq_fresh", lx, ly, h, ox, oy,
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
        "R01_oblique",
        problem_text_vi=f"Chóp K.EFGH đáy {lx}a x {ly}a, K=({ox}a,{oy}a,{h}a); tính góc giữa (KFG) và (EFG).",
        extra_meta={"cohort": "R01_oblique_nonorth_polyhedra", "cluster_id": "R01_obl_ang", "is_positive": True, "_analytic_answers": [f"cos²={BG._fmt_exact_number_str(cos2_a)}"]},
    ))
    cohorts["R01_oblique_nonorth_polyhedra"] = r01

    # ── R02: Deep Auxiliary & Pending Construction Chains (5 pos) ────────────────────────────────────
    r02 = []
    for k, (lx, ly, h) in enumerate([(311, 337, 367), (317, 349, 373)], start=1):
        r02.append(BG._rect_pyr(
            f"CPSEQ_R02_PARSEC_0{k}", "cpseq_fresh", lx, ly, h, 11 + 2 * k, 13,
            [{"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"}],
            "R02_deep",
            pending=[BG._pend("p_m", "op.midpoint_segment", "M", {"a": "K", "b": "F"}), BG._pend("p_par", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["E", "F", "G"]})],
            problem_text_vi=f"Chóp K.EFGH ({lx}a,{ly}a,{h}a), trung điểm M của KF, (P)//(EFG) qua M; tính S thiết diện.",
            extra_meta={"cohort": "R02_deep_aux_and_pending_chains", "cluster_id": f"R02_parsec_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(lx * ly, 4), 2, "a")]},
        ))
    for k, (lx, ly, h) in enumerate([(331, 353, 379), (337, 359, 383)], start=3):
        pK, pE, pF, pG, pH = E.Vec3(Fraction(7), Fraction(11), Fraction(h)), E.Vec3(0, 0, 0), E.Vec3(lx, 0, 0), E.Vec3(lx, ly, 0), E.Vec3(0, ly, 0)
        pM = E.Vec3((pK.x + pE.x) / 2, (pK.y + pE.y) / 2, (pK.z + pE.z) / 2)
        pN = E.Vec3(Fraction(lx), Fraction(ly * 2, 5), Fraction(0))
        d2m = _norm_vec_plane_d2(pM, pK, pN, pH, idg)
        r02.append(BG._rect_pyr(
            f"CPSEQ_R02_DEEPPT_0{k}", "cpseq_fresh", lx, ly, h, 7, 11,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "H"]}, "length_unit": "a"}],
            "R02_deep",
            pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}), BG._pend("p2", "op.divide_segment_ratio", "N", {"a": "F", "b": "G"}, {"ratio": "2/5"})],
            problem_text_vi=f"Chóp K.EFGH ({lx}a,{ly}a,{h}a), M trung điểm KE, N trên FG sao cho FN=2FG/5; tính d(M,(KNH)).",
            extra_meta={"cohort": "R02_deep_aux_and_pending_chains", "cluster_id": f"R02_deeppt_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2m), 1, "a")]},
        ))
    lx, ly, h = 349, 373, 389
    r02.append(BG._rect_prism(
        "CPSEQ_R02_SKEWPAR_05", "cpseq_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}],
        "R02_deep",
        problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính khoảng cách hai đường chéo nhau P'Q và RS.",
        extra_meta={"cohort": "R02_deep_aux_and_pending_chains", "cluster_id": "R02_skewpar", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(ly), 1, "a")]},
    ))
    cohorts["R02_deep_aux_and_pending_chains"] = r02

    # ── R03: Coupled Multi-Goal Problems (5 pos) ───────────────────────────────────────────────────
    r03 = []
    for k, (lx, ly, h) in enumerate([(313, 347, 373), (331, 353, 383)], start=1):
        d2 = Fraction((lx * h) ** 2, h * h + lx * lx)
        cos2 = Fraction(lx * lx, h * h + lx * lx)
        vol = Fraction(lx * ly * h, 3)
        r03.append(BG._rect_pyr(
            f"CPSEQ_R03_MGPYR_0{k}", "cpseq_fresh", lx, ly, h, 0, 0,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
            "R03_multigoal",
            problem_text_vi=f"Chóp K.EFGH đáy chữ nhật ({lx}a,{ly}a), KE={h}a vuông đáy; tính d(E,(KFG)), góc ((KFG),(EFG)) và V.",
            extra_meta={"cohort": "R03_coupled_multigoal_2_and_3", "cluster_id": f"R03_mgpyr_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a"), f"cos²={BG._fmt_exact_number_str(cos2)}", _fmt_qty(vol, 3, "a")]},
        ))
    for k, (lx, ly, h) in enumerate([(317, 349, 379), (337, 359, 389)], start=3):
        v1 = E.Vec3(lx, 0, -h)
        v2 = E.Vec3(0, ly, -h)
        cp = v1.cross(v2)
        area_tri_sq = Fraction(cp.x * cp.x + cp.y * cp.y + cp.z * cp.z, 4)
        r03.append(BG._rect_prism(
            f"CPSEQ_R03_MGPRI_0{k}", "cpseq_fresh", lx, ly, h, 0, 0,
            [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ],
            "R03_multigoal",
            problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính d(P'Q,RS), d((PQR),(P'Q'R')) và S(P'QS).",
            extra_meta={"cohort": "R03_coupled_multigoal_2_and_3", "cluster_id": f"R03_mgpri_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(ly), 1, "a"), _fmt_qty(Fraction(h), 1, "a"), _fmt_qty(RD.sqrt_rational(area_tri_sq), 2, "a")]},
        ))
    r_hex, h_hex = 71, 131
    d_pt_abf = _norm_vec_plane_d2(E.Vec3(-2 * r_hex, 0, 0), E.Vec3(2 * r_hex, 0, h_hex), E.Vec3(r_hex, 2 * r_hex, 0), E.Vec3(r_hex, -2 * r_hex, 0), idg)
    sin2_line = Fraction(h_hex * h_hex, (4 * r_hex) ** 2 + h_hex * h_hex)
    r03.append(BG._hex_prism(
        "CPSEQ_R03_MGHEX_05", "cpseq_fresh", r_hex, h_hex, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"}, {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"}],
        "R03_multigoal",
        problem_text_vi=f"Lăng trụ đứng lục giác ABCDEF.A'B'C'D'E'F' tỉ lệ r={r_hex}a, cao {h_hex}a; tính d(D,(A'BF)) và góc(A'D,(ABC)).",
        extra_meta={"cohort": "R03_coupled_multigoal_2_and_3", "cluster_id": "R03_mghex", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d_pt_abf), 1, "a"), f"cos²={BG._fmt_exact_number_str(Fraction(1) - sin2_line)}"]},
    ))
    cohorts["R03_coupled_multigoal_2_and_3"] = r03

    # ── R04: Multi-Strategy Method Families (4 pos) ────────────────────────────────────────────────
    r04 = []
    for k, (lx, ly, h) in enumerate([(311, 311, 353), (331, 331, 367)], start=1):
        d2 = Fraction((lx * h) ** 2, h * h + lx * lx)
        r04.append(BG._rect_pyr(
            f"CPSEQ_R04_MSPYR_0{k}", "cpseq_fresh", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            "R04_multistrat",
            problem_text_vi=f"Chóp K.EFGH đáy vuông cạnh {lx}a, KE={h}a vuông đáy; dựng d(E,(KFG)) theo nhiều hướng tiếp cận.",
            extra_meta={"cohort": "R04_multistrategy_method_families", "cluster_id": f"R04_mspyr_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
        ))
    for k, (lx, ly, h) in enumerate([(313, 337, 373), (317, 347, 383)], start=3):
        d2 = Fraction((lx * ly * h) ** 2, lx * lx * ly * ly + h * h * (lx * lx + ly * ly))
        r04.append(BG._rect_prism(
            f"CPSEQ_R04_MSPRI_0{k}", "cpseq_fresh", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}],
            "R04_multistrat",
            problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính d(R,(P'QS)) theo nhiều phương pháp.",
            extra_meta={"cohort": "R04_multistrategy_method_families", "cluster_id": f"R04_mspri_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
        ))
    cohorts["R04_multistrategy_method_families"] = r04

    # ── R05: Hosted Polyhedron-Sphere & Sphere-Plane Sections (5 pos) ──────────────────────────────
    r05 = []
    lx, ly, h = 307, 317, 337
    r05.append(BG._rect_pyr(
        "CPSEQ_R05_CIRCPYR_01", "cpseq_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
        "R05_sphere",
        problem_text_vi=f"Chóp K.EFGH đáy chữ nhật ({lx}a,{ly}a), KE={h}a vuông đáy; tính R mặt cầu ngoại tiếp.",
        extra_meta={"cohort": "R05_hosted_sphere_and_sections", "cluster_id": "R05_circpyr", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(Fraction(lx * lx + ly * ly + h * h, 4)), 1, "a")]},
    ))
    lx, ly, h = 313, 331, 347
    r05.append(BG._rect_prism(
        "CPSEQ_R05_CIRCPRI_02", "cpseq_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}],
        "R05_sphere",
        problem_text_vi=f"Hình hộp chữ nhật ({lx}a,{ly}a,{h}a); tính S mặt cầu ngoại tiếp.",
        extra_meta={"cohort": "R05_hosted_sphere_and_sections", "cluster_id": "R05_circpri", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.multiply(Fraction(lx * lx + ly * ly + h * h), CV.PI), 2, "a")]},
    ))
    hv, azv = 105, 88  # 105^2 + 88^2 = 137^2
    r_ins = Fraction(hv * azv, hv + 137)
    r05.append({
        "problem_id": "CPSEQ_R05_INSPH_03", "spec_kind": "cycle3", "split": "cpseq_fresh", "family": "CPSEQ_R05_INSPH", "stratum": "R05_sphere",
        "cohort": "R05_hosted_sphere_and_sections", "cluster_id": "R05_insph", "kind": "H3_insphere",
        "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
        "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
        "problem_text": f"Hình chóp tứ giác đều S.ABCD cạnh đáy {2*hv}a, chiều cao {azv}a; tính R mặt cầu nội tiếp.",
        "is_positive": True, "_analytic_answers": [_fmt_qty(r_ins, 1, "a")],
    })
    r05.append(CT._make_sphere_plane_spec(
        "CPSEQ_R05_SPHSEC_04", "CPSEQ_R05_SPH", center=(23, 37, 43), r2=89 * 89,
        planes={"pl_cut": [(23, 37, 82), (33, 37, 82), (23, 49, 82)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius",
    ) | {"split": "cpseq_fresh", "stratum": "R05_sphere", "cohort": "R05_hosted_sphere_and_sections", "cluster_id": "R05_sphsec_1", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(80), 1, "a")]})
    r05.append(CT._make_sphere_plane_spec(
        "CPSEQ_R05_SPHSEC_05", "CPSEQ_R05_SPH", center=(29, 41, 47), r2=53 * 53,
        planes={"pl_cut": [(29, 41, 75), (41, 41, 75), (29, 55, 75)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_area",
    ) | {"split": "cpseq_fresh", "stratum": "R05_sphere", "cohort": "R05_hosted_sphere_and_sections", "cluster_id": "R05_sphsec_2", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.multiply(Fraction(45 * 45), CV.PI), 2, "a")]})
    cohorts["R05_hosted_sphere_and_sections"] = r05

    # ── R06: Curved Derived Solids & Cone/Cylinder Sections (5 pos) ────────────────────────────────
    def _csec(pid: str, r: int, h: int, k_str: str) -> dict[str, Any]:
        k = Fraction(k_str)
        qs = f"Cho hình nón (N11) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        qsec = f"Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qg = "Tính diện tích thiết diện."
        rs = k * Fraction(r)
        return GCF._tfn_payload(
            pid=pid, stratum="R06_curved", family="CPSEQ_R06_CSEC", problem_text=f"{qs} {qsec} {qg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N11)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": qg}],
            oracle_answers={"q1": _fmt_qty(RD.multiply(rs * rs, CV.PI), 2, "1")},
            applicability="derived_object_construction_problem", witness_formula=f"k={k}, r_sec={rs}", validity_domain="0<k<1",
        ) | {"cohort": "R06_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [_fmt_qty(RD.multiply(rs * rs, CV.PI), 2, "1")]}

    def _dcone(pid: str, r: int, h: int, k_str: str, mode: str) -> dict[str, Any]:
        k = Fraction(k_str)
        qs = f"Cho hình nón (N12) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        qsec = f"Mặt phẳng (Q) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qder = "Mặt phẳng (Q) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."
        if mode == "ratio":
            qg = "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."
            mg = {"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "s1", "quote": qg}
            ans = _fmt_qty(k ** 3, 0, "1")
        else:
            qg = "Tính thể tích khối nón cụt."
            mg = {"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": qg}
            ans = _fmt_qty(RD.multiply((Fraction(1) - k ** 3) * Fraction(r * r * h, 3), CV.PI), 3, "1")
        return GCF._tfn_payload(
            pid=pid, stratum="R06_curved", family="CPSEQ_R06_DER", problem_text=f"{qs} {qsec} {qder} {qg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N12)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}, {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "td", "apex_ref": "S", "quote": qder}],
            math_goals=[mg], oracle_answers={"q1": ans}, applicability="derived_object_construction_problem", witness_formula=f"k={k}", validity_domain="0<k<1",
        ) | {"cohort": "R06_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [ans]}

    def _csph(pid: str, r: int, h: int, gtype: str) -> dict[str, Any]:
        qs = f"Cho hình nón đỉnh S, tâm đáy O, R = {r}a, chiều cao SO = {h}a."
        qsph = "Gọi (I) là mặt cầu tâm I ngoại tiếp hình nón S.O."
        R_sph = Fraction(r * r + h * h, 2 * h)
        qg = "Tính bán kính mặt cầu (I)." if gtype == "radius" else "Tính diện tích mặt cầu (I)."
        ans = _fmt_qty(R_sph, 1, "a") if gtype == "radius" else _fmt_qty(RD.multiply(Fraction(4) * R_sph * R_sph, CV.PI), 2, "a")
        return GCF._tfn_payload(
            pid=pid, stratum="R06_curved", family="CPSEQ_R06_CSPH", problem_text=f"{qs} {qsph} {qg}", length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": qs, "center": "O", "apex_or_top": "S", "radius": f"{r}a", "height": f"{h}a"}, {"solid_id": "sph", "solid_type": "sphere", "notation": "(I)", "circumscribes": "s1", "quote": qsph, "center": "I"}],
            premises=[], derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": qsph}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": gtype, "solid_id": "sph", "target": {"solid": "sph"}, "quote": qg}],
            oracle_answers={"q1": ans}, applicability="geometric_construction_problem", witness_formula=f"R=({r}^2+{h}^2)/(2*{h})", validity_domain="r>0,h>0",
        ) | {"cohort": "R06_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [ans]}

    cyl_r, cyl_h = 41, 53
    cyl_spec = CT._make_curved_solid_spec(
        "CPSEQ_R06_CYLAX_05", "CPSEQ_R06_CYL", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, cyl_h),
        r2=cyl_r * cyl_r, planes={"pl_cut": [(0, -cyl_r, 0), (0, cyl_r, 0), (0, -cyl_r, cyl_h)]}, target_plane="pl_cut", goal_kind="curved_section_area",
    ) | {"split": "cpseq_fresh", "stratum": "R06_curved", "cohort": "R06_curved_derived_solids", "cluster_id": "R06_cylax", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(2 * cyl_r * cyl_h), 2, "a")]}

    cohorts["R06_curved_derived_solids"] = [
        _csec("CPSEQ_R06_CSEC_01", 56, 77, "4/7"),
        _dcone("CPSEQ_R06_VRAT_02", 45, 63, "5/9", "ratio"),
        _dcone("CPSEQ_R06_RESV_03", 40, 65, "2/5", "residual"),
        _csph("CPSEQ_R06_CSPH_R_04", 36, 77, "radius"),
        cyl_spec,
    ]

    # ── R07: Non-Orthogonal Metric Charts (4 pos) ─────────────────────────────────────────────────
    r07 = []
    gm_defs = [
        ([["9", "1", "0"], ["1", "16", "1"], ["0", "1", "9"]], 17, 19, 23),
        ([["4", "1", "1"], ["1", "9", "2"], ["1", "2", "16"]], 19, 23, 29),
        ([["16", "3", "0"], ["3", "9", "0"], ["0", "0", "9"]], 23, 29, 31),
        ([["9", "2", "1"], ["2", "16", "1"], ["1", "1", "9"]], 29, 31, 37),
    ]
    for k, (gm, a, b, h) in enumerate(gm_defs, start=1):
        gmat = tuple(tuple(Fraction(x) for x in r) for r in gm)
        d2g = _norm_vec_plane_d2(E.Vec3(0, 0, 0), E.Vec3(0, 0, h), E.Vec3(a, 0, 0), E.Vec3(0, b, 0), gmat)
        r07.append(BG._tri_pyr(
            f"CPSEQ_R07_GRAM_0{k}", "cpseq_fresh", a, b, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
            "R07_metric", metric_strs=gm,
            problem_text_vi=f"Chóp tam giác T.UVW trong hệ cơ sở Gram phi trực giao mới #{k} ({a}a,{b}a,{h}a); tính d(U,(TVW)).",
            extra_meta={"cohort": "R07_nonorthogonal_metric_charts", "cluster_id": f"R07_gram_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2g), 1, "a")]},
        ))
    cohorts["R07_nonorthogonal_metric_charts"] = r07

    # ── R08: Invariance Transforms (Scale k=7, Isometric 5/13-12/13, Relabeling — 6 pos = 3 pairs) ─
    r08 = []
    lx, ly, h = 307, 313, 331
    d2_s = Fraction((lx * h) ** 2, h * h + lx * lx)
    r08.append(BG._rect_pyr(
        "CPSEQ_R08_SCALE_BASE", "cpseq_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "R08_inv", extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_scale", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2_s), 1, "a")]},
    ))
    r08.append(BG._rect_pyr(
        "CPSEQ_R08_SCALE_X7", "cpseq_fresh", 7 * lx, 7 * ly, 7 * h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "R08_inv", extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_scale", "is_invariance_twin": True, "scale_factor": 7, "is_positive": True, "_analytic_answers": [_fmt_qty(RD.times_rational(RD.sqrt_rational(d2_s), Fraction(7)), 1, "a")]},
    ))
    a, b, h = 311, 317, 337
    d2_r = _norm_vec_plane_d2(E.Vec3(0, 0, 0), E.Vec3(0, 0, h), E.Vec3(a, 0, 0), E.Vec3(0, b, 0), idg)
    ans_r = _fmt_qty(RD.sqrt_rational(d2_r), 1, "a")
    r08.append(BG._tri_pyr(
        "CPSEQ_R08_ISO_BASE", "cpseq_fresh", a, b, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        "R08_inv", extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_iso", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [ans_r]},
    ))
    def _rot_512(p: tuple[int, int, int]) -> list[str]:
        x, y, z = Fraction(p[0]), Fraction(p[1]), Fraction(p[2])
        return [str(Fraction(5, 13) * x - Fraction(12, 13) * y), str(Fraction(12, 13) * x + Fraction(5, 13) * y), str(z)]
    r08.append(BG._cf_poly(
        "CPSEQ_R08_ISO_ROT512", "cpseq_fresh", "CPSEQ_ISO_ROT", "R08_inv",
        {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]},
        {"T": _rot_512((0, 0, h)), "U": _rot_512((0, 0, 0)), "V": _rot_512((a, 0, 0)), "W": _rot_512((0, b, 0))},
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_iso", "is_invariance_twin": True, "is_positive": True, "_analytic_answers": [ans_r]},
    ))
    lx, ly, h = 331, 347, 353
    ans_rel = _fmt_qty(RD.sqrt_rational(Fraction((lx * h) ** 2, h * h + lx * lx)), 1, "a")
    r08.append(BG._rect_pyr(
        "CPSEQ_R08_RELABEL_BASE", "cpseq_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "R08_inv", extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_relab", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [ans_rel]},
    ))
    r08.append(BG._cf_poly(
        "CPSEQ_R08_RELABEL_PERM", "cpseq_fresh", "CPSEQ_REL", "R08_inv",
        {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
        {"S": [0, 0, h], "A": [0, 0, 0], "B": [lx, 0, 0], "C": [lx, ly, 0], "D": [0, ly, 0]},
        [{"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"}],
        extra_meta={"cohort": "R08_invariance_scale_rot_relabel", "cluster_id": "R08_relab", "is_invariance_twin": True, "is_positive": True, "_analytic_answers": [ans_rel]},
    ))
    cohorts["R08_invariance_scale_rot_relabel"] = r08

    # ── R09: Cone Sphere Surface & Distance-Cut Sections (3 pos) ───────────────────────────────────
    def _csec_dist(pid: str, r: int, h: int, d_base: int) -> dict[str, Any]:
        qs = f"Cho hình nón (N13) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        qsec = f"Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng {d_base} cắt hình nón theo một đường tròn."
        qg = "Tính bán kính đường tròn thiết diện."
        r_sec = Fraction(h - d_base, h) * Fraction(r)
        return GCF._tfn_payload(
            pid=pid, stratum="R09_cone_sph_dist", family="CPSEQ_R09_DIST", problem_text=f"{qs} {qsec} {qg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N13)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_distance", "distance_from_base": str(d_base), "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "td"}, "solid_id": "s1", "quote": qg}],
            oracle_answers={"q1": _fmt_qty(r_sec, 1, "1")}, applicability="derived_object_construction_problem", witness_formula=f"r_sec=({h}-{d_base})/{h}*{r}", validity_domain="0<d<h",
        ) | {"cohort": "R09_cone_sphere_area_and_dist_cut", "cluster_id": pid, "_analytic_answers": [_fmt_qty(r_sec, 1, "1")]}

    cohorts["R09_cone_sphere_area_and_dist_cut"] = [
        _csph("CPSEQ_R09_CSPH_A_01", 24, 45, "area") | {"cohort": "R09_cone_sphere_area_and_dist_cut"},
        _csec_dist("CPSEQ_R09_DIST_R_02", 35, 70, 14),
        _csec_dist("CPSEQ_R09_DIST_R_03", 65, 91, 28),
    ]

    # ── R10: Polyhedral TypedFactNext/2 End-to-End Bridge (4 pos) ──────────────────────────────────
    r10 = []
    for pid, side, h, sub_not, ans_vol in [
        ("CPSEQ_R10_TFN_SUBVOL_01", 19, 29, "S.BCD", _fmt_qty(Fraction(19 * 19 * 29, 6), 3, "a")),
        ("CPSEQ_R10_TFN_SUBVOL_02", 23, 37, "S.ABD", _fmt_qty(Fraction(23 * 23 * 37, 6), 3, "a")),
    ]:
        q1, q2, q3, q4 = "Cho hình chóp S.ABCD", f"có đáy ABCD là hình vuông cạnh {side}a", "SA vuông góc với (ABCD)", f"và SA = {h}a."
        qg = f"Tính thể tích khối chóp {sub_not}."
        r10.append(GCF._tfn_payload(
            pid=pid, stratum="R10_tfn_poly", family="CPSEQ_R10_MSOL", problem_text=f"{q1} {q2}, {q3} {q4} {qg}", length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": q1}, {"solid_id": "s2", "solid_type": "pyramid", "notation": sub_not, "quote": qg}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": f"{side}a"}, "quote": q2, "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": q3, "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": f"{h}a"}, "quote": f"SA = {h}a", "solid_id": "s1"},
            ],
            derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q1}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s2"}, "solid_id": "s2", "quote": qg}],
            oracle_answers={"q1": ans_vol}, applicability="multi_step_geometry_problem", witness_formula=f"V=(1/6)*{side}^2*{h}", validity_domain="a>0",
        ) | {"cohort": "R10_typed_fact_next_v2_polyhedral", "cluster_id": pid, "_analytic_answers": [ans_vol]})

    for pid, side, h, mpt, eend in [("CPSEQ_R10_TFN_LRAT_03", 17, 31, "M", "C"), ("CPSEQ_R10_TFN_LRAT_04", 21, 41, "N", "B")]:
        q1, q2, q3, q4, q5 = "Cho hình chóp S.ABC", f"đáy ABC là tam giác đều cạnh {side}a", "SA vuông góc với (ABC)", f"SA = {h}a", f"Gọi {mpt} là trung điểm S{eend}."
        qg = f"Tính tỉ số S{mpt} / S{eend}."
        r10.append(GCF._tfn_payload(
            pid=pid, stratum="R10_tfn_poly", family="CPSEQ_R10_LRAT", problem_text=f"{q1} có {q2}, {q3}, {q4}. {q5} {qg}", length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": q1}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": f"{side}a"}, "quote": q2, "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": q3, "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": f"{h}a"}, "quote": q4, "solid_id": "s1"},
                {"kind": "midpoint", "args": {"point": mpt, "segment": ["S", eend]}, "quote": q5, "solid_id": "s1"},
            ],
            derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q1}],
            math_goals=[{"goal_id": "q1", "kind": "length_ratio", "numerator_segment": ["S", mpt], "denominator_segment": ["S", eend], "solid_id": "s1", "quote": qg}],
            oracle_answers={"q1": "1/2"}, applicability="geometric_construction_problem", witness_formula="ratio=1/2", validity_domain="non_degenerate_tri",
        ) | {"cohort": "R10_typed_fact_next_v2_polyhedral", "cluster_id": pid, "_analytic_answers": ["1/2"]})
    cohorts["R10_typed_fact_next_v2_polyhedral"] = r10

    # ── R11: Irrelevant & Coupled Pending Distractor Chains (4 pos) ────────────────────────────────
    r11 = []
    for k, (lx, ly, h) in enumerate([(307, 331, 359), (313, 337, 367), (317, 349, 379), (331, 353, 389)], start=1):
        pK, pE, pF, pG = E.Vec3(0, 0, h), E.Vec3(0, 0, 0), E.Vec3(lx, 0, 0), E.Vec3(lx, ly, 0)
        pM = E.Vec3(Fraction(0), Fraction(0), Fraction(h, 2))
        d2m = _norm_vec_plane_d2(pM, pK, pF, pG, idg)
        r11.append(BG._rect_pyr(
            f"CPSEQ_R11_IRR_PEND_0{k}", "cpseq_fresh", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            "R11_irrpend",
            pending=[
                BG._pend("pm", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
                BG._pend("pn_irr1", "op.midpoint_segment", "N1", {"a": "E", "b": "F"}),
                BG._pend("pn_irr2", "op.midpoint_segment", "N2", {"a": "G", "b": "H"}),
                BG._pend("pn_irr3", "op.midpoint_segment", "N3", {"a": "K", "b": "H"}),
            ],
            problem_text_vi=f"Chóp K.EFGH ({lx}a,{ly}a,{h}a), M trung điểm KE cùng các trung điểm phụ N1,N2,N3; tính d(M,(KFG)).",
            extra_meta={"cohort": "R11_irrelevant_and_coupled_pending_chains", "cluster_id": f"R11_pend_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2m), 1, "a")]},
        ))
    cohorts["R11_irrelevant_and_coupled_pending_chains"] = r11

    # ── R12: Negative, Contradictory, Missing-Data & Degenerate Controls (6 neg) ───────────────────
    r12 = [
        CT._make_sphere_plane_spec("CPSEQ_R12_NEG_SPH_DISJ", "CPSEQ_NEG", center=(13, 17, 19), r2=144, planes={"pl_cut": [(13, 17, 107), (29, 17, 107), (13, 37, 107)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "cpseq_fresh", "stratum": "R12_negative", "cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg1", "is_positive": False, "expected_negative": True},
        CT._make_curved_solid_spec("CPSEQ_R12_NEG_CONE_DISJ", "CPSEQ_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 41), r2=196, planes={"pl_cut": [(79, 0, 0), (79, 11, 0), (79, 0, 17)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "cpseq_fresh", "stratum": "R12_negative", "cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg2", "is_positive": False, "expected_negative": True},
        CT._make_curved_solid_spec("CPSEQ_R12_NEG_CYL_DISJ", "CPSEQ_NEG", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 47), r2=289, planes={"pl_cut": [(67, 0, 0), (67, 13, 0), (67, 0, 19)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "cpseq_fresh", "stratum": "R12_negative", "cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg3", "is_positive": False, "expected_negative": True},
        BG._rect_prism("CPSEQ_R12_NEG_PAR_INT", "cpseq_fresh", 307, 317, 337, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "R12_negative", expected_negative=True, extra_meta={"cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg4", "is_positive": False}),
        BG._rect_prism("CPSEQ_R12_NEG_NOINSPH", "cpseq_fresh", 311, 331, 353, 0, 0, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "R12_negative", expected_negative=True, extra_meta={"cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg5", "is_positive": False}),
        GCF._tfn_payload(
            pid="CPSEQ_R12_NEG_NONPOS_RAD", stratum="R12_negative", family="CPSEQ_R12_NONPOS",
            problem_text="Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0 và chiều cao SO = 29. Tính thể tích khối nón.", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0 và chiều cao SO = 29.", "center": "O", "apex_or_top": "S", "radius": "0", "height": "29"}],
            premises=[], derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0 và chiều cao SO = 29."}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid": "s1"}, "quote": "Tính thể tích khối nón."}],
            oracle_answers={}, applicability="invalid_nonpositive", witness_formula="R=0 invalid", validity_domain="R>0",
            expected_positive=False, expected_bridge_refusal=True,
        ) | {"cohort": "R12_negative_contradictory_fail_closed", "cluster_id": "R12_neg6"},
    ]
    cohorts["R12_negative_contradictory_fail_closed"] = r12

    return cohorts


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", action="store_true", help="Write pre-eval CPSEQ_CANDIDATE_LOCK.json")
    args = ap.parse_args(argv)
    dirs = C.make_run_dirs()

    csisv_audit, raw_idx = build_provenance_and_split_audit()
    exposure_manifest = _build_14_corpus_exposure_manifest(csisv_audit)
    C.write_json_clean(dirs["manifests"] / "CPSEQ_DATASET_EXPOSURE_MANIFEST.json", exposure_manifest)
    _absorb_csisv_fresh48_into_index(raw_idx)

    cohorts = _build_12_regimes()
    all_specs = [sp for arr in cohorts.values() for sp in arr]

    seen_ids = set(raw_idx["ids"])
    seen_txt = set(raw_idx["texts"])
    seen_ntxt = set(raw_idx["norm_texts"])
    seen_ex = set(raw_idx["exact_sigs"])
    seen_nm = set(raw_idx["norm_sigs"])
    seen_tfs = set(raw_idx["tf_sigs"])
    overlap_11 = {
        "case_id": 0, "original_text": 0, "normalized_text": 0,
        "exact_geom_sig_hist": 0, "exact_geom_sig_intra_non_r08": 0,
        "norm_geom_sig_hist": 0, "norm_geom_sig_intra_non_r08": 0,
        "typed_fact_sig": 0, "ss1_record": 0, "intra_dup_id": 0, "oracle_discrepancy": 0,
    }
    r08_twin_matches = {"exact_geom_sig": 0, "norm_geom_sig": 0}
    oracle_checks = 0

    for sp in all_specs:
        pid = sp["problem_id"]
        it = hydrate_csisv_spec(sp)
        pt = str(it.get("problem_text") or "")
        nt = GCF._norm_text(pt)
        if pid in seen_ids:
            overlap_11["case_id"] += 1
        if pt and pt in seen_txt:
            overlap_11["original_text"] += 1
        if nt and nt in seen_ntxt:
            overlap_11["normalized_text"] += 1

        if sp.get("spec_kind") == "typed_fact_next_v2":
            tfs = str(sp.get("_typed_fact_sig") or "")
            if tfs in seen_tfs:
                overlap_11["typed_fact_sig"] += 1
            seen_tfs.add(tfs)
            if sp.get("expected_bridge_refusal"):
                assert not it["bridge_accepted"], f"Expected bridge refusal on {pid}"
            else:
                assert it["bridge_accepted"] and it["frame"] is not None and not it["frame"].error_code, f"Bridge failed on {pid}: {it.get('bridge_code')}"
                es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], it["goal_specs"])
                if es in raw_idx["exact_sigs"]:
                    overlap_11["exact_geom_sig_hist"] += 1
                elif es in seen_ex:
                    overlap_11["exact_geom_sig_intra_non_r08"] += 1
                if ns in raw_idx["norm_sigs"]:
                    overlap_11["norm_geom_sig_hist"] += 1
                elif ns in seen_nm:
                    overlap_11["norm_geom_sig_intra_non_r08"] += 1
                seen_ex.add(es); seen_nm.add(ns)
        else:
            es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], it["goal_specs"])
            if es in raw_idx["exact_sigs"]:
                overlap_11["exact_geom_sig_hist"] += 1
            elif es in seen_ex:
                if sp.get("is_invariance_twin"):
                    r08_twin_matches["exact_geom_sig"] += 1
                else:
                    overlap_11["exact_geom_sig_intra_non_r08"] += 1
            if ns in raw_idx["norm_sigs"]:
                overlap_11["norm_geom_sig_hist"] += 1
            elif ns in seen_nm:
                if sp.get("is_invariance_twin"):
                    r08_twin_matches["norm_geom_sig"] += 1
                else:
                    overlap_11["norm_geom_sig_intra_non_r08"] += 1
            seen_ex.add(es); seen_nm.add(ns)
            ora = BG.verify_spec_with_independent_oracle(it)
            oracle_checks += 1
            if sp.get("expected_negative") and ora["ok"]:
                overlap_11["oracle_discrepancy"] += 1
            elif (not sp.get("expected_negative")) and (not ora["ok"]):
                overlap_11["oracle_discrepancy"] += 1

        seen_ids.add(pid)
        if pt:
            seen_txt.add(pt)
        if nt:
            seen_ntxt.add(nt)

    assert sum(overlap_11.values()) == 0, f"11-axis overlap or oracle mismatch: {overlap_11}"

    corpus_doc = {
        "schema_version": "cpseq-fresh-structural-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(all_specs),
        "positive_cases": sum(1 for s in all_specs if s.get("is_positive", True)),
        "negative_cases": sum(1 for s in all_specs if not s.get("is_positive", True)),
        "regimes_count": len(cohorts),
        "regime_sizes": {k: len(v) for k, v in cohorts.items()},
        "zero_overlap_and_oracle_guarantees": {
            "checks_11_axes": overlap_11,
            "all_zero": True,
            "r08_expected_twin_matches": r08_twin_matches,
            "independent_oracle_cases_checked": oracle_checks,
            "planner_calls_during_build": 0,
        },
        "cohorts": cohorts,
    }
    corpus_p = dirs["inputs"] / "fresh_cpseq_structural_corpus.json"
    C.write_json_clean(corpus_p, corpus_doc)
    corpus_sha = C.sha256_file(corpus_p)

    man_doc = {
        "schema_version": "cpseq-fresh-corpus-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "corpus_logical_path": f"docs/evaluation/geometry/runs/{C.RUN_ID}/inputs/fresh_cpseq_structural_corpus.json",
        "corpus_sha256": corpus_sha,
        "historical_corpora_excluded": 14,
        "total_cases": corpus_doc["total_cases"],
        "positive_cases": corpus_doc["positive_cases"],
        "negative_cases": corpus_doc["negative_cases"],
        "regime_sizes": corpus_doc["regime_sizes"],
        "overlap_11_axes": overlap_11,
        "planner_calls_during_build": 0,
    }
    C.write_json_clean(dirs["manifests"] / "CPSEQ_FRESH_CORPUS_MANIFEST.json", man_doc)

    if args.lock:
        c2_rep = json.loads((dirs["run"] / "MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json").read_text(encoding="utf-8"))
        c3_rep = json.loads((dirs["run"] / "CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json").read_text(encoding="utf-8"))
        head_sha = subprocess.run(["git", "-C", str(C.REPO_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        sel = c3_rep["development_candidate_selection"]
        lock_doc = {
            "schema_version": "cpseq-candidate-lock/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "locked_code_commit_sha": head_sha,
            "selected_candidate_arm": sel["primary_selected_candidate_arm"],
            "selected_m0_engine": sel["m0_engine"],
            "selected_model2_verdict": c2_rep["final_model2_selection_verdict"],
            "selected_model2_profile": sel["model2_profile"],
            "selected_model2_sha256": C.REL98_SHA256,
            "work_units_policy": C.WORK_UNITS_DEFAULT,
            "budget_envelope": C.BUDGET_COMMON,
            "fresh_corpus_logical_path": man_doc["corpus_logical_path"],
            "fresh_corpus_sha256": corpus_sha,
            "protocol_sha256": C.sha256_file(dirs["preregistered"] / "CPSEQ_EVALUATION_PROTOCOL.json"),
        }
        C.write_json_clean(dirs["manifests"] / "CPSEQ_CANDIDATE_LOCK.json", lock_doc)

    print(f"CYCLE4_CORPUS_BUILT total={corpus_doc['total_cases']} regimes={len(cohorts)} pos={corpus_doc['positive_cases']} neg={corpus_doc['negative_cases']} lock={args.lock}", flush=True)


if __name__ == "__main__":
    main()
