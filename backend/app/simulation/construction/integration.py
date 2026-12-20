# -*- coding: utf-8 -*-
"""Controlled feature-flagged integration adapter (`dynamic-construction-integration-adapter/1`).

Implements `AXO_DYNAMIC_CONSTRUCTION_MODE` with 3 isolated modes:
- `"experimental"` (default after Candidate 162 cutover): uses Dynamic Construction Planner ONLY when Source Gate
  accepts, L0–L4 passes, Scene3D passes `validate_construction_continuity`, and execution completes within timeout;
  otherwise fails closed or skips/falls back to verified Hybrid output (Hybrid stays answer authority).
- `"off"` (instant rollback): runs ONLY verified product pipeline `function_route.run_fact_route` + `adapter4_route.build_adapter4_response`
- `"shadow"`: serves verified product pipeline, runs Dynamic Construction Planner offline on Source-Gate-verified input,
  and emits `ShadowComparisonReceipt` without affecting user output or performing any external AI call
"""
from __future__ import annotations

import os
import time
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

from . import INTEGRATION_ADAPTER_VERSION
from .bridge import bridge_verified_facts_to_construction_input
from .model2_advisor import create_model2_advisor
from .planner import DynamicConstructionPlanner, SearchBudget
from .presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d
from .verifier import verify_full_proof_and_scene

DynamicMode = Literal["off", "shadow", "experimental"]
VALID_DYNAMIC_MODES = frozenset({"off", "shadow", "experimental"})



@lru_cache(maxsize=1)
def _construction_runtime_content_digest() -> str:
    """Short cross-platform (LF-normalized) content digest of construction & presentation runtime modules.

    Ensures any meaningful change to construction planning, grounding, continuity, or presentation
    automatically advances `dynamic_cache_policy_suffix()` even within the same `CACHE_VERSION`,
    preventing stale `SimulationCache` or `LearningHistoryEntry` rows from masquerading as current.
    """
    base = Path(__file__).resolve().parent
    files = (
        base / "bridge.py",
        base / "educational_presentation.py",
        base / "graph.py",
        base / "operators.py",
        base / "planner.py",
        base / "presentation_adapter.py",
        base / "state.py",
        base.parent / "geometry_functions" / "construction_continuity.py",
    )
    h = sha256()
    for path in files:
        h.update(path.name.encode("utf-8"))
        h.update(b"\x00")
        try:
            raw = path.read_bytes().replace(b"\r\n", b"\n")
        except OSError:
            raw = b""
        h.update(raw)
        h.update(b"\x00")
    return h.hexdigest()[:12]


def dynamic_cache_policy_suffix() -> str:
    """Suffix of `main.ROUTE_D_CACHE_POLICY`: `""` unless this process serves dynamic plans (`experimental`), so the
    default policy stays `"<CACHE_VERSION>:route-d"`. Otherwise a short hash of everything that shapes the attached
    plans (adapter, planner, search engine, operator contract, answer comparator, and runtime module content), so rows
    from another planner, comparator, or presentation revision never answer each other. Admission capacity is NOT
    identity: a response whose plans were skipped for a transient reason is never cached (see `TRANSIENT_SKIP_CODES`)."""
    if resolve_dynamic_construction_mode() != "experimental":
        return ""
    from . import PRESENTATION_STEP_GRAPH_SCHEMA, SCENE3D_BRIDGE_VERSION, VERIFIED_INPUT_BRIDGE_VERSION
    from .answer_equivalence import COMPARATOR_VERSION
    from .planner import DYNAMIC_PLANNER_V2_VERSION
    from .policy import DEFAULT_SEARCH_ENGINE, SEARCH_ENGINES, operator_contract_hash, trained_policy_cache_identity
    from app.ai.local_slm_runtime import compute_model1_semantic_fingerprint

    engine = (os.getenv("AXO_CONSTRUCTION_SEARCH_ENGINE") or DEFAULT_SEARCH_ENGINE).strip().lower()
    engine = engine if engine in SEARCH_ENGINES else DEFAULT_SEARCH_ENGINE
    simfirst_mode = (os.getenv("AXO_SIMULATION_FIRST_MODE") or "on").strip().lower()
    m1_fp = compute_model1_semantic_fingerprint()
    # Every version that shapes the CACHED envelope: a Scene3D or presentation change without a new suffix served
    # stale broken scenes (same CACHE_VERSION across passes). Model 2 (`trained_policy`) can change which alternative
    # plans are found: its pin + controller join the identity (`""` when off ⇒ unchanged).
    parts = (
        INTEGRATION_ADAPTER_VERSION,
        VERIFIED_INPUT_BRIDGE_VERSION,
        DYNAMIC_PLANNER_V2_VERSION,
        engine,
        operator_contract_hash(),
        COMPARATOR_VERSION,
        SCENE3D_BRIDGE_VERSION,
        PRESENTATION_STEP_GRAPH_SCHEMA,
        "simfirst-int/1",
        simfirst_mode,
        "student-construction-bundle/1",
        m1_fp,
        _construction_runtime_content_digest(),
    )
    m2 = trained_policy_cache_identity()
    ident = "|".join(parts + ((m2,) if m2 else ()))
    return ":dyn:" + sha256(ident.encode("utf-8")).hexdigest()[:12]


def build_effective_vacl_cache_identity(
    *,
    model1_identity: str,
    model2_artifact_path: Any = None,
    model2_policy: Any = None,
    search_engine: str | None = None,
    timeout_mode: str = "work_units",
    work_units: int = 4096,
    search_budgets: dict[str, Any] | None = None,
    stage_b_progress_window: int = 128,
    student_projection_version: str = "student-construction-bundle/1",
    runtime_flags: dict[str, Any] | None = None,
) -> str:
    """Coordinated-integration cache identity helper covering Model 1/2 hashes, work_units, W128 & student projection.

    Does NOT alter `dynamic_cache_policy_suffix()` or `CACHE_VERSION='166'` while `AXO_VACL_MODE='off'`.
    """
    from .policy import DEFAULT_SEARCH_ENGINE
    from .vacl.registry import build_effective_vacl_cache_identity as _build_ident

    ident = _build_ident(
        model1_identity=model1_identity,
        model2_artifact_path=model2_artifact_path,
        model2_policy=model2_policy,
        search_engine=search_engine or DEFAULT_SEARCH_ENGINE,
        timeout_mode=timeout_mode,
        work_units=work_units,
        search_budgets=search_budgets,
        stage_b_progress_window=stage_b_progress_window,
        student_projection_version=student_projection_version,
        runtime_flags=runtime_flags,
    )
    return ident.digest()


#: Skips that say nothing about the problem — a retry may attach plans. `/api/analyze` must not cache such a response
#: (`main._dynamic_construction_deferred`); stable skips (Source Gate, unsupported goal, proven mismatch, no plan within
#: the deterministic R1 budget) may be cached like any served result.
TRANSIENT_SKIP_CODES = frozenset({"CONSTRUCTION_CAPACITY_EXHAUSTED", "SEARCH_TIMEOUT", "DYNAMIC_CONSTRUCTION_FAULT",
                                  "CONSTRUCTION_WORKER_FAILURE", "CONSTRUCTION_WORKER_INVALID_OUTPUT"})


def plans_agree_with_authority(authority: Any, goal_specs: Any, plans: Any) -> dict[str, Any]:
    """Exact semantic agreement of EVERY plan with Hybrid (the answer authority): `answer_equivalence.compare_answers`
    per plan; the worst verdict wins (NOT_EQUIVALENT > UNKNOWN > EQUIVALENT). Only EQUIVALENT allows attachment."""
    goals = [{"goal_kind": g.goal_kind, "operands": dict(g.operands)} for g in goal_specs]
    return _agreement(authority, goals, [p.answers_exact or {} for p in plans or ()])


def _agreement(authority: Any, goals: list[dict[str, Any]], plan_answers: list[dict[str, Any]]) -> dict[str, Any]:
    from .answer_equivalence import ASK_TO_FAMILY, EQUIVALENT, NOT_EQUIVALENT, PLANNER_TO_FAMILY, UNKNOWN, compare_answers

    calls = [dict(c) for c in (getattr(authority, "calls", None) or []) if isinstance(c, dict)]
    exact = dict(getattr(authority, "answer_exact", None) or {})
    hyb_points = getattr(authority, "points", None)
    scene_cfg = ((getattr(authority, "details", None) or {}).get("scene_configuration") or {})
    if scene_cfg.get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE" and not (getattr(authority, "answers", None) or exact):
        if not goals or not plan_answers:
            return {"verdict": UNKNOWN, "reason": "NO_PLANS", "per_goal": []}
        expected_fams: list[str] = []
        for c in calls:
            fn = str(c.get("fn") or "")
            if fn in ASK_TO_FAMILY:
                expected_fams.append(ASK_TO_FAMILY[fn])
            elif fn == "section":
                expected_fams.append("construct_section")
            elif fn == "intersection_line":
                expected_fams.append("construct_intersection_line")
            elif fn == "common_perpendicular":
                expected_fams.append("distance_skew_lines")
        goal_fams = [PLANNER_TO_FAMILY.get(str(g.get("goal_kind") or ""), str(g.get("goal_kind") or "")) for g in goals]
        if expected_fams:
            if sorted(goal_fams) != sorted(expected_fams):
                return {"verdict": UNKNOWN, "reason": "GOAL_SETS_DIFFER", "per_goal": []}
        elif not all(gf == "construct_point" for gf in goal_fams):
            return {"verdict": UNKNOWN, "reason": "GOAL_SETS_DIFFER", "per_goal": []}
        for pa in plan_answers:
            if not isinstance(pa, dict):
                return {"verdict": UNKNOWN, "reason": "SIMULATION_FIRST_WITNESS_MISSING", "per_goal": []}
            for i in range(len(goals)):
                gv = pa.get(f"q{i + 1}")
                if gv is None or (isinstance(gv, dict) and gv.get("mode") == "witness_only" and gv.get("witness_verified") is not True):
                    return {"verdict": UNKNOWN, "reason": "SIMULATION_FIRST_WITNESS_MISSING", "per_goal": []}
        return {
            "verdict": EQUIVALENT,
            "reason": "SIMULATION_FIRST_ILLUSTRATIVE_CONSTRUCTION_VERIFIED",
            "per_goal": [
                {"family": gf, "verdict": EQUIVALENT, "reason": "SIMULATION_FIRST_ILLUSTRATIVE_CONSTRUCTION_VERIFIED"}
                for gf in goal_fams
            ],
        }
    worst: dict[str, Any] | None = None
    for answers in plan_answers:
        pg = [{**g, "exact": answers.get(f"q{i + 1}")} for i, g in enumerate(goals)]
        r = compare_answers(hybrid_calls=calls, hybrid_exact=exact, planner_goals=pg, hybrid_points=hyb_points)
        rank = {EQUIVALENT: 0, UNKNOWN: 1, NOT_EQUIVALENT: 2}[r["verdict"]]
        if worst is None or rank > {EQUIVALENT: 0, UNKNOWN: 1, NOT_EQUIVALENT: 2}[worst["verdict"]]:
            worst = r
    return worst or {"verdict": UNKNOWN, "reason": "NO_PLANS", "per_goal": []}


def preload_worker_modules() -> None:
    """Construction worker start (`worker_pool._init_worker`): the Hybrid route and local parser that `analyze-text`
    calls, imported before the first job. Never `app.main`, the database or a model runtime."""
    from app.ai import adapter4_route, local_geometry_parser, slm_verified_normalizer  # noqa: F401


def _scrub_illustrative_plan_payloads(plans: list[dict[str, Any]]) -> None:
    """Remove computed numeric goal values from illustrative SS2 plan payloads (preserving L0-L4 Scene3D geometry)."""
    note_txt = "Xác định hình học mục tiêu trên cấu hình minh họa (không tính giá trị số do đề không ấn định kích thước duy nhất)."
    for pl in plans:
        if not isinstance(pl, dict):
            continue
        pl.pop("answer", None)
        pl.pop("answers", None)
        sc = pl.get("scene3d")
        if not isinstance(sc, dict):
            continue
        stripped_qids: set[str] = set()
        for obj in sc.get("objects") or ():
            if isinstance(obj, dict) and obj.get("type") == "quantity" and obj.get("origin") != "given":
                stripped_qids.add(str(obj.get("id") or ""))
                for k in ("value", "exact", "display_value", "formula", "formulas"):
                    obj.pop(k, None)
                if isinstance(obj.get("measured_quantity"), dict):
                    obj["measured_quantity"].pop("value", None)
                    obj["measured_quantity"].pop("exact", None)
                obj["illustrative_only"] = True
                obj["numeric_answer_determined"] = False
        for ev in sc.get("events") or ():
            if isinstance(ev, dict) and (ev.get("object") in stripped_qids or ev.get("semantic_kind") == "FINAL_RESULT"):
                ev["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                if ev.get("object") in stripped_qids:
                    ev["learner_text"] = note_txt
                    ev["explanation"] = note_txt
        for fst in (sc.get("formation") or {}).get("steps") or ():
            if not isinstance(fst, dict):
                continue
            if isinstance(fst.get("readout_ids"), list):
                fst["readout_ids"] = [rid for rid in fst["readout_ids"] if rid not in stripped_qids]
            created = set(fst.get("created_ids") or ())
            if (created & stripped_qids) or fst.get("semantic_kind") == "FINAL_RESULT":
                fst["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                if not (created - stripped_qids):
                    fst["learner_text"] = note_txt
                if isinstance(fst.get("step_summary"), dict):
                    fst["step_summary"].pop("result", None)


def _hook_work(
    raw_facts_payload: Any,
    problem_text: str,
    case_id: str,
    max_plans: int,
    allow_illustrative_construction: bool = False,
    scrub_numeric_answers: bool = False,
) -> dict[str, Any]:
    """The CPU part of the `/api/analyze` hook — bridge (Source Gate) → planner → L0–L4 → Scene3D bundle — run in a
    construction worker (or inline). Returns plain data; the API process compares answers and decides."""
    t0 = time.perf_counter()
    bridge_res = bridge_verified_facts_to_construction_input(
        case_id=case_id,
        problem_text=problem_text,
        raw_facts_payload=raw_facts_payload,
        allow_illustrative_construction=allow_illustrative_construction,
    )
    if not bridge_res.accepted or bridge_res.frame is None or not bridge_res.goal_specs:
        return {"status": "SKIPPED", "reason_code": bridge_res.source_gate_code or "SOURCE_GATE_REFUSED"}
    from .model2_advisor import resolve_model2_advisor_mode
    from .policy import plan_for_advisor_mode

    # The server's own Model 2 mode (a request cannot raise it). Only `trained_policy` changes the search order; the
    # Exact Kernel, L0–L4 and the comparator below decide what is attached, Hybrid stays the answer authority.
    # For illustrative or pure construction requests, skip scalar answer evaluation causally inside SS2 planner/verifier.
    compute_scalar = not (allow_illustrative_construction or scrub_numeric_answers)
    res = plan_for_advisor_mode(
        DynamicConstructionPlanner(mode="v2"),
        resolve_model2_advisor_mode(None),
        frame=bridge_res.frame,
        goal_specs=bridge_res.goal_specs,
        budget=SearchBudget(max_plans=max_plans),
        compute_scalar_answer=compute_scalar,
    )
    m2 = res.telemetry.get("model2_policy")
    if res.status != "GOAL_VERIFIED" or res.best_plan is None:
        return {"status": "SKIPPED", "reason_code": res.failure_code or res.status}
    best = res.best_plan
    scene3d = compile_proof_graph_to_scene3d(bridge_res.frame, best.proof_graph, best.presentation_graph)
    rep = verify_full_proof_and_scene(best.proof_graph, bridge_res.frame.chart_metric, scene3d=scene3d, strict_node_replay=True)
    if not rep.passed:
        return {"status": "SKIPPED", "reason_code": rep.failure_code or "VERIFICATION_FAILED"}
    bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans, deduplicate_isomorphic=True)
    if not bundle["multiplan_validation"]["valid"]:
        return {"status": "SKIPPED", "reason_code": "SCENE3D_CONTINUITY_FAILED"}
    dc_meta: dict[str, Any] = {
        "plans_count": bundle["plans_count"],
        "raw_plans_count": bundle.get("raw_plans_count", len(res.plans)),
        "deduplicated_isomorphic_count": bundle.get("deduplicated_isomorphic_count", 0),
        "proof_graph_id": best.proof_graph.graph_id,
        "planner_version": res.planner_version,
        "search_engine": res.telemetry.get("search_engine", "legacy"),
        "work_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        **({"model2_policy": m2} if m2 else {}),  # absent when Model 2 is off ⇒ default response unchanged
    }
    if allow_illustrative_construction or scrub_numeric_answers:
        _scrub_illustrative_plan_payloads(bundle["plans"])
        dc_meta["illustrative_only"] = True
        dc_meta["numeric_answer_determined"] = False
    else:
        dc_meta["answer"] = best.answer
        dc_meta["answers"] = dict(best.answers)
    return {
        "status": "VERIFIED",
        "goals": [{"goal_kind": g.goal_kind, "operands": dict(g.operands)} for g in bridge_res.goal_specs],
        "plan_answers_exact": [dict(p.answers_exact or {}) for p in res.plans],
        "alternative_plans": bundle["plans"],
        "dynamic_construction": dc_meta,
    }


def _work_result_ok(out: Any) -> bool:
    """Shape check of a worker's result before anything from it reaches a response."""
    if not isinstance(out, dict) or out.get("status") not in ("VERIFIED", "SKIPPED"):
        return False
    if out["status"] == "SKIPPED":
        return isinstance(out.get("reason_code"), str)
    goals, answers, plans, dc = out.get("goals"), out.get("plan_answers_exact"), out.get("alternative_plans"), out.get("dynamic_construction")
    return (isinstance(goals, list) and bool(goals) and all(isinstance(g, dict) and isinstance(g.get("goal_kind"), str) and isinstance(g.get("operands"), dict) for g in goals)
            and isinstance(answers, list) and bool(answers) and all(isinstance(a, dict) for a in answers)
            and isinstance(plans, list) and bool(plans) and isinstance(dc, dict))


def verified_construction_for_served_result(
    *,
    raw_facts_payload: Any,
    problem_text: str,
    authority: Any,
    case_id: str = "analyze",
    max_plans: int = 3,
    mode: str | None = None,
) -> dict[str, Any]:
    """`/api/analyze` hook: dynamic construction steps for a result Hybrid ALREADY served (`authority`: its
    `KetQuaTuyen` — answers, exact answers, `ask_*` calls; never modified, never sent to a worker).

    Runs only in `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` (off ⇒ no slot, no worker, no planner, no Model 2), on
    the same Source-Gate-verified typed facts (no second extraction, no provider call), under ONE admission slot taken
    without waiting; the search itself runs in a construction worker (`worker_pool`) unless execution is `inline`.
    Returns `{"status": "ATTACHED", ...}` only when the search is verified, final L0–L4 with Scene3D passes, the bundle
    is valid and every plan is EXACTLY equivalent to Hybrid's answers (checked here, in the API process). Otherwise
    `{"status": "SKIPPED", "reason_code", "transient"}` and the caller serves Hybrid unchanged. Never raises.
    """
    from concurrent.futures.process import BrokenProcessPool

    from . import admission

    if resolve_dynamic_construction_mode(mode) != "experimental":
        return {"status": "SKIPPED", "reason_code": "DYNAMIC_CONSTRUCTION_OFF", "transient": False}
    if admission.in_admitted_search():  # e.g. analyze-text borrowing this route's envelope: it already searched
        return {"status": "SKIPPED", "reason_code": "NESTED_CONSTRUCTION_CALL", "transient": False}
    t0 = time.perf_counter()

    def skipped(code: str, **extra: Any) -> dict[str, Any]:
        return {"status": "SKIPPED", "reason_code": code, "transient": code in TRANSIENT_SKIP_CODES, **extra}

    scene_cfg = (getattr(authority, "details", None) or {}).get("scene_configuration") or {}
    allow_illustrative = scene_cfg.get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE"
    scrub_numeric = allow_illustrative or not (getattr(authority, "answers", None) or getattr(authority, "answer_exact", None))
    try:
        out = admission.controller().execute(
            _hook_work,
            raw_facts_payload,
            problem_text,
            case_id,
            max_plans,
            allow_illustrative,
            scrub_numeric,
        )
    except admission.CapacityExhausted:
        return skipped("CONSTRUCTION_CAPACITY_EXHAUSTED")
    except admission.DeadlineExceeded:
        return skipped("SEARCH_TIMEOUT")
    except BrokenProcessPool:
        return skipped("CONSTRUCTION_WORKER_FAILURE")
    except Exception as exc:  # noqa: BLE001 — an optional enrichment must never break a served Hybrid response
        return skipped("DYNAMIC_CONSTRUCTION_FAULT", detail=type(exc).__name__)
    if not _work_result_ok(out):
        return skipped("CONSTRUCTION_WORKER_INVALID_OUTPUT")
    if out["status"] != "VERIFIED":
        return skipped(out["reason_code"])
    agreement = _agreement(authority, out["goals"], out["plan_answers_exact"])
    if agreement["verdict"] != "EQUIVALENT":
        return skipped(f"ANSWER_{agreement['verdict']}", comparator_reason=agreement.get("reason"))
    return {
        "status": "ATTACHED",
        "alternative_plans": out["alternative_plans"],
        "dynamic_construction": {**out["dynamic_construction"], "answer_agreement": agreement["verdict"],
                                 "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3)},
    }


def resolve_dynamic_construction_mode(explicit_mode: str | None = None) -> DynamicMode:
    raw = (explicit_mode if explicit_mode is not None else os.environ.get("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")).strip().lower()
    if raw not in VALID_DYNAMIC_MODES:
        return "off"
    return raw  # type: ignore[return-value]


def run_with_dynamic_construction_mode(
    *,
    case_id: str,
    problem_text: str,
    raw_facts_payload: dict[str, Any],
    mode: str | None = None,
    budget: SearchBudget | None = None,
    advisor_mode: str | None = None,
    pedagogical_preference: str = "minimal_aux",
    force_experimental_failure: bool = False,
) -> dict[str, Any]:
    """Execute controlled integration mode without modifying `adapter4_route.py` or `HYBRID_ROUTE_MODE`."""
    from app.ai import adapter4_route, function_route

    active_mode = resolve_dynamic_construction_mode(mode)
    t0 = time.perf_counter()

    t_legacy0 = time.perf_counter()
    kq_legacy = function_route.run_fact_route(problem_text, raw_facts_payload)
    if problem_text and not kq_legacy.ai.get("source_sha256"):
        kq_legacy.ai["source_sha256"] = sha256(problem_text.encode("utf-8")).hexdigest()
        kq_legacy.route_d = deepcopy(adapter4_route._phong_bi(kq_legacy))
    resp_legacy = adapter4_route.build_adapter4_response(kq_legacy, problem_text)
    legacy_ms = round((time.perf_counter() - t_legacy0) * 1000.0, 3)

    legacy_status = kq_legacy.status
    legacy_ans = str((kq_legacy.answers or {}).get("q1") or "") or None
    legacy_served_verified = (
        legacy_status == "SERVED"
        and resp_legacy.get("route_d", {}).get("status") == "SERVED"
        and kq_legacy.kernel_check is True
    )

    if active_mode == "off":
        return {
            "adapter_version": INTEGRATION_ADAPTER_VERSION,
            "mode": "off",
            "served_by": "LEGACY_PRODUCT_PIPELINE",
            "status": legacy_status,
            "code": kq_legacy.code,
            "answer": legacy_ans,
            "scene3d": (resp_legacy.get("envelope") or {}).get("scene3d"),
            "fallback_used": False,
            "shadow_receipt": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    t_dyn0 = time.perf_counter()
    bridge_res = bridge_verified_facts_to_construction_input(
        case_id=case_id,
        problem_text=problem_text,
        raw_facts_payload=raw_facts_payload,
    )
    dyn_status = "REFUSED"
    dyn_code = bridge_res.source_gate_code
    dyn_ans: str | None = None
    dyn_l0_l4 = False
    dyn_bundle: dict[str, Any] | None = None
    dyn_scene: dict[str, Any] | None = None
    dyn_plans_count = 0

    res: Any = None
    ran = not force_experimental_failure and bridge_res.accepted and bridge_res.frame is not None and bool(bridge_res.goal_specs)
    if ran:
        dp = DynamicConstructionPlanner(mode="v2")
        from . import admission
        from .model2_advisor import effective_advisor_mode
        from .policy import plan_for_advisor_mode

        run_mode = effective_advisor_mode(advisor_mode) if advisor_mode else "off"
        adv = create_model2_advisor(run_mode) if advisor_mode and run_mode != "trained_policy" else None
        try:
            res = admission.controller().run(lambda: plan_for_advisor_mode(
                dp,
                run_mode,
                frame=bridge_res.frame,
                goal_specs=bridge_res.goal_specs,
                budget=budget or SearchBudget(),
                advisor=adv,
                advisory_context={"pedagogical_preference": pedagogical_preference},
            ))
        except admission.CapacityExhausted:
            res = None
    if ran and res is None:
        dyn_status, dyn_code = "REFUSED", "CONSTRUCTION_CAPACITY_EXHAUSTED"
    elif ran:
        dyn_status = res.status
        dyn_code = res.failure_code
        dyn_plans_count = len(res.plans)
        if res.status == "GOAL_VERIFIED" and res.best_plan is not None:
            bp = res.best_plan
            dyn_scene = compile_proof_graph_to_scene3d(bridge_res.frame, bp.proof_graph, bp.presentation_graph)
            full_rep = verify_full_proof_and_scene(bp.proof_graph, bridge_res.frame.chart_metric, scene3d=dyn_scene, strict_node_replay=True)
            dyn_l0_l4 = full_rep.passed
            if dyn_l0_l4:
                dyn_ans = bp.answer
                dyn_bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans, deduplicate_isomorphic=True)
            else:
                dyn_status = "VERIFICATION_FAILED"
                dyn_code = full_rep.failure_code
    elif force_experimental_failure:
        dyn_status = "SEARCH_TIMEOUT"
        dyn_code = "FORCED_TIMEOUT_FAULT_INJECTION"

    dyn_ms = round((time.perf_counter() - t_dyn0) * 1000.0, 3)
    shadow_receipt = {
        "source_gate_status": bridge_res.source_gate_status,
        "legacy_status": legacy_status,
        "legacy_code": kq_legacy.code,
        "legacy_answer": legacy_ans,
        "legacy_ms": legacy_ms,
        "dynamic_status": dyn_status,
        "dynamic_code": dyn_code,
        "dynamic_answer": dyn_ans,
        "dynamic_l0_l4_verified": dyn_l0_l4,
        "dynamic_plans_count": dyn_plans_count,
        "dynamic_ms": dyn_ms,
        # exact semantic agreement; UNKNOWN counts as "not matching" (fail closed), None when one side has no answer
        "answers_match": (plans_agree_with_authority(kq_legacy, bridge_res.goal_specs, res.plans)["verdict"] == "EQUIVALENT") if (legacy_ans and dyn_ans and res is not None) else None,
        "user_impact": "NONE",
    }

    if active_mode == "shadow":
        return {
            "adapter_version": INTEGRATION_ADAPTER_VERSION,
            "mode": "shadow",
            "served_by": "LEGACY_PRODUCT_PIPELINE",
            "status": legacy_status,
            "code": kq_legacy.code,
            "answer": legacy_ans,
            "scene3d": (resp_legacy.get("envelope") or {}).get("scene3d"),
            "fallback_used": False,
            "shadow_receipt": shadow_receipt,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    # Two verified solvers that disagree mean one is wrong: never serve the planner's answer over the authority's.
    disagree = shadow_receipt["answers_match"] is False
    if dyn_status == "GOAL_VERIFIED" and dyn_l0_l4 and dyn_scene is not None and dyn_bundle is not None and not disagree:
        if dyn_bundle["multiplan_validation"]["valid"]:
            return {
                "adapter_version": INTEGRATION_ADAPTER_VERSION,
                "mode": "experimental",
                "served_by": "DYNAMIC_CONSTRUCTION_PLANNER_V2",
                "status": "SERVED",
                "code": None,
                "answer": dyn_ans,
                "scene3d": dyn_scene,
                "multiplan_bundle": dyn_bundle,
                "fallback_used": False,
                "shadow_receipt": shadow_receipt,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

    if legacy_served_verified and bridge_res.source_gate_status == "VERIFIED":
        return {
            "adapter_version": INTEGRATION_ADAPTER_VERSION,
            "mode": "experimental",
            "served_by": "SAFE_VERIFIED_LEGACY_FALLBACK",
            "status": legacy_status,
            "code": kq_legacy.code,
            "answer": legacy_ans,
            "scene3d": (resp_legacy.get("envelope") or {}).get("scene3d"),
            "fallback_used": True,
            "fallback_reason": "SOLVER_ANSWER_DISAGREEMENT" if disagree else (dyn_code or dyn_status),
            "shadow_receipt": shadow_receipt,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    return {
        "adapter_version": INTEGRATION_ADAPTER_VERSION,
        "mode": "experimental",
        "served_by": "FAIL_CLOSED_REFUSED",
        "status": "REFUSED",
        "code": dyn_code or kq_legacy.code or "REFUSED",
        "answer": None,
        "scene3d": None,
        "fallback_used": False,
        "shadow_receipt": shadow_receipt,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }


def analyze_text_with_dynamic_construction(
    *,
    problem_text: str,
    case_id: str | None = None,
    max_plans: int = 3,
    advisor_mode: str | None = None,
    pedagogical_preference: str = "synthetic_pedagogical",
    allow_model1_fallback: bool = False,
    slm_runtime: Any = None,
) -> dict[str, Any]:
    """Local Vietnamese geometry problem -> Source Gate -> Dynamic Planner v2 -> Scene3D envelope."""
    from app.ai import adapter4_route
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction.model2_advisor import (
        build_model2_observation,
        effective_advisor_mode,
    )

    t0 = time.perf_counter()
    clean_text = str(problem_text or "").strip()
    cid = str(case_id or f"dyn_{sha256(clean_text.encode('utf-8')).hexdigest()[:12]}")
    if not clean_text:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "INPUT_VALIDATION",
            "failure_code": "EMPTY_PROBLEM_TEXT",
            "failure_detail": "Problem statement cannot be empty.",
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "elapsed_ms": 0.0,
        }

    from app.ai.adaptive_input_router import _verify_canonical_against_original_source
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding

    v3_norm = normalize_for_slm_grounding(clean_text, normalizer_version="v4")
    orig_safe, orig_reason = _verify_canonical_against_original_source(clean_text, v3_norm)
    can_use_norm = bool(v3_norm.changed and not v3_norm.typo_detected and orig_safe)
    parse_text = v3_norm.canonical_text if can_use_norm else clean_text
    normalizer_provenance = {
        "normalizer_version": "v4",
        "changed": bool(v3_norm.changed),
        "safety_verified": bool(orig_safe),
        "rejection_reason": orig_reason,
        "canonical_text": parse_text if can_use_norm else None,
    }
    parsed = parse_geometry_problem_locally(parse_text)
    raw_facts_payload: dict[str, Any] | None = (
        parsed.payload if parsed.status == "LOCAL_PARSE_COMPLETE" and isinstance(parsed.payload, dict) else None
    )
    bridge_problem_text = parse_text if raw_facts_payload is not None else clean_text
    extraction_source = "LOCAL_DETERMINISTIC_PARSER"

    if raw_facts_payload is None and allow_model1_fallback and not v3_norm.typo_detected:
        from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction

        slm_res = run_local_slm_extraction(
            parse_text,
            model_key="v9-active",
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            runtime=slm_runtime,
            allow_download=False,
        )
        if slm_res.ok and isinstance(slm_res.canonical_payload, dict):
            raw_facts_payload = slm_res.canonical_payload
            bridge_problem_text = str(raw_facts_payload.get("problem_text") or clean_text)
            extraction_source = "LOCAL_SLM_GROUNDED"
        else:
            return {
                "schema_version": "dynamic-construction-analyze-text/1",
                "status": "REFUSED",
                "stage": "MODEL1_SLM_FALLBACK",
                "parse_status": parsed.status,
                "failure_code": slm_res.reason_code or parsed.reason_code or "SLM_EXTRACTION_REFUSED",
                "failure_detail": slm_res.reason_detail or "Model 1 local extraction refused input.",
                "envelope": None,
                "route_d": None,
                "multiplan_bundle": None,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

    if raw_facts_payload is None:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "LOCAL_PARSE",
            "parse_status": parsed.status,
            "failure_code": ("TYPO_OR_AMBIGUOUS_INPUT" if v3_norm.typo_detected else None) or parsed.reason_code or "PARSE_REJECTED",
            "failure_detail": parsed.fallback_reason or f"Local geometry parser refused input ({parsed.status}).",
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    bridge_res = bridge_verified_facts_to_construction_input(
        case_id=cid,
        problem_text=clean_text,
        raw_facts_payload=raw_facts_payload,
        verified_canonical_source=bridge_problem_text if bridge_problem_text != clean_text else None,
        provenance_meta=normalizer_provenance,
    )
    if not bridge_res.accepted or bridge_res.frame is None or not bridge_res.goal_specs:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "SOURCE_GATE",
            "source_gate_status": bridge_res.source_gate_status,
            "failure_code": bridge_res.source_gate_code or "SOURCE_GATE_REFUSED",
            "failure_detail": bridge_res.source_gate_reason or "Rejected by Source Gate before dynamic planning.",
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    adv_mode = effective_advisor_mode(advisor_mode)
    advisor = create_model2_advisor(adv_mode) if adv_mode not in ("off", "trained_policy") else None
    try:
        from .policy import plan_for_advisor_mode

        planner_inst = DynamicConstructionPlanner(mode="v2")
        res = plan_for_advisor_mode(
            planner_inst,
            adv_mode,
            frame=bridge_res.frame,
            goal_specs=bridge_res.goal_specs,
            budget=SearchBudget(max_plans=max(1, min(6, int(max_plans)))),
            advisor=advisor,
            advisory_context={"pedagogical_preference": pedagogical_preference},
        )
    finally:
        if advisor is not None and hasattr(advisor, "close"):
            try:
                advisor.close()
            except Exception:
                pass

    if res.status != "GOAL_VERIFIED" or res.best_plan is None:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "DYNAMIC_PLANNER",
            "planner_status": res.status,
            "failure_code": res.failure_code or res.status,
            "failure_detail": res.failure_detail,
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "telemetry": res.telemetry,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    best = res.best_plan
    scene3d = compile_proof_graph_to_scene3d(bridge_res.frame, best.proof_graph, best.presentation_graph)
    l0_l4 = verify_full_proof_and_scene(
        best.proof_graph,
        bridge_res.frame.chart_metric,
        scene3d=scene3d,
        strict_node_replay=True,
    )
    if not l0_l4.passed:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "VERIFICATION",
            "planner_status": "VERIFICATION_FAILED",
            "failure_code": l0_l4.failure_code,
            "failure_detail": l0_l4.failure_detail,
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans, deduplicate_isomorphic=True)
    if not bundle["multiplan_validation"]["valid"]:
        return {
            "schema_version": "dynamic-construction-analyze-text/1",
            "status": "REFUSED",
            "stage": "SCENE3D_BUNDLE",
            "planner_status": "SCENE3D_MULTIPLAN_INVALID",
            "failure_code": "SCENE3D_CONTINUITY_FAILED",
            "failure_detail": "; ".join(bundle["multiplan_validation"]["issues"]),
            "envelope": None,
            "route_d": None,
            "multiplan_bundle": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    obs = build_model2_observation(
        proof_graph=best.proof_graph,
        presentation_graph=best.presentation_graph,
        completed_step_ids=(),
        requested_goal=bridge_res.goal_specs[0].to_dict(),
    )

    # Pair with read-only Adapter /4 envelope when supported so compiled frontend consumers can load seamlessly
    kq_a4 = adapter4_route.run_typed_fact_next_v2_route(raw_facts_payload)  # the payload the planner used (parser or Model 1)
    if not kq_a4.ai.get("source_sha256"):
        kq_a4.ai["source_sha256"] = sha256(clean_text.encode("utf-8")).hexdigest()
        kq_a4.route_d = deepcopy(adapter4_route._phong_bi(kq_a4))
    resp_a4 = adapter4_route.build_adapter4_response(kq_a4, bridge_problem_text)

    # Pair with the Adapter /4 envelope only when it shows the SAME answers; otherwise serve the planner's own scene.
    if (isinstance(resp_a4.get("envelope"), dict) and resp_a4["envelope"].get("status") == "ok"
            and plans_agree_with_authority(kq_a4, bridge_res.goal_specs, res.plans)["verdict"] == "EQUIVALENT"):
        envelope_out = deepcopy(resp_a4["envelope"])
        envelope_out["alternative_plans"] = bundle["plans"]
        envelope_out["dynamic_construction"] = {
            "answer": best.answer,
            "answers": dict(best.answers),
            "plans_count": bundle["plans_count"],
            "raw_plans_count": bundle.get("raw_plans_count", len(res.plans)),
            "deduplicated_isomorphic_count": bundle.get("deduplicated_isomorphic_count", 0),
            "proof_graph_id": best.proof_graph.graph_id,
        }
        schema_ver = resp_a4.get("schema_version") or "hybrid-route-d-simulation/4"
        route_d_out = resp_a4.get("route_d")
    else:
        schema_ver = "dynamic-construction-analyze-text/1"
        route_d_out = None
        pres_steps = list(best.presentation_graph.steps) or []
        sem_frames = [
            {
                "step_index": idx,
                "narration": st.learner_text,
                "objects": [],
                "highlighted_object_ids": list(st.visual_emphasis),
            }
            for idx, st in enumerate(pres_steps)
        ] or [{"step_index": 0, "narration": "Khởi tạo mô phỏng hình học không gian.", "objects": [], "highlighted_object_ids": []}]
        sem_view_steps = [
            {"view_index": idx, "frame_lo": idx, "frame_hi": idx, "narration": fr["narration"]}
            for idx, fr in enumerate(sem_frames)
        ]
        display_title = "Mô phỏng hình học không gian 3D"
        envelope_out = {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": "geometry",
            "visual_mode": "3d",
            "title": display_title,
            "description": clean_text,
            "config": {
                "spec_version": "semantic-program/1",
                "title": display_title,
                "frames": sem_frames,
                "view_steps": sem_view_steps,
                "grouping_level": "step",
                "presentation_overflow": False,
                "execution_truncated": False,
            },
            "scene3d": scene3d,
            "alternative_plans": bundle["plans"],
            "dynamic_construction": {
                "answer": best.answer,
                "answers": dict(best.answers),
                "plans_count": bundle["plans_count"],
                "raw_plans_count": bundle.get("raw_plans_count", len(res.plans)),
                "deduplicated_isomorphic_count": bundle.get("deduplicated_isomorphic_count", 0),
                "proof_graph_id": best.proof_graph.graph_id,
            },
        }

    return {
        "schema_version": schema_ver,
        "status": "SERVED",
        "planner_status": res.status,
        "advisor_mode": adv_mode,
        "answer": best.answer,
        "answers": dict(best.answers),
        "answer_exact": best.answer_exact,
        "verification_report": l0_l4.to_dict(),
        "proof_graph": best.proof_graph.to_dict(),
        "presentation_graph": best.presentation_graph.to_dict(),
        "multiplan_bundle": bundle,
        "initial_observation": obs.to_dict(),
        "envelope": envelope_out,
        "route_d": route_d_out,
        "normalizer_provenance": normalizer_provenance,
        "telemetry": res.telemetry,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }
