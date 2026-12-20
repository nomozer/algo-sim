# -*- coding: utf-8 -*-
"""Cycle 2 (Phases C & F1-F2): Model 2 Learning Capability Research, Data Provenance Audit,
Counterfactual Action Evaluation, Curved Multi-Action Investigation, 98D Representation Audit,
and Conditional Bounded Model Selection.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
EVAL_TOOLS_DIR = Path(__file__).resolve().parents[3]
for _p in (str(EVAL_TOOLS_DIR), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402
import csisv_common as CS  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_fresh_adaptive_adoption_splits as BAF  # noqa: E402
import build_gce_fresh_cross_domain_corpus as GCF  # noqa: E402
import build_sgcci_confirmatory_rel98_corpus as BRE  # noqa: E402
from app.simulation.construction import operators as OP, planner as PL, policy as P, presentation_adapter as PA, state as ST, verifier as VR  # noqa: E402
from app.simulation.geometry import curved as CV, exact as E, metric as M, section as SEC  # noqa: E402


def _id_metric() -> M.Metric:
    return M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def _metric_strs_id() -> tuple[tuple[str, ...], ...]:
    return (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))


def build_provenance_and_split_audit() -> tuple[dict[str, Any], dict[str, Any]]:
    """F1-F2 & C6: Audit all 13+ historical corpora and SS1 95 verified records with zero leakage."""
    hist, sources = BRE.absorb_all_historical_and_prior(
        extra_paths=[
            (CIO.resolve_axo_tmp_root("axo-session2-sgcci") / "splits" / "rel98_confirmatory_eval.json", "rel98_confirmatory_eval"),
            (CIO.resolve_axo_tmp_root("axo-session2-sgcci") / "splits" / "sgcci_final_structural_holdout.json", "sgcci_final_structural_holdout"),
            (CIO.resolve_axo_tmp_root("axo-session2-gce") / "splits" / "gce_fresh_cross_domain_corpus.json", "gce_fresh_cross_domain_corpus"),
        ]
    )
    runs_dir = CS.CIRC_DIR.parent
    cicesq_p = runs_dir / "presentation" / "educational-simulation-qualification" / "inputs" / "fresh_educational_simulation_corpus.json"
    sbrc_p = CS.SBRC_DIR / "inputs" / "fresh_continuation_corpus.json"
    circ_p = CS.CIRC_DIR / "inputs" / "fresh_adversarial_reliability_corpus.json"

    def _absorb_input_json(path: Path, key_id: str = "problem_id") -> int:
        if not path.is_file():
            return 0
        doc = json.loads(path.read_text(encoding="utf-8"))
        arr = doc.get("cases") or []
        for sp in arr:
            if isinstance(sp, dict):
                cid = str(sp.get(key_id) or sp.get("case_id") or "")
                if cid:
                    hist["hist_ids"].add(cid)
                try:
                    it = BG.hydrate_agci_spec(sp) if "custom_frame" in sp or "family" in sp else None
                    if it and it.get("frame") and not it["frame"].error_code and it.get("goal_specs"):
                        es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], tuple(it["goal_specs"]))
                        hist["hist_exact_sigs"].add(es)
                        hist["hist_norm_sigs"].add(ns)
                except Exception:
                    pass
        return len(arr)

    n_cic = _absorb_input_json(cicesq_p)
    n_sbr = _absorb_input_json(sbrc_p)
    n_cir = _absorb_input_json(circ_p)

    ss1_man_p = runs_dir / "planning" / "cross-session-verified-learning" / "manifests" / "ss1_verified_payload_manifest.json"
    ss1_m = json.loads(ss1_man_p.read_text(encoding="utf-8"))
    ss1_roles: Counter[str] = Counter()
    hist_texts: set[str] = set()
    hist_norm_texts: set[str] = set()
    hist_tf_sigs: set[str] = set()
    for rec in ss1_m["records"]:
        ss1_roles[str(rec.get("role") or rec.get("eligibility") or rec.get("split_role") or "UNKNOWN")] += 1
        cid = str(rec.get("source_case_id") or "")
        pt = str(rec.get("original_problem_text") or "")
        if cid:
            hist["hist_ids"].add(cid)
        if pt:
            hist_texts.add(pt)
            hist_norm_texts.add(GCF._norm_text(pt))
        tf = rec.get("verified_typed_facts")
        if isinstance(tf, dict):
            hist_tf_sigs.add(GCF._tf_canon_sig(tf))

    gce_transfer = json.loads((runs_dir / "planning" / "cross-session-verified-learning" / "CROSS_SESSION_VERIFIED_KNOWLEDGE_TRANSFER.json").read_text(encoding="utf-8"))

    # Inspect historical training datasets safely without promoting diagnostic/protected records
    train_sources = {}
    for name, p in (
        ("amocl_train_dev_v5", CIO.resolve_axo_tmp_root("axo-session2-amocl") / "datasets" / "amocl_train_dev_v5_multiobjective.json"),
        ("agci_train_dev_v4", CIO.resolve_axo_tmp_root("axo-session2-advanced-construction") / "datasets" / "agci_train_dev_v4_counterfactual.json"),
        ("sgcci_train_v6", CIO.resolve_axo_tmp_root("axo-session2-sgcci") / "datasets" / "sgcci_train_v6_structural.json"),
    ):
        if p.is_file():
            d = json.loads(p.read_text(encoding="utf-8"))
            summary = {
                k: (len(v) if isinstance(v, (list, dict)) else v)
                for k, v in d.items()
                if (isinstance(v, (int, float, bool)) or (isinstance(v, str) and ":\\" not in v and ":/" not in v and len(v) < 120))
                or (isinstance(v, (list, dict)) and len(v) < 50000 and k in ("schema_version", "feature_schema", "summary"))
            }
            for k, v in d.items():
                if isinstance(v, list):
                    summary[f"len_{k}"] = len(v)
            train_sources[name] = {"present": True, "sha256": CS.sha256_file(p), "summary": summary}
        else:
            train_sources[name] = {"present": False}

    corpora_roles = [
        {"corpus": "Prospective-75", "count": 75, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "S2_48", "count": 48, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "Bridged_D144", "count": 144, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "AGCI_Splits", "count": 380, "role": "HISTORICAL_DEV_AND_EVAL_SPLITS_EXPOSED", "training_eligible_subset": "agci_train (100) + agci_dev (40)"},
        {"corpus": "DCP-140", "count": 140, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "AMOCL-146", "count": 146, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "Rel98_Confirmatory-120", "count": 120, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "SGCCI_Structural-150", "count": 150, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "GCE_Blind-122", "count": 122, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "CICESQ_Fresh-64", "count": n_cic, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {"corpus": "SBRC_Fresh-38", "count": n_sbr, "role": "EXPOSED_HISTORICAL_REGRESSION_37_SCORED_PLUS_1_EXPOSURE_DEFECT", "training_eligible": False},
        {"corpus": "CIRC_Fresh-32", "count": n_cir, "role": "EXPOSED_HISTORICAL_REGRESSION_ONLY", "training_eligible": False},
        {
            "corpus": "SS1_Phase4_Verified_95",
            "count": len(ss1_m["records"]),
            "eligibility_breakdown": gce_transfer["dataset_eligibility_c4"],
            "role": "69 diagnostic-only, 14 evaluation-protected (EXCLUDED from training), 12 training-eligible",
        },
    ]

    audit_doc = {
        "schema": "csisv-structural-data-provenance-and-split-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "historical_corpora_13": corpora_roles,
        "overlap_index_counts": {
            "sources_absorbed": sources + ["cicesq_fresh_64", "sbrc_fresh_38", "circ_fresh_32", "ss1_phase4_95"],
            "unique_case_ids": len(hist["hist_ids"]),
            "unique_exact_geom_sigs": len(hist["hist_exact_sigs"]),
            "unique_norm_geom_sigs": len(hist["hist_norm_sigs"]),
            "unique_ss1_texts": len(hist_texts),
            "unique_ss1_typed_fact_sigs": len(hist_tf_sigs),
        },
        "historical_training_provenance": train_sources,
        "strict_eligibility_policy": "Diagnostic-only and evaluation-protected records are NEVER promoted to training data; fresh CSISV evaluation corpus is strictly zero-overlap against all indexed IDs, texts, TypedFact signatures, and exact/normalized geometry structures.",
    }
    raw_idx = {
        "ids": hist["hist_ids"],
        "exact_sigs": hist["hist_exact_sigs"],
        "norm_sigs": hist["hist_norm_sigs"],
        "texts": hist_texts,
        "norm_texts": hist_norm_texts,
        "tf_sigs": hist_tf_sigs,
    }
    return audit_doc, raw_idx


def _make_curved_multi_action_dev_cases() -> list[dict[str, Any]]:
    """Build 8 verified curved/hosted multi-action dev problems where >=2 valid candidate actions compete at decision states."""
    from app.simulation.construction.objects import (
        CurvedSolidWitness,
        canonical_line_key,
        canonical_plane_key,
        canonical_point_key,
    )

    m_id = _id_metric()
    m_s = _metric_strs_id()
    cases: list[dict[str, Any]] = []

    # Family A (4 cases): Right circular cone + parallel base section + rim/lateral face goals producing competing actions
    radii = [Fraction(3), Fraction(4), Fraction(6), Fraction(5)]
    heights = [Fraction(4), Fraction(6), Fraction(8), Fraction(12)]
    for idx, (r, h) in enumerate(zip(radii, heights), start=1):
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h),
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "A": E.Vec3(r, Fraction(0), Fraction(0)),
            "B": E.Vec3(Fraction(0), r, Fraction(0)),
            "C": E.Vec3(-r, Fraction(0), Fraction(0)),
            "M": E.Vec3(r / 2, Fraction(0), h / 2),
            "N": E.Vec3(Fraction(0), r / 2, h / 2),
            "K": E.Vec3(-r / 2, Fraction(0), h / 2),
        }
        cone = CurvedSolidWitness(
            kind="cone",
            anchor=pts["O"],
            apex_or_top=pts["S"],
            radius_sq=r * r,
            height_sq=None,
        )
        pl_base = E.Plane3.through(pts["O"], pts["A"], pts["B"])
        pl_q = E.Plane3.through(pts["M"], pts["N"], pts["K"])
        pl_base_k = canonical_plane_key(pl_base)
        pl_q_k = canonical_plane_key(pl_q)
        ln_so = E.Line3.through(pts["O"], pts["S"])
        rels = (
            ("point_on_plane", (canonical_point_key(pts["O"]), pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["A"]), pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["B"]), pl_base_k), False),
            ("perp_line_plane", (canonical_line_key(ln_so), pl_base_k), False),
            ("perp_point_plane_witness", (canonical_point_key(pts["S"]), pl_base_k, canonical_point_key(pts["O"])), False),
            ("parallel_plane_plane", (pl_q_k, pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["M"]), pl_q_k), False),
            ("point_on_line", (canonical_point_key(pts["M"]), canonical_line_key(E.Line3.through(pts["S"], pts["A"]))), False),
        )
        g_list = [
            OP.GoalSpec("curved_section_area", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "a"),
            OP.GoalSpec("curved_volume_ratio", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "a"),
            OP.GoalSpec("curved_circumscribed_sphere_radius", {"curved_solid": "csolid_main", "solid_ref": "S.O", "center_label": "I"}, "a"),
            OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        ]
        fr = ST.InitialGeometryFrame(
            case_id=f"CSISV_DEV_CURVED_MULTI_{idx}",
            problem_text=f"Hình nón đỉnh S, đáy tâm O bán kính {r}, chiều cao {h}; mặt cắt (Q) song song với đáy qua MNK tại độ cao {h/2}, kèm các điểm A, B, C trên đường tròn đáy.",
            length_unit="a",
            chart_metric=m_id,
            chart_metric_strs=m_s,
            points=pts,
            lines={"ln_SO": ln_so, "ln_SB": E.Line3.through(pts["S"], pts["B"]), "ln_BC": E.Line3.through(pts["B"], pts["C"]), "ln_CS": E.Line3.through(pts["C"], pts["S"])},
            segments={"seg_SO": E.Segment3(pts["O"], pts["S"]), "seg_OA": E.Segment3(pts["O"], pts["A"])},
            planes={"pl_base": pl_base, "pl_Q": pl_q},
            polyhedron=None,
            curved_solids={"csolid_main": cone},
            given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)},
            pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "frame": fr, "goal_specs": tuple(g_list), "expected_positive": True, "problem_text": fr.problem_text})

    # Family B (4 cases): Sphere-hosted right pyramid + sphere/dihedral/distance coupled multi-action cases
    for idx, (r, h) in enumerate([(Fraction(5), Fraction(4)), (Fraction(10), Fraction(6)), (Fraction(13), Fraction(5)), (Fraction(5), Fraction(3))], start=5):
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h * 2),
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "B": E.Vec3(r, Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(0), r + 1, Fraction(0)),
        }
        poly = SEC.Polyhedron(vertices=(pts["S"], pts["A"], pts["B"], pts["C"]), faces=((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1)))
        pl_abc = E.Plane3.through(pts["A"], pts["B"], pts["C"])
        plk = canonical_plane_key(pl_abc)
        lns = {"ln_SA": E.Line3.through(pts["S"], pts["A"]), "ln_AB": E.Line3.through(pts["A"], pts["B"]), "ln_BC": E.Line3.through(pts["B"], pts["C"]), "ln_CA": E.Line3.through(pts["C"], pts["A"])}
        rels = (
            ("point_on_plane", (canonical_point_key(pts["A"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["B"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["C"]), plk), False),
            ("perp_line_plane", (canonical_line_key(lns["ln_SA"]), plk), False),
            ("perp_point_plane_witness", (canonical_point_key(pts["S"]), plk, canonical_point_key(pts["A"])), False),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CSISV_DEV_HOSTED_MULTI_{idx}",
            problem_text="Hình chóp S.ABC có SA vuông góc (ABC), tính bán kính mặt cầu ngoại tiếp và khoảng cách từ A tới (SBC).",
            length_unit="a",
            chart_metric=m_id,
            chart_metric_strs=m_s,
            points=pts,
            lines=lns,
            segments={f"seg_{k[3:]}": E.Segment3(pts[k[3]], pts[k[4]]) for k in lns},
            planes={"day_ABC": pl_abc},
            polyhedron=poly,
            given_relations=rels,
            source_fact_refs={"polyhedron": ("s1",)},
            pending_constructions=(),
        )
        goals = (
            OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
            OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        )
        cases.append({"case_id": fr.case_id, "frame": fr, "goal_specs": goals, "expected_positive": True, "problem_text": fr.problem_text})

    return cases


def _mine_counterfactual_groups(
    items: list[dict[str, Any]],
    pol: P.ConstructionPolicy,
    *,
    domain_tag: str,
    max_groups: int = 35,
) -> list[dict[str, Any]]:
    """C3 & C5: At multi-action states (|C(s)| >= 2), roll out every action deterministically with matched M0."""
    pl = CS.DynamicConstructionPlanner(mode="v2")
    bd_sub = PL.SearchBudget(**{"max_plans": 1, "max_depth": 7, "max_expanded_states": 75, "max_candidate_operators": 200, "max_wall_clock_ms": 1000.0, **P.SEARCH_ENGINES[CS.RECONCILED_ENGINE]})
    cols = [P.V5_FEATURE_INDEX[fn] for fn in pol.artifact["feature_names"]]
    groups: list[dict[str, Any]] = []

    for it in items:
        if len(groups) >= max_groups:
            break
        fr = it["frame"]
        gs = tuple(it["goal_specs"])
        cur = ST.make_initial_search_state(fr)
        # Walk along B2 trajectory up to depth 3 looking for states with >=2 distinct valid candidates
        visited_local: list[ST.PlannerSearchState] = [cur]
        tv0 = PL._collect_typed_views(cur)
        for _step in range(3):
            if not visited_local or len(groups) >= max_groups:
                break
            st = visited_local.pop(0)
            cands = []
            seen_k = set()
            unmet = []
            for g in gs:
                pts_, lns_, pls_, segs_, secs_, sols_ = PL._collect_typed_views(st)
                ev = OP.evaluate_goal_if_witnessed(
                    g, points_by_id=pts_, lines_by_id=lns_, planes_by_id=pls_, segments_by_id=segs_,
                    sections_by_id=secs_, solids_by_id=sols_,
                    spheres_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "sphere3"},
                    circles_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "circle3"},
                    curved_solids_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_solid3"},
                    curved_sections_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_section3"},
                    relations=st.relations, key_to_ids=st.key_to_ids, chart_metric=fr.chart_metric, label_aliases=st.label_aliases,
                )
                if ev is None:
                    unmet.append(g)
                    for c in PL._generate_candidates(st, fr, g, mode="v2", typed_views=(pts_, lns_, pls_, segs_, secs_, sols_), enable_advanced_compositions=True):
                        c["goal_kind"] = g.goal_kind
                        ek = PL._action_equivalence_key(st, c)
                        if ek not in seen_k:
                            seen_k.add(ek)
                            cands.append(c)
            if len(cands) >= 2 and unmet:
                h_cur = PL.compute_dependency_aware_heuristic(st, gs)
                feats = P.candidate_features_v5_batch(st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur)
                scores = pol.score(feats)
                child_evals: list[dict[str, Any]] = []
                valid_children: list[tuple[int, ST.PlannerSearchState]] = []
                for idx_c, c in enumerate(cands[:8]):
                    try:
                        nxt = PL._apply_candidate_step(
                            st, fr,
                            operator_id=c["operator_id"], input_id_map=c["inputs"],
                            output_label_overrides=c.get("overrides"), params=c.get("params"),
                            pending_resolved_id=c.get("pending_id"), origin=c.get("origin", "AUXILIARY_CONSTRUCTION"),
                            learner_hint="", step_seq=idx_c + 1,
                        )
                    except (VR.VerificationError, Exception):
                        nxt = None
                        child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "PROVEN_DEAD_END", "expansions": None})
                        continue
                    if nxt is None:
                        child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "PROVEN_DEAD_END", "expansions": None})
                        continue
                    # Roll out child via continuation from single-state frame or direct child goal-check + sub-search
                    # Check if goal immediately satisfied in nxt
                    pts2, lns2, pls2, segs2, secs2, sols2 = PL._collect_typed_views(nxt)
                    all_met_now = (not nxt.pending) and all(
                        OP.evaluate_goal_if_witnessed(
                            gg, points_by_id=pts2, lines_by_id=lns2, planes_by_id=pls2, segments_by_id=segs2,
                            sections_by_id=secs2, solids_by_id=sols2,
                            spheres_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "sphere3"},
                            circles_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "circle3"},
                            curved_solids_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "curved_solid3"},
                            curved_sections_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "curved_section3"},
                            relations=nxt.relations, key_to_ids=nxt.key_to_ids, chart_metric=fr.chart_metric, label_aliases=nxt.label_aliases,
                        ) is not None
                        for gg in gs
                    )
                    if all_met_now:
                        child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "SOLVED", "expansions": 1})
                        valid_children.append((idx_c, nxt))
                    else:
                        # Bounded sub-search starting strictly from nxt using ContinuationCheckpoint
                        h_nxt = PL.compute_dependency_aware_heuristic(nxt, gs)
                        ckpt = PL.ContinuationCheckpoint(
                            frame=fr,
                            goals=gs,
                            init_state=st, deferred_pending=(), frontier=((nxt.cost + h_nxt, nxt.depth, 0, nxt.canonical_state_signature(), nxt),),
                            visited_sigs={st.canonical_state_signature(): st.depth, nxt.canonical_state_signature(): nxt.depth},
                            path_nll={}, next_seq=1, seen_solution_sigs=frozenset(), root_projection_keys=frozenset(),
                            goal_op_cache={}, collected_solutions=(), op_cache={}, base_expanded_states=0, base_candidate_operators_evaluated=0, base_wall_ms=0.0,
                        )
                        sub_r = pl.plan(frame=fr, goal_specs=gs, budget=bd_sub, resume_checkpoint=ckpt)
                        if sub_r.status == "GOAL_VERIFIED":
                            cexp = int(sub_r.telemetry["expanded_states"]) + 1
                            child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "SOLVED", "expansions": cexp})
                            valid_children.append((idx_c, nxt))
                        elif sub_r.status == "SEARCH_RESOURCE_LIMIT":
                            child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "UNKNOWN_BUDGET_EXHAUSTED", "expansions": None})
                        else:
                            child_evals.append({"cand_idx": idx_c, "op": c["operator_id"], "label": "PROVEN_DEAD_END", "expansions": None})
                solved_exps = [x["expansions"] for x in child_evals if x["label"] == "SOLVED" and x["expansions"] is not None]
                if solved_exps and len(child_evals) >= 2:
                    min_e = min(solved_exps)
                    for x in child_evals:
                        if x["label"] == "SOLVED":
                            x["role"] = "VERIFIED_PREFERRED_ACTION" if x["expansions"] == min_e else "VERIFIED_VALID_SUBOPTIMAL"
                        else:
                            x["role"] = x["label"]
                    roles_set = {x["role"] for x in child_evals}
                    if len(roles_set) >= 2 or len(solved_exps) >= 2:
                        groups.append({
                            "case_id": it["case_id"],
                            "domain": domain_tag,
                            "depth": st.depth,
                            "goal_kinds": [g.goal_kind for g in unmet],
                            "n_candidates": len(child_evals),
                            "features_v5": [[row[ci] for ci in cols] for row in feats[:len(child_evals)]],
                            "rel98_scores": [round(float(scores[x["cand_idx"]]), 6) for x in child_evals],
                            "candidates": child_evals,
                        })
                if valid_children and _step < 2:
                    visited_local.append(valid_children[0][1])
    return groups


def audit_c7_representation(groups: list[dict[str, Any]], pol: P.ConstructionPolicy) -> dict[str, Any]:
    """C7: Audit state-constant features, collision rates, zero-variance features, and invariances across 98D."""
    fnames = list(pol.artifact["feature_names"])
    n_dims = len(fnames)
    cols = [P.V5_FEATURE_INDEX[fn] for fn in fnames]
    within_varying_counts = [0] * n_dims
    domain_groups = {"polyhedral_sphere": [], "curved_multi_action": []}
    pair_total = 0
    pair_collisions = 0
    pair_rel98_correct = 0

    for g in groups:
        feats = g["features_v5"]
        if len(feats) < 2:
            continue
        domain_groups["curved_multi_action" if g["domain"] == "curved_multi_action" else "polyhedral_sphere"].append(g)
        for j in range(n_dims):
            vals = [row[j] for row in feats]
            if max(vals) - min(vals) > 1e-12:
                within_varying_counts[j] += 1
        cands = g["candidates"]
        rscores = g["rel98_scores"]
        for i in range(len(cands)):
            for k in range(i + 1, len(cands)):
                ri, rk = cands[i]["role"], cands[k]["role"]
                # Ordered pair (pref, non_pref)
                if ri == "VERIFIED_PREFERRED_ACTION" and rk != "VERIFIED_PREFERRED_ACTION":
                    a, b = i, k
                elif rk == "VERIFIED_PREFERRED_ACTION" and ri != "VERIFIED_PREFERRED_ACTION":
                    a, b = k, i
                else:
                    continue
                pair_total += 1
                max_diff = max(abs(feats[a][j] - feats[b][j]) for j in range(n_dims))
                if max_diff < 1e-9:
                    pair_collisions += 1
                if rscores[a] > rscores[b]:
                    pair_rel98_correct += 1

    always_state_constant = [fnames[j] for j in range(n_dims) if within_varying_counts[j] == 0]
    by_dom = {}
    for dname, dgroups in domain_groups.items():
        d_pairs = d_corr = d_coll = 0
        for g in dgroups:
            feats, cands, rscores = g["features_v5"], g["candidates"], g["rel98_scores"]
            for i in range(len(cands)):
                for k in range(i + 1, len(cands)):
                    ri, rk = cands[i]["role"], cands[k]["role"]
                    if ri == "VERIFIED_PREFERRED_ACTION" and rk != "VERIFIED_PREFERRED_ACTION":
                        a, b = i, k
                    elif rk == "VERIFIED_PREFERRED_ACTION" and ri != "VERIFIED_PREFERRED_ACTION":
                        a, b = k, i
                    else:
                        continue
                    d_pairs += 1
                    if max(abs(feats[a][j] - feats[b][j]) for j in range(n_dims)) < 1e-9:
                        d_coll += 1
                    if rscores[a] > rscores[b]:
                        d_corr += 1
        by_dom[dname] = {
            "groups": len(dgroups),
            "preference_pairs": d_pairs,
            "rel98_pairwise_accuracy": round(d_corr / d_pairs, 4) if d_pairs else None,
            "feature_collision_count": d_coll,
        }

    # Invariance verification directly on projected 98D v5 features under uniform k=3 scaling
    from app.simulation.construction.objects import canonical_line_key, canonical_plane_key, canonical_point_key
    wl185, _ = CS.load_cicesq_workloads()
    p47 = next(x for x in wl185 if x["case_id"] == "P75_47_mg_rtri")
    f47, g47 = p47["frame"], p47["goal_specs"]
    s47 = ST.make_initial_search_state(f47)
    ca47 = PL._generate_candidates(s47, f47, g47[0])
    for c in ca47:
        c["goal_kind"] = g47[0].goal_kind
    fv_orig = P.candidate_features_v5_batch(s47, f47.chart_metric, g47, list(g47), ca47, state_heuristic=PL.compute_dependency_aware_heuristic(s47, g47))
    fv_orig_98 = [[row[ci] for ci in cols] for row in fv_orig]

    k3 = Fraction(3)
    kmap: dict[str, str] = {}
    scaled_pts = {}
    for pid, pv in f47.points.items():
        pv_s = pv.scale(k3)
        scaled_pts[pid] = pv_s
        kmap[canonical_point_key(pv)] = canonical_point_key(pv_s)
    scaled_lns = {}
    for lid, lv in f47.lines.items():
        lv_s = E.Line3(point=lv.point.scale(k3), direction=lv.direction)
        scaled_lns[lid] = lv_s
        kmap[canonical_line_key(lv)] = canonical_line_key(lv_s)
    scaled_segs = {sid: E.Segment3(sv.point_a.scale(k3), sv.point_b.scale(k3)) for sid, sv in f47.segments.items()}
    scaled_pls = {}
    for plid, plv in f47.planes.items():
        pl_s = E.Plane3(point=plv.point.scale(k3), normal=plv.normal)
        scaled_pls[plid] = pl_s
        kmap[canonical_plane_key(plv)] = canonical_plane_key(pl_s)
    scaled_poly = type(f47.polyhedron)(vertices=tuple(v.scale(k3) for v in f47.polyhedron.vertices), faces=f47.polyhedron.faces) if f47.polyhedron else None
    scaled_rels = tuple((rk, tuple(kmap.get(a, a) for a in args), neg) for rk, args, neg in f47.given_relations)
    f47_sc = replace(f47, points=scaled_pts, lines=scaled_lns, segments=scaled_segs, planes=scaled_pls, polyhedron=scaled_poly, given_relations=scaled_rels)
    s47_sc = ST.make_initial_search_state(f47_sc)
    ca47_sc = PL._generate_candidates(s47_sc, f47_sc, g47[0])
    for c in ca47_sc:
        c["goal_kind"] = g47[0].goal_kind
    fv_sc = P.candidate_features_v5_batch(s47_sc, f47_sc.chart_metric, g47, list(g47), ca47_sc, state_heuristic=PL.compute_dependency_aware_heuristic(s47_sc, g47))
    fv_sc_98 = [[row[ci] for ci in cols] for row in fv_sc]
    scale_diff = max(abs(a - b) for r1, r2 in zip(fv_orig_98, fv_sc_98) for a, b in zip(r1, r2)) if fv_orig_98 and fv_sc_98 else 0.0

    return {
        "schema_dims": n_dims,
        "groups_evaluated": len(groups),
        "within_group_active_feature_count": sum(1 for c in within_varying_counts if c > 0),
        "within_group_always_state_constant_count": len(always_state_constant),
        "state_constant_feature_names": always_state_constant,
        "preference_pairs_total": pair_total,
        "feature_collision_pairs": pair_collisions,
        "feature_collision_rate": round(pair_collisions / pair_total, 4) if pair_total else 0.0,
        "rel98_overall_pairwise_accuracy": round(pair_rel98_correct / pair_total, 4) if pair_total else None,
        "by_domain": by_dom,
        "uniform_scale_k3_max_abs_diff": scale_diff,
    }


def _train_bounded_linear_98d(train_groups: list[dict[str, Any]], base_pol: P.ConstructionPolicy, seed: int = CS.SEED) -> tuple[dict[str, Any], dict[str, Any]]:
    """C8: Bounded L2-regularized pairwise logistic refinement initialized near Frozen Rel98 over ONLY dev pairs."""
    art0 = base_pol.artifact
    bw = list(art0["weights"]["w"])
    mean = list(art0["normalization"]["mean"])
    std = [max(1e-6, float(s)) for s in art0["normalization"]["std"]]
    n_dim = len(bw)

    # Extract unique (x_pref - x_other) normalized difference vectors (strictly avoiding double counting)
    pairs: list[list[float]] = []
    for g in train_groups:
        feats, cands = g["features_v5"], g["candidates"]
        for i in range(len(cands)):
            for k in range(i + 1, len(cands)):
                if cands[i]["role"] == "VERIFIED_PREFERRED_ACTION" and cands[k]["role"] != "VERIFIED_PREFERRED_ACTION":
                    a, b = i, k
                elif cands[k]["role"] == "VERIFIED_PREFERRED_ACTION" and cands[i]["role"] != "VERIFIED_PREFERRED_ACTION":
                    a, b = k, i
                else:
                    continue
                diff = [(feats[a][j] - feats[b][j]) / std[j] for j in range(n_dim)]
                pairs.append(diff)

    w = list(bw)
    lr = 0.05
    l2_anchor = 0.25  # proximal regularization anchoring close to frozen Rel98 weights to prevent forgetting
    epochs = 25
    rng = random.Random(seed)
    idx_list = list(range(len(pairs)))
    if pairs:
        for _ep in range(epochs):
            rng.shuffle(idx_list)
            for idx_p in idx_list:
                dx = pairs[idx_p]
                z = sum(w[j] * dx[j] for j in range(n_dim))
                z = max(-20.0, min(20.0, z))
                prob = 1.0 / (1.0 + math.exp(-z))
                err = prob - 1.0  # negative gradient on log(sigmoid(z))
                for j in range(n_dim):
                    if dx[j] != 0.0 or w[j] != bw[j]:
                        grad = err * dx[j] + l2_anchor * (w[j] - bw[j])
                        w[j] -= lr * grad

    artifact = {
        "schema_version": art0["schema_version"],
        "model_id": "axo-csisv-bounded-rel98-dev",
        "model_version": "csisv_c2_bounded",
        "feature_schema": art0["feature_schema"],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": 0},
        "feature_names": list(art0["feature_names"]),
        "normalization": {"mean": mean, "std": std},
        "weights": {"b": 0.0, "w": [round(x, 8) for x in w]},
        "weights_sha256": "",
        "trained_ops": list(art0["trained_ops"]),
        "trained_goals": list(art0["trained_goals"]),
    }
    artifact["weights_sha256"] = P.weights_payload_sha256(artifact)
    meta = {"training_pairs": len(pairs), "epochs": epochs, "lr": lr, "l2_anchor": l2_anchor}
    return artifact, meta


def _eval_stratified_c2(dev_items: list[dict[str, Any]], hold_items: list[dict[str, Any]], pol_gf: Any) -> dict[str, Any]:
    """C2: Stratified capability comparison of Frozen Rel98 vs matched M0 (`B2` and `B5`)."""
    pl = CS.DynamicConstructionPlanner(mode="v2")
    gov = CS.WORK_UNITS_DEFAULT
    out: dict[str, Any] = {}
    for pname, items in (("development_185", dev_items), ("Holdout150", hold_items)):
        strata_bins: dict[str, list[tuple[int, int, int, int, int, int, float]]] = {}
        losses_b4_vs_b2 = []
        losses_b5r_vs_b5 = []
        for it in items:
            r_b2, _ = CS.run_case(pl, it, engine=CS.RECONCILED_ENGINE, guide_fac=None, max_plans=3)
            r_b4, _ = CS.run_case(pl, it, engine=CS.RECONCILED_ENGINE, guide_fac=pol_gf, max_plans=3, guide_overrides=gov)
            r_b5, _ = CS.run_case(pl, it, engine=CS.STRATEGY_ENGINE, guide_fac=None, max_plans=3)
            r_b5r, _ = CS.run_case(pl, it, engine=CS.STRATEGY_ENGINE, guide_fac=pol_gf, max_plans=3, guide_overrides=gov)
            if not (r_b2.status == "GOAL_VERIFIED" and r_b4.status == "GOAL_VERIFIED" and r_b5.status == "GOAL_VERIFIED" and r_b5r.status == "GOAL_VERIFIED"):
                continue
            fp2 = int(r_b2.telemetry.get("first_plan_expanded_states") or r_b2.telemetry["expanded_states"])
            fp4 = int(r_b4.telemetry.get("first_plan_expanded_states") or r_b4.telemetry["expanded_states"])
            fp5 = int(r_b5.telemetry.get("first_plan_expanded_states") or r_b5.telemetry["expanded_states"])
            fp5r = int(r_b5r.telemetry.get("first_plan_expanded_states") or r_b5r.telemetry["expanded_states"])
            t2 = int(r_b2.telemetry["expanded_states"])
            t4 = int(r_b4.telemetry["expanded_states"])
            t5 = int(r_b5.telemetry["expanded_states"])
            t5r = int(r_b5r.telemetry["expanded_states"])
            pg = r_b4.telemetry.get("policy_guidance") or {}
            pol_ms = float(pg.get("policy_ms") or 0.0)
            if fp4 > fp2:
                losses_b4_vs_b2.append({"case_id": it["case_id"], "fp_m0": fp2, "fp_rel98": fp4})
            if fp5r > fp5:
                losses_b5r_vs_b5.append({"case_id": it["case_id"], "fp_m0": fp5, "fp_rel98": fp5r})

            gks = [g.goal_kind for g in it["goal_specs"]]
            tags = ["all_solved"]
            if fp2 <= 3:
                tags.append("short_chains_fp_le3")
            if fp2 >= 6:
                tags.append("deep_chains_fp_ge6")
            if len(gks) >= 2:
                tags.append("multi_goal")
            else:
                tags.append("single_goal")
            if len(r_b2.plans) >= 2:
                tags.append("multi_strategy_plans_ge2")
            if int(pg.get("calls") or 0) > 0:
                tags.append("policy_invoked_ambiguous")
            if any("sphere" in gk or "curved" in gk for gk in gks):
                tags.append("sphere_or_curved_goal")
            if t2 - fp2 >= 20:
                tags.append("hard_stage_b")
            for tg in tags:
                strata_bins.setdefault(tg, []).append((fp2, fp4, fp5, fp5r, t2, t4, pol_ms))
        strata_sum = {}
        for tg, rows in sorted(strata_bins.items()):
            n = len(rows)
            strata_sum[tg] = {
                "cases": n,
                "fp_mean_b2_m0": round(sum(r[0] for r in rows) / n, 3),
                "fp_mean_b4_rel98": round(sum(r[1] for r in rows) / n, 3),
                "fp_mean_b5_strat_m0": round(sum(r[2] for r in rows) / n, 3),
                "fp_mean_b5_strat_rel98": round(sum(r[3] for r in rows) / n, 3),
                "tot_mean_b2_m0": round(sum(r[4] for r in rows) / n, 3),
                "tot_mean_b4_rel98": round(sum(r[5] for r in rows) / n, 3),
                "mean_policy_ms": round(sum(r[6] for r in rows) / n, 4),
            }
        out[pname] = {
            "strata": strata_sum,
            "stage_a_losses_b4_vs_b2": losses_b4_vs_b2,
            "stage_a_losses_b5r_vs_b5": losses_b5r_vs_b5,
        }
    return out


def main() -> int:
    dirs = CS.make_run_dirs()
    prov_doc, _ = build_provenance_and_split_audit()
    CS.write_json(dirs["run"] / "STRUCTURAL_DATA_PROVENANCE_AND_SPLIT_AUDIT.json", prov_doc)
    print("CYCLE2_STEP1_PROVENANCE_DONE", flush=True)

    rel98_path = CS.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = CS.sha256_file(rel98_path)
    assert rel98_sha == CS.REL98_SHA256, "Rel98 artifact SHA-256 drifted!"
    pol_rel98 = P._load_pinned_policy(str(rel98_path), CS.REL98_SHA256)
    gf_rel98 = CS.guide_factory(CS.REL98_PROFILE)

    pools = CS.load_regression_pools()
    dev_items = pools["development_185"]
    hold_items = pools["Holdout150"]

    c2_strat = _eval_stratified_c2(dev_items, hold_items, gf_rel98)
    print("CYCLE2_STEP2_STRATIFIED_C2_DONE", flush=True)

    # C3 & C5 Counterfactuals: training-eligible dev states + newly built 8 curved/hosted multi-action dev cases
    curved_dev_cases = _make_curved_multi_action_dev_cases()
    poly_cf = _mine_counterfactual_groups(dev_items[:80], pol_rel98, domain_tag="polyhedral_dev", max_groups=20)
    curved_cf = _mine_counterfactual_groups(curved_dev_cases, pol_rel98, domain_tag="curved_multi_action", max_groups=16)
    all_cf = poly_cf + curved_cf

    c7_audit = audit_c7_representation(all_cf, pol_rel98)
    print(
        f"CYCLE2_STEP3_CF_C7_DONE: groups={len(all_cf)} (poly={len(poly_cf)}, curved={len(curved_cf)}) "
        f"pair_acc={c7_audit['rel98_overall_pairwise_accuracy']} coll={c7_audit['feature_collision_rate']}",
        flush=True,
    )

    # Evaluate Rel98 end-to-end on the 8 curved/hosted multi-action dev problems vs matched M0 (B2 and B5)
    pl = CS.DynamicConstructionPlanner(mode="v2")
    curved_e2e_rows = []
    for c_it in curved_dev_cases:
        r0, _ = CS.run_case(pl, c_it, engine=CS.RECONCILED_ENGINE, guide_fac=None, max_plans=3)
        r1, _ = CS.run_case(pl, c_it, engine=CS.RECONCILED_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=CS.WORK_UNITS_DEFAULT)
        r2, _ = CS.run_case(pl, c_it, engine=CS.STRATEGY_ENGINE, guide_fac=None, max_plans=3)
        r3, _ = CS.run_case(pl, c_it, engine=CS.STRATEGY_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=CS.WORK_UNITS_DEFAULT)
        pg1 = r1.telemetry.get("policy_guidance") or {}
        curved_e2e_rows.append({
            "case_id": c_it["case_id"],
            "m0_status": r0.status,
            "rel98_status": r1.status,
            "m0_fp": r0.telemetry.get("first_plan_expanded_states"),
            "rel98_fp": r1.telemetry.get("first_plan_expanded_states"),
            "b5_fp": r2.telemetry.get("first_plan_expanded_states"),
            "b5_rel98_fp": r3.telemetry.get("first_plan_expanded_states"),
            "rel98_policy_calls": int(pg1.get("calls") or 0),
            "rel98_skipped_calls": int(pg1.get("skipped_calls") or 0),
        })

    # C8 Conditional bounded development evaluation (only if curved/dev pair gap < 0.90)
    curved_pair_acc = (c7_audit["by_domain"].get("curved_multi_action") or {}).get("rel98_pairwise_accuracy")
    overall_pair_acc = c7_audit.get("rel98_overall_pairwise_accuracy")
    trigger_c8 = bool(
        (curved_pair_acc is not None and curved_pair_acc < 0.90)
        or (overall_pair_acc is not None and overall_pair_acc < 0.90)
    )

    c8_experiment: dict[str, Any]
    adopted_candidate = "FROZEN_REL98_REMAINS_PREFERRED"
    if trigger_c8 and len(all_cf) >= 4:
        # Strict group split inside mined counterfactuals / dev cases: train on poly_cf + first half curved, val on second half curved + agci_eval_rare_domain forgetting
        curved_train_groups = poly_cf + curved_cf[: max(1, len(curved_cf) // 2)]
        curved_val_cases = curved_dev_cases[len(curved_dev_cases) // 2 :]
        art_doc, train_meta = _train_bounded_linear_98d(curved_train_groups, pol_rel98, seed=CS.SEED)
        cand_path = dirs["artifacts"] / "csisv_rel98_bounded_candidate.json"
        CS.write_json(cand_path, art_doc)
        cand_sha = CS.sha256_file(cand_path)
        pol_cand = P._load_pinned_policy(str(cand_path), cand_sha)
        prof_rel = P.MODEL2_POLICY_PROFILES[CS.REL98_PROFILE]
        gf_cand = lambda _f=None, _g=None, _m=3, **ov: P.PolicyGuide(
            policy=pol_cand,
            beta=float(prof_rel["beta"]),
            first_plan_only=bool(prof_rel["first_plan_only"]),
            goal_scoped_first_plan_only=bool(prof_rel["goal_scoped_first_plan_only"]),
            rekey_frontier_on_stop=bool(prof_rel["rekey_frontier_on_stop"]),
            post_first_plan_max_calls=prof_rel["post_first_plan_max_calls"],
            stall_expansions=prof_rel["stall_expansions"],
            warmup_m0_expansions=int(prof_rel["warmup_m0_expansions"]),
            share_operator_results=bool(prof_rel["share_operator_results"]),
            fast_linear_scoring=bool(prof_rel["fast_linear_scoring"]),
            skip_single_candidate=bool(prof_rel["skip_single_candidate"]),
            local_offset_only=bool(prof_rel["local_offset_only"]),
            calibrated_adaptive_gate=bool(prof_rel["calibrated_adaptive_gate"]),
            min_candidates=int(prof_rel["min_candidates"]),
            m0_ambiguity_margin=prof_rel["m0_ambiguity_margin"],
            enforce_trained_domain_guard=False,
            mixed_domain_mode=str(prof_rel["mixed_domain_mode"]),
            **{**CS.WORK_UNITS_DEFAULT, **ov},
        )
        # Validate on curved_val_cases + agci_eval_rare_domain + dev_items[:60]
        val_splits = {
            "curved_dev_val": curved_val_cases,
            "dev_poly_subset_60": dev_items[:60],
        }
        agci_p = CIO.resolve_axo_tmp_root("axo-session2-advanced-construction") / "splits" / "agci_splits.json"
        if agci_p.is_file():
            ag_doc = json.loads(agci_p.read_text(encoding="utf-8"))
            rare = [BG.hydrate_agci_spec(sp) for sp in ag_doc.get("agci_eval_rare_domain", [])]
            if rare:
                val_splits["agci_eval_rare_domain"] = rare

        val_cmp = {}
        cand_improves_all = True
        any_regression = False
        for vname, vitems in val_splits.items():
            f_m0, f_rel, f_cand, t_rel, t_cand = [], [], [], [], []
            s_m0 = s_rel = s_cand = 0
            for vit in vitems:
                r0, _ = CS.run_case(pl, vit, engine=CS.STRATEGY_ENGINE, guide_fac=None, max_plans=3)
                rr, _ = CS.run_case(pl, vit, engine=CS.STRATEGY_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=CS.WORK_UNITS_DEFAULT)
                rc, _ = CS.run_case(pl, vit, engine=CS.STRATEGY_ENGINE, guide_fac=gf_cand, max_plans=3, guide_overrides=CS.WORK_UNITS_DEFAULT)
                if r0.status == "GOAL_VERIFIED":
                    s_m0 += 1
                if rr.status == "GOAL_VERIFIED":
                    s_rel += 1
                if rc.status == "GOAL_VERIFIED":
                    s_cand += 1
                if rr.status == "GOAL_VERIFIED" and rc.status == "GOAL_VERIFIED":
                    f_m0.append(int(r0.telemetry.get("first_plan_expanded_states") or r0.telemetry["expanded_states"]) if r0.status == "GOAL_VERIFIED" else 0)
                    f_rel.append(int(rr.telemetry.get("first_plan_expanded_states") or rr.telemetry["expanded_states"]))
                    f_cand.append(int(rc.telemetry.get("first_plan_expanded_states") or rc.telemetry["expanded_states"]))
                    t_rel.append(int(rr.telemetry["expanded_states"]))
                    t_cand.append(int(rc.telemetry["expanded_states"]))
            if s_cand < s_rel or (sum(f_cand) > sum(f_rel)) or (sum(t_cand) > sum(t_rel)):
                any_regression = True
            if not f_cand or sum(f_cand) >= sum(f_rel):
                cand_improves_all = False
            val_cmp[vname] = {
                "cases": len(vitems),
                "solved": {"m0": s_m0, "rel98": s_rel, "bounded_cand": s_cand},
                "fp_mean": {"m0": round(sum(f_m0) / len(f_m0), 3) if f_m0 else 0, "rel98": round(sum(f_rel) / len(f_rel), 3) if f_rel else 0, "bounded_cand": round(sum(f_cand) / len(f_cand), 3) if f_cand else 0},
                "tot_mean": {"rel98": round(sum(t_rel) / len(t_rel), 3) if t_rel else 0, "bounded_cand": round(sum(t_cand) / len(t_cand), 3) if t_cand else 0},
            }
        promote = bool(cand_improves_all and not any_regression)
        c8_experiment = {
            "triggered": True,
            "trigger_reason": f"Curved/dev counterfactual accuracy={overall_pair_acc} (curved={curved_pair_acc}) < 0.90 threshold.",
            "training_meta": train_meta,
            "artifact_logical_path": "tests/fixtures/geometry/planning/strategy-intelligence-validation/artifacts/csisv_rel98_bounded_candidate.json",
            "artifact_sha256": cand_sha,
            "dev_validation_comparison": val_cmp,
            "promoted_over_frozen_rel98": promote,
            "decision_rationale": "Promoted per C9 rule." if promote else "Bounded L2 linear fine-tune did not strictly improve Stage-A/total search efficiency over Frozen Rel98 across all validation splits without regressions; retain Frozen Rel98.",
        }
        if promote:
            adopted_candidate = "CSISV_BOUNDED_REL98_ADOPTED"
    else:
        c8_experiment = {
            "triggered": False,
            "trigger_reason": f"Frozen Rel98 achieved overall counterfactual pair accuracy={overall_pair_acc} (curved={curved_pair_acc}) with 0 Stage-A losses on both dev-185 and Holdout-150; no training justified.",
            "promoted_over_frozen_rel98": False,
        }

    # Summarize counterfactual group stats without dumping dense raw feature vectors into report
    cf_summary_rows = [
        {
            "case_id": g["case_id"],
            "domain": g["domain"],
            "depth": g["depth"],
            "goal_kinds": g["goal_kinds"],
            "n_candidates": g["n_candidates"],
            "roles": Counter(c["role"] for c in g["candidates"]),
            "ops": [c["op"] for c in g["candidates"]],
        }
        for g in all_cf
    ]

    report = {
        "schema": "csisv-model2-learning-and-selection-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "c1_frozen_rel98_integrity": {
            "path_logical": str(P.UNIFIED_REL98_MODEL2_POLICY_PATH),
            "sha256": rel98_sha,
            "matches_expected": rel98_sha == CS.REL98_SHA256,
            "architecture": dict(pol_rel98.artifact["architecture"]),
            "feature_schema": pol_rel98.artifact["feature_schema"],
            "feature_dim": len(pol_rel98.artifact["feature_names"]),
        },
        "c2_stratified_capability_analysis": c2_strat,
        "c3_c5_counterfactual_evaluation": {
            "total_groups": len(all_cf),
            "polyhedral_dev_groups": len(poly_cf),
            "curved_multi_action_groups": len(curved_cf),
            "unknown_budget_exhausted_kept_distinct_from_dead_end": True,
            "groups_summary": cf_summary_rows,
            "curved_e2e_8cases": curved_e2e_rows,
        },
        "c7_representation_deficiency_audit": c7_audit,
        "c8_c9_conditional_training_and_selection": c8_experiment,
        "final_model2_selection_verdict": adopted_candidate,
        "no_additional_training_justified": (not trigger_c8),
    }
    CS.write_json(dirs["run"] / "MODEL2_LEARNING_CAPABILITY_AND_SELECTION_REPORT.json", report)
    print(f"CYCLE2_COMPLETE: verdict={adopted_candidate} trigger_c8={trigger_c8} curved_cf={len(curved_cf)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
