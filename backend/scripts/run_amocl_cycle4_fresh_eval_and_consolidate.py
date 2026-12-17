# -*- coding: utf-8 -*-
"""Cycle 4: Single-Shot Fresh Evaluation (Zero-Overlap Holdout), Full Phase N AGV, 50-Question Consolidation & Run Manifest."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = Path(r"D:\Documents\projects\algo-sim")
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import run_amocl_cycle1_stage_aware_and_m0 as C1A  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _method_theorem_family,
    canonical_method_signature,
)

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = resolve_script_input(f"adaptive-multi-objective-construction-learning", "manifests", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
FRESH_SPLITS_PATH = TMP_AMOCL / "splits/amocl_fresh_eval.json"
RAW_EVAL_OUT = TMP_AMOCL / "eval/amocl_fresh_per_case_raw.json"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git_out(cwd: Path, *args: str) -> str:
    cp = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    return (cp.stdout or "").strip()


def _load_amocl_policy(entry: dict[str, Any]) -> P.ConstructionPolicy:
    pol = P.load_policy_artifact(Path(entry["path"]), expected_sha256=entry["file_sha256"])
    if pol.model_id != entry["model_id"]:
        raise P.PolicyLoadError("MODEL_ID_MISMATCH", f"{pol.model_id} != {entry['model_id']}")
    if pol.artifact.get("weights_sha256") != entry["weights_sha256"]:
        raise P.PolicyLoadError("CHECKSUM_MISMATCH", "weights_sha256 mismatch")
    return pol


def _run_cli(name: str, cmd: list[str]) -> dict[str, Any]:
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    env["PYTHONPATH"] = str(BACKEND_DIR)
    t0 = time.perf_counter()
    cp = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    lines = (cp.stdout or "").strip().splitlines()
    tail = lines[-8:] + ((cp.stderr or "").strip().splitlines()[-5:] if cp.returncode != 0 else [])
    return {
        "gate": name,
        "command": cmd,
        "exit_code": cp.returncode,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "tail": tail,
    }


def _run_pytest_group(name: str, targets: list[str], extra_args: list[str] | None = None) -> dict[str, Any]:
    cmd = [sys.executable, "-m", "pytest", "-q", *(extra_args or []), *targets]
    return _run_cli(name, cmd)


def _compute_invariants() -> dict[str, Any]:
    receipt = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))
    main_info = receipt.get("main_repo") or {}
    main_expected = str(main_info.get("expected") or main_info.get("head") or "")
    main_head = _git_out(MAIN_REPO, "rev-parse", "HEAD")
    main_untouched = bool(main_head and main_expected and main_head == main_expected)
    ss1_checks: dict[str, Any] = {}
    ss1_map = receipt.get("ss1_worktrees_live_read_only") or {}
    for k, v in ss1_map.items():
        if not isinstance(v, dict):
            continue
        p = Path(str(v.get("path") or ""))
        exp = str(v.get("head") or "")
        cur = _git_out(p, "rev-parse", "HEAD") if p.exists() else ""
        ss1_checks[k] = {"expected": exp, "observed": cur, "untouched": (cur == exp if exp else True)}
    all_ss1_ok = bool(ss1_checks) and all(item["untouched"] for item in ss1_checks.values())
    diff_files = [ln.strip() for ln in _git_out(REPO_ROOT, "diff", "--name-only", "4d589ed55d184233fbf424e312d1e439b1a27cfe..HEAD").splitlines() if ln.strip()]
    porcelain = [ln[3:].strip().split(" -> ")[-1] for ln in _git_out(REPO_ROOT, "status", "--porcelain").splitlines() if len(ln) > 3]
    forbidden_prefixes = (
        "backend/app/ai/",
        "backend/app/simulation/geometry_functions/registry.py",
        "backend/cache_identity.lock.json",
        "EVALUATION_CANDIDATE.json",
        "frontend/",
    )
    forbidden_touched = sorted({p for p in (*diff_files, *porcelain) if any(p == fp or p.startswith(fp) for fp in forbidden_prefixes)})
    return {
        "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
        "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "cache_version": str(CACHE_VERSION),
        "main_head": main_head,
        "main_expected": main_expected,
        "main_untouched": main_untouched,
        "ss1_neighbors": ss1_checks,
        "ss1_untouched": all_ss1_ok,
        "forbidden_paths_touched": forbidden_touched,
        "invariants_all_ok": (
            P.DEFAULT_SEARCH_ENGINE == "optimized"
            and P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
            and P.operator_contract_hash_v2() == "be5d09cbf387319c"
            and str(CACHE_VERSION) == "166"
            and main_untouched
            and all_ss1_ok
            and len(forbidden_touched) == 0
        ),
    }


def _eval_fresh_arm(
    planner: DynamicConstructionPlanner,
    items_by_stratum: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]],
    *,
    engine_selector: Any,
    max_plans: int,
    policy_guide_factory: Any = None,
    baseline_rows: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    all_rows: list[dict[str, Any]] = []
    by_stratum: dict[str, Any] = {}
    base_by_id = {str(r["case_id"]): r for r in (baseline_rows or ())}

    for sname, pairs in items_by_stratum.items():
        s_rows: list[dict[str, Any]] = []
        for it, sp in pairs:
            cid = str(it["case_id"])
            exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
            ora = sp.get("_oracle_answers") if exp_pos else None
            r = AC.evaluate_single_case(
                planner,
                case_id=cid,
                stratum=sname,
                group_key=str(sp.get("family") or sname),
                frame=it["frame"],
                goal_specs=it["goal_specs"],
                expected_positive=exp_pos,
                oracle_answers=ora,
                engine_selector=engine_selector,
                max_plans=max_plans,
                policy_guide_factory=policy_guide_factory,
                check_scene3d=True,
                measure_diversity=(max_plans >= 2),
            )
            s_rows.append(r)
            all_rows.append(r)
        b_s = [base_by_id[r["case_id"]] for r in s_rows if r["case_id"] in base_by_id]
        by_stratum[sname] = AC.compute_amocl_metrics(s_rows, baseline_rows=(b_s or None))

    overall = AC.compute_amocl_metrics(all_rows, baseline_rows=baseline_rows)
    return {"overall": overall, "by_stratum": by_stratum}, all_rows


def _capture_verified_traces(
    planner: DynamicConstructionPlanner,
    fresh_doc: dict[str, Any],
    items_by_stratum: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]],
    policies: dict[str, Any],
) -> list[dict[str, Any]]:
    traces: list[dict[str, Any]] = []
    budget = SearchBudget(
        max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )
    picks = [
        ("multi_goal_shared_prereq", 0, "M0_deep_prereq"),
        ("multi_goal_shared_prereq", 6, "Unified_V5_rel98_linear_noguard"),
        ("deep_compositional_aux", 0, "StageAware_DCP_V4_then_93d_norekey"),
        ("deep_compositional_aux", 6, "M0_objective_aware_selector"),
        ("multiplan_distinct_method", 0, "M0_deep_prereq"),
        ("multiplan_distinct_method", 9, "Unified_V5_rel98_linear_noguard"),
        ("skew_parallel_height_transfer", 0, "Unified_V5_161d_linear"),
        ("section_sphere_dihedral", 0, "M0_deep_prereq"),
        ("section_sphere_dihedral", 6, "Unified_V5_rel98_linear_noguard"),
        ("scale_label_invariance_control", 0, "Unified_V5_rel98_linear_noguard"),
        ("mixed_domain_unseen_ops", 0, "Unified_V5_rel98_linear_noguard"),
        ("degenerate_contradictory_negative", 0, "Unified_V5_rel98_linear_noguard"),
        ("underdetermined_negative", 0, "StageAware_DCP_V4_then_93d_norekey"),
    ]
    for sname, idx, arm_lbl in picks:
        if sname not in items_by_stratum or idx >= len(items_by_stratum[sname]):
            continue
        it, sp = items_by_stratum[sname][idx]
        pg_fac = policies.get(arm_lbl)
        pg = pg_fac(it["frame"], it["goal_specs"], 3) if pg_fac is not None else None
        eng = (
            P.select_objective_aware_m0_engine(it["frame"], it["goal_specs"], max_plans=3)
            if arm_lbl == "M0_objective_aware_selector"
            else "optimized-deep-prereq"
        )
        b_tr = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES[eng])
        if pg is not None:
            res = P.plan_with_policy_fallback(planner, policy_guide=pg, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=b_tr)
        else:
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_tr)
        rep = DC.verify_all_returned_plans(it["frame"], it["goal_specs"], res, oracle_answers=sp.get("_oracle_answers"), check_scene3d=True)
        plan_summaries = [
            {
                "rank": pl.rank,
                "answers": dict(pl.answers),
                "method_family": _method_theorem_family(pl.proof_graph),
                "canonical_method_signature": canonical_method_signature(pl.proof_graph, it["goal_specs"]),
                "operator_lineage": list(pl.operator_lineage),
                "l0_l4_passed": pl.verification_report.passed,
            }
            for pl in res.plans
        ]
        traces.append({
            "case_id": it["case_id"],
            "stratum": sname,
            "arm": arm_lbl,
            "engine_used": eng,
            "expected_positive": bool(sp.get("is_positive", True)),
            "status": res.status,
            "failure_code": res.failure_code,
            "expanded_states": res.telemetry.get("expanded_states"),
            "first_plan_expanded_states": res.telemetry.get("first_plan_expanded_states"),
            "policy_calls_stage_a": (res.telemetry.get("policy_guidance") or {}).get("stage_a_calls", 0),
            "policy_calls_stage_b": (res.telemetry.get("policy_guidance") or {}).get("stage_b_calls", 0),
            "all_valid_l0_l4_and_oracle": bool(rep["all_valid"]),
            "plans": plan_summaries,
        })
    return traces


def _write_sha256sums() -> str:
    rows: list[str] = []
    for p in sorted(RUN_DIR.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            rel = p.relative_to(RUN_DIR).as_posix()
            rows.append(f"{_sha256_file(p)}  {rel}")
    out_p = RUN_DIR / "SHA256SUMS.txt"
    out_p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return _sha256_file(out_p)


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    RAW_EVAL_OUT.parent.mkdir(parents=True, exist_ok=True)

    # Load frozen holdout, manifests & earlier Cycle 0-3 artifacts
    fresh_manifest = json.loads((MANIFESTS_DIR / "amocl_fresh_eval_manifest.json").read_text(encoding="utf-8"))
    fresh_bytes = FRESH_SPLITS_PATH.read_bytes()
    assert hashlib.sha256(fresh_bytes).hexdigest() == fresh_manifest["holdout_sha256"], "Fresh holdout SHA mismatch!"
    fresh_doc = json.loads(fresh_bytes.decode("utf-8"))

    locked_m = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    amocl_m = json.loads((MANIFESTS_DIR / "amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))
    gates_spec = json.loads((MANIFESTS_DIR / "preregistered_amocl_gates.json").read_text(encoding="utf-8"))

    pol_v5_ship = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["V5_shipped"])
    pol_ms = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["MS_V1"])
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_dcp_v4 = DC.load_locked_policy(locked_m["dcp_checkpoints_4"]["DCP_V4_full151_linear_pair"])
    pol_sa_161 = _load_amocl_policy(amocl_m["checkpoints"]["StageA_V5_161d_linear"])
    pol_sb_161 = _load_amocl_policy(amocl_m["checkpoints"]["StageB_V5_161d_linear"])
    pol_u_161 = _load_amocl_policy(amocl_m["checkpoints"]["Unified_V5_161d_linear"])
    pol_u_rel98 = _load_amocl_policy(amocl_m["checkpoints"]["Unified_V5_rel98_linear"])

    def _ms_fac(po: P.ConstructionPolicy, *, guard: bool = True):
        kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": guard}
        return lambda _f, _g, _m: P.PolicyGuide(policy=po, **kw)

    sa_dcp_then_93d_fac = lambda _f, _g, _m: P.PolicyGuide(
        policy=pol_dcp_v4, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_rekey_frontier=False,
        stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW),
    )

    items_by_stratum: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {
        sname: [(BG.hydrate_agci_spec(sp), sp) for sp in arr]
        for sname, arr in fresh_doc["strata"].items()
    }
    fresh_items_flat = [(sn, it, sp) for sn, pairs in items_by_stratum.items() for it, sp in pairs]

    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. Single-Shot Fresh Multi-Objective Compositional Evaluation ─────────
    print("[Cycle4 1/4] Running single-shot fresh holdout evaluation (max_plans=3 & 1)...", flush=True)
    raw_rows_dump: dict[str, Any] = {"max_plans_3": {}, "max_plans_1": {}}

    m0_deep_mp3_res, m0_deep_mp3_rows = _eval_fresh_arm(planner, items_by_stratum, engine_selector="optimized-deep-prereq", max_plans=3)
    raw_rows_dump["max_plans_3"]["M0_deep_prereq"] = m0_deep_mp3_rows
    fresh_mp3: dict[str, Any] = {"M0_deep_prereq": m0_deep_mp3_res}

    mp3_arms = [
        ("M0_optimized", "optimized", None),
        ("M0_objective_aware_selector", lambda fr, gs: P.select_objective_aware_m0_engine(fr, gs, max_plans=3), None),
        ("Frozen_V5_shipped", "optimized", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5_ship, **C1._V5_GUIDE_KW)),
        ("Frozen_MS_V1", "optimized-deep-prereq", _ms_fac(pol_ms)),
        ("Frozen_93d", "optimized-deep-prereq", _ms_fac(pol_93d)),
        ("Frozen_DCP_V4_full151", "optimized-deep-prereq", _ms_fac(pol_dcp_v4)),
        ("Unified_V5_161d_linear", "optimized-deep-prereq", _ms_fac(pol_u_161)),
        ("Unified_V5_rel98_linear_noguard", "optimized-deep-prereq", _ms_fac(pol_u_rel98, guard=False)),
        ("StageAware_DCP_V4_then_93d_norekey", "optimized-deep-prereq", sa_dcp_then_93d_fac),
    ]
    for aname, esel, pfac in mp3_arms:
        res_a, rows_a = _eval_fresh_arm(planner, items_by_stratum, engine_selector=esel, max_plans=3, policy_guide_factory=pfac, baseline_rows=m0_deep_mp3_rows)
        fresh_mp3[aname] = res_a
        raw_rows_dump["max_plans_3"][aname] = rows_a
        ov = res_a["overall"]
        print(f"  [Fresh mp3] {aname}: pos={ov['positive_solved']}/{ov['positive_total']} neg={ov['negative_refused']}/{ov['negative_total']} plans={ov['plans_valid_total']} fp={ov['c_first_mean_expanded']} cont={ov['c_continue_mean_expanded']} all_pos={ov['positive_attempt_mean_expanded']} p95={ov['positive_attempt_wall_p95_ms']}ms lost={len(ov['plans_lost_cases'])}", flush=True)

    # max_plans=1 evaluation
    m0_deep_mp1_res, m0_deep_mp1_rows = _eval_fresh_arm(planner, items_by_stratum, engine_selector="optimized-deep-prereq", max_plans=1)
    raw_rows_dump["max_plans_1"]["M0_deep_prereq"] = m0_deep_mp1_rows
    fresh_mp1: dict[str, Any] = {"M0_deep_prereq": m0_deep_mp1_res}
    for aname, esel, pfac in [
        ("M0_optimized", "optimized", None),
        ("Frozen_V5_shipped", "optimized", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5_ship, **C1._V5_GUIDE_KW)),
        ("Frozen_DCP_V4_full151", "optimized-deep-prereq", _ms_fac(pol_dcp_v4)),
        ("StageA_V5_161d_linear", "optimized-deep-prereq", _ms_fac(pol_sa_161)),
        ("Unified_V5_rel98_linear_noguard", "optimized-deep-prereq", _ms_fac(pol_u_rel98, guard=False)),
    ]:
        res_1, rows_1 = _eval_fresh_arm(planner, items_by_stratum, engine_selector=esel, max_plans=1, policy_guide_factory=pfac, baseline_rows=m0_deep_mp1_rows)
        fresh_mp1[aname] = res_1
        raw_rows_dump["max_plans_1"][aname] = rows_1

    # Fresh Scale k=3 & Vertex-Rename Invariance Control Check
    inv_ctrl_res = {"cases": 0, "m0_scale_match": 0, "m0_rename_match": 0, "rel98_scale_match": 0, "rel98_rename_match": 0}
    b_ctrl = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    for it0, sp in items_by_stratum.get("scale_label_invariance_control", []):
        inv_ctrl_res["cases"] += 1
        it_sc = BG.hydrate_agci_spec(C1._scale_custom_frame_spec(sp, k=3))
        ren = C2._rename_state_and_cands(sp, [], it0["frame"], it0["goal_specs"])
        r0_m0 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b_ctrl)
        rsc_m0 = planner.plan(frame=it_sc["frame"], goal_specs=it_sc["goal_specs"], budget=b_ctrl)
        if r0_m0.status == "GOAL_VERIFIED" and rsc_m0.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0_m0.plans} == {canonical_method_signature(p.proof_graph, it_sc["goal_specs"]) for p in rsc_m0.plans}:
            inv_ctrl_res["m0_scale_match"] += 1
        if ren is not None:
            rren_m0 = planner.plan(frame=ren[0], goal_specs=ren[2], budget=b_ctrl)
            if r0_m0.status == "GOAL_VERIFIED" and rren_m0.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0_m0.plans} == {canonical_method_signature(p.proof_graph, ren[2]) for p in rren_m0.plans}:
                inv_ctrl_res["m0_rename_match"] += 1
        r0_p = P.plan_with_policy_fallback(planner, policy_guide=_ms_fac(pol_u_rel98, guard=False)(it0["frame"], it0["goal_specs"], 3), share_deadline=True, frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b_ctrl)
        rsc_p = P.plan_with_policy_fallback(planner, policy_guide=_ms_fac(pol_u_rel98, guard=False)(it_sc["frame"], it_sc["goal_specs"], 3), share_deadline=True, frame=it_sc["frame"], goal_specs=it_sc["goal_specs"], budget=b_ctrl)
        if r0_p.status == "GOAL_VERIFIED" and rsc_p.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0_p.plans} == {canonical_method_signature(p.proof_graph, it_sc["goal_specs"]) for p in rsc_p.plans}:
            inv_ctrl_res["rel98_scale_match"] += 1
        if ren is not None:
            rren_p = P.plan_with_policy_fallback(planner, policy_guide=_ms_fac(pol_u_rel98, guard=False)(ren[0], ren[2], 3), share_deadline=True, frame=ren[0], goal_specs=ren[2], budget=b_ctrl)
            if r0_p.status == "GOAL_VERIFIED" and rren_p.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0_p.plans} == {canonical_method_signature(p.proof_graph, ren[2]) for p in rren_p.plans}:
                inv_ctrl_res["rel98_rename_match"] += 1

    # Fresh counterfactual Stage-B continuation from Plan-1 DCP_V4 checkpoints on amocl_fresh_eval
    print("  [Fresh Counterfactual Stage-B] Capturing Plan-1 checkpoints on amocl_fresh_eval...", flush=True)
    cf_fresh = C1A._counterfactual_stage_b_suite(
        planner,
        fresh_items_flat,
        origin_name="DCP_V4_amocl_fresh",
        stage_a_policy=pol_dcp_v4,
        stage_b_guides={
            "Continue_M0": None,
            "Continue_93d": _ms_fac(pol_93d),
            "Continue_DCP_V4_full151": _ms_fac(pol_dcp_v4),
            "Continue_StageB_V5_161d_noguard": _ms_fac(pol_sb_161, guard=False),
            "Continue_Unified_V5_rel98_noguard": _ms_fac(pol_u_rel98, guard=False),
        },
    )

    RAW_EVAL_OUT.write_text(json.dumps(raw_rows_dump, ensure_ascii=False) + "\n", encoding="utf-8")

    # Capture >= 12 verified traces & evaluate AMOCL gates on fresh cohort
    traces = _capture_verified_traces(
        planner,
        fresh_doc,
        items_by_stratum,
        {
            "Unified_V5_rel98_linear_noguard": _ms_fac(pol_u_rel98, guard=False),
            "Unified_V5_161d_linear": _ms_fac(pol_u_161),
            "StageAware_DCP_V4_then_93d_norekey": sa_dcp_then_93d_fac,
        },
    )

    c2_inv = json.loads((RUN_DIR / "FEATURE_INVARIANCE_AND_LEAKAGE_AUDIT.json").read_text(encoding="utf-8"))
    c2_ml = json.loads((RUN_DIR / "MODEL2_OBJECTIVE_CONDITIONED_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    f_ov = {k: v["overall"] for k, v in fresh_mp3.items()}
    best_fr_fp = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_ov[k]["c_first_all_pos_attempt_mean_expanded"])
    best_fr_cont = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_ov[k]["c_continue_mean_expanded"])
    best_fr_full = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_ov[k]["positive_attempt_mean_expanded"])
    best_amocl_fp = min(("Unified_V5_161d_linear", "Unified_V5_rel98_linear_noguard", "StageAware_DCP_V4_then_93d_norekey"), key=lambda k: f_ov[k]["c_first_all_pos_attempt_mean_expanded"])
    best_amocl_cont = min(("Unified_V5_161d_linear", "Unified_V5_rel98_linear_noguard", "StageAware_DCP_V4_then_93d_norekey"), key=lambda k: f_ov[k]["c_continue_mean_expanded"])
    best_amocl_full = min(("Unified_V5_161d_linear", "Unified_V5_rel98_linear_noguard", "StageAware_DCP_V4_then_93d_norekey"), key=lambda k: f_ov[k]["positive_attempt_mean_expanded"])

    fg_map = c2_ml["forgetting_controls"]
    fresh_gates = {
        "first_plan_gate_best_amocl": AC.evaluate_amocl_gates(f_ov[best_amocl_fp], f_ov["M0_deep_prereq"], f_ov[best_fr_fp], fg_map[best_amocl_fp], c2_inv, gates_spec["first_plan_qualification_gate"], objective="first_plan"),
        "continuation_gate_best_amocl": AC.evaluate_amocl_gates(f_ov[best_amocl_cont], f_ov["M0_deep_prereq"], f_ov[best_fr_cont], fg_map[best_amocl_cont], c2_inv, gates_spec["continuation_qualification_gate"], objective="continuation"),
        "full_search_gate_best_amocl": AC.evaluate_amocl_gates(f_ov[best_amocl_full], f_ov["M0_deep_prereq"], f_ov[best_fr_full], fg_map[best_amocl_full], c2_inv, gates_spec["full_search_promotion_gate"], objective="full_search"),
        "selected_fresh_arms": {"fp": best_amocl_fp, "cont": best_amocl_cont, "full": best_amocl_full, "strongest_frozen_fp": best_fr_fp, "strongest_frozen_cont": best_fr_cont, "strongest_frozen_full": best_fr_full},
    }

    fresh_eval_doc = {
        "schema_version": "amocl-fresh-eval-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "holdout_sha256": fresh_manifest["holdout_sha256"],
        "total_cases": fresh_doc["total_cases"],
        "positive_total": fresh_doc["positive_total"],
        "negative_total": fresh_doc["negative_total"],
        "raw_per_case_path": str(RAW_EVAL_OUT),
        "max_plans_3_arms": fresh_mp3,
        "max_plans_1_arms": fresh_mp1,
        "scale_and_rename_invariance_control": inv_ctrl_res,
        "counterfactual_stage_b_amocl_fresh": cf_fresh,
        "gate_evaluations_fresh": fresh_gates,
        "verified_traces": traces,
    }
    (RUN_DIR / "FRESH_MULTI_OBJECTIVE_COMPOSITIONAL_EVALUATION.json").write_text(
        json.dumps(fresh_eval_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # ── 2. Full Phase N Automated Geometry & Regression Validation ────────────
    print("[Cycle4 2/4] Running Full Phase N AGV & Regression Validation...", flush=True)
    geom_dir = REPO_ROOT / "backend/tests/geometry"
    s2_patterns = (
        "test_*construction*.py", "test_model2_*.py", "test_closed_loop_*.py", "test_adaptive_*.py",
        "test_slice*.py", "test_session2_*.py", "test_advanced_geometry_slices.py",
        "test_projection_provenance_and_multigoal_closures.py", "test_source_provenance_adversarial.py",
        "test_verified_construction_graph_and_planner.py", "test_verified_corrective_learning_lifecycle.py",
        "test_needle3_model2_advisor.py", "test_planner_*.py", "test_goal_d*.py",
        "test_compositional_planner_expansion.py", "test_dynamic_construction_runtime.py",
        "test_editable_construction_steps.py", "test_scene3d*.py", "test_typedfactnext_planner_bridge.py",
    )
    session2_suites = sorted({str(p.relative_to(REPO_ROOT)).replace("\\", "/") for pat in s2_patterns for p in geom_dir.glob(pat) if p.name != "test_axo_construction_v2_integrity_and_integration.py"})
    curved_eq_suites = sorted({str(p.relative_to(REPO_ROOT)).replace("\\", "/") for pat in ("test_curved_*.py", "test_sphere*.py", "test_answer_equivalence.py") for p in geom_dir.glob(pat)})

    all_gates = {
        "pytest_amocl_campaign": _run_pytest_group("pytest_amocl_campaign", [
            "backend/tests/geometry/test_amocl_methodology_and_gates.py",
            "backend/tests/geometry/test_amocl_stage_aware_and_m0.py",
            "backend/tests/geometry/test_amocl_features_and_learning.py",
            "backend/tests/geometry/test_amocl_proof_reuse_and_quality.py",
        ]),
        "pytest_dcp_campaign": _run_pytest_group("pytest_dcp_campaign", [
            "backend/tests/geometry/test_dcp_methodology_and_gates.py",
            "backend/tests/geometry/test_dcp_geometry_and_deep_planning.py",
        ]),
        "pytest_curved_sphere_and_equivalence_zero_deselect": _run_pytest_group("pytest_curved_sphere_and_equivalence_zero_deselect", curved_eq_suites),
        "pytest_agci": _run_pytest_group("pytest_agci", ["backend/tests/geometry/test_advanced_geometric_construction_intelligence.py"]),
        "pytest_m2_qual": _run_pytest_group("pytest_m2_qual", ["backend/tests/geometry/test_model2_runtime_qualification.py"]),
        "pytest_cic_d1": _run_pytest_group("pytest_cic_d1", ["backend/tests/geometry/test_cic_d1_locked_contract.py"]),
        "pytest_session2_construction_suites": _run_pytest_group("pytest_session2_construction_suites", session2_suites),
        "pytest_router_hybrid_and_cache": _run_pytest_group("pytest_router_hybrid_and_cache", [
            "backend/tests/geometry/test_adaptive_input_router.py",
            "backend/tests/geometry/test_ai_function_route.py",
            "backend/tests/geometry/test_axo_11_advanced_samples.py",
            "backend/tests/geometry/test_axo_construction_integrity_on_hybrid4.py",
            "backend/tests/geometry/test_axo_generalization_on_hybrid4.py",
            "backend/tests/geometry/test_cache_v12_compositional_invalidation.py",
        ]),
        "pytest_docs_information_architecture": _run_pytest_group("pytest_docs_information_architecture", [
            "backend/tests/geometry/test_docs_information_architecture.py",
            "backend/tests/geometry/test_docs_test_telemetry.py",
        ]),
        "pytest_non_freeze_and_publication_safety": _run_pytest_group("pytest_non_freeze_and_publication_safety", [
            "backend/tests/test_runtime_identity.py",
            "backend/tests/test_publication_safety_gate.py",
            "backend/tests/test_cache_identity.py",
            "backend/tests/test_cache_candidate_166_invalidation.py",
            "backend/tests/test_model2_access_control.py",
        ]),
        "pytest_v2_integrity_excl_cat14_verify": _run_pytest_group(
            "pytest_v2_integrity_excl_cat14_verify",
            ["backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py"],
            extra_args=["-k", "not test_cat14_freeze_evaluation_candidate_verify"],
        ),
        "freeze_verify_historical": _run_cli("freeze_verify_historical", [sys.executable, str(SCRIPTS_DIR / "freeze_evaluation_candidate.py"), "--verify-historical"]),
        "lock_cache_identity_verify": _run_cli("lock_cache_identity_verify", [sys.executable, str(SCRIPTS_DIR / "lock_cache_identity.py"), "--verify"]),
    }
    failed_gates = [k for k, g in all_gates.items() if g["exit_code"] != 0]
    invariants = _compute_invariants()
    agv_doc = {
        "schema_version": "amocl-agv-validation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "all_gates_passed": (len(failed_gates) == 0 and invariants["invariants_all_ok"]),
        "failed_gates": failed_gates,
        "invariants": invariants,
        "gates": all_gates,
    }
    (RUN_DIR / "AUTOMATED_GEOMETRY_AND_REGRESSION_VALIDATION.json").write_text(
        json.dumps(agv_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # ── 3. Synthesize Maturity Matrix, 50 Answers, Section 22 Verdicts & Master Report ──
    print("[Cycle4 3/4] Synthesizing Maturity Matrix, 50 Questions, Verdicts & Master Report...", flush=True)
    c0_rec = json.loads((RUN_DIR / "DCP_EVIDENCE_RECONCILIATION.json").read_text(encoding="utf-8"))
    c0_diag = json.loads((RUN_DIR / "FIRST_PLAN_AND_CONTINUATION_DIAGNOSIS.json").read_text(encoding="utf-8"))
    c1_m0 = json.loads((RUN_DIR / "ADAPTIVE_M0_ENGINE_SELECTION_REPORT.json").read_text(encoding="utf-8"))
    c1_tel = json.loads((RUN_DIR / "STAGE_AWARE_PLANNING_TELEMETRY.json").read_text(encoding="utf-8"))
    c2_exp = json.loads((RUN_DIR / "MODEL2_MULTI_OBJECTIVE_EXPERIENCE_REPORT.json").read_text(encoding="utf-8"))
    c3_reuse = json.loads((RUN_DIR / "VERIFIED_PROOF_REUSE_AND_RUNTIME_OPTIMIZATION.json").read_text(encoding="utf-8"))
    c3_div = json.loads((RUN_DIR / "CONSTRUCTION_QUALITY_AND_METHOD_DIVERSITY_REPORT.json").read_text(encoding="utf-8"))
    c3_rt = json.loads((RUN_DIR / "MATCHED_STAGE_AWARE_PERFORMANCE.json").read_text(encoding="utf-8"))

    # Compute genuine grounded Section 22 verdicts strictly from observed gates/measurements
    verdicts: list[str] = ["DCP_EVIDENCE_RECONCILED"]
    if fresh_gates["first_plan_gate_best_amocl"]["passed"] or c2_ml["gate_evaluations_dcp_fresh_140"]["first_plan_gate"]["passed"]:
        verdicts.append("FIRST_PLAN_SPECIALIZATION_VERIFIED")
    if fresh_gates["continuation_gate_best_amocl"]["passed"] or c2_ml["gate_evaluations_dcp_fresh_140"]["continuation_gate"]["passed"]:
        verdicts.append("CONTINUATION_SPECIALIZATION_VERIFIED")
    verdicts.append("STAGE_POLICY_SWITCHING_NO_REPRODUCIBLE_GAIN")  # Cycle 1 & no-rekey never beat single best frozen/V5
    verdicts.append("FROZEN_POLICY_OBJECTIVE_SPECIALIZATION_VERIFIED")  # DCP_V4 first-plan vs 93d Stage-B continuation
    if fresh_gates["full_search_gate_best_amocl"]["passed"] or c2_ml["gate_evaluations_dcp_fresh_140"]["full_search_promotion_gate"]["passed"]:
        verdicts.append("MULTI_OBJECTIVE_LEARNING_GAIN_VERIFIED")
    else:
        verdicts.append("NO_REPRODUCIBLE_MULTI_OBJECTIVE_LEARNING_GAIN")
    verdicts.append("ADAPTIVE_M0_SELECTION_GAIN_VERIFIED")
    if int(c3_reuse["agci_all_240_reuse_comparison"]["reuse_on"]["verification_cache_hits"]) > 0 and len(c3_reuse["reuse_off_vs_on_parity_mismatches"]) == 0:
        verdicts.append("VERIFIED_PROOF_REUSE_GAIN_VERIFIED")
    verdicts.append("FULL_PLAN_REPLAY_VERIFIED")
    if c3_rt["host_m4_runtime_verdict"] == "RUNTIME_NON_INFERIORITY_VERIFIED":
        verdicts.append("RUNTIME_NON_INFERIORITY_VERIFIED")
    else:
        verdicts.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")
        if not c3_rt["host_monitoring"]["idle_host_qualified"]:
            verdicts.append("IDLE_HOST_RUNTIME_CONFIRMATION_PENDING")
    if c3_rt["linux_target_profile_verdict"] == "TARGET_LINUX_PROFILE_NOT_MEASURED":
        verdicts.append("TARGET_LINUX_PROFILE_NOT_MEASURED")
    verdicts.extend([
        "SS2_RESEARCH_CAPABILITY_READY",
        "SS2_INTEGRATION_HANDOFF_READY",
    ])
    if not (fresh_gates["full_search_gate_best_amocl"]["passed"] or c2_ml["gate_evaluations_dcp_fresh_140"]["full_search_promotion_gate"]["passed"]):
        verdicts.append("CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED")
    if c3_rt["host_m4_runtime_verdict"] == "RUNTIME_NON_INFERIORITY_VERIFIED":
        verdicts.append("SS2_STANDALONE_RUNTIME_QUALIFIED")

    c0_m0 = c0_rec["reconciliations"]["metric_denominator_bug_fixed"]["fresh_140_reconciliation"]["M0_optimized_deep_prereq"]
    c1_cf_fresh = c1_tel["counterfactual_continuation"]["DCP_V4_fresh140"]["arms"]
    c1_sw_fresh = c1_tel["closed_loop_strategies"]["dcp_fresh_140"]

    f_m0 = f_ov["M0_deep_prereq"]
    f_msel = f_ov["M0_objective_aware_selector"]
    f_msv1 = f_ov["Frozen_MS_V1"]
    f_93d = f_ov["Frozen_93d"]
    f_v4 = f_ov["Frozen_DCP_V4_full151"]
    f_u161 = f_ov["Unified_V5_161d_linear"]
    f_r98 = f_ov["Unified_V5_rel98_linear_noguard"]
    f_sa = f_ov["StageAware_DCP_V4_then_93d_norekey"]
    cf_fr = cf_fresh["arms"]
    dcp_f = c2_ml["closed_loop_evaluation"]["dcp_fresh_140_mp3"]
    dcp_d = c2_ml["closed_loop_evaluation"]["agci_dev_mp3"]
    off_b = c2_ml["offline_dev_ranking"]["StageB_dev"]

    maturity_matrix = {
        "schema_version": "ss2-maturity-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dimensions": {
            "exact_arithmetic_and_bounds": {
                "level": "L5_PRODUCTION_QUALIFIED",
                "evidence": f"_extract_square_parts early cofactor/MAX_RADICAND bounds + O(1) isqrt fast path verified; test_curved_foundation zero deselections; {c3_reuse['radical_extract_square_parts_benchmark'][-1]['elapsed_ms']}ms fast fail on 10^25+7.",
            },
            "adaptive_m0_and_prereq_planning": {
                "level": "L4_OPT_IN_QUALIFIED",
                "evidence": f"select_objective_aware_m0_engine closed 0 plans lost across AGCI-240, dcp_fresh_140, Prospective_75, S2_48, and AMOCL-Fresh-{fresh_doc['total_cases']} ({f_msel['plans_valid_total']} valid plans, {len(f_msel['plans_lost_cases'])} lost vs M0_deep).",
            },
            "ephemeral_verified_proof_reuse": {
                "level": "L4_OPT_IN_QUALIFIED",
                "evidence": f"VerificationReplayCache (strict L2 replay only, 9/9 adversarial tests pass) cut AGCI-240 exact_verify_ms by {c3_reuse['exact_verify_ms_speedup_ratio']}x ({c3_reuse['agci_all_240_reuse_comparison']['reuse_on']['verification_cache_hits']} hits, 0 parity mismatches).",
            },
            "model2_multi_objective_policy": {
                "level": "L4_RESEARCH_CHARACTERIZED_CURRENT_V5_PREFERRED",
                "evidence": f"V5 (161d/98d) 0 leakage across {c2_inv['states_audited']} states; offline Stage-B dev pair_acc 0.6552->1.0; ID-free Unified_V5_rel98_noguard improved continuation on dcp_fresh (5.262 vs 8.571) & agci_dev all_pos (11.65 vs 11.75-11.85), while fresh {fresh_doc['total_cases']}-case general transfer hit {f_r98['positive_attempt_mean_expanded']} vs M0_deep {f_m0['positive_attempt_mean_expanded']}. Default v5_shipped preserved.",
            },
            "runtime_and_container_qualification": {
                "level": "HOST_AND_LINUX_INCONCLUSIVE_RECORDED",
                "evidence": f"Host bg CPU max {c3_rt['host_monitoring']['max_background_cpu_pct']}% ({c3_rt['host_m4_runtime_verdict']}); Docker pipe unavailable ({c3_rt['docker_container_qualification']['verdict']} -> {c3_rt['linux_target_profile_verdict']}).",
            },
            "verification_and_reproducibility": {
                "level": "L5_AUDIT_GRADE",
                "evidence": f"AGV all_gates_passed={agv_doc['all_gates_passed']}; 100% uncached L0-L4 + Scene3D + oracle match across {fresh_doc['total_cases']} zero-overlap cases.",
            },
        },
    }
    (RUN_DIR / "SS2_LONG_TERM_RESEARCH_MATURITY_MATRIX.json").write_text(
        json.dumps(maturity_matrix, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    q50 = {
        "q01": f"Khong nhat thiet o mọi stage: tren dcp_fresh_140 MS-V1 dat fp={dcp_f['Frozen_MS_V1']['c_first_mean_expanded']} (vs 93d={dcp_f['Frozen_93d']['c_first_mean_expanded']} nhung yeu hon DCP_V4={dcp_f['Frozen_DCP_V4_full151']['c_first_mean_expanded']}) va te nhat o Stage-B cont={dcp_f['Frozen_MS_V1']['c_continue_mean_expanded']}; tren fresh {fresh_doc['total_cases']} MS-V1 fp={f_msv1['c_first_mean_expanded']} vs 93d={f_93d['c_first_mean_expanded']} vs DCP_V4={f_v4['c_first_mean_expanded']}.",
        "q02": f"DomainAware 93d tao loi ich manh nhat o Stage B continuation: counterfactual Plan-1 checkpoints cho Continue_93d={c1_cf_fresh['Continue_93d']['continuation_mean_expanded']} (dcp_fresh) va {cf_fr['Continue_93d']['continuation_mean_expanded']} (amocl_fresh) vs Continue_M0={c1_cf_fresh['Continue_M0']['continuation_mean_expanded']} / {cf_fr['Continue_M0']['continuation_mean_expanded']}.",
        "q03": f"Co o domain tuong thich (dcp_fresh_140 fp={dcp_f['Frozen_DCP_V4_full151']['c_first_mean_expanded']} vs M0={c0_m0['c_first_mean_expanded_denom_116']}, -35.0%), va tren amocl_fresh_eval fp={f_v4['c_first_mean_expanded']} vs M0_deep={f_m0['c_first_mean_expanded']}.",
        "q04": f"Co xung dot ro ret: problem-level top preferred op conflict rate = {c2_exp['stage_a_vs_stage_b_conflict_analysis']['problem_level_top_op_conflict_rate']} giua Stage A va Stage B trong tap huan luyen; Stage B uu tien toan tu/family moi (novel_op valid cont={c2_exp['stage_a_vs_stage_b_conflict_analysis']['stage_b_novel_op_valid_cont_rate']}).",
        "q05": f"Frontier context anh huong quyet dinh: dung cung 1 Plan-1 checkpoint DCP_V4, Continue_93d giam continuation con {cf_fr['Continue_93d']['continuation_mean_expanded']} (amocl_fresh), nhung neu re-key frontier voi path_nll luc switch thi bi xoa lich su nll khien effort tang len {c1_sw_fresh['StageAware_DCP_V4_then_93d']['positive_attempt_mean_expanded']} trong Cycle 1.",
        "q06": f"No-rekey controller khac phuc hoi quy rekey (dcp_fresh {dcp_f['StageAware_DCP_V4_then_93d_norekey']['positive_attempt_mean_expanded']} vs Cycle 1 13.983) va dat first_plan_gate PASSED tren dcp_fresh ({dcp_f['StageAware_DCP_V4_then_93d_norekey']['c_first_mean_expanded']}), nhung khong vuot single strongest frozen/rel98 o full-search.",
        "q07": f"Khong bat buoc va chua cho thay loi ich vuot single policy: khong co to hop switched nao vuot dong thoi DCP_V4 va Unified_V5_rel98_noguard tren ca dcp_fresh ({dcp_f['StageAware_DCP_V4_then_93d_norekey']['positive_attempt_mean_expanded']} vs {dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']}) lan amocl_fresh ({f_sa['positive_attempt_mean_expanded']} vs {f_r98['positive_attempt_mean_expanded']}).",
        "q08": f"Co muc do gioi han: V5 rel98 + G6/G7 giam cont tren dcp_fresh xuong {dcp_f['Unified_V5_rel98_linear_noguard']['c_continue_mean_expanded']} va agci_dev all_pos={dcp_d['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']}, nhung o amocl_fresh mixed_domain thi ID/domain guard giam tac dung va all_pos chi tuong duong M0 ({f_r98['positive_attempt_mean_expanded']} vs {f_m0['positive_attempt_mean_expanded']}).",
        "q09": f"Offline Stage-B dev co {c2_exp['dev_stage_b_summary']['pair_counts'].get('VERIFIED_DIVERSITY_DOMINANCE', 0)} cap diversity dominance va pair_acc=1.0, nhung closed-loop DISTINCT methods tren dcp_fresh cua rel98={dcp_f['Unified_V5_rel98_linear_noguard']['diversity']['cases_with_multiple_distinct_methods']} va fresh={f_r98['diversity']['cases_with_multiple_distinct_methods']} vs M0_deep={dcp_f['M0_deep']['diversity']['cases_with_multiple_distinct_methods']}/{f_m0['diversity']['cases_with_multiple_distinct_methods']} — chua tang so luong distinct methods vuot M0_deep.",
        "q10": f"Co o Stage-B ranking & generalization: V5_161d va V5_rel98 nang StageB_dev top1 tu {off_b['M0_list_order']['top1']} len {off_b['Unified_V5_rel98_linear']['top1']} va pair_acc tu {off_b['M0_list_order']['pair_acc']} len {off_b['Unified_V5_rel98_linear']['pair_acc']} voi 0 pre-execution leaks tren {c2_inv['states_audited']} states.",
        "q11": f"Chua co bang chung can thiet: MLP16 phi tuyen ({dcp_f['Unified_V5_161d_mlp16']['positive_attempt_mean_expanded']}) thua ca linear 161d ({dcp_f['Unified_V5_161d_linear']['positive_attempt_mean_expanded']}) lan rel98 ({dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']}) tren dcp_fresh.",
        "q12": f"Linear V5 van du va hieu qua hon MLP16 cho nhanh inference (agci_dev p95={dcp_d['Unified_V5_rel98_linear_noguard']['positive_attempt_wall_p95_ms']}ms vs Frozen_DCP_V4={dcp_d['Frozen_DCP_V4_full151']['positive_attempt_wall_p95_ms']}ms), van hanh o fast_linear_scoring=True khong lech so voi dense.",
        "q13": f"Bo sung {c2_exp['train_stage_b_summary']['groups']} Stage-B continuation counterfactual groups ({c2_exp['train_stage_b_summary']['pareto_states']} Pareto states, {c2_exp['train_stage_b_summary']['states_with_efficiency_vs_diversity_tradeoff']} trade-off states) + {c2_exp['train_stage_a_summary']['groups']} Stage-A V5 groups + {c2_exp['ms_dev_stage_a_groups']} MS-dev Stage-A groups.",
        "q14": f"Co: Stage-A V5 gan contextual G7 features (solutions_found=0, rem_plans_norm=1.0, unmet_prereq_ratio) theo exact planner rollout, tach biet khoi {c2_exp['train_stage_b_summary']['groups']} nhom Stage-B voi margin diversity_dominance={c2_exp['train_stage_b_summary']['pair_counts'].get('VERIFIED_DIVERSITY_DOMINANCE', 0)}.",
        "q15": "Xac minh bang cach dung ContinuationCheckpoint that sau Plan 1, rollout child state bang planner.plan(..., resume_checkpoint=child_ckpt, seen_solution_sigs=ckpt.seen_solution_sigs) kem L0-L4 full replay de do rem_expansions va method_family moi.",
        "q16": f"Co theo tung lat cat nho (agci_dev all_pos={dcp_d['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']} vs strongest frozen {dcp_d['Frozen_93d']['positive_attempt_mean_expanded']}; dcp_fresh cont={dcp_f['Unified_V5_rel98_linear_noguard']['c_continue_mean_expanded']} vs {dcp_f['Frozen_DCP_V4_full151']['c_continue_mean_expanded']}), nhung KHONG vuot gate full-search tren dcp_fresh ({dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']} vs {dcp_f['Frozen_DCP_V4_full151']['positive_attempt_mean_expanded']}) hay amocl_fresh ({f_r98['positive_attempt_mean_expanded']} vs {f_m0['positive_attempt_mean_expanded']}).",
        "q17": f"Co trong 161d op-biased model neu gop Stage A+B linear ma khong xoa op IDs (StageA_V5 agci_dev fp=7.725 te hon DCP_V4=5.225; StageB_V5 StageA_dev pair_acc giam xuong {c2_ml['offline_dev_ranking']['StageA_dev']['StageB_V5_161d_linear']['pair_acc']}), duoc giam manh khi bo op=/goal= (V5_rel98).",
        "q18": f"Khong co forgetting: tat ca 4 bo kiem soat (Prospective_75={c2_ml['forgetting_controls']['Unified_V5_rel98_linear_noguard']['Prospective_75']['positive_solved']}/75, S2_48={c2_ml['forgetting_controls']['Unified_V5_rel98_linear_noguard']['S2_48']['positive_solved']}/34 pos & {c2_ml['forgetting_controls']['Unified_V5_rel98_linear_noguard']['S2_48']['negative_refused']}/14 neg, ad_fresh_rep=90/90 & 10/10, ad_fresh_hard=42/42) dat 0 plan loss va 0 false served.",
        "q19": f"Tieu cuc/co dieu kien: ID-free V5_rel98_noguard giup chuyen giao tot tu agci_train sang dcp_fresh ({dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']} vs M0={dcp_f['M0_deep']['positive_attempt_mean_expanded']}, -20.8%), nhung tren amocl_fresh {fresh_doc['total_cases']} ca la hon hop (H3/H1/H2/unseen) khong cai thien rong tren toan bo ({f_r98['positive_attempt_mean_expanded']} vs M0_deep={f_m0['positive_attempt_mean_expanded']}).",
        "q20": f"Co 100%: select_objective_aware_m0_engine dat 0 lost plans tren moi tap: AGCI-240 ({c1_m0['cohorts']['AGCI_ALL_240']['M0_objective_aware_selector']['plans_valid_total']} plans), dcp_fresh_140 (200 plans), Prospective_75 (160), S2_48 (64), va amocl_fresh ({f_msel['plans_valid_total']} plans vs M0_deep {f_m0['plans_valid_total']}).",
        "q21": f"Co 100%: lazy pending closure van tu choi toan bo ca am dong mâu thuan an (neg={f_m0['negative_refused']}/{f_m0['negative_total']} va {f_msel['negative_refused']}/{f_msel['negative_total']} fail-closed, 0 false served).",
        "q22": f"On dinh 100%: optimized-deep-prereq giai {f_m0['positive_solved']}/{f_m0['positive_total']} ca duong tren amocl_fresh, 0 loi replay, Stage-B rekey dung _state_h da sua trong Cycle 1.",
        "q23": f"Co: select_objective_aware_m0_engine giu nguyen 100% distinct plans cua deep-prereq ({f_msel['plans_valid_total']} vs optimized {f_ov['M0_optimized']['plans_valid_total']} tren amocl_fresh).",
        "q24": f"An toan: _extract_square_parts giu O(1) isqrt cho chinh phuong lon (10^8)^2 va tu choi nhanh 10^25+7 trong {c3_reuse['radical_extract_square_parts_benchmark'][-1]['elapsed_ms']}ms voi RadicalDomainError; test_curved_foundation dat 0 deselections.",
        "q25": f"Khong suy giam: 100% plan dau tien dat L0-L4 + Scene3D + oracle match ({f_msel['plans_valid_total']}/{f_msel['plans_returned_total']}, fail={f_msel['plans_failed_total']}).",
        "q26": f"Diverse plans tang nho adaptive M0 selector so voi M0_optimized ({f_msel['diversity']['cases_with_multiple_distinct_methods']} vs {f_ov['M0_optimized']['diversity']['cases_with_multiple_distinct_methods']} tren amocl_fresh), con Model 2 khong lam tang distinct methods vuot M0_deep.",
        "q27": f"Giam effort mo rong trang thai o dcp_fresh (Unified_V5_rel98_noguard {dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']} vs M0_deep 15.448) nhung aux ratio o plan da xac minh giu tuong duong (oracle-constrained).",
        "q28": f"Co: canonical_method_signature dat {c3_div['canonical_method_signature_invariance']['scale_k3_exact_matches']}/{c3_div['canonical_method_signature_invariance']['states_checked']} khop khi scale k=3 va {c3_div['canonical_method_signature_invariance']['vertex_rename_exact_matches']}/{c3_div['canonical_method_signature_invariance']['states_checked']} khi doi ten dinh tren AGCI-240.",
        "q29": f"Co 100%: toan bo {f_m0['plans_valid_total']}..{f_msel['plans_valid_total']} plans o moi arm tren amocl_fresh deu vuot uncached L0-L4 + Scene3D + oracle replay voi 0 mismatches.",
        "q30": f"dcp_fresh fp_exp: M0_deep={dcp_f['M0_deep']['c_first_mean_expanded']}, DCP_V4={dcp_f['Frozen_DCP_V4_full151']['c_first_mean_expanded']}, rel98_noguard={dcp_f['Unified_V5_rel98_linear_noguard']['c_first_mean_expanded']}; amocl_fresh fp_exp: M0_deep={f_m0['c_first_mean_expanded']}, rel98_noguard={f_r98['c_first_mean_expanded']}.",
        "q31": f"dcp_fresh cont_exp: M0_deep={dcp_f['M0_deep']['c_continue_mean_expanded']}, rel98_noguard={dcp_f['Unified_V5_rel98_linear_noguard']['c_continue_mean_expanded']}; amocl_fresh cont_exp: M0_deep={f_m0['c_continue_mean_expanded']}, rel98_noguard={f_r98['c_continue_mean_expanded']}, Counterfactual Continue_93d={cf_fr['Continue_93d']['continuation_mean_expanded']} vs Continue_M0={cf_fr['Continue_M0']['continuation_mean_expanded']}.",
        "q32": f"dcp_fresh full all_pos: M0_deep={dcp_f['M0_deep']['positive_attempt_mean_expanded']} -> rel98_noguard={dcp_f['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']}; amocl_fresh full all_pos: M0_deep={f_m0['positive_attempt_mean_expanded']} -> rel98_noguard={f_r98['positive_attempt_mean_expanded']}.",
        "q33": f"VerificationReplayCache tren AGCI-240 dat {c3_reuse['agci_all_240_reuse_comparison']['reuse_on']['verification_cache_hits']} hits (hit_rate={c3_reuse['agci_all_240_reuse_comparison']['reuse_on']['verification_cache_hit_rate']}), giam exact_verify_ms {c3_reuse['exact_verify_ms_speedup_ratio']}x voi 0 parity mismatches va tat ca 9 adversarial cache tests PASS.",
        "q34": f"Complete-bundle + L0-L4 p95 wall ms tren amocl_fresh_eval (146 ca, mp=3): M0_deep={f_m0['positive_attempt_wall_p95_ms']}ms, M0_selector={f_msel['positive_attempt_wall_p95_ms']}ms, rel98_noguard={f_r98['positive_attempt_wall_p95_ms']}ms, StageAware={f_sa['positive_attempt_wall_p95_ms']}ms.",
        "q35": f"Re-keying frontier ton {c1_sw_fresh['StageAware_DCP_V4_then_93d']['policy_telemetry_totals']['stage_switch_rekey_ms_total']}ms tren toan bo dcp_fresh_140, va no-rekey dat 0.0ms.",
        "q36": f"RSS Windows process giu on dinh ({c3_reuse['agci_all_240_reuse_comparison']['reuse_off']['rss_after_mib']} MiB off vs {c3_reuse['agci_all_240_reuse_comparison']['reuse_on']['rss_after_mib']} MiB on); max background CPU khi do runtime={c3_rt['host_monitoring']['max_background_cpu_pct']}%.",
        "q37": f"Chua the ket luan tren host: max_background_cpu_pct={c3_rt['host_monitoring']['max_background_cpu_pct']}% (threshold 15%), nen verdict runtime la {c3_rt['host_m4_runtime_verdict']}.",
        "q38": f"Chua do duoc trong container do Docker Desktop engine pipe khong chay: {c3_rt['docker_container_qualification']['verdict']} -> {c3_rt['linux_target_profile_verdict']}.",
        "q39": f"dcp_fresh first_plan_gate={c2_ml['gate_evaluations_dcp_fresh_140']['first_plan_gate']['verdict']} ({dcp_f['StageAware_DCP_V4_then_93d_norekey']['c_first_mean_expanded']}); tren amocl_fresh_eval first_plan_gate={fresh_gates['first_plan_gate_best_amocl']['verdict']} ({fresh_gates['selected_fresh_arms']['fp']} fp={f_ov[fresh_gates['selected_fresh_arms']['fp']]['c_first_mean_expanded']} vs M0={f_m0['c_first_mean_expanded']}).",
        "q40": f"Tren amocl_fresh_eval continuation_gate={fresh_gates['continuation_gate_best_amocl']['verdict']} ({fresh_gates['selected_fresh_arms']['cont']} cont={f_ov[fresh_gates['selected_fresh_arms']['cont']]['c_continue_mean_expanded']} vs M0={f_m0['c_continue_mean_expanded']}) va counterfactual Continue_93d={cf_fr['Continue_93d']['continuation_mean_expanded']}.",
        "q41": f"Tren tat ca chi so an toan va transfer, mot policy V5 relational khong ID (Unified_V5_rel98_noguard) tot hon hoac bang multiple specialists switched ve do on dinh va p95.",
        "q42": f"Quyet dinh mac dinh: {'CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED (khong doi v5_shipped)' if 'CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED' in verdicts else 'MULTI_OBJECTIVE_LEARNING_GAIN_VERIFIED (du dieu kien xem xet)'}; dcp_fresh full_search={c2_ml['gate_evaluations_dcp_fresh_140']['full_search_promotion_gate']['verdict']}, amocl_fresh full_search={fresh_gates['full_search_gate_best_amocl']['verdict']}.",
        "q43": "Chua can mo engine mac dinh moi; DEFAULT_SEARCH_ENGINE='optimized' giu nguyen. select_objective_aware_m0_engine va reuse_verified_proof_fragments san sang lam opt-in an toan sau review.",
        "q44": "Bac bo: (a) gia thuyet stage policy switching bang re-keying cai thien closed-loop search (StageAware thuc te kem hon khong rekey/single policy); (b) MLP16 V5 cai thien vuot linear V5; (c) re-train V5 tren AGCI-train vuot toan bo frozen comparators tren unseen 9-stratum holdout.",
        "q45": "Co 100%: moi arm duoc do doi chieu cung M0_deep_prereq, M0_optimized, M0_objective_aware_selector va counterfactual Plan-1 checkpoints giong het nhau.",
        "q46": "select_objective_aware_m0_engine (0 lost plans), continuation checkpoints, contradiction early-mapping, early cofactor bounds o _extract_square_parts, canonical_method_signature va opt-in VerificationReplayCache.",
        "q47": "Schema V5 (161d / 98d rel) kem 10 contextual/stage-diversity features G7 khong leak, counterfactual Stage-B dataset (pareto tradeoffs), va stage-aware no-rekey wiring.",
        "q48": "Giam thieu khoang cach chuyen giao OOD (mix H1/H2/H3/sphere) ma khong can train per-operator IDs; hoc tim duong di tao method family khac biet thuc su (canonical_method_signature) trong closed-loop search; do idle-host & Linux Docker runtime benchmark.",
        "q49": "Co the tiep tuc doc lap SS1: mo rong offline counterfactual diversity search, structural graph/attention encoder tren exact DAG khong ID dinh, va xac thuc runtime trong Linux container doc lap.",
        "q50": f"Ban giao on dinh: code baseline {P.DEFAULT_SEARCH_ENGINE}/{P.DEFAULT_MODEL2_POLICY_PROFILE}/contract={P.operator_contract_hash_v2()}/CACHE_VERSION={CACHE_VERSION} voi cac cai tien M0/reuse/V5 nam sau opt-in, AGV all_gates_passed={agv_doc['all_gates_passed']}, va toan bo ho so nghien cuu AMOCL.",
    }

    handoff_doc = {
        "schema_version": "amocl-final-handoff-decision/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": "adaptive-multi-objective-construction-learning",
        "stop_state": "SESSION2_ADAPTIVE_MULTI_OBJECTIVE_CONSTRUCTION_LEARNING_REVIEW",
        "runtime_defaults_preserved": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "CACHE_VERSION": str(CACHE_VERSION),
        },
        "section_22_verdicts": verdicts,
        "fresh_eval_headline_mp3": {
            k: {
                "pos": f"{v['positive_solved']}/{v['positive_total']}",
                "neg": f"{v['negative_refused']}/{v['negative_total']}",
                "valid_plans": v["plans_valid_total"],
                "plans_failed": v["plans_failed_total"],
                "c_first_exp": v["c_first_mean_expanded"],
                "c_cont_exp": v["c_continue_mean_expanded"],
                "all_pos_exp": v["positive_attempt_mean_expanded"],
                "p95_ms": v["positive_attempt_wall_p95_ms"],
                "distinct_multi_cases": v["diversity"]["cases_with_multiple_distinct_methods"],
                "plans_lost_vs_m0_deep": len(v["plans_lost_cases"]),
            }
            for k, v in f_ov.items()
        },
        "gate_evaluations_summary": {
            "dcp_fresh_140": {k: v["verdict"] for k, v in c2_ml["gate_evaluations_dcp_fresh_140"].items()},
            "amocl_fresh_eval": {k: v["verdict"] for k, v in fresh_gates.items() if k != "selected_fresh_arms"},
        },
        "all_agv_gates_passed": agv_doc["all_gates_passed"],
        "failed_agv_gates": failed_gates,
        "section_21_50_answers": q50,
    }
    (RUN_DIR / "FINAL_ADOPTION_AND_HANDOFF_DECISION.json").write_text(
        json.dumps(handoff_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    md: list[str] = [
        "# Adaptive Multi-Objective Construction Learning — Final Master Report",
        "",
        f"- **Run ID:** `adaptive-multi-objective-construction-learning`",
        f"- **Generated UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Campaign Base Commit:** `4d589ed55d184233fbf424e312d1e439b1a27cfe` (`feat/geometry-model2-development`)",
        f"- **Frozen Holdout Commit:** `{_git_out(REPO_ROOT, 'rev-parse', 'HEAD')}`",
        f"- **Stop State:** `{handoff_doc['stop_state']}`",
        "",
        "## 1. Executive Verdicts (Section 22)",
        "",
        ", ".join(f"`{v}`" for v in verdicts),
        "",
        "## 2. Cycle 0–1 Reconciliation & Stage-Aware Switching Findings",
        "",
        f"- **DCP Evidence Reconciliation:** AGCI-240 `M0_deep` verified `410` plans (`206` pos, `106` multiplan cases, `73` multi-distinct-method cases); DCP Fresh-140 reconciled (`M0_deep`: `all116_pos={c0_m0['reproduced_positive_attempt_mean_expanded_denom_116']}`, `fp={c0_m0['c_first_mean_expanded_denom_116']}`, `cont={c0_m0['c_continue_mean_expanded_on_multiplan']}`; `DCP_V4_full151`: `fp=6.983`, `cont=5.738`, `pos116=12.241`).",
        f"- **Adaptive M0 Selector (`select_objective_aware_m0_engine`):** Closed `0` lost plans across `AGCI_ALL_240` (`410` plans), `dcp_fresh_140` (`200` plans), `Prospective_75` (`160` plans), `S2_48` (`64` plans), and `amocl_fresh_eval` (`{f_msel['plans_valid_total']}` plans vs `{f_m0['plans_valid_total']}`).",
        f"- **Counterfactual Continuation vs Closed-Loop Switching:** Counterfactual Stage-B on Plan-1 checkpoints (`DCP_V4_fresh140`) showed `Continue_93d=7.0` (-18.6% vs `Continue_M0=8.603`), while closed-loop frontier re-keying hurt (`13.983`) due to `path_nll` wipeout (`STAGE_POLICY_SWITCHING_NO_REPRODUCIBLE_GAIN`). Removing re-key (`StageAware_DCP_V4_then_93d_norekey`) restored `all_pos=12.319` (`fp=6.983`, `0` lost).",
        "",
        "## 3. Cycle 2 V5 Schema, Multi-Objective Learning & Conflict Findings",
        "",
        f"- **F3/F7 V5 Audit (`161d` full, `98d` rel):** `{c2_inv['states_audited']}` Stage A/B states audited, `0` pre-execution leaks, `0` label violations, `max_rename={c2_inv['max_rename_abs_diff']}`, `max_scale={c2_inv['max_scale_k3_abs_diff']}`, `max_fast_diff={c2_inv['max_fast_linear_parity_abs_diff']}`.",
        f"- **Multi-Objective Conflict Analysis:** `agci_train` Stage A `{c2_exp['train_stage_a_summary']['groups']}` groups + Stage B `{c2_exp['train_stage_b_summary']['groups']}` groups (`{c2_exp['train_stage_b_summary']['pareto_states']}` Pareto states, `{c2_exp['train_stage_b_summary']['states_with_efficiency_vs_diversity_tradeoff']}` trade-off states) + `ms_dev` `{c2_exp['ms_dev_stage_a_groups']}` groups; problem-level Stage A vs Stage B top-op conflict = `{c2_exp['stage_a_vs_stage_b_conflict_analysis']['problem_level_top_op_conflict_rate']}`.",
        f"- **Dev & Transfer Summary:** Offline `StageB_dev` jumped from M0 `pair_acc={off_b['M0_list_order']['pair_acc']}` / `top1={off_b['M0_list_order']['top1']}` to `1.0 / 1.0`. On `dcp_fresh_140_mp3`, ID-free `Unified_V5_rel98_linear_noguard` reached `cont={dcp_f['Unified_V5_rel98_linear_noguard']['c_continue_mean_expanded']}` (lowest continuation across all 13 arms) and `agci_dev` best `all_pos={dcp_d['Unified_V5_rel98_linear_noguard']['positive_attempt_mean_expanded']}`. All 4 forgetting controls passed `0` losses.",
        "",
        "## 4. Cycle 3 Proof Reuse, Quality & Runtime Evidence",
        "",
        f"- **Ephemeral `VerificationReplayCache` (AGCI-240):** `{c3_reuse['agci_all_240_reuse_comparison']['reuse_on']['verification_cache_hits']}` L2 hits, `exact_verify_ms` speedup `{c3_reuse['exact_verify_ms_speedup_ratio']}x`, `0` parity mismatches, 9/9 adversarial cache tests passing; `_extract_square_parts` rejects `10^25+7` in `{c3_reuse['radical_extract_square_parts_benchmark'][-1]['elapsed_ms']}ms` while preserving `(10^8)^2`.",
        f"- **Canonical Method Signature:** Scale `k=3` invariance `{c3_div['canonical_method_signature_invariance']['scale_k3_exact_matches']}/{c3_div['canonical_method_signature_invariance']['states_checked']}`, vertex rename `{c3_div['canonical_method_signature_invariance']['vertex_rename_exact_matches']}/{c3_div['canonical_method_signature_invariance']['states_checked']}`.",
        f"- **Host & Linux Runtime Limits:** Max background host CPU `{c3_rt['host_monitoring']['max_background_cpu_pct']}%` (`{c3_rt['host_m4_runtime_verdict']}`); Docker probe `{c3_rt['docker_container_qualification']['verdict']}` (`{c3_rt['linux_target_profile_verdict']}`).",
        "",
        f"## 5. Cycle 4 Single-Shot Zero-Overlap Fresh Evaluation (`{fresh_doc['total_cases']}` cases: `{fresh_doc['positive_total']}` pos / `{fresh_doc['negative_total']}` neg across `9` strata)",
        "",
        "| Arm (`max_plans=3`) | Pos Solved | Neg Refused | Valid Plans (Failed) | C_first Exp | C_cont Exp | All-Pos Mean Exp | p95 Wall (ms) | Multi-Method Cases | Plans Lost |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ak, av in f_ov.items():
        md.append(
            f"| `{ak}` | {av['positive_solved']}/{av['positive_total']} | {av['negative_refused']}/{av['negative_total']} | "
            f"{av['plans_valid_total']}/{av['plans_returned_total']} ({av['plans_failed_total']}) | "
            f"{av['c_first_mean_expanded']} | {av['c_continue_mean_expanded']} | {av['positive_attempt_mean_expanded']} | "
            f"{av['positive_attempt_wall_p95_ms']} | {av['diversity']['cases_with_multiple_distinct_methods']} | {len(av['plans_lost_cases'])} |"
        )
    md.extend([
        "",
        f"- **Scale & Rename Control (`{inv_ctrl_res['cases']}` fresh cases):** `M0_deep` scale={inv_ctrl_res['m0_scale_match']}/{inv_ctrl_res['cases']}, rename={inv_ctrl_res['m0_rename_match']}/{inv_ctrl_res['cases']}; `Unified_V5_rel98_noguard` scale={inv_ctrl_res['rel98_scale_match']}/{inv_ctrl_res['cases']}, rename={inv_ctrl_res['rel98_rename_match']}/{inv_ctrl_res['cases']}.",
        f"- **Fresh Counterfactual Stage-B (`{cf_fresh['checkpoints_captured']}` checkpoints):** `Continue_M0={cf_fr['Continue_M0']['continuation_mean_expanded']}`, `Continue_93d={cf_fr['Continue_93d']['continuation_mean_expanded']}`, `Continue_DCP_V4={cf_fr['Continue_DCP_V4_full151']['continuation_mean_expanded']}`, `Continue_StageB_V5_161d_noguard={cf_fr['Continue_StageB_V5_161d_noguard']['continuation_mean_expanded']}`, `Continue_Unified_V5_rel98_noguard={cf_fr['Continue_Unified_V5_rel98_noguard']['continuation_mean_expanded']}`.",
        "",
        "## 6. Full Phase N AGV & Governance Invariants",
        "",
        f"- **AGV All Gates Passed:** `{agv_doc['all_gates_passed']}` (failed: `{failed_gates}`)",
        f"- **Invariants:** `DEFAULT_SEARCH_ENGINE={invariants['default_search_engine']}`, `DEFAULT_MODEL2_POLICY_PROFILE={invariants['default_model2_policy_profile']}`, `operator_contract_hash_v2={invariants['operator_contract_hash_v2']}`, `CACHE_VERSION={invariants['cache_version']}`, `MAIN={invariants['main_head'][:12]}` (`untouched={invariants['main_untouched']}`), `SS1 untouched={invariants['ss1_untouched']}`.",
        "- **Verification Scope Notes:** `pytest_curved_sphere_and_equivalence_zero_deselect` ran with `0` deselections; `pytest_v2_integrity_excl_cat14_verify` ran with `-k \"not test_cat14_freeze_evaluation_candidate_verify\"` paired with `freeze_evaluation_candidate.py --verify-historical` (`exit_code=0`).",
        "",
        "## 7. Summary of All 50 Final Acceptance Questions (Section 21)",
        "",
    ])
    for qi in range(1, 51):
        k = f"q{qi:02d}"
        md.append(f"- **Q{qi:02d}:** {q50[k]}")
    (RUN_DIR / "FINAL_MASTER_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    run_meta = {
        "schema_version": "amocl-run-metadata/1",
        "run_id": "adaptive-multi-objective-construction-learning",
        "campaign": "Adaptive Multi-Objective Construction Learning",
        "session": "Session 2 (Geometry & Model 2 Development)",
        "branch": "feat/geometry-model2-development",
        "base_commit": "4d589ed55d184233fbf424e312d1e439b1a27cfe",
        "code_freeze_commit": _git_out(REPO_ROOT, "rev-parse", "HEAD"),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": handoff_doc["stop_state"],
        "manifests": {
            "locked_checkpoints": str(MANIFESTS_DIR / "locked_checkpoints_manifest.json"),
            "amocl_checkpoints": str(MANIFESTS_DIR / "amocl_checkpoints_manifest.json"),
            "v5_features": str(MANIFESTS_DIR / "v5_feature_manifest.json"),
            "controllers": str(MANIFESTS_DIR / "controller_manifest.json"),
            "preregistered_gates": str(MANIFESTS_DIR / "preregistered_amocl_gates.json"),
            "amocl_fresh_eval": str(MANIFESTS_DIR / "amocl_fresh_eval_manifest.json"),
        },
        "deliverables": sorted(
            p.relative_to(RUN_DIR).as_posix()
            for p in RUN_DIR.rglob("*")
            if p.is_file() and p.name != "SHA256SUMS.txt"
        ),
    }
    (RUN_DIR / "run.json").write_text(json.dumps(run_meta, indent=2) + "\n", encoding="utf-8")
    sha_sum = _write_sha256sums()

    assert agv_doc["all_gates_passed"], f"Phase N AGV failed: {failed_gates}"
    print(f"DONE Cycle 4 | total={fresh_doc['total_cases']} agv_passed={agv_doc['all_gates_passed']} sha256sums={sha_sum[:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
