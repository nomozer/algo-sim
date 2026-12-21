# -*- coding: utf-8 -*-
"""Unified benchmark workload loaders, planner runners, and statistical helpers.

Consolidates the shared benchmark harnesses previously chained across per-campaign
`*_common.py` modules into a single reusable module under `backend/scripts/eval_tools/`.
"""
from __future__ import annotations

import copy
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from typing import Any, Callable, Sequence

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")
os.environ.setdefault("GEMINI_API_KEY", "")

EVAL_TOOLS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = EVAL_TOOLS_DIR.parent
BACKEND_DIR = SCRIPTS_DIR.parent
REPO_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = REPO_ROOT / "frontend"
FIXTURES_DIR = BACKEND_DIR / "tests" / "fixtures"

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(EVAL_TOOLS_DIR), str(BACKEND_DIR / "tests" / "geometry")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as BR,
    operators as OP,
    policy as P,
    presentation_adapter as PA,
    state as ST,
    verifier as VR,
)
from app.simulation.construction.objects import (  # noqa: E402
    CurvedSolidWitness,
    SphereWitness,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
)
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as SEC  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402


def _resolve_storage_root() -> Path:
    env_root = str(os.environ.get("AXO_STORAGE_ROOT") or "").strip()
    if env_root:
        return Path(env_root).expanduser()
    for parent in REPO_ROOT.parents:
        cand = parent / "axo-storage"
        if cand.is_dir():
            return cand
    return REPO_ROOT.parent / "axo-storage"


STORAGE_ROOT = _resolve_storage_root()
SS1_P10_STORAGE = STORAGE_ROOT / "research" / "SS1" / "semantic-learning-generalization-20261206"
AMOCL_DATASET_PATH = Path(
    os.environ.get("AXO_AMOCL_DATASET")
    or os.environ.get("AXO_AMOCL_DATASET_PATH")
    or str(
        CIO.resolve_axo_tmp_root("axo-session2-amocl", repo_root=REPO_ROOT)
        / "datasets"
        / "amocl_train_dev_v5_multiobjective.json"
    )
)
HOLDOUT150_PATH = (
    CIO.resolve_axo_tmp_root("axo-session2-sgcci", repo_root=REPO_ROOT)
    / "splits"
    / "sgcci_final_structural_holdout.json"
)

PROSPECTIVE_75_PATH = (
    FIXTURES_DIR / "integration" / "local-native-policy-adoption" / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
)
FRESH56_CORPUS_PATH = (
    FIXTURES_DIR / "planning" / "planning-efficiency-qualification" / "inputs" / "fresh_cpseq_structural_corpus.json"
)
FRESH64_CORPUS_PATH = (
    FIXTURES_DIR
    / "presentation"
    / "educational-simulation-qualification"
    / "inputs"
    / "fresh_educational_simulation_corpus.json"
)
SS1_P6_SERVED_PATH = (
    FIXTURES_DIR
    / "presentation"
    / "educational-simulation-qualification"
    / "fixtures"
    / "ss1_phase6_62_served_payloads.json"
)
FRESH38_CORPUS_PATH = FIXTURES_DIR / "planning" / "search-budget-runtime" / "inputs" / "fresh_continuation_corpus.json"
CPPFV_DIR = FIXTURES_DIR / "presentation" / "presentation-policy-validation"
CPPFV_IH_PATH = CPPFV_DIR / "preregistered" / "internal_holdout_set.json"
SPCSC_IQ_PATH = (
    FIXTURES_DIR / "presentation" / "semantic-presentation-contract" / "preregistered" / "spcsc_internal_qualification_set.json"
)
GACLQ_EVAL_PATH = (
    FIXTURES_DIR / "research" / "generalization-continual-learning" / "preregistered" / "gaclq_locked_evaluation_set.json"
)
CGVIS_DIR = FIXTURES_DIR / "integration" / "cross-session-validation"
CIRC_DIR = FIXTURES_DIR / "integration" / "coordinated-integration-reliability"
GCRPQ_DIR = FIXTURES_DIR / "presentation" / "pedagogical-qualification"

SEED = 20261207
BUDGET_COMMON = {
    "max_depth": 8,
    "max_expanded_states": 250,
    "max_candidate_operators": 600,
    "max_wall_clock_ms": 2500.0,
}
WORK_UNITS_DEFAULT = {"timeout_mode": "work_units", "max_call_work_units": 4096}

RECONCILED_ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"
STRATEGY_ENGINE = "optimized-s2-strategy-aware-stage-b-progress"
CPSEQ_ENGINE = "optimized-s2-cpseq-stage-b-progress"
UCS_ENGINE = "optimized-s2-ucs"
REL98_PROFILE = "unified_rel98_consolidated"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"

sha256_file = CIO.sha256_file
sha256_bytes = CIO.sha256_bytes
norm_text_key = CIO.norm_text_key
text_sha256 = CIO.text_sha256


def sha256_json_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def run_git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def guide_factory(profile_name: str) -> Callable[[Any, Any, int], Any]:
    prof = dict(P.MODEL2_POLICY_PROFILES[profile_name])
    pol = P._load_pinned_policy(str(BACKEND_DIR / prof["default_path"]), prof["default_sha256"])

    def _fac(_f: Any = None, _g: Any = None, _m: int = 3, **overrides: Any) -> Any:
        kw = dict(
            policy=pol,
            beta=float(prof["beta"]),
            first_plan_only=bool(prof["first_plan_only"]),
            goal_scoped_first_plan_only=bool(prof["goal_scoped_first_plan_only"]),
            rekey_frontier_on_stop=bool(prof["rekey_frontier_on_stop"]),
            post_first_plan_max_calls=prof["post_first_plan_max_calls"],
            stall_expansions=prof["stall_expansions"],
            warmup_m0_expansions=int(prof["warmup_m0_expansions"]),
            share_operator_results=bool(prof["share_operator_results"]),
            fast_linear_scoring=bool(prof["fast_linear_scoring"]),
            skip_single_candidate=bool(prof["skip_single_candidate"]),
            local_offset_only=bool(prof["local_offset_only"]),
            calibrated_adaptive_gate=bool(prof["calibrated_adaptive_gate"]),
            min_candidates=int(prof["min_candidates"]),
            m0_ambiguity_margin=prof["m0_ambiguity_margin"],
            enforce_trained_domain_guard=bool(prof["enforce_trained_domain_guard"]),
            mixed_domain_mode=str(prof["mixed_domain_mode"]),
        )
        kw.update(overrides)
        return P.PolicyGuide(**kw)

    return _fac


def make_budget(engine: str, max_plans: int, **extra: Any) -> SearchBudget:
    return SearchBudget(**{"max_plans": max_plans, **BUDGET_COMMON, **P.SEARCH_ENGINES[engine], **extra})


def run_case(
    planner: Any,
    item: dict[str, Any],
    *,
    engine: str,
    guide_fac: Any,
    max_plans: int,
    budget_extra: dict[str, Any] | None = None,
    guide_overrides: dict[str, Any] | None = None,
    profiling: bool = False,
) -> tuple[Any, float]:
    extra = dict(budget_extra or {})
    if profiling:
        extra["enable_phase_profiling"] = True
    bd = make_budget(engine, max_plans, **extra)
    g = (
        guide_fac(item["frame"], item["goal_specs"], max_plans, **(guide_overrides or {}))
        if guide_fac is not None
        else None
    )
    t0 = time.perf_counter()
    res = P.plan_with_policy_fallback(
        planner,
        policy_guide=g,
        share_deadline=True,
        frame=item["frame"],
        goal_specs=item["goal_specs"],
        budget=bd,
    )
    return res, (time.perf_counter() - t0) * 1000.0


def stage_summary(res: Any) -> dict[str, Any]:
    tel = res.telemetry or {}
    fb = tel.get("policy_fallback") or {}
    pg = fb.get("guide") or tel.get("policy_guidance") or {}
    pp = tel.get("phase_profile") or {}
    fp = tel.get("first_plan_expanded_states")
    exp = int(tel.get("expanded_states") or 0)
    return {
        "status": res.status,
        "plans": len(res.plans),
        "expanded_total": exp,
        "guided_expanded_before_fallback": fb.get("guided_expanded_states"),
        "used_full_request_fallback": bool(fb),
        "first_plan_expanded": fp,
        "post_first_plan_expanded": (exp - int(fp)) if fp is not None else None,
        "cand_ops_before_p1": tel.get("candidate_operators_evaluated_before_first_plan"),
        "cand_ops_after_p1": tel.get("candidate_operators_evaluated_after_first_plan"),
        "policy_calls_before_p1": tel.get("policy_calls_before_first_plan"),
        "policy_calls_after_p1": tel.get("policy_calls_after_first_plan"),
        "policy_skips_after_p1": tel.get("policy_skipped_calls_after_first_plan"),
        "first_plan_verified_ms": tel.get("first_plan_elapsed_ms"),
        "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
        "search_ms": tel.get("search_ms"),
        "plan_milestones": [
            {k: m.get(k) for k in ("plan_index", "expanded_states", "candidate_operators_evaluated", "verified_ms")}
            for m in tel.get("plan_milestones") or ()
        ],
        "stop_reason": tel.get("stop_reason"),
        "stage_b": tel.get("stage_b"),
        "phase_profile": pp or None,
        "stage_switch_event": pg.get("stage_switch_event"),
        "skip_reasons": pg.get("skip_reasons"),
        "duplicate_plan_verifications_skipped": tel.get("duplicate_plan_verifications_skipped"),
        "action_equivalence_pruned": tel.get("action_equivalence_pruned"),
    }


def hydrate_p75(sp: dict[str, Any]) -> tuple[ST.InitialGeometryFrame, tuple[GoalSpec, ...]]:
    pend = [
        ST.PendingConstruction(
            p["req_id"],
            p["operator_id"],
            p["output_label"],
            p["input_refs"],
            p.get("params") or {},
        )
        for p in sp["pending"]
    ]
    fr = ST.build_initial_frame(
        case_id=sp["problem_id"],
        problem_text=sp["problem_text"],
        solid_spec=sp["solid_spec"],
        chart_premises=sp["chart_premises"],
        pending_constructions=pend,
        length_unit="a",
    )
    gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in sp["goal_specs"])
    return fr, gs


def hydrate_csisv_spec(sp: dict[str, Any]) -> dict[str, Any]:
    """Hydrate any declarative structural/curved/TypedFactNext benchmark spec into a runnable planner item."""
    if sp.get("spec_kind") == "typed_fact_next_v2":
        br = BR.bridge_verified_facts_to_construction_input(
            case_id=sp["problem_id"],
            problem_text=sp["problem_text"],
            raw_facts_payload=sp["verified_typed_facts"],
        )
        return {
            "case_id": sp["problem_id"],
            "cohort": sp["cohort"],
            "cluster_id": sp["cluster_id"],
            "problem_text": sp["problem_text"],
            "frame": br.frame,
            "goal_specs": tuple(br.goal_specs or ()),
            "bridge_accepted": bool(br.accepted),
            "bridge_code": br.source_gate_code,
            "expected_positive": bool(sp.get("is_positive", True)),
            "expected_negative": bool(sp.get("expected_negative", False)),
            "expected_bridge_refusal": bool(sp.get("expected_bridge_refusal", False)),
            "analytic_answers": sp.get("_analytic_answers", []),
        }
    import build_agci_benchmark_corpus as BG  # noqa: E402

    it = BG.hydrate_agci_spec(sp)
    it["cohort"] = sp["cohort"]
    it["cluster_id"] = sp["cluster_id"]
    it["problem_text"] = sp.get("problem_text") or sp.get("problem_text_vi") or it["frame"].problem_text
    it["expected_positive"] = bool(sp.get("is_positive", True))
    it["expected_negative"] = bool(sp.get("expected_negative", False))
    it["expected_bridge_refusal"] = False
    it["analytic_answers"] = sp.get("_analytic_answers", [])
    return it


def hydrate_fresh64() -> list[dict[str, Any]]:
    import build_agci_benchmark_corpus as BG  # noqa: E402

    corpus = json.loads(FRESH64_CORPUS_PATH.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = []
    for sp in corpus["cases"]:
        if sp.get("spec_kind") == "typed_fact_next_v2":
            if sp.get("expected_bridge_refusal"):
                continue
            br = BR.bridge_verified_facts_to_construction_input(
                case_id=sp["problem_id"],
                problem_text=sp["problem_text"],
                raw_facts_payload=sp["verified_typed_facts"],
            )
            items.append({"case_id": sp["problem_id"], "frame": br.frame, "goal_specs": tuple(br.goal_specs)})
        else:
            it = BG.hydrate_agci_spec(sp)
            items.append({"case_id": sp["problem_id"], "frame": it["frame"], "goal_specs": tuple(it["goal_specs"])})
    return items


def load_prospective_75() -> list[dict[str, Any]]:
    raw = json.loads(PROSPECTIVE_75_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for c in raw["cases"]:
        pend = [
            ST.PendingConstruction(
                req_id=str(p["req_id"]),
                operator_id=str(p["operator_id"]),
                output_label=str(p["output_label"]),
                input_refs=dict(p.get("input_refs") or {}),
                params=dict(p.get("params") or {}),
            )
            for p in (c.get("pending") or ())
        ]
        fr = BR.build_initial_frame(
            case_id=str(c["case_id"]),
            problem_text=str(c["problem_text"]),
            solid_spec=dict(c["solid_spec"]),
            chart_premises=list(c.get("chart_premises") or ()),
            pending_constructions=pend,
            length_unit=str((c.get("goal_specs") or [{}])[0].get("length_unit") or "a"),
        )
        gs = tuple(
            GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or "a"))
            for g in c["goal_specs"]
        )
        out.append(
            {
                "case_id": str(c["case_id"]),
                "cohort": "Prospective_75",
                "family": str(c.get("family") or ""),
                "category": str(c.get("category") or ""),
                "structural_fingerprint": str(c.get("structural_fingerprint") or ""),
                "frame": fr,
                "goal_specs": gs,
                "expected_positive": True,
                "min_expected_plans": int(c.get("min_expected_plans") or 1),
                "problem_text": str(c["problem_text"]),
            }
        )
    return out


def load_fresh56() -> list[dict[str, Any]]:
    raw = json.loads(FRESH56_CORPUS_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for arr in raw["cohorts"].values():
        for sp in arr:
            out.append(hydrate_csisv_spec(sp))
    return out


def load_cicesq_workloads() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load the 185 powered planner workload (Prospective_75 + S2_48 + SS1_Phase6) and its 24-case subset."""
    import construction_prospective_cases as S2  # noqa: E402

    p75_raw = json.loads(PROSPECTIVE_75_PATH.read_text(encoding="utf-8"))
    wl185: list[dict[str, Any]] = []
    for c in p75_raw["cases"]:
        pend = [
            ST.PendingConstruction(
                p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}
            )
            for p in c["pending"]
        ]
        fr = ST.build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=pend,
            length_unit="a",
        )
        gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
        wl185.append(
            {
                "case_id": c["case_id"],
                "cohort": "Prospective_75",
                "expected_positive": True,
                "problem_text": c["problem_text"],
                "frame": fr,
                "goal_specs": gs,
            }
        )

    for c in S2.build_prospective_s2_cases():
        fr = ST.build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=c["pending"],
            length_unit="a",
        )
        wl185.append(
            {
                "case_id": c["case_id"],
                "cohort": "S2_48",
                "expected_positive": c["expected_status"] == "GOAL_VERIFIED",
                "problem_text": c["problem_text"],
                "frame": fr,
                "goal_specs": tuple(c["goal_specs"]),
            }
        )

    p6_doc = json.loads(SS1_P6_SERVED_PATH.read_text(encoding="utf-8"))
    for c in p6_doc["records"]:
        cid = str(c["case_id"])
        pt = str(c["problem_text"])
        br = BR.bridge_verified_facts_to_construction_input(
            case_id=cid, problem_text=pt, raw_facts_payload=c["typed_fact_next"]
        )
        assert br.accepted and br.frame is not None, f"Bridge failed on {cid}: {br.source_gate_code}"
        wl185.append(
            {
                "case_id": cid,
                "cohort": "SS1_Phase6",
                "expected_positive": True,
                "problem_text": pt,
                "frame": br.frame,
                "goal_specs": tuple(br.goal_specs),
            }
        )

    for idx, it in enumerate(wl185):
        it["uid"] = f"{it['cohort']}::{idx:03d}::{it['case_id']}"

    by_id = {it["case_id"]: it for it in wl185}
    p75_picks = [by_id["P75_70_m0_regtri_vol"]] + [
        it for it in wl185 if it["cohort"] == "Prospective_75" and it["case_id"] != "P75_70_m0_regtri_vol"
    ][:7]
    s2_picks = [it for it in wl185 if it["cohort"] == "S2_48" and it["expected_positive"]][:4] + [
        it for it in wl185 if it["cohort"] == "S2_48" and not it["expected_positive"]
    ][:2]
    ss1_picks = [
        by_id[cid]
        for cid in (
            "ENT_CYLINDER_NAMED",
            "ENT_CONE_NAMED",
            "SEC_CURVED_AXIAL",
            "SEC_CONE_RATIO_SUBSOLID",
            "GOAL_RESIDUAL_VOLUME",
            "P4_C2_AXIS_POINT_SECTION",
            "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER",
            "P6_DESC_1",
            "P6_DESC_2",
            "P6_AXIAL_1",
        )
    ]
    wl24 = [*p75_picks, *s2_picks, *ss1_picks]
    return wl185, wl24


def _load_holdout_150() -> list[dict[str, Any]]:
    import build_agci_benchmark_corpus as BG  # noqa: E402

    if not HOLDOUT150_PATH.is_file():
        raise FileNotFoundError(f"Missing Holdout-150 corpus: {HOLDOUT150_PATH}")
    hdoc = json.loads(HOLDOUT150_PATH.read_text(encoding="utf-8"))
    h_items: list[dict[str, Any]] = []
    for sname, arr in hdoc["strata"].items():
        for sp in arr:
            it = BG.hydrate_agci_spec(sp)
            exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
            h_items.append(
                {
                    "case_id": str(it["case_id"]),
                    "uid": f"Holdout150::{it['case_id']}",
                    "cohort": "Holdout150",
                    "stratum": str(sname),
                    "group_key": str(sp.get("family") or sname),
                    "frame": it["frame"],
                    "goal_specs": it["goal_specs"],
                    "expected_positive": exp_pos,
                }
            )
    return h_items


def load_regression_pools() -> dict[str, list[dict[str, Any]]]:
    """Load the four planner regression pools: development_185, Holdout150, Fresh64, Fresh38_planner."""
    import build_agci_benchmark_corpus as BG  # noqa: E402

    wl185, _ = load_cicesq_workloads()
    pools: dict[str, list[dict[str, Any]]] = {
        "development_185": [{**it, "uid": f"dev185::{it['case_id']}"} for it in wl185],
        "Holdout150": _load_holdout_150(),
        "Fresh64": [{**it, "uid": f"Fresh64::{it['case_id']}", "cohort": "Fresh64"} for it in hydrate_fresh64()],
    }
    corpus = json.loads(FRESH38_CORPUS_PATH.read_text(encoding="utf-8"))
    f38: list[dict[str, Any]] = []
    for sp in corpus["cases"]:
        if sp.get("spec_kind") == "typed_fact_next_v2":
            continue
        it = (
            dict(zip(("frame", "goal_specs"), hydrate_p75(sp)))
            if sp.get("spec_kind") == "p75_style"
            else BG.hydrate_agci_spec(sp)
        )
        f38.append(
            {
                **it,
                "case_id": sp["problem_id"],
                "uid": f"Fresh38::{sp['problem_id']}",
                "spec_kind": sp.get("spec_kind"),
                "expected_negative": bool(sp.get("expected_negative")),
            }
        )
    pools["Fresh38_planner"] = f38
    return pools


def materialize_blind_case(
    spec: dict[str, Any],
) -> tuple[str, ST.InitialGeometryFrame | None, tuple[GoalSpec, ...], dict[str, Any]]:
    """Materialize one preregistered qualification case from declarative JSON."""
    cid = str(spec["case_id"])
    kind = str(spec["spec_kind"])
    pt = str(spec["problem_text"])
    if kind == "typed_fact_next_v2":
        br = BR.bridge_verified_facts_to_construction_input(
            case_id=cid,
            problem_text=pt,
            raw_facts_payload=spec["payload"],
        )
        return (
            cid,
            br.frame,
            br.goal_specs,
            {
                "bridge_accepted": bool(br.accepted),
                "bridge_status": "ACCEPTED" if br.accepted else "REFUSED",
                "bridge_code": str(br.source_gate_code),
            },
        )

    def _make_metric(cfg: dict[str, Any]) -> tuple[M.Metric, tuple[tuple[str, ...], ...]]:
        raw_g = cfg.get("chart_metric")
        if raw_g is not None:
            rows = tuple(tuple(Fraction(str(x)) for x in row) for row in raw_g)
            m_strs = tuple(tuple(str(x) for x in row) for row in rows)
            return M.Metric(g=rows), m_strs
        m_id = (
            M.Metric.euclidean()
            if hasattr(M.Metric, "euclidean")
            else M.Metric(
                g=(
                    (Fraction(1), Fraction(0), Fraction(0)),
                    (Fraction(0), Fraction(1), Fraction(0)),
                    (Fraction(0), Fraction(0), Fraction(1)),
                )
            )
        )
        return m_id, (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))

    if kind == "poly_frame_v1":
        cfg = spec["poly_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        chart_m, m_strs = _make_metric(cfg)
        poly_verts_order = list(cfg["poly_vertices"])
        v_idx = {lbl: i for i, lbl in enumerate(poly_verts_order)}
        faces_spec: list[tuple[str, list[str]]] = [(str(fn), list(fv)) for fn, fv in cfg["faces"]]
        poly = SEC.Polyhedron(
            vertices=tuple(pts[l] for l in poly_verts_order),
            faces=tuple(tuple(v_idx[v] for v in fv) for _fn, fv in faces_spec),
        )
        edges = [tuple(e) for e in cfg["edges"]]
        segs: dict[str, E.Segment3] = {}
        lines: dict[str, E.Line3] = {}
        planes: dict[str, E.Plane3] = {}
        rels: list[tuple[str, tuple[str, ...], bool]] = []
        with M.using(chart_m):
            for u, v in edges:
                seg = E.Segment3.between(pts[u], pts[v])
                ln = E.Line3.through(pts[u], pts[v])
                segs[f"seg_{u}_{v}"] = seg
                lines[f"ln_{u}_{v}"] = ln
                lk = canonical_line_key(ln)
                rels.append(("point_on_line", (canonical_point_key(pts[u]), lk), False))
                rels.append(("point_on_line", (canonical_point_key(pts[v]), lk), False))
            for fname, fverts in faces_spec:
                pl = E.Plane3.through(pts[fverts[0]], pts[fverts[1]], pts[fverts[2]])
                planes[fname] = pl
                plk = canonical_plane_key(pl)
                for fv in fverts:
                    if pl.signed_eval(pts[fv]) == 0:
                        rels.append(("point_on_plane", (canonical_point_key(pts[fv]), plk), False))
                for i in range(len(fverts)):
                    u, v = fverts[i], fverts[(i + 1) % len(fverts)]
                    lk = canonical_line_key(E.Line3.through(pts[u], pts[v]))
                    rels.append(("line_in_plane", (lk, plk), False))
            for pl_id, pspec in (cfg.get("extra_planes") or {}).items():
                if "three_points" in pspec:
                    p1, p2, p3 = pspec["three_points"]
                    planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
                else:
                    planes[pl_id] = E.Plane3(
                        point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                        normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                    )
            for rk, rargs in cfg.get("given_relations") or ():
                mapped_args: list[str] = []
                for atyp, aval in rargs:
                    if atyp == "pt":
                        mapped_args.append(canonical_point_key(pts[aval]))
                    elif atyp == "pl":
                        mapped_args.append(canonical_plane_key(planes[aval]))
                    elif atyp == "ln":
                        ln_obj = lines.get(aval)
                        if ln_obj is None and isinstance(aval, str) and aval.startswith("ln_"):
                            parts = aval.split("_", 2)
                            if len(parts) == 3:
                                ln_obj = lines.get(f"ln_{parts[2]}_{parts[1]}")
                        if ln_obj is None:
                            raise KeyError(aval)
                        mapped_args.append(canonical_line_key(ln_obj))
                rels.append((str(rk), tuple(mapped_args), False))
        pending = tuple(
            ST.PendingConstruction(
                req_id=str(pc["req_id"]),
                operator_id=str(pc["operator_id"]),
                output_label=str(pc["output_label"]),
                input_refs=dict(pc.get("input_refs") or {}),
                params=dict(pc.get("params") or {}),
                source_fact_ref=str(pc.get("source_fact_ref") or ""),
                description=str(pc.get("description") or ""),
            )
            for pc in (cfg.get("pending_constructions") or ())
        )
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=chart_m,
            chart_metric_strs=m_strs,
            points=pts,
            lines=lines,
            segments=segs,
            planes=planes,
            polyhedron=poly,
            given_relations=tuple(dict.fromkeys(rels)),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=pending,
        )
        goals = tuple(
            GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"]
        )
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    if kind == "sphere_frame_v1":
        cfg = spec["sphere_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        chart_m, m_strs = _make_metric(cfg)
        c_lbl = str(cfg["center_label"])
        r_val = Fraction(str(cfg["radius"]))
        c_pt = pts[c_lbl]
        sph = SphereWitness(
            center=c_pt,
            radius_sq=r_val * r_val,
            rim_point=E.Vec3(c_pt.x + r_val, c_pt.y, c_pt.z),
            vertex_count=0,
            sphere_kind="given",
        )
        planes: dict[str, E.Plane3] = {}
        for pl_id, pspec in (cfg.get("planes") or {}).items():
            if "three_points" in pspec:
                p1, p2, p3 = pspec["three_points"]
                planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
            else:
                planes[pl_id] = E.Plane3(
                    point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                    normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                )
        rels = [
            ("point_on_plane", (canonical_point_key(c_pt), canonical_plane_key(pl)), False)
            for pl in planes.values()
            if pl.signed_eval(c_pt) == 0
        ]
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=chart_m,
            chart_metric_strs=m_strs,
            points=pts,
            lines={},
            segments={},
            planes=planes,
            polyhedron=None,
            spheres={"sph_main": sph},
            given_relations=tuple(rels),
            source_fact_refs={"sphere": ("s1",)},
            pending_constructions=(),
        )
        goals = tuple(
            GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"]
        )
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    if kind == "curved_frame_v1":
        cfg = spec["curved_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        m_id, m_strs = _make_metric({})
        c_kind = str(cfg["solid_kind"])
        c_lbl = str(cfg["center_label"])
        t_lbl = str(cfg["top_label"])
        r_val = Fraction(cfg["radius"])
        cs = CurvedSolidWitness(
            kind=c_kind,
            anchor=pts[c_lbl],
            apex_or_top=pts[t_lbl],
            radius_sq=r_val * r_val,
            height_sq=None,
        )
        planes = {}
        for pl_id, pspec in cfg["planes"].items():
            if "three_points" in pspec:
                p1, p2, p3 = pspec["three_points"]
                planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
            else:
                planes[pl_id] = E.Plane3(
                    point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                    normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                )
        lines = {lid: E.Line3.through(pts[lpts[0]], pts[lpts[1]]) for lid, lpts in (cfg.get("lines") or {}).items()}
        segs = {sid: E.Segment3(pts[spts[0]], pts[spts[1]]) for sid, spts in (cfg.get("segments") or {}).items()}
        rels = []
        for rk, rargs in cfg.get("given_relations") or ():
            mapped_args = []
            for atyp, aval in rargs:
                if atyp == "pt":
                    mapped_args.append(canonical_point_key(pts[aval]))
                elif atyp == "pl":
                    mapped_args.append(canonical_plane_key(planes[aval]))
                elif atyp == "ln":
                    mapped_args.append(canonical_line_key(lines[aval]))
            rels.append((str(rk), tuple(mapped_args), False))
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=m_id,
            chart_metric_strs=m_strs,
            points=pts,
            lines=lines,
            segments=segs,
            planes=planes,
            polyhedron=None,
            curved_solids={"csolid_main": cs},
            given_relations=tuple(rels),
            source_fact_refs={"curved_solid": ("s1",)},
            pending_constructions=(),
        )
        goals = tuple(
            GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"]
        )
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    raise ValueError(f"Unknown blind case spec_kind={kind!r}")


materialize_case = materialize_blind_case


def load_blind_cohort(path: Path, cohort_name: str) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for sp in raw["cases"]:
        cid, fr, gs, meta = materialize_blind_case(sp)
        exp_out = sp.get("expected_outcome")
        is_pos = (exp_out == "GOAL_VERIFIED") if exp_out is not None else bool(sp.get("expected_positive", True))
        out.append(
            {
                "case_id": cid,
                "cohort": cohort_name,
                "family": str(sp.get("family") or sp.get("category") or ""),
                "frame": fr,
                "goal_specs": gs,
                "expected_positive": is_pos,
                "expected_outcome": exp_out,
                "expected_bridge_refusal": bool(sp.get("expected_bridge_refusal", False)),
                "bridge_meta": meta,
                "problem_text": str(sp.get("problem_text") or ""),
                "raw_spec": sp,
            }
        )
    return out


def gcrpq_blind_fingerprints() -> dict[str, set[str]]:
    p = GCRPQ_DIR / "preregistered" / "independent_qualification_set.json"
    cids: set[str] = set()
    ts: set[str] = set()
    if p.is_file():
        d = json.loads(p.read_text(encoding="utf-8"))
        for c in d.get("cases") or ():
            if c.get("case_id"):
                cids.add(str(c["case_id"]))
            if c.get("problem_text"):
                ts.add(text_sha256(str(c["problem_text"])))
    return {"case_ids": cids, "text_sha256": ts}


def holdout69_fingerprints() -> dict[str, set[str]]:
    """Compute SHA-256 text & case-id exclusion fingerprints ONLY (never persist raw holdout text)."""
    text_hashes: set[str] = set()
    case_ids: set[str] = set()
    for fname in ("holdout.jsonl", "holdout_r2.jsonl"):
        p = SS1_P10_STORAGE / "dataset" / fname
        if not p.is_file():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            row = json.loads(ln)
            cid = str(row.get("case_id") or "").strip()
            if cid:
                case_ids.add(cid)
            pt = ""
            if isinstance(row.get("canonical"), dict):
                pt = str(row["canonical"].get("problem_text") or "")
            elif isinstance(row.get("text"), str):
                pt = row["text"]
            elif isinstance(row.get("messages"), list):
                for msg in row["messages"]:
                    if isinstance(msg, dict) and msg.get("role") == "user":
                        pt = str(msg.get("content") or "")
                        break
            norm_pt = norm_text_key(pt)
            if norm_pt:
                text_hashes.add(hashlib.sha256(norm_pt.encode("utf-8")).hexdigest())
    return {"case_ids": case_ids, "text_sha256": text_hashes}


def build_genuine_curved_multiaction_suite() -> list[dict[str, Any]]:
    """Build 10 curved and sphere-hosted multi-action cases across cone, frustum, cylinder, and hosted sphere."""
    m_id = M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    cases: list[dict[str, Any]] = []

    for idx, (r, h) in enumerate(
        [(Fraction(3), Fraction(4)), (Fraction(4), Fraction(6)), (Fraction(6), Fraction(8)), (Fraction(5), Fraction(12))],
        start=1,
    ):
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
        cone = CurvedSolidWitness(kind="cone", anchor=pts["O"], apex_or_top=pts["S"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["A"], pts["B"])
        pl_q = E.Plane3.through(pts["M"], pts["N"], pts["K"])
        pl_base_k, pl_q_k = canonical_plane_key(pl_base), canonical_plane_key(pl_q)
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
        goals = (
            GoalSpec("curved_section_area", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "a"),
            GoalSpec("curved_volume_ratio", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "a"),
            GoalSpec("curved_circumscribed_sphere_radius", {"curved_solid": "csolid_main", "solid_ref": "S.O", "center_label": "I"}, "a"),
            GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_CONE_{idx}",
            problem_text=f"Hình nón đỉnh S, đáy tâm O bán kính {r}, chiều cao {h}; mặt (Q) song song đáy qua MNK ở độ cao {h/2}; các điểm A, B, C trên đường tròn đáy.",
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
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cone_section_circumsphere", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    for idx, (r, h, zcut) in enumerate([(Fraction(6), Fraction(9), Fraction(3)), (Fraction(9), Fraction(12), Fraction(4))], start=1):
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h),
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "A": E.Vec3(r, Fraction(0), Fraction(0)),
            "B": E.Vec3(Fraction(0), r, Fraction(0)),
            "M": E.Vec3(r * (h - zcut) / h, Fraction(0), zcut),
            "N": E.Vec3(Fraction(0), r * (h - zcut) / h, zcut),
            "P": E.Vec3(-r * (h - zcut) / h, Fraction(0), zcut),
        }
        cone = CurvedSolidWitness(kind="cone", anchor=pts["O"], apex_or_top=pts["S"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["A"], pts["B"])
        pl_cut = E.Plane3.through(pts["M"], pts["N"], pts["P"])
        ln_so = E.Line3.through(pts["O"], pts["S"])
        rels = (
            ("parallel_plane_plane", (canonical_plane_key(pl_cut), canonical_plane_key(pl_base)), False),
            ("perp_line_plane", (canonical_line_key(ln_so), canonical_plane_key(pl_base)), False),
            ("point_on_plane", (canonical_point_key(pts["M"]), canonical_plane_key(pl_cut)), False),
        )
        goals = (
            GoalSpec("curved_residual_volume", {"curved_solid": "csolid_main", "plane": "pl_cut", "derived_id": "kn_top"}, "a"),
            GoalSpec("curved_section_radius", {"curved_solid": "csolid_main", "plane": "pl_cut"}, "a"),
            GoalSpec("curved_solid_volume", {"curved_solid": "csolid_main"}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_FRUSTUM_{idx}",
            problem_text=f"Hình nón đỉnh S đáy tâm O bán kính {r}, cao {h}; cắt bởi mặt phẳng song song đáy tại cao độ {zcut}. Tính bán kính thiết diện, thể tích nón cụt phần dưới và thể tích nón.",
            length_unit="a",
            chart_metric=m_id,
            chart_metric_strs=m_s,
            points=pts,
            lines={"ln_SO": ln_so},
            segments={"seg_SO": E.Segment3(pts["O"], pts["S"])},
            planes={"pl_base": pl_base, "pl_cut": pl_cut},
            polyhedron=None,
            curved_solids={"csolid_main": cone},
            given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)},
            pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cone_frustum_residual", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    for idx, (r, h, xoff) in enumerate([(Fraction(5), Fraction(8), Fraction(3)), (Fraction(10), Fraction(14), Fraction(6))], start=1):
        y_half = Fraction(4) if idx == 1 else Fraction(8)
        pts = {
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "Op": E.Vec3(Fraction(0), Fraction(0), h),
            "A": E.Vec3(xoff, -y_half, Fraction(0)),
            "B": E.Vec3(xoff, y_half, Fraction(0)),
            "C": E.Vec3(xoff, y_half, h),
            "D": E.Vec3(r, Fraction(0), Fraction(0)),
        }
        cyl = CurvedSolidWitness(kind="cylinder", anchor=pts["O"], apex_or_top=pts["Op"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["D"], E.Vec3(Fraction(0), r, Fraction(0)))
        pl_sec = E.Plane3.through(pts["A"], pts["B"], pts["C"])
        ln_ax = E.Line3.through(pts["O"], pts["Op"])
        rels = (
            ("perp_line_plane", (canonical_line_key(ln_ax), canonical_plane_key(pl_base)), False),
            ("point_on_plane", (canonical_point_key(pts["A"]), canonical_plane_key(pl_sec)), False),
        )
        goals = (
            GoalSpec("curved_section_area", {"curved_solid": "csolid_main", "plane": "pl_sec"}, "a"),
            GoalSpec("curved_solid_lateral_area", {"curved_solid": "csolid_main"}, "a"),
            GoalSpec("distance_point_plane", {"point": "O", "plane": ["A", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_CYL_{idx}",
            problem_text=f"Hình trụ trục OO' bán kính {r}, cao {h}; thiết diện song song trục tại khoảng cách {xoff} qua A,B,C. Tính diện tích thiết diện, diện tích xung quanh và khoảng cách từ O tới (ABC).",
            length_unit="a",
            chart_metric=m_id,
            chart_metric_strs=m_s,
            points=pts,
            lines={"ln_axis": ln_ax},
            segments={"seg_axis": E.Segment3(pts["O"], pts["Op"])},
            planes={"pl_base": pl_base, "pl_sec": pl_sec},
            polyhedron=None,
            curved_solids={"csolid_main": cyl},
            given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)},
            pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cylinder_section_and_distance", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    for idx, (r_py, h_py) in enumerate([(Fraction(6), Fraction(8)), (Fraction(3), Fraction(4))], start=1):
        a_l, b_l, h_s = Fraction(2) * r_py, Fraction(2) * (r_py + 2), Fraction(2) * h_py
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h_s),
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "B": E.Vec3(a_l, Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(0), b_l, Fraction(0)),
        }
        poly = SEC.Polyhedron(vertices=(pts["S"], pts["A"], pts["B"], pts["C"]), faces=((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1)))
        pl_abc = E.Plane3.through(pts["A"], pts["B"], pts["C"])
        plk = canonical_plane_key(pl_abc)
        lns = {
            "ln_SA": E.Line3.through(pts["S"], pts["A"]),
            "ln_AB": E.Line3.through(pts["A"], pts["B"]),
            "ln_BC": E.Line3.through(pts["B"], pts["C"]),
            "ln_CA": E.Line3.through(pts["C"], pts["A"]),
        }
        rels = (
            ("point_on_plane", (canonical_point_key(pts["A"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["B"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["C"]), plk), False),
            ("perp_line_plane", (canonical_line_key(lns["ln_SA"]), plk), False),
            ("perp_point_plane_witness", (canonical_point_key(pts["S"]), plk, canonical_point_key(pts["A"])), False),
        )
        goals = (
            GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
            GoalSpec("sphere_plane_section_area", {"plane": ["A", "B", "C"], "sphere_kind": "circumscribed", "base": ["A", "B", "C"]}, "a"),
            GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_HOSTED_SPH_{idx}",
            problem_text=f"Hình chóp S.ABC có SA={h_s} vuông góc (ABC), AB={a_l}, AC={b_l}; tính R mặt cầu ngoại tiếp, diện tích đường tròn giao tuyến với (ABC), và d(A,(SBC)).",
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
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "sphere_hosted_pyramid_secant", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    return cases


def _semantic_config_for_scene(title: str, scene3d: dict[str, Any]) -> dict[str, Any]:
    steps = (scene3d.get("formation") or {}).get("steps") or ()
    if not steps:
        steps = [{"step_index": 0, "learner_text": "Khởi tạo không gian mô phỏng."}]
    frames = []
    view_steps = []
    for idx, st in enumerate(steps):
        narr = str(st.get("learner_text") or st.get("title") or f"Bước dựng {idx + 1}")
        hl = list(st.get("focus_ids") or st.get("created_ids") or ())
        frames.append({"step_index": idx, "narration": narr, "objects": [], "highlighted_object_ids": [str(x) for x in hl if x]})
        view_steps.append({"view_index": idx, "frame_lo": idx, "frame_hi": idx, "narration": narr})
    return {
        "spec_version": "1.0",
        "title": title,
        "frames": frames,
        "view_steps": view_steps,
        "grouping_level": "step",
        "presentation_overflow": False,
        "execution_truncated": False,
    }


def _plan_signatures_distinct(plans: list[Any]) -> tuple[bool, list[list[str]]]:
    sigs = [[str(n.op_name) for n in p.proof_graph.nodes if n.node_type == "construction"] for p in plans]
    unique_sigs = {tuple(s) for s in sigs}
    return len(unique_sigs) == len(sigs) and len(unique_sigs) >= 2, sigs


def build_representative_scene_cases() -> list[dict[str, Any]]:
    """Build representative visual-acceptance cases spanning polyhedra, sections, curved solids, and sphere."""
    wl185, _ = load_cicesq_workloads()
    wl_by_id = {c["case_id"]: c for c in wl185}
    curved_by_id = {c["case_id"]: c for c in build_genuine_curved_multiaction_suite()}
    cgvis_pkg = json.loads((CGVIS_DIR / "fixtures/cgvis_verified_geometry_reference_package.json").read_text(encoding="utf-8"))
    cgvis_by_id = {r["case_id"]: r for r in cgvis_pkg["records"]}
    circ_p7 = json.loads((CIRC_DIR / "cycle4/fixtures/ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8"))["phase7_dev_payloads"]

    def _from_wl(cid: str, cat: str, label: str) -> dict[str, Any]:
        c = wl_by_id[cid]
        return {"case_id": cid, "category": cat, "label": label, "kind": "workload", "item": c, "problem_text": str(c.get("problem_text") or c["frame"].problem_text)}

    def _from_payload(cid: str, cat: str, label: str, pay: dict[str, Any], *, expected_b7b: str = "GOAL_VERIFIED") -> dict[str, Any]:
        return {"case_id": cid, "category": cat, "label": label, "kind": "typed_fact_next_v2", "payload": pay, "problem_text": str(pay["problem_text"]), "expected_b7b": expected_b7b}

    return [
        _from_wl("P75_67_m0_cuboid_vol", "1_basic_polyhedral", "Hình hộp chữ nhật — thể tích"),
        _from_payload("CGVIS_REF_S1_TETRA_PARAPHRASE_VOL", "2_pyramid_perp_edge", "Tứ diện H.UVW cạnh bên HU vuông góc đáy", cgvis_by_id["CGVIS_REF_S1_TETRA_PARAPHRASE_VOL"]["canonical_typed_fact_next_v2"]),
        _from_wl("P75_31_proj_sq_foot", "3_projection_point_plane", "Hình chiếu điểm lên mặt phẳng đáy"),
        _from_wl("P75_01_dpp_rect_pyr", "4_distance_point_plane", "Khoảng cách từ điểm đến mặt phẳng"),
        _from_wl("P75_12_alp_rtri_pyr", "5_angle_line_plane", "Góc giữa đường thẳng và mặt phẳng"),
        _from_wl("P75_17_dih_sq_pyr", "6_angle_between_planes", "Góc nhị diện giữa hai mặt phẳng"),
        _from_wl("P75_07_skew_sq_pyr", "7_skew_lines_common_perp", "Khoảng cách hai đường thẳng chéo nhau"),
        _from_payload("P7_D04", "8_described_points_centroid", "Điểm mô tả kết hợp (trung điểm + trọng tâm)", circ_p7["P7_D04"]["payload"]),
        _from_wl("P75_57_deep_ratio_dpl", "9_midpoints_and_ratio_points", "Điểm chia tỉ số & khoảng cách điểm-đường"),
        _from_wl("P75_29_sec_cube_construct", "10_polygonal_section", "Thiết diện đa giác trên hình lập phương"),
        _from_wl("P75_02_dpp_rtri_pyr", "11_multiple_methods", "Đa phương án dựng hình khác chiến lược"),
        _from_wl("P75_47_mg_rtri", "12_multi_goal_geometry", "Bài toán đa mục tiêu (d + góc + R mặt cầu)"),
        _from_payload("CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "13_cone_and_axial_section", "Hình nón & thiết diện qua trục", cgvis_by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"]["canonical_typed_fact_next_v2"]),
        {"case_id": "CPSEQ_CURVED_CYL_1", "category": "14_cylinder_and_circular_section", "label": "Hình trụ đa mục tiêu & thiết diện tròn", "kind": "workload", "item": curved_by_id["CPSEQ_CURVED_CYL_1"], "problem_text": str(curved_by_id["CPSEQ_CURVED_CYL_1"]["frame"].problem_text)},
        _from_wl("SEC_SPHERE_AT_DIST", "15_sphere_and_section", "Mặt cầu & thiết diện phẳng"),
        _from_wl("P75_41_sph_cuboid_r", "16_circumscribed_sphere", "Mặt cầu ngoại tiếp hình hộp chữ nhật"),
        {"case_id": "CPSEQ_HOSTED_SPH_1", "category": "17a_composite_hosted_sphere_d8_vs_d12", "label": "Mặt cầu ngoại tiếp đa mục tiêu CPSEQ_HOSTED_SPH_1", "kind": "hosted_sphere_diag", "item": curved_by_id["CPSEQ_HOSTED_SPH_1"], "problem_text": str(curved_by_id["CPSEQ_HOSTED_SPH_1"]["frame"].problem_text)},
        {"case_id": "CPSEQ_HOSTED_SPH_2", "category": "17b_composite_hosted_sphere_d8_vs_d12", "label": "Mặt cầu ngoại tiếp đa mục tiêu CPSEQ_HOSTED_SPH_2", "kind": "hosted_sphere_diag", "item": curved_by_id["CPSEQ_HOSTED_SPH_2"], "problem_text": str(curved_by_id["CPSEQ_HOSTED_SPH_2"]["frame"].problem_text)},
    ]


def run_representative_scene_case(spec: dict[str, Any], planner: Any, gf: Any) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Execute one representative case through DynamicConstructionPlanner + student-safe Scene3D projection."""
    cid = spec["case_id"]
    kind = spec["kind"]
    pt = spec["problem_text"]

    if kind == "typed_fact_next_v2":
        pay = spec["payload"]
        res = run_typed_fact_next_v2_route(pay)
        br = BR.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=pay)
        if not (br.accepted and br.frame is not None):
            b_code = str(getattr(br, "source_gate_code", None) or getattr(br, "source_gate_reason", None))
            return ({
                "case_id": cid,
                "category": spec["category"],
                "label": spec["label"],
                "render_in_browser": False,
                "l3_kernel_status": res.status,
                "bridge_accepted": False,
                "bridge_code": b_code,
                "b7b_status": "BRIDGE_REFUSED",
                "plans_count": 0,
                "l0_l4_all_passed": False,
                "student_zero_leak": True,
            }, None)
        it = {"case_id": cid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": pt}
    else:
        it = spec["item"]

    frame = it["frame"]

    def _exec_profile(*, depth: int = 8) -> dict[str, Any]:
        p_cold = DynamicConstructionPlanner(mode="v2")
        _pr_cold, wall_cold = run_case(
            p_cold, it, engine=CPSEQ_ENGINE, guide_fac=gf, max_plans=3, budget_extra={"max_depth": depth}, guide_overrides=WORK_UNITS_DEFAULT
        )
        pr_warm, wall_warm = run_case(
            planner, it, engine=CPSEQ_ENGINE, guide_fac=gf, max_plans=3, budget_extra={"max_depth": depth}, guide_overrides=WORK_UNITS_DEFAULT
        )
        if pr_warm.status != "GOAL_VERIFIED" or not pr_warm.plans:
            return {"depth": depth, "status": pr_warm.status, "cold_ms": round(wall_cold, 2), "warm_ms": round(wall_warm, 2), "plans_count": 0, "l0_l4_all_passed": False, "student_zero_leak": True, "safe_bundle": None}
        raw_bundle = PA.compile_multiplan_scene3d_bundle(frame, pr_warm.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        target_ans = {k: str(v) for p in pr_warm.plans for k, v in (p.answers or {}).items() if v is not None}
        if not target_ans and pr_warm.plans[0].answer:
            target_ans = {"q1": str(pr_warm.plans[0].answer)}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))
        l0_l4_all = True
        cont_issues: list[str] = []
        for idx, pl in enumerate(pr_warm.plans):
            sc = PA.compile_proof_graph_to_scene3d(frame, pl.proof_graph, pl.presentation_graph)
            vr = VR.verify_full_proof_and_scene(pl.proof_graph, frame.chart_metric, scene3d=sc, strict_node_replay=True)
            if not vr.passed:
                l0_l4_all = False
            ci = validate_construction_continuity(sc)
            if ci:
                cont_issues.extend(f"plan[{idx}]:{x}" for x in ci)
        equiv = len({tuple(sorted((p.answers or {}).items())) or (p.answer,) for p in pr_warm.plans}) == 1
        distinct_methods, sigs = _plan_signatures_distinct(list(pr_warm.plans))
        return {
            "depth": depth,
            "status": pr_warm.status,
            "cold_first_and_bundle_ms": round(wall_cold, 2),
            "warm_first_and_bundle_ms": round(wall_warm, 2),
            "plans_count": len(pr_warm.plans),
            "plans_mathematically_equivalent": equiv,
            "plans_distinct_strategies": distinct_methods if len(pr_warm.plans) >= 2 else None,
            "op_signatures": sigs,
            "l0_l4_all_passed": l0_l4_all and not cont_issues,
            "continuity_issues": cont_issues,
            "student_proj_valid": bool(aud["valid"]),
            "student_zero_leak": bool(aud["valid"] and not aud["prohibited_keys_found"] and not aud["leakage_violations"]),
            "safe_bundle": safe_bundle,
        }

    primary_d8 = _exec_profile(depth=8)
    diag_d12 = _exec_profile(depth=12) if kind == "hosted_sphere_diag" else None
    render_src = diag_d12 if (diag_d12 and diag_d12.get("safe_bundle")) else primary_d8
    envelope = None
    if render_src.get("safe_bundle") is not None:
        sb = render_src["safe_bundle"]
        scene0 = copy.deepcopy(sb["plans"][0]["scene3d"])
        envelope = {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": "geometry",
            "visual_mode": "3d",
            "title": spec["label"],
            "description": "Mô phỏng dựng hình học không gian 3D từ nhân chính xác.",
            "problem_statement": pt,
            "config": _semantic_config_for_scene(spec["label"], scene0),
            "scene3d": scene0,
            "alternative_plans": sb["plans"],
        }
        primary_d8.pop("safe_bundle", None)
        if diag_d12:
            diag_d12.pop("safe_bundle", None)

    summary = {"case_id": cid, "category": spec["category"], "label": spec["label"], "kind": kind, "render_in_browser": envelope is not None, "b7b_d8": primary_d8, "b7b_d12_diagnostic": diag_d12}
    return summary, envelope


def verify_plans_uncached_l0_l4_and_student(
    frame: Any,
    plans: tuple[Any, ...],
    *,
    problem_text: str = "",
) -> dict[str, Any]:
    """Uncached L0-L4 verification (`replay_cache=None`) and strict student-projection zero-leak audit."""
    if not plans:
        return {"plans_checked": 0, "all_l0_l4_passed": False, "student_leak_clean": False, "student_proj_valid": False, "multiplan_parity_verified": False}
    PA._BUNDLE_SCENE_CACHE.clear()
    bundle = PA.compile_multiplan_scene3d_bundle(frame, plans)
    safe = PA.project_student_facing_construction_bundle(bundle)
    mv = bundle.get("multiplan_validation") or {}
    parity_ok = bool(mv.get("valid") and mv.get("answer_parity_verified"))
    l0_l4_ok_n = leak_ok_n = proj_ok_n = 0
    for idx_p, plan in enumerate(plans):
        pg = plan.proof_graph
        pres = plan.presentation_graph
        sc = PA.compile_proof_graph_to_scene3d(frame, pg, pres)
        rep = VR.verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
        if rep.passed:
            l0_l4_ok_n += 1
        gnodes = [n for n in pg.nodes if n.node_type == "GOAL"]
        ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
        if not ans_toks:
            ans_toks = tuple(str(v) for v in (getattr(plan, "answers", None) or {}).values()) or (str(plan.answer),)
        leak = PA.validate_student_facing_no_answer_leakage(pg, pres, sc, target_answers=ans_toks, method_label=bundle["plans"][idx_p].get("method_label"), given_texts=(problem_text,))
        if leak.get("valid") and int(leak.get("issue_count", 0)) == 0:
            leak_ok_n += 1
        proj_pl = safe["plans"][idx_p]
        sub_proj = {"student_projection_version": safe.get("student_projection_version"), "audience": safe.get("audience"), "multiplan_validation": safe.get("multiplan_validation"), "plans": [proj_pl]}
        vproj = PA.validate_projected_student_bundle(sub_proj, target_answers=ans_toks, given_texts=(problem_text,))
        if "answer" not in proj_pl and "answers" not in proj_pl and "unique_answer" not in (safe.get("multiplan_validation") or {}) and bool(vproj.get("valid")):
            proj_ok_n += 1
    n = len(plans)
    return {
        "plans_checked": n,
        "plans_l0_l4_passed": l0_l4_ok_n,
        "all_l0_l4_passed": l0_l4_ok_n == n,
        "leak_clean_plans": leak_ok_n,
        "student_leak_clean": leak_ok_n == n,
        "proj_valid_plans": proj_ok_n,
        "student_proj_valid": proj_ok_n == n,
        "multiplan_parity_verified": parity_ok,
    }


def p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    return float(s[min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))])


def cluster_bootstrap(
    cand: dict[str, list[float]],
    base: dict[str, list[float]],
    *,
    ids: list[str] | None = None,
    n_boot: int = 4000,
    seed: int = SEED,
) -> dict[str, Any]:
    cids = sorted(ids if ids is not None else (set(cand) & set(base)))
    cids = [c for c in cids if cand.get(c) and base.get(c)]
    n = len(cids)
    if n == 0:
        return {"clusters": 0}
    cc = [cand[c] for c in cids]
    bb = [base[c] for c in cids]
    cf = [x for cl in cc for x in cl]
    bf = [x for cl in bb for x in cl]
    pr = [statistics.mean(cc[i]) / max(1e-6, statistics.mean(bb[i])) for i in range(n)]
    rng = random.Random(seed)
    b95, bm, bp = [], [], []
    for _ in range(n_boot):
        ix = [rng.randrange(n) for _ in range(n)]
        xc = [x for i in ix for x in cc[i]]
        xb = [x for i in ix for x in bb[i]]
        b95.append(p95(xc) / max(1e-6, p95(xb)))
        bm.append((sum(xc) / len(xc)) / max(1e-6, sum(xb) / len(xb)))
        bp.append(sum(pr[i] for i in ix) / n)
    for arr in (b95, bm, bp):
        arr.sort()
    lo, hi = max(0, int(0.025 * n_boot)), min(n_boot - 1, int(0.975 * n_boot))
    return {
        "clusters": n,
        "samples_per_arm": len(cf),
        "cand_p95_ms": round(p95(cf), 4),
        "base_p95_ms": round(p95(bf), 4),
        "p95_ratio": round(p95(cf) / max(1e-6, p95(bf)), 4),
        "p95_paired_ci_95": [round(b95[lo], 4), round(b95[hi], 4)],
        "cand_mean_ms": round(statistics.mean(cf), 4),
        "base_mean_ms": round(statistics.mean(bf), 4),
        "mean_ratio": round(statistics.mean(cf) / max(1e-6, statistics.mean(bf)), 4),
        "mean_paired_ci_95": [round(bm[lo], 4), round(bm[hi], 4)],
        "paired_per_case_ratio_mean": round(statistics.mean(pr), 4),
        "paired_per_case_ratio_ci_95": [round(bp[lo], 4), round(bp[hi], 4)],
    }


def exact_wilcoxon_signed_rank(xs: Sequence[float], ys: Sequence[float]) -> dict[str, Any]:
    if len(xs) != len(ys):
        raise ValueError("Paired Wilcoxon requires equal-length sequences")
    wins = sum(1 for x, y in zip(xs, ys) if x < y)
    ties = sum(1 for x, y in zip(xs, ys) if x == y)
    losses = sum(1 for x, y in zip(xs, ys) if x > y)
    diffs = [(x - y) for x, y in zip(xs, ys) if x != y]
    n = len(diffs)
    if n == 0:
        return {"n_total": len(xs), "n_nonzero": 0, "wins_x_lt_y": wins, "ties": ties, "losses_x_gt_y": losses, "w_plus": 0.0, "w_minus": 0.0, "p_value": 1.0, "method": "degenerate_all_zero"}
    indexed = sorted((abs(d), 1 if d > 0 else -1) for d in diffs)
    ranks = [0.0] * n
    tie_sizes: list[int] = []
    i = 0
    while i < n:
        j = i + 1
        while j < n and indexed[j][0] == indexed[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[k] = avg_rank
        tie_sizes.append(j - i)
        i = j
    w_plus = sum(r for (_, sgn), r in zip(indexed, ranks) if sgn > 0)
    w_minus = sum(r for (_, sgn), r in zip(indexed, ranks) if sgn < 0)
    w_stat = min(w_plus, w_minus)
    total_rank = n * (n + 1) / 2.0
    if n <= 18:
        r2 = tuple(int(round(2.0 * rv)) for rv in ranks)
        obs2 = min(int(round(2.0 * w_plus)), int(round(2.0 * w_minus)))
        freq: dict[int, int] = {0: 1}
        for rv in r2:
            nxt: dict[int, int] = {}
            for s, c in freq.items():
                nxt[s] = nxt.get(s, 0) + c
                nxt[s + rv] = nxt.get(s + rv, 0) + c
            freq = nxt
        tot2 = sum(r2)
        extreme = sum(cnt for s2, cnt in freq.items() if min(s2, tot2 - s2) <= obs2)
        pval = min(1.0, extreme / float(1 << n))
        method = "exact_dp"
    else:
        mean_w = total_rank / 2.0
        tie_corr = sum(t * (t * t - 1) for t in tie_sizes)
        var_w = (n * (n + 1) * (2 * n + 1) - 0.5 * tie_corr) / 24.0
        pval = 1.0 if var_w <= 0.0 else math.erfc(max(0.0, (abs(w_stat - mean_w) - 0.5) / math.sqrt(var_w)) / math.sqrt(2.0))
        method = "normal_approx_tie_corrected"
    return {
        "n_total": len(xs),
        "n_nonzero": n,
        "wins_x_lt_y": wins,
        "ties": ties,
        "losses_x_gt_y": losses,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "p_value": float(f"{pval:.6g}"),
        "method": method,
    }


def cliffs_delta(xs: Sequence[float], ys: Sequence[float]) -> float:
    if not xs or not ys:
        return 0.0
    gt = sum(1 for x in xs for y in ys if x > y)
    lt = sum(1 for x in xs for y in ys if x < y)
    return round((gt - lt) / float(len(xs) * len(ys)), 4)


cliffs_delta_unpaired = cliffs_delta


def holm_bonferroni(pvals: Sequence[float]) -> list[float]:
    m = len(pvals)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda idx: float(pvals[idx]))
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        running_max = max(running_max, min(1.0, float(pvals[idx]) * float(m - rank)))
        adj[idx] = float(f"{running_max:.6g}")
    return adj


def paired_rank_biserial(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    w = exact_wilcoxon_signed_rank(xs, ys)
    tot_w = float(w["w_plus"]) + float(w["w_minus"])
    if tot_w <= 0.0:
        return None
    return round((float(w["w_plus"]) - float(w["w_minus"])) / tot_w, 4)


def paired_win_tie_loss(xs: Sequence[float], ys: Sequence[float]) -> dict[str, int]:
    return {
        "wins_x_lt_y": sum(1 for x, y in zip(xs, ys) if x < y),
        "ties": sum(1 for x, y in zip(xs, ys) if x == y),
        "losses_x_gt_y": sum(1 for x, y in zip(xs, ys) if x > y),
    }


def exact_cluster_permutation_test(
    cand_by_cluster: dict[str, list[float]],
    base_by_cluster: dict[str, list[float]],
    *,
    n_mc: int = 10000,
    seed: int = SEED,
) -> dict[str, Any]:
    common_clusters = sorted(set(cand_by_cluster.keys()) & set(base_by_cluster.keys()))
    diffs = [
        (sum(cand_by_cluster[ck]) / len(cand_by_cluster[ck])) - (sum(base_by_cluster[ck]) / len(base_by_cluster[ck]))
        for ck in common_clusters
        if cand_by_cluster[ck] and base_by_cluster[ck]
    ]
    nz = [d for d in diffs if abs(d) > 1e-12]
    k_total, k_nz = len(diffs), len(nz)
    obs = sum(diffs) / k_total if k_total else 0.0
    if k_nz == 0:
        return {"clusters_total": k_total, "clusters_nonzero": 0, "mean_cluster_diff": 0.0, "p_value": 1.0, "method": "degenerate_all_zero"}
    obs_abs = abs(sum(nz))
    if k_nz <= 18:
        sums = [0.0]
        for d in nz:
            sums = [s + d for s in sums] + [s - d for s in sums]
        extreme = sum(1 for s in sums if abs(s) >= obs_abs - 1e-12)
        return {"clusters_total": k_total, "clusters_nonzero": k_nz, "mean_cluster_diff": round(obs, 4), "p_value": float(f"{min(1.0, extreme / float(1 << k_nz)):.6g}"), "method": "exact_cluster_sign_flip"}
    rng = random.Random(seed)
    extreme = sum(1 for _ in range(n_mc) if abs(sum(d if rng.random() < 0.5 else -d for d in nz)) >= obs_abs - 1e-12)
    return {"clusters_total": k_total, "clusters_nonzero": k_nz, "mean_cluster_diff": round(obs, 4), "p_value": float(f"{min(1.0, (extreme + 1) / float(n_mc + 1)):.6g}"), "method": f"mc_cluster_sign_flip_{n_mc}"}


def construction_goal_verified(goal: dict[str, Any], response: dict[str, Any]) -> bool:
    """Check a requested section or intersection-line goal using its exact Scene3D witness or section certificate."""
    route = response.get("route_d") or {}
    if route.get("status") != "SERVED":
        return False
    scene = (response.get("envelope") or {}).get("scene3d") or {}
    objects = {obj["id"]: obj for obj in scene.get("objects") or []}
    operands = goal["operands"]
    if goal["goal_kind"] == "construct_section":
        plane = set(operands["plane"])
        for cert in route.get("sections") or []:
            section = objects.get(cert["section_object_id"], {})
            closure = cert["closure_certificate"]
            if (
                set(cert["plane_points"]) == plane
                and closure.get("verified") is True
                and section.get("closed") is True
                and section.get("polygon") == closure.get("polygon")
            ):
                return True
        return False
    if goal["goal_kind"] != "construct_intersection_line":
        return False
    expected = {frozenset(operands[key]) for key in ("plane1", "plane2")}
    for line in objects.values():
        if line.get("type") != "line3" or line.get("producer") != "intersect_plane_plane":
            continue
        planes = [objects.get(key, {}) for key in line.get("depends", ())]
        if len(planes) != 2 or any(plane.get("type") != "plane3" for plane in planes):
            continue
        labels = {
            frozenset((objects.get(key, {}).get("notation") or key).replace("′", "'") for key in plane["depends"])
            for plane in planes
        }
        if labels != expected:
            continue
        point = tuple(Fraction(v) for v in line["point"])
        direction = tuple(Fraction(v) for v in line["direction"])
        normals = [tuple(Fraction(v) for v in plane["normal"]) for plane in planes]
        independent = any(
            normals[0][i] * normals[1][j] != normals[1][i] * normals[0][j]
            for i, j in ((0, 1), (0, 2), (1, 2))
        )
        if independent and any(direction) and all(
            sum(n * d for n, d in zip(normal, direction, strict=True)) == 0
            and sum(n * p for n, p in zip(normal, point, strict=True))
            == sum(n * q for n, q in zip(normal, tuple(Fraction(v) for v in plane["point"]), strict=True))
            for normal, plane in zip(normals, planes, strict=True)
        ):
            return True
    return False

