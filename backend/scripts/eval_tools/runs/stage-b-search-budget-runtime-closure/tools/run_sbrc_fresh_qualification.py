# -*- coding: utf-8 -*-
"""SBRC — single-shot locked FRESH continuation qualification (4 arms) on the frozen fresh continuation corpus.

Discipline:
  * Verifies manifests/SBRC_CANDIDATE_LOCK.json (locked file hashes, Rel98 sha, engine config) and the corpus manifest sha
    BEFORE the first planner call; aborts on any mismatch.
  * Arms: v5_shipped (product default optimized+v5_shipped), frozen CICESQ RC, locked Stage-B candidate,
    matched M0 + identical Stage-B controller (learned-contribution control).
  * Reuses the CICESQ Cycle-4 single-shot evaluator verbatim (`_evaluate_arm`: uncached L0-L4 replay of EVERY plan,
    exact oracle, AnswerEquivalence, continuity, 8-class aux audit, `student-construction-bundle/1` zero-leak projection,
    public C1-C5 fail-closed). Only additions: p75_style hydration and per-request Stage-B telemetry/plan-signature recording.
  * Emits FRESH_CONTINUATION_QUALIFICATION.json, raw/fresh_continuation_per_case.json, traces/fresh_stage_ab_traces.json,
    traces/fresh_internal_exact_traces.json, traces/fresh_student_facing_traces_no_answers.json.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

from build_sbrc_fresh_continuation_corpus import hydrate_p75  # noqa: E402

LOCK = C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json"
CORPUS_MANIFEST = C.RUN_DIR / "manifests/FRESH_CONTINUATION_CORPUS_MANIFEST.json"
AMEND2 = C.RUN_DIR / "preregistered/SBRC_PROTOCOL_AMENDMENT_2.json"


class PlannerException:
    """Synthetic result for an uncaught planner exception (Amendment 2): never served, never counted as a clean refusal."""

    def __init__(self, exc: BaseException) -> None:
        self.status = "PLANNER_EXCEPTION"
        self.failure_code = f"{type(exc).__name__}:{str(exc).split(':', 1)[0][:60]}"
        self.plans = ()
        self.telemetry = {}


def _load_fe() -> Any:
    src = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/run_cicesq_cycle4_fresh_eval.py")
    spec = importlib.util.spec_from_file_location("cicesq_fresh_eval", src)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def verify_lock() -> tuple[dict[str, Any], dict[str, Any], str]:
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    amend = json.loads(AMEND2.read_text(encoding="utf-8")) if AMEND2.is_file() else {}
    sup = amend.get("superseded_locked_files_sha256") or {}
    bad = []
    for rel, sha in lock["locked_files_sha256"].items():
        got = C.sha256_file(C.REPO_ROOT / rel)
        if rel in sup:
            ok = sup[rel]["locked_sha256"] == sha and sup[rel]["amended_sha256"] == got
        else:
            ok = got == sha
        if not ok:
            bad.append((rel, got[:12], sha[:12]))
    assert not bad, f"Locked file hash mismatch: {bad}"
    sc = lock["selected_candidate"]
    assert C.P.SEARCH_ENGINES[sc["search_engine"]] == sc["effective_engine_config"], "Effective engine config drift"
    assert C.sha256_file(C.BACKEND_DIR / C.P.UNIFIED_REL98_MODEL2_POLICY_PATH) == sc["model2_artifact_sha256"] == C.P.UNIFIED_REL98_MODEL2_POLICY_SHA256
    rc = subprocess.run(["git", "merge-base", "--is-ancestor", lock["source_commit_sha"], "HEAD"], cwd=str(C.REPO_ROOT), capture_output=True)
    assert rc.returncode == 0, "Locked source commit is not an ancestor of HEAD"
    man = json.loads(CORPUS_MANIFEST.read_text(encoding="utf-8"))
    corpus = C.RUN_DIR / man["corpus_rel_path"]
    csha = C.sha256_file(corpus)
    assert csha == man["corpus_sha256"], "Corpus sha mismatch vs manifest"
    assert man.get("generated_after_lock_sha256") == C.sha256_file(LOCK), "Corpus manifest not bound to this lock"
    return lock, json.loads(corpus.read_text(encoding="utf-8")), csha


def _plan_sig_rows(res: Any, goal_specs: tuple[Any, ...]) -> list[dict[str, Any]]:
    from app.simulation.construction.planner import _plan_footprint
    from app.simulation.construction.presentation_adapter import _method_theorem_family, canonical_method_signature_v2
    out = []
    for p in tuple(getattr(res, "plans", ()) or ()):
        pg = p.proof_graph
        out.append({
            "method_signature_v2": canonical_method_signature_v2(pg, goal_specs),
            "theorem_family": _method_theorem_family(pg),
            "footprint_sha": C.hashlib.sha256(_plan_footprint(pg).encode("utf-8")).hexdigest()[:16],
            "construction_ops": [n.producing_operation_id for n in pg.nodes if n.node_type == "CONSTRUCTION"],
        })
    return out


def main() -> int:
    smoke = "--smoke" in sys.argv
    if smoke:  # plumbing check only: exposed historical Fresh-64 cases + one synthetic p75_style case NOT in the fresh corpus
        lock = {"source_commit_sha": "SMOKE", "selected_candidate": {"search_engine": "optimized-s2-deep-prereq-certified-stage-b-progress"}}
        f64 = json.loads((C.CICESQ_DIR / "inputs/fresh_educational_simulation_corpus.json").read_text(encoding="utf-8"))["cases"]
        import build_sbrc_fresh_continuation_corpus as BSC
        syn = BSC._p75("SMOKE_REGTRI", "SMOKE", "smoke", "Cho hình chóp tam giác đều S.ABC có cạnh đáy 8a, cạnh bên 9a.",
                       {"solid_name": "S.ABC", "solid_type": "pyramid", "regular": True, "apex": "S", "base_vertices": ["A", "B", "C"], "quote": "Cho hình chóp tam giác đều S.ABC"},
                       [{**BSC._len("p_b", "A", "B", 8), "quotes": ["cạnh đáy 8a"]}, {**BSC._len("p_l", "S", "A", 9), "quotes": ["cạnh bên 9a"]}],
                       [{"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"}],
                       {"0": BSC._rd(BSC.RD.times_rational(BSC.RD.sqrt_rational(BSC.Fraction(3 * 81 - 64)), BSC.Fraction(64, 12)))}, role="smoke")
        neg = [c for c in f64 if c.get("expected_bridge_refusal")][:1]
        corpus, csha = {"cases": [syn, *f64[:3], *neg]}, "SMOKE"
    else:
        lock, corpus, csha = verify_lock()  # BEFORE any planner call
    FE = _load_fe()
    P = FE.P
    orig_h = FE.BG.hydrate_agci_spec
    FE.BG.hydrate_agci_spec = lambda sp: (dict(zip(("frame", "goal_specs"), hydrate_p75(sp))) if sp.get("spec_kind") == "p75_style" else orig_h(sp))

    REC: list[dict[str, Any]] = []
    GUIDES: list[Any] = []
    orig_pwpf = P.plan_with_policy_fallback

    def _rec(res: Any, kw: dict[str, Any]) -> None:
        gs = tuple(kw.get("goal_specs") or ())
        REC.append({"summary": C.stage_summary(res), "plans": _plan_sig_rows(res, gs)})

    def pwpf(planner: Any, **kw: Any) -> Any:
        try:
            r = orig_pwpf(planner, **kw)
        except Exception as exc:  # Amendment 2: uncaught planner exceptions are recorded, never hidden
            r = PlannerException(exc)
        _rec(r, kw)
        return r

    class RecPlanner:
        def __init__(self, inner: Any) -> None:
            self.inner = inner

        def plan(self, **kw: Any) -> Any:
            try:
                r = self.inner.plan(**kw)
            except Exception as exc:
                r = PlannerException(exc)
            _rec(r, kw)
            return r

    orig_gf = FE._guide_factory

    def gf(pol: Any, prof: str) -> Any:
        fac = orig_gf(pol, prof)

        def _f(*a: Any) -> Any:
            g = fac(*a)
            GUIDES.append(g)
            return g
        return _f

    P.plan_with_policy_fallback = pwpf
    FE._guide_factory = gf
    planner = C.DynamicConstructionPlanner(mode="v2")
    pol_v5 = P.load_policy_artifact(C.BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH, expected_sha256=P.DEFAULT_MODEL2_POLICY_SHA256)
    pol_rel = P.load_policy_artifact(C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)
    cases = list(corpus["cases"])
    amend = json.loads(AMEND2.read_text(encoding="utf-8")) if (AMEND2.is_file() and not smoke) else {}
    excluded = {e["case_id"] for e in amend.get("excluded_from_scoring") or ()}
    probe_cases = [c for c in cases if c["problem_id"] in excluded]
    cases = [c for c in cases if c["problem_id"] not in excluded]
    cand_engine = lock["selected_candidate"]["search_engine"]
    arms_cfg = [
        ("v5_shipped", "optimized", pol_v5, "v5_shipped", False),
        ("frozen_cicesq_rc", "optimized-s2-deep-prereq-certified", pol_rel, "unified_rel98_consolidated", True),
        ("stage_b_candidate", cand_engine, pol_rel, "unified_rel98_consolidated", True),
        ("matched_m0_stage_b", cand_engine, None, None, False),
    ]
    refusal_ids = {c["problem_id"] for c in cases if c.get("spec_kind") == "typed_fact_next_v2" and c.get("expected_bridge_refusal")}
    arms: dict[str, Any] = {}
    for arm_id, eng, pol, prof, traces in arms_cfg:
        REC.clear()
        GUIDES.clear()
        pl = planner if pol is not None else RecPlanner(planner)
        base = arms.get("frozen_cicesq_rc", {}).get("per_case_rows") if arm_id != "frozen_cicesq_rc" else None
        out = FE._evaluate_arm(pl, cases, arm_id=arm_id, engine=eng, pol=pol, profile_name=prof, baseline_rows=base, capture_traces=traces)
        planned = [r for r in out["per_case_rows"] if r["case_id"] not in refusal_ids]
        assert len(planned) == len(REC), f"{arm_id}: recorder misaligned {len(planned)} vs {len(REC)}"
        if pol is not None:
            assert len(GUIDES) == len(REC)
        for i, r in enumerate(planned):
            r["stage_ab"] = REC[i]["summary"]
            r["plan_signatures"] = REC[i]["plans"]
            r["policy_disabled_reason"] = getattr(GUIDES[i], "disabled_reason", None) if pol is not None else None
        out["policy_disabled_reasons"] = dict(Counter(str(r.get("policy_disabled_reason")) for r in planned))
        arms[arm_id] = out
        s = out["summary"]
        print(f"[{arm_id}] pos={s['positive_solved']}/{s['positive_total']} neg={s['negative_refused']}/{s['negative_total']} plans={s['plans_valid_total']}/{s['plans_returned_total']} wrong={s['wrong_served_count']} leaks={s['student_facing_answer_leak_count']}", flush=True)
    P.plan_with_policy_fallback = orig_pwpf
    # Amendment 2 exposure probe: excluded (mis-specified) corpus items still run on every arm, exceptions captured
    probe: dict[str, Any] = {}
    for c in probe_cases:
        it = FE.BG.hydrate_agci_spec(c)
        probe[c["problem_id"]] = {}
        for arm_id, eng, pol, prof, _t in arms_cfg:
            g = FE._guide_factory(pol, prof)(it["frame"], tuple(it["goal_specs"]), 3) if pol is not None else None
            try:
                r = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=tuple(it["goal_specs"]),
                                                budget=C.SearchBudget(**FE.BUDGET_COMMON, **P.SEARCH_ENGINES[eng]))
                probe[c["problem_id"]][arm_id] = {"status": r.status, "failure_code": r.failure_code, "plans": len(r.plans)}
            except Exception as exc:
                probe[c["problem_id"]][arm_id] = {"status": "PLANNER_EXCEPTION", "exception_type": type(exc).__name__, "exception_code": str(exc).split(":", 1)[0][:60]}

    rc_rows = {r["case_id"]: r for r in arms["frozen_cicesq_rc"]["per_case_rows"]}

    def compare(arm_id: str) -> dict[str, Any]:
        st_exp_mis, st_proof_mis, lost, mlost, newref, dups, gains = [], [], [], [], [], 0, []
        b_exp_c = b_exp_rc = 0
        for r in arms[arm_id]["per_case_rows"]:
            b = rc_rows.get(r["case_id"])
            if b is None or "plan_signatures" not in r:
                continue
            if r.get("first_plan_expanded") != b.get("first_plan_expanded"):
                st_exp_mis.append(r["case_id"])
            p1c = (r["plan_signatures"] or [{}])[0]
            p1b = (b["plan_signatures"] or [{}])[0]
            if (p1c.get("footprint_sha"), p1c.get("method_signature_v2")) != (p1b.get("footprint_sha"), p1b.get("method_signature_v2")):
                st_proof_mis.append(r["case_id"])
            if int(r.get("plans_valid") or 0) < int(b.get("plans_valid") or 0):
                lost.append(r["case_id"])
            if int(r.get("plans_valid") or 0) > int(b.get("plans_valid") or 0):
                gains.append(r["case_id"])
            sc = {p["method_signature_v2"] for p in r["plan_signatures"]}
            sb = {p["method_signature_v2"] for p in b["plan_signatures"]}
            if not sb <= sc:
                mlost.append({"case_id": r["case_id"], "missing": sorted(sb - sc)})
            if b.get("solved_valid") and not r.get("solved_valid"):
                newref.append(r["case_id"])
            elif r.get("status") == "PLANNER_EXCEPTION" and b.get("status") != "PLANNER_EXCEPTION":
                newref.append(r["case_id"])
            fps = [p["footprint_sha"] for p in r["plan_signatures"]]
            dups += len(fps) - len(set(fps))
            if r.get("first_plan_expanded") is not None:
                b_exp_c += int(r["stage_ab"].get("post_first_plan_expanded") or 0)
                b_exp_rc += int(b["stage_ab"].get("post_first_plan_expanded") or 0)
        return {
            "stage_a_first_plan_expanded_mismatches": len(st_exp_mis), "stage_a_first_plan_expanded_mismatch_cases": st_exp_mis,
            "stage_a_first_plan_proof_mismatches": len(st_proof_mis), "stage_a_first_plan_proof_mismatch_cases": st_proof_mis,
            "plans_lost_cases": lost, "plans_gained_cases": gains, "method_lost_cases": mlost, "new_refusals_vs_rc": newref,
            "duplicate_footprint_plans_candidate": dups,
            "post_first_plan_expanded_total": {"arm": b_exp_c, "frozen_rc": b_exp_rc},
        }

    cand = arms["stage_b_candidate"]["summary"]
    keys = ("positive_solved", "positive_total", "negative_refused", "negative_total", "plans_returned_total", "plans_replayed_total",
            "plans_valid_total", "plans_failed_total", "wrong_served_count", "invalid_witness_count", "unsupported_false_acceptance_count",
            "unexplained_false_refusal_count", "c1_c5_public_leak_acceptances", "missing_required_dependency_count", "step_continuity_violations",
            "scalar_only_fake_aux_count", "student_facing_answer_leak_count", "student_bundles_checked", "student_bundles_invalid")
    stop_reasons = {a: dict(Counter(str((r.get("stage_ab") or {}).get("stop_reason")) for r in arms[a]["per_case_rows"] if "stage_ab" in r)) for a in arms}
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "schema_version": "sbrc-fresh-continuation-qualification/1",
        "generated_at_utc": now,
        "single_shot_locked": True,
        "lock_verified_before_first_planner_call": True,
        "lock_sha256": C.sha256_file(LOCK) if not smoke else "SMOKE",
        "source_commit_sha": lock["source_commit_sha"],
        "corpus_sha256": csha,
        "candidate_engine": cand_engine,
        "observed_rel98_sha256": C.sha256_file(C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH),
        "measurement_boundary": "CICESQ Cycle-4 evaluator (planner search + multiplan Scene3D bundle + independent replay + projection); single process, Windows host; correctness/preservation only (latency is qualified in MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json)",
        "candidate": {k: cand.get(k) for k in keys} | {"planner_exception_cases": [r["case_id"] for r in arms["stage_b_candidate"]["per_case_rows"] if r.get("status") == "PLANNER_EXCEPTION"]},
        "planner_exception_cases_by_arm": {a: [r["case_id"] for r in arms[a]["per_case_rows"] if r.get("status") == "PLANNER_EXCEPTION"] for a in arms},
        "amendment_2": {"sha256": C.sha256_file(AMEND2) if AMEND2.is_file() else None, "excluded_from_scoring": sorted(excluded), "exposure_probe": probe},
        "scored_cases": len(cases),
        "vs_frozen_rc": compare("stage_b_candidate"),
        "matched_m0_stage_b_vs_frozen_rc": compare("matched_m0_stage_b"),
        "v5_shipped_vs_frozen_rc": compare("v5_shipped"),
        "arms": {a: {"engine": arms[a]["engine"], "profile_name": arms[a]["profile_name"], "summary": arms[a]["summary"], "by_stratum": arms[a]["by_stratum"],
                     "policy_disabled_reasons": arms[a]["policy_disabled_reasons"], "stop_reasons": stop_reasons[a]} for a in arms},
        "notes": [
            "Fresh corpus generated after the candidate lock and never used for tuning (protocol fresh_corpus_generation_rules).",
            "PolicyGuide.max_call_ms is the product default (50 ms); POLICY_TIMEOUT fail-closed fallbacks are counted in policy_disabled_reasons.",
        ],
    }
    raw = {"schema_version": "sbrc-fresh-continuation-per-case/1", "generated_at_utc": now, "corpus_sha256": csha,
           "arms": {a: [{k: v for k, v in r.items() if k != "stage_ab"} for r in arms[a]["per_case_rows"]] for a in arms}}
    ab = {"schema_version": "sbrc-fresh-stage-ab-traces/1", "generated_at_utc": now,
          "arms": {a: [{"case_id": r["case_id"], **(r.get("stage_ab") or {})} for r in arms[a]["per_case_rows"]] for a in arms}}
    it = {"schema_version": "sbrc-fresh-internal-exact-traces/1", "audience": "internal_verification_only", "generated_at_utc": now,
          "arms": {a: arms[a]["internal_traces"] for a in ("frozen_cicesq_rc", "stage_b_candidate")}}
    st = {"schema_version": "sbrc-fresh-student-facing-traces-no-answers/1", "audience": "student", "student_projection_contract": "student-construction-bundle/1",
          "generated_at_utc": now, "arm_id": "stage_b_candidate", "traces": arms["stage_b_candidate"]["student_traces"]}
    out_dir = C.RUN_DIR if not smoke else Path(C.os.environ.get("SBRC_SMOKE_OUT") or (C.RUN_DIR / "_smoke"))
    C.write_json(out_dir / "FRESH_CONTINUATION_QUALIFICATION.json", doc)
    C.write_json(out_dir / "raw/fresh_continuation_per_case.json", raw)
    C.write_json(out_dir / "traces/fresh_stage_ab_traces.json", ab)
    C.write_json(out_dir / "traces/fresh_internal_exact_traces.json", it)
    C.write_json(out_dir / "traces/fresh_student_facing_traces_no_answers.json", st)
    v = doc["vs_frozen_rc"]
    print(f"FRESH QUAL | cand pos={cand['positive_solved']}/{cand['positive_total']} plans={cand['plans_valid_total']}/{cand['plans_returned_total']} "
          f"wrong={cand['wrong_served_count']} leaks={cand['student_facing_answer_leak_count']} stageA_mis={v['stage_a_first_plan_expanded_mismatches']}/{v['stage_a_first_plan_proof_mismatches']} "
          f"lost={v['plans_lost_cases']} mlost={len(v['method_lost_cases'])} newref={v['new_refusals_vs_rc']} postP1={v['post_first_plan_expanded_total']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
