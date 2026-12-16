# -*- coding: utf-8 -*-
"""Phase B Confirmatory Runner: Independent Locked Evaluation of Frozen Rel98 (zero holdout tuning)."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/structural-generalization-confidence-aware-construction-intelligence/manifests"
AMOCL_RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/adaptive-multi-objective-construction-learning"
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")
CONF_RAW_OUT = TMP_SGCCI / "eval/rel98_confirmatory_per_case_raw.json"


def _paired_cluster_sign_p(pairs: list[tuple[str, float, float]], *, n_perm: int = 2000, seed: int = 20261204) -> float:
    """One-sided cluster sign-flip permutation p-value testing H1: cand_exp < base_exp."""
    if not pairs:
        return 1.0
    by_cl: dict[str, list[float]] = {}
    for g, cv, bv in pairs:
        by_cl.setdefault(str(g or "default"), []).append(float(cv) - float(bv))
    cl_sums = [sum(v) for v in by_cl.values() if abs(sum(v)) > 1e-12]
    if not cl_sums:
        return 1.0
    obs = sum(cl_sums)
    rng = random.Random(seed)
    le_cnt = 0
    for _ in range(n_perm):
        tot = sum((d if rng.random() < 0.5 else -d) for d in cl_sums)
        if tot <= obs + 1e-12:
            le_cnt += 1
    return round((le_cnt + 1.0) / float(n_perm + 1.0), 6)


def main() -> int:
    CONF_RAW_OUT.parent.mkdir(parents=True, exist_ok=True)
    lock_receipt = json.loads((MANIFESTS_DIR / "rel98_candidate_lock_receipt.json").read_text(encoding="utf-8"))
    conf_manifest = json.loads((MANIFESTS_DIR / "rel98_confirmatory_manifest.json").read_text(encoding="utf-8"))
    locked_ckpts = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    protocol = json.loads((MANIFESTS_DIR / "preregistered_sgcci_protocol.json").read_text(encoding="utf-8"))

    # Verify frozen corpus & freeze commit integrity BEFORE eval
    conf_path = Path(conf_manifest["holdout_path"])
    conf_bytes = conf_path.read_bytes()
    actual_sha = hashlib.sha256(conf_bytes).hexdigest()
    assert actual_sha == lock_receipt["locked_confirmatory_corpus_sha256"], "Confirmatory corpus SHA mismatch!"
    conf_doc = json.loads(conf_bytes.decode("utf-8"))

    # Load locked checkpoints
    pol_v5 = DC.load_locked_policy(locked_ckpts["historical_checkpoints_10"]["V5_shipped"])
    pol_ms = DC.load_locked_policy(locked_ckpts["historical_checkpoints_10"]["MS_V1"])
    pol_93d = DC.load_locked_policy(locked_ckpts["historical_checkpoints_10"]["DomainAware_93d"])
    pol_v4 = DC.load_locked_policy(locked_ckpts["dcp_checkpoints_4"]["DCP_V4_full151_linear_pair"])
    pol_rel98 = SC.load_amocl_policy(locked_ckpts["amocl_checkpoints_5"]["Unified_V5_rel98_linear"])
    assert pol_rel98.file_sha256 == lock_receipt["primary_candidate"]["file_sha256"]

    def _ms_fac(po: P.ConstructionPolicy, *, guard: bool = True):
        kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": guard}
        return lambda _f, _g, _m: P.PolicyGuide(policy=po, **kw)

    items_by_stratum = {
        sname: [(BG.hydrate_agci_spec(sp), sp) for sp in arr]
        for sname, arr in conf_doc["strata"].items()
    }
    planner = DynamicConstructionPlanner(mode="v2")

    t_cpu0 = time.process_time()
    host0 = SC.read_host_counters()
    mem0 = SC.measure_process_memory()

    arm_defs = [
        ("M0_deep_prereq", "optimized-deep-prereq", None),
        ("Shipped_V5_Optimized", "optimized", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5, **C1._V5_GUIDE_KW)),
        ("M0_objective_aware_selector", lambda fr, gs: P.select_objective_aware_m0_engine(fr, gs, max_plans=3), None),
        ("Frozen_MS_V1", "optimized-deep-prereq", _ms_fac(pol_ms, guard=True)),
        ("Frozen_93d", "optimized-deep-prereq", _ms_fac(pol_93d, guard=True)),
        ("Frozen_DCP_V4_full151", "optimized-deep-prereq", _ms_fac(pol_v4, guard=True)),
        ("Frozen_Rel98_noguard", "optimized-deep-prereq", _ms_fac(pol_rel98, guard=False)),
    ]

    raw_by_arm: dict[str, list[dict[str, Any]]] = {}
    metrics_by_arm: dict[str, Any] = {}
    base_rows: list[dict[str, Any]] | None = None

    for aname, esel, pfac in arm_defs:
        all_rows: list[dict[str, Any]] = []
        by_st: dict[str, Any] = {}
        base_by_id = {str(r["case_id"]): r for r in (base_rows or ())}
        for sname, pairs in items_by_stratum.items():
            s_rows = []
            for it, sp in pairs:
                exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
                r = SC.evaluate_case_sgcci(
                    planner,
                    case_id=str(it["case_id"]),
                    stratum=sname,
                    group_key=str(sp.get("family") or sname),
                    frame=it["frame"],
                    goal_specs=it["goal_specs"],
                    expected_positive=exp_pos,
                    oracle_answers=sp.get("_oracle_answers") if exp_pos else None,
                    engine_selector=esel,
                    max_plans=3,
                    policy_guide_factory=pfac,
                    check_scene3d=True,
                    measure_diversity=True,
                )
                s_rows.append(r)
                all_rows.append(r)
            b_s = [base_by_id[r["case_id"]] for r in s_rows if r["case_id"] in base_by_id]
            by_st[sname] = SC.compute_sgcci_metrics(s_rows, baseline_rows=(b_s or None))
        ov = SC.compute_sgcci_metrics(all_rows, baseline_rows=base_rows)
        if base_rows is None:
            base_rows = all_rows
        raw_by_arm[aname] = all_rows
        metrics_by_arm[aname] = {"overall": ov, "by_stratum": by_st}
        print(
            f"  [PhaseB Conf] {aname}: pos={ov['positive_solved']}/{ov['positive_total']} neg={ov['negative_refused']}/{ov['negative_total']} "
            f"plans={ov['plans_valid_total']} fp={ov['c_first_mean_expanded']} cont={ov['c_continue_mean_expanded']} "
            f"all_pos={ov['positive_attempt_mean_expanded']} search_p95={ov['positive_attempt_wall_p95_ms']}ms "
            f"bundle_p95={ov['t_bundle_p95_ms']}ms lost={len(ov['plans_lost_cases'])}",
            flush=True,
        )

    mem1 = SC.measure_process_memory()
    host1 = SC.read_host_counters()
    host_win = SC.compute_host_window_stats(host0, host1, proc_cpu_s=(time.process_time() - t_cpu0))

    CONF_RAW_OUT.write_text(json.dumps(raw_by_arm, ensure_ascii=False) + "\n", encoding="utf-8")

    # ── Phase B4 Model Weakness & Intervention Analysis for Frozen Rel98 ────
    m0_pos = {r["case_id"]: r for r in raw_by_arm["M0_deep_prereq"] if r["expected_positive"]}
    r98_pos = {r["case_id"]: r for r in raw_by_arm["Frozen_Rel98_noguard"] if r["expected_positive"]}
    v4_pos = {r["case_id"]: r for r in raw_by_arm["Frozen_DCP_V4_full151"] if r["expected_positive"]}

    invoked_cases = [cid for cid, r in r98_pos.items() if r["policy_calls_total"] > 0]
    not_invoked = [cid for cid, r in r98_pos.items() if r["policy_calls_total"] == 0]
    fallback_cases = [cid for cid, r in r98_pos.items() if r["used_fallback"]]
    unchanged_ties = [cid for cid, r in r98_pos.items() if r["policy_calls_total"] > 0 and r["expanded_states"] == m0_pos[cid]["expanded_states"]]
    wins_vs_m0 = [{"case_id": cid, "stratum": r["stratum"], "m0": m0_pos[cid]["expanded_states"], "rel98": r["expanded_states"]} for cid, r in r98_pos.items() if r["expanded_states"] < m0_pos[cid]["expanded_states"]]
    losses_vs_m0 = [{"case_id": cid, "stratum": r["stratum"], "m0": m0_pos[cid]["expanded_states"], "rel98": r["expanded_states"]} for cid, r in r98_pos.items() if r["expanded_states"] > m0_pos[cid]["expanded_states"]]
    harmful_cases = sorted(losses_vs_m0, key=lambda x: x["rel98"] - x["m0"], reverse=True)

    # Paired confirmatory tests & Holm-Bonferroni correction
    total_pairs = [(r["group_key"], float(r["expanded_states"]), float(m0_pos[cid]["expanded_states"])) for cid, r in r98_pos.items()]
    fp_pairs = [
        (r["group_key"], float(r["first_plan_expanded"] if r["first_plan_expanded"] is not None else r["expanded_states"]), float(m0_pos[cid]["first_plan_expanded"] if m0_pos[cid]["first_plan_expanded"] is not None else m0_pos[cid]["expanded_states"]))
        for cid, r in r98_pos.items()
    ]
    v4_pairs = [(r["group_key"], float(r["expanded_states"]), float(v4_pos[cid]["expanded_states"])) for cid, r in r98_pos.items()]
    raw_p = {
        "rel98_vs_m0_total_exp": _paired_cluster_sign_p(total_pairs),
        "rel98_vs_m0_first_plan_exp": _paired_cluster_sign_p(fp_pairs),
        "rel98_vs_frozen_dcp_v4_total_exp": _paired_cluster_sign_p(v4_pairs),
    }
    adj_p = SC.holm_bonferroni_adjust(raw_p)

    # Executable Phase B Gate Evaluation (using frozen pre-registered lock + AMOCL F5/forgetting evidence)
    amocl_inv = json.loads((AMOCL_RUN_DIR / "FEATURE_INVARIANCE_AND_LEAKAGE_AUDIT.json").read_text(encoding="utf-8"))
    amocl_ml = json.loads((AMOCL_RUN_DIR / "MODEL2_OBJECTIVE_CONDITIONED_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    fg_controls = amocl_ml["forgetting_controls"]["Unified_V5_rel98_linear_noguard"]
    r98_ov = metrics_by_arm["Frozen_Rel98_noguard"]["overall"]
    m0_ov = metrics_by_arm["M0_deep_prereq"]["overall"]
    best_fr_key = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: metrics_by_arm[k]["overall"]["positive_attempt_mean_expanded"])
    best_fr_ov = metrics_by_arm[best_fr_key]["overall"]

    gate_fp = SC.evaluate_sgcci_gates(
        candidate_id="Frozen_Rel98_noguard",
        candidate_metrics=r98_ov,
        baseline_m0=m0_ov,
        strongest_frozen=metrics_by_arm["Frozen_DCP_V4_full151"]["overall"],
        forgetting_controls=fg_controls,
        invariance_audit=amocl_inv,
        protocol_spec=protocol["gates"]["phase_b_rel98_confirmatory"],
        objective="first_plan",
        artifact_locked=True,
        dataset_locked=True,
        candidate_locked_before_eval=True,
        post_hoc_selected=False,
        memory_measured=(mem1.get("status") == "OK"),
        host_cpu_qualified=(host_win.get("estimated_background_cpu_pct") is not None and float(host_win["estimated_background_cpu_pct"]) <= 15.0),
        require_official_runtime=False,
    )
    gate_full = SC.evaluate_sgcci_gates(
        candidate_id="Frozen_Rel98_noguard",
        candidate_metrics=r98_ov,
        baseline_m0=m0_ov,
        strongest_frozen=best_fr_ov,
        forgetting_controls=fg_controls,
        invariance_audit=amocl_inv,
        protocol_spec=protocol["gates"]["phase_b_rel98_confirmatory"],
        objective="full_search",
        artifact_locked=True,
        dataset_locked=True,
        candidate_locked_before_eval=True,
        post_hoc_selected=False,
        memory_measured=(mem1.get("status") == "OK"),
        host_cpu_qualified=(host_win.get("estimated_background_cpu_pct") is not None and float(host_win["estimated_background_cpu_pct"]) <= 15.0),
        require_official_runtime=False,
    )

    confirmed = bool(gate_full["passed"] and gate_fp["passed"])
    verdict = "FROZEN_REL98_GAIN_INDEPENDENTLY_CONFIRMED" if confirmed else "FROZEN_REL98_GAIN_NOT_CONFIRMED"

    commit_rc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()
    report = {
        "schema_version": "sgcci-frozen-rel98-confirmatory/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_corpus_commit": commit_rc,
        "locked_corpus_sha256": actual_sha,
        "total_cases": conf_doc["total_cases"],
        "positive_total": conf_doc["positive_total"],
        "negative_total": conf_doc["negative_total"],
        "raw_per_case_path": str(CONF_RAW_OUT),
        "verdict": verdict,
        "arms": metrics_by_arm,
        "statistical_tests": {
            "raw_cluster_perm_p": raw_p,
            "holm_bonferroni_adjusted_p": adj_p,
            "strongest_historical_learned_comparator": best_fr_key,
            "rel98_vs_best_historical_total_exp_delta": round(r98_ov["positive_attempt_mean_expanded"] - best_fr_ov["positive_attempt_mean_expanded"], 3),
        },
        "weakness_and_intervention_analysis": {
            "positive_cases": len(r98_pos),
            "guidance_invoked_cases": len(invoked_cases),
            "guidance_not_invoked_cases": len(not_invoked),
            "fallback_cases": len(fallback_cases),
            "ties_despite_invocation": len(unchanged_ties),
            "wins_vs_m0_deep_count": len(wins_vs_m0),
            "losses_vs_m0_deep_count": len(losses_vs_m0),
            "harmful_cases_top10": harmful_cases[:10],
            "not_invoked_sample": not_invoked[:10],
        },
        "gate_evaluations": {"first_plan": gate_fp, "full_search": gate_full},
        "resource_and_host_window": {"memory_before": mem0, "memory_after": mem1, "host_window": host_win},
    }
    (RUN_DIR / "FROZEN_REL98_CONFIRMATORY_EVALUATION.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PHASE B VERDICT: {verdict} | fp={r98_ov['c_first_mean_expanded']} vs M0={m0_ov['c_first_mean_expanded']} | full={r98_ov['positive_attempt_mean_expanded']} vs M0={m0_ov['positive_attempt_mean_expanded']} | adj_p={adj_p}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
