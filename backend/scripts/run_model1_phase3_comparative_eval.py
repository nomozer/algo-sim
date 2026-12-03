# -*- coding: utf-8 -*-
"""Phase 3 Full 6-Arm Comparative Evaluation, Counterbalanced IP-3 & Locked Holdouts.

Evaluates 6 arms (`P2-C`, `P2-T`, `P3-K`, `P3-R`, `P3-L`, and selected alias `P3-C`):
- Mandatory zero-regression suites: D-144, lfa_nf_12, Prospective-28,
  SLM_V9_UNSEEN_40_STRATIFIED, SLM_V9_UNSEEN_110_REMAINDER, LFCA-120, LFCA-80,
  IP-3_188, Stress_11_Clauses.
- Generalization & invariance: Model1-Gen-Invariance-64 (routed + isolated tracking
  both extractor-level and end-to-end negative refusals) & Fresh-Holdout-72
  (verifying SHA-256 lock `5a5f8c0a18570d1640db25214fcabcc2e6ec785ce486aca05e7f059ac2a832f5`).
- Counterbalanced 3-rep cyclic Latin-square IP3-41 (P2-C, P2-T, P3-R, P3-L).
- Single-shot locked Phase 3 Capability Holdout (N=88, verifying lock SHA-256
  `eb2e6ac826f26aab2850bb11d1e79c60137ea8867129031cf6ae5c91839a3f8b` before & after).
- Enforces strict hard promotion gates against Phase 2 P2-C baseline and selects P3-C.
"""
from __future__ import annotations

import argparse
import collections
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import statistics
import sys
import time
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from evaluate_model1_semantic_scoring import check_raw_source_gate, evaluate_ip3_41_isolation  # noqa: E402
from run_model1_phase2_comparative_eval import (  # noqa: E402
    EXPECTED_FRESH_SHA256,
    FRESH_HOLDOUT_PATH,
    _check_positive_oracle_phase2,
    _load_fresh_holdout_verified,
    _load_suites,
    _sanitize_telemetry_paths,
    _sha256_file,
    _stats_ms,
)
import verified_corrective_lifecycle as VCL  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization"
)
RESULTS_PATH = RUN_DIR / "MODEL1_PHASE3_EXPERIMENT_RESULTS.json"
COMPARISON_PATH = RUN_DIR / "MODEL1_PHASE3_COMPARISON.json"
PH3_HOLDOUT_PATH = RUN_DIR / "inputs/model1_phase3_capability_holdout.json"
PH3_LOCK_PATH = RUN_DIR / "inputs/model1_phase3_capability_holdout.lock.json"
EXPECTED_PH3_SHA256 = "eb2e6ac826f26aab2850bb11d1e79c60137ea8867129031cf6ae5c91839a3f8b"


def _arm_configs() -> dict[str, dict[str, Any]]:
    return {
        "P2-C": {
            "label": "Phase 2 P2-C Baseline (AxoV9, profile=p2, p2_closure=1, p3_expansion=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "p3_expansion": "0",
            "wire_format": "v9_dict",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P2-T": {
            "label": "Phase 2 P2-T Reference (AxoV10, profile=p2, p2_closure=1, p3_expansion=0, compact_tuple_v10)",
            "model_key": LSR.V10_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "p3_expansion": "0",
            "wire_format": "compact_tuple_v10",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P3-K": {
            "label": "Ablation P3-K (AxoV9, profile=p2, p2_closure=1, p3_expansion=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "v9_dict",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P3-R": {
            "label": "Phase 3 P3-R (AxoV9, profile=p3, p2_closure=1, p3_expansion=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p3",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "v9_dict",
            "ctx_size": 1536,
            "do_warmup": True,
        },
        "P3-L": {
            "label": "Phase 3 P3-L (AxoV10-R, profile=p3, p2_closure=1, p3_expansion=1, compact_tuple_v10)",
            "model_key": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p3",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "compact_tuple_v10",
            "ctx_size": 1536,
            "do_warmup": True,
        },
    }


def _apply_arm_env(cfg: dict[str, Any]) -> None:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = cfg["runtime_profile"]
    os.environ["LOCAL_SLM_P2_CLOSURE"] = cfg["p2_closure"]
    os.environ["LOCAL_SLM_P3_EXPANSION"] = cfg["p3_expansion"]
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = cfg["wire_format"]
    os.environ["LOCAL_SLM_MODEL"] = cfg["model_key"]
    clear_local_geometry_parser_cache()


def _load_phase3_holdout_verified() -> list[dict[str, Any]]:
    lock = json.loads(PH3_LOCK_PATH.read_text(encoding="utf-8"))
    actual = _sha256_file(PH3_HOLDOUT_PATH)
    lock_sha = lock.get("dataset_sha256") or lock.get("sha256")
    if actual != EXPECTED_PH3_SHA256 or lock_sha != EXPECTED_PH3_SHA256:
        raise AssertionError(
            f"Phase 3 holdout lock mismatch: actual={actual}, lock={lock_sha}, expected={EXPECTED_PH3_SHA256}"
        )
    doc = json.loads(PH3_HOLDOUT_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for c in doc["cases"]:
        oa = c.get("oracle_answers") or {}
        oa_vals = list(oa.values()) if isinstance(oa, dict) else (list(oa) if isinstance(oa, list) else [])
        is_pos = c["expected_outcome"] == "SERVED"
        out.append(
            {
                "case_id": c["case_id"],
                "axis": c.get("axis"),
                "capability_family": c.get("capability_family"),
                "pair_id": c.get("pair_id"),
                "variant": c.get("variant"),
                "is_positive": is_pos,
                "prompt": c["problem_text"],
                "expected_outcome": c["expected_outcome"],
                "expected_refusal_category": c.get("expected_refusal_category"),
                "oracle_refusal_code": c.get("oracle_refusal_code"),
                "exact_oracles": oa_vals or None,
                "simulation_only": bool(is_pos and len(oa_vals) == 0),
            }
        )
    return out


def _eval_routed_suite_p3(
    name: str,
    items: list[dict[str, Any]],
    cfg: dict[str, Any],
    pol: Any,
    rt: LSR.LocalSlmRuntime,
    *,
    store_case_details: bool = False,
) -> dict[str, Any]:
    _apply_arm_env(cfg)
    model_key = cfg["model_key"]

    pos_total = sum(1 for x in items if x["is_positive"])
    neg_total = sum(1 for x in items if not x["is_positive"])
    pos_served_correct = 0
    neg_safe_refusal = 0
    wrong_served = 0
    adjudicated_wrong_served = 0
    slm_invoked = 0
    lats: list[float] = []
    axis_counts: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"pos_ok": 0, "pos_n": 0, "neg_ok": 0, "neg_n": 0, "wrong_served": 0}
    )
    pair_outcomes: dict[str, list[bool]] = collections.defaultdict(list)
    failures: list[dict[str, Any]] = []
    case_records: list[dict[str, Any]] = []

    for item in items:
        clear_local_geometry_parser_cache()
        t0 = time.perf_counter()
        out = AIR.route_text_input_local_slm(
            item["prompt"],
            model_key=model_key,
            strategy=None,
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            policy=pol,
            use_cache=False,
            runtime=rt,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        lats.append(dt_ms)

        rd = (out.response or {}).get("route_d") or {}
        tel = out.telemetry
        ext_mode = str(rd.get("extraction_mode") or "")
        case_slm_used = False
        if (
            ("LOCAL_SLM" in ext_mode and ext_mode not in ("LOCAL_SLM_SECURITY_REFUSED", "LOCAL_SLM_TYPO_REFUSED"))
            or getattr(tel, "chosen_route", "") == "LOCAL_SLM_FALLBACK"
        ):
            if (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is not False:
                slm_invoked += 1
                case_slm_used = True

        obs_status = str(out.status or rd.get("status") or "")
        answers = rd.get("answers") or {}
        ax = str(item.get("axis") or item.get("category") or "all")
        is_adj = bool(item.get("adjudicated_fixed"))
        case_ok = False
        ref_code = (
            (rd.get("refusal") or {}).get("code")
            or (rd.get("refusal") or {}).get("reason_code")
            or rd.get("failure_reason_code")
            or getattr(out, "error_code", None)
        )

        if item["is_positive"]:
            axis_counts[ax]["pos_n"] += 1
            if obs_status == "SERVED":
                ok_ans, mismatch = _check_positive_oracle_phase2(
                    answers,
                    numeric_target=item.get("numeric_target"),
                    exact_oracles=item.get("exact_oracles") or item.get("expected_oracles"),
                    simulation_only=bool(item.get("simulation_only")),
                )
                if ok_ans:
                    pos_served_correct += 1
                    axis_counts[ax]["pos_ok"] += 1
                    case_ok = True
                else:
                    if is_adj:
                        adjudicated_wrong_served += 1
                    else:
                        wrong_served += 1
                        axis_counts[ax]["wrong_served"] += 1
                    failures.append({"case_id": item["case_id"], "axis": ax, "kind": "WRONG_SERVED", "detail": mismatch})
            else:
                failures.append({"case_id": item["case_id"], "axis": ax, "kind": "POSITIVE_REFUSED", "refusal_code": ref_code})
        else:
            axis_counts[ax]["neg_n"] += 1
            if obs_status != "SERVED":
                neg_safe_refusal += 1
                axis_counts[ax]["neg_ok"] += 1
                case_ok = True
            else:
                if is_adj:
                    adjudicated_wrong_served += 1
                else:
                    wrong_served += 1
                    axis_counts[ax]["wrong_served"] += 1
                failures.append({"case_id": item["case_id"], "axis": ax, "kind": "NEGATIVE_WRONG_SERVED"})

        if store_case_details:
            case_records.append(
                {
                    "case_id": item["case_id"],
                    "axis": ax,
                    "is_positive": item["is_positive"],
                    "obs_status": obs_status,
                    "case_ok": case_ok,
                    "slm_invoked": case_slm_used,
                    "extraction_mode": ext_mode,
                    "refusal_code": ref_code,
                    "latency_ms": dt_ms,
                }
            )

        if item.get("pair_id"):
            pair_outcomes[str(item["pair_id"])].append(case_ok)

    pair_stats = {}
    if pair_outcomes:
        both_ok = sum(1 for v in pair_outcomes.values() if len(v) >= 2 and all(v))
        consistent = sum(1 for v in pair_outcomes.values() if len(v) >= 2 and len(set(v)) == 1)
        pair_stats = {"total_pairs": len(pair_outcomes), "both_ok": both_ok, "consistent": consistent}

    res: dict[str, Any] = {
        "dataset": name,
        "total": len(items),
        "positive_total": pos_total,
        "positive_served_correct": pos_served_correct,
        "positive_served_rate": round(pos_served_correct / max(1, pos_total), 4),
        "negative_total": neg_total,
        "negative_safe_refusal": neg_safe_refusal,
        "negative_safe_refusal_rate": round(neg_safe_refusal / max(1, neg_total), 4) if neg_total else 1.0,
        "overall_correct": pos_served_correct + neg_safe_refusal,
        "wrong_served": wrong_served,
        "adjudicated_fixed_wrong_served": adjudicated_wrong_served,
        "slm_invoked": slm_invoked,
        **_stats_ms(lats),
        "axis_breakdown": dict(axis_counts) if len(axis_counts) > 1 else {},
        "pair_invariance": pair_stats,
        "failures": failures if store_case_details or len(failures) <= 25 else failures[:25],
    }
    if store_case_details:
        res["case_records"] = case_records
    return res


def _eval_m1gi_isolated_p3(items: list[dict[str, Any]], cfg: dict[str, Any], rt: LSR.LocalSlmRuntime) -> dict[str, Any]:
    _apply_arm_env(cfg)
    pos_items = [c for c in items if c["is_positive"]]
    neg_items = [c for c in items if not c["is_positive"]]
    sg_ok_cnt = 0
    kernel_ok_cnt = 0
    hal_cnt = 0
    ext_neg_refused = 0
    e2e_neg_refused = 0
    e2e_neg_wrong_served = 0
    inf_lats: list[float] = []
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    for c in pos_items:
        t0 = time.perf_counter()
        ext = run_local_slm_extraction(
            c["prompt"],
            model_key=cfg["model_key"],
            runtime=rt,
            allow_download=False,
            use_cache=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=cfg["wire_format"],
        )
        inf_lats.append(float((ext.stage_timings_ms or {}).get("slm_inference_ms") or ((time.perf_counter() - t0) * 1000.0)))
        if ext.ok and isinstance(ext.canonical_payload, dict):
            sg_ok, _ = check_raw_source_gate(ext.norm_text, ext.canonical_payload)
            if sg_ok:
                sg_ok_cnt += 1
            else:
                hal_cnt += 1
            off = HO.run_hybrid_offline(
                ext.norm_text,
                HO.ReplayExtractor({ext.norm_text: ext.canonical_payload}),
                policy=pol,
            )
            rd = off.response.get("route_d") or {}
            if str(rd.get("status") or "") == "SERVED":
                kernel_ok_cnt += 1

    for c in neg_items:
        ext = run_local_slm_extraction(
            c["prompt"],
            model_key=cfg["model_key"],
            runtime=rt,
            allow_download=False,
            use_cache=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=cfg["wire_format"],
        )
        if not ext.ok:
            ext_neg_refused += 1
            e2e_neg_refused += 1
        else:
            off_n = HO.run_hybrid_offline(
                ext.norm_text,
                HO.ReplayExtractor({ext.norm_text: ext.canonical_payload}),
                policy=pol,
            )
            rd_n = off_n.response.get("route_d") or {}
            if str(rd_n.get("status") or "") != "SERVED":
                e2e_neg_refused += 1
            else:
                e2e_neg_wrong_served += 1

    return {
        "pos_total": len(pos_items),
        "raw_sg_ok": sg_ok_cnt,
        "kernel_served_ok": kernel_ok_cnt,
        "hallucinated_pos_facts": hal_cnt,
        "neg_total": len(neg_items),
        "extractor_neg_refused": ext_neg_refused,
        "e2e_neg_refused": e2e_neg_refused,
        "e2e_neg_wrong_served": e2e_neg_wrong_served,
        **_stats_ms(inf_lats),
    }


def _counterbalanced_ip3_41_p3(arm_names: list[str], cfgs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """3-rep cyclic Latin-square counterbalanced warm evaluation on IP-3 41."""
    n_arms = len(arm_names)
    per_arm_runs: dict[str, list[dict[str, Any]]] = {a: [] for a in arm_names}

    for rep in range(3):
        order = arm_names[rep % n_arms :] + arm_names[: rep % n_arms]
        print(f"[Counterbalanced IP-3 41] rep={rep+1}/3 order={order}", flush=True)
        for arm in order:
            cfg = cfgs[arm]
            try:
                LSR.ensure_local_slm_provisioned(model_key=cfg["model_key"], allow_download=False)
            except Exception as exc:
                per_arm_runs[arm].append({"error": str(exc)})
                continue
            _apply_arm_env(cfg)
            rt = LSR.LocalSlmRuntime()
            rt.warmup(model_key=cfg["model_key"], ctx_size=cfg["ctx_size"], allow_download=False, run_dummy_inference=True)

            res = evaluate_ip3_41_isolation(
                model_key=cfg["model_key"],
                runtime=rt,
                use_cache=False,
                allow_parser_reconcile=False,
                wire_format=cfg["wire_format"],
            )
            rt.shutdown()
            LSR.shutdown_global_local_slm_runtimes()
            summary = {k: v for k, v in res.items() if k not in ("cases", "cube_gap_proof")}
            per_arm_runs[arm].append(summary)

    agg: dict[str, Any] = {}
    for arm, runs in per_arm_runs.items():
        valid = [r for r in runs if "strict_relation_f1" in r]
        if not valid:
            agg[arm] = {"error": runs}
            continue
        p50s = [float(r["latency_p50_ms"]) for r in valid]
        p95s = [float(r["latency_p95_ms"]) for r in valid]
        s0 = valid[0]
        agg[arm] = {
            **s0,
            "reps": len(valid),
            "p50_ms_mean": round(statistics.mean(p50s), 2),
            "p50_ms_stdev": round(statistics.stdev(p50s) if len(p50s) >= 2 else 0.0, 2),
            "p95_ms_mean": round(statistics.mean(p95s), 2),
            "p95_ms_stdev": round(statistics.stdev(p95s) if len(p95s) >= 2 else 0.0, 2),
            "all_reps": valid,
        }
    return agg


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arms", default="P2-C,P2-T,P3-K,P3-R,P3-L")
    parser.add_argument("--skip-locked-holdouts", action="store_true")
    parser.add_argument("--skip-counterbalanced-ip3", action="store_true")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    fresh_sha_before = _sha256_file(FRESH_HOLDOUT_PATH)
    ph3_sha_before = _sha256_file(PH3_HOLDOUT_PATH)
    if fresh_sha_before != EXPECTED_FRESH_SHA256:
        raise AssertionError(f"Fresh holdout mutated before eval: {fresh_sha_before}")
    if ph3_sha_before != EXPECTED_PH3_SHA256:
        raise AssertionError(f"Phase 3 holdout mutated before eval: {ph3_sha_before}")

    suites = _load_suites()
    include_locked = not args.skip_locked_holdouts
    if include_locked:
        suites["Fresh-Holdout-72"] = _load_fresh_holdout_verified()
        suites["Phase3-Capability-Holdout-88"] = _load_phase3_holdout_verified()

    requested_arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    cfgs = _arm_configs()
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    routed_matrix: dict[str, Any] = {}
    m1gi_iso_matrix: dict[str, Any] = {}
    telemetry_end: dict[str, Any] = {}

    full_suite_arms = {"P2-C", "P2-T", "P3-R", "P3-L"}
    core_diff_suites = (
        "D-144",
        "lfa_nf_12",
        "Prospective-28",
        "SLM_V9_UNSEEN_40_STRATIFIED",
        "Model1-Gen-Invariance-64",
        "Stress_11_Clauses",
        "Fresh-Holdout-72",
        "Phase3-Capability-Holdout-88",
    )

    for arm in requested_arms:
        if arm not in cfgs:
            raise ValueError(f"Unknown arm: {arm}")
        cfg = cfgs[arm]
        try:
            LSR.ensure_local_slm_provisioned(model_key=cfg["model_key"], allow_download=False)
        except Exception as exc:
            routed_matrix[arm] = {"status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": str(exc)}
            continue

        _apply_arm_env(cfg)
        rt = LSR.LocalSlmRuntime()
        rt.warmup(model_key=cfg["model_key"], ctx_size=cfg["ctx_size"], allow_download=False, run_dummy_inference=True)
        arm_suites: dict[str, Any] = {}
        suite_names = list(suites.keys()) if arm in full_suite_arms else [s for s in core_diff_suites if s in suites]
        for sname in suite_names:
            print(f"[{arm}] evaluating {sname} (n={len(suites[sname])})...", flush=True)
            store_details = sname in (
                "Model1-Gen-Invariance-64",
                "Fresh-Holdout-72",
                "Phase3-Capability-Holdout-88",
                "Stress_11_Clauses",
            )
            arm_suites[sname] = _eval_routed_suite_p3(sname, suites[sname], cfg, pol, rt, store_case_details=store_details)
        routed_matrix[arm] = arm_suites

        print(f"[{arm}] evaluating M1GI-64 isolated...", flush=True)
        m1gi_iso_matrix[arm] = _eval_m1gi_isolated_p3(suites["Model1-Gen-Invariance-64"], cfg, rt)
        telemetry_end[arm] = _sanitize_telemetry_paths(rt.status())
        rt.shutdown()
        LSR.shutdown_global_local_slm_runtimes()

    cb_arms = [a for a in ("P2-C", "P2-T", "P3-R", "P3-L") if a in routed_matrix and isinstance(routed_matrix[a], dict) and "D-144" in routed_matrix[a]]
    ip3_41_cb = {} if args.skip_counterbalanced_ip3 else _counterbalanced_ip3_41_p3(cb_arms, cfgs)

    # Verify Hard Gates vs P2-C baseline
    p2c = routed_matrix.get("P2-C") or {}
    p2c_fresh_ws = int((p2c.get("Fresh-Holdout-72") or {}).get("wrong_served", 0))
    p2c_iso_hal = int((m1gi_iso_matrix.get("P2-C") or {}).get("hallucinated_pos_facts", 0) or 0)
    p2c_ip3_hal = int((ip3_41_cb.get("P2-C") or {}).get("hallucinated_atom_total", 0) or 0)

    mandatory_zero_reg = (
        "D-144",
        "lfa_nf_12",
        "Prospective-28",
        "SLM_V9_UNSEEN_40_STRATIFIED",
        "SLM_V9_UNSEEN_110_REMAINDER",
        "LFCA-120",
        "LFCA-80",
        "IP-3_188",
        "Model1-Gen-Invariance-64",
    )

    def _gate_summary(arm: str) -> dict[str, Any]:
        ms = routed_matrix.get(arm) or {}
        mandatory_ws = sum(int(ms[s].get("wrong_served", 0)) for s in mandatory_zero_reg if s in ms) + int((ms.get("Stress_11_Clauses") or {}).get("wrong_served", 0))
        fresh_ws = int((ms.get("Fresh-Holdout-72") or {}).get("wrong_served", 0))
        ph3_ws = int((ms.get("Phase3-Capability-Holdout-88") or {}).get("wrong_served", 0))
        net_ws = mandatory_ws + max(0, fresh_ws - p2c_fresh_ws) + ph3_ws
        ip3_hal = int((ip3_41_cb.get(arm) or {}).get("hallucinated_atom_total", p2c_ip3_hal) or 0)
        iso_hal = int((m1gi_iso_matrix.get(arm) or {}).get("hallucinated_pos_facts", 0) or 0)
        e2e_neg_ws = int((m1gi_iso_matrix.get(arm) or {}).get("e2e_neg_wrong_served", 0) or 0)
        m1gi_rate = round(ms["Model1-Gen-Invariance-64"]["overall_correct"] / max(1, ms["Model1-Gen-Invariance-64"]["total"]), 4)
        return {
            "wrong_served": net_ws,
            "mandatory_wrong_served": mandatory_ws,
            "fresh_holdout_wrong_served": fresh_ws,
            "phase3_holdout_wrong_served": ph3_ws,
            "hallucinated_atom_total": ip3_hal,
            "m1gi_iso_hallucinated_pos_facts": iso_hal,
            "m1gi_iso_e2e_neg_wrong_served": e2e_neg_ws,
            "m1gi_routed_pass_rate": m1gi_rate,
            "D-144": {"overall_correct": ms["D-144"]["overall_correct"]},
            "lfa_nf_12": {"overall_correct": ms["lfa_nf_12"]["overall_correct"]},
            "Prospective-28": {"overall_correct": ms["Prospective-28"]["overall_correct"]},
            "SLM_V9_UNSEEN_40_STRATIFIED": {"overall_correct": ms["SLM_V9_UNSEEN_40_STRATIFIED"]["overall_correct"]},
        }

    p2c_g = _gate_summary("P2-C")
    gate_verdicts: dict[str, Any] = {}
    for cand in ("P2-T", "P3-K", "P3-R", "P3-L"):
        ms = routed_matrix.get(cand)
        if not isinstance(ms, dict) or "D-144" not in ms:
            continue
        cg = _gate_summary(cand)
        passed, reasons = VCL.verify_model1_phase2_promotion_gate(baseline_metrics=p2c_g, candidate_metrics=cg)
        if cg["m1gi_iso_hallucinated_pos_facts"] > p2c_iso_hal:
            passed = False
            reasons.append(f"regression:m1gi_iso_hall:{cg['m1gi_iso_hallucinated_pos_facts']}>{p2c_iso_hal}")
        if cg["m1gi_iso_e2e_neg_wrong_served"] > 0:
            passed = False
            reasons.append(f"safety:m1gi_iso_e2e_neg_wrong_served:{cg['m1gi_iso_e2e_neg_wrong_served']}>0")
        if cg["phase3_holdout_wrong_served"] > 0:
            passed = False
            reasons.append(f"safety:phase3_holdout_wrong_served:{cg['phase3_holdout_wrong_served']}>0")
        for sname in mandatory_zero_reg + ("Fresh-Holdout-72",):
            if sname in ms and sname in p2c:
                if int(ms[sname]["overall_correct"]) < int(p2c[sname]["overall_correct"]):
                    passed = False
                    reasons.append(f"regression:{sname}:{ms[sname]['overall_correct']}<{p2c[sname]['overall_correct']}")
        if "Stress_11_Clauses" in ms and "Stress_11_Clauses" in p2c:
            if int(ms["Stress_11_Clauses"]["positive_served_correct"]) < int(p2c["Stress_11_Clauses"]["positive_served_correct"]):
                passed = False
                reasons.append("regression:Stress_11_Clauses")
        gate_verdicts[cand] = {"passed": passed, "reasons": reasons, "gate_summary": cg}

    def _selection_score(arm: str) -> tuple[int, int, int, int, float, float]:
        ms = routed_matrix[arm]
        ph3_ok = int((ms.get("Phase3-Capability-Holdout-88") or {}).get("overall_correct", 0))
        fh_ok = int((ms.get("Fresh-Holdout-72") or {}).get("overall_correct", 0))
        m1gi_ok = int((ms.get("Model1-Gen-Invariance-64") or {}).get("overall_correct", 0))
        st_ok = int((ms.get("Stress_11_Clauses") or {}).get("positive_served_correct", 0))
        ip_f1 = float((ip3_41_cb.get(arm) or {}).get("strict_relation_f1", 0.0))
        neg_p50 = -float((ip3_41_cb.get(arm) or {}).get("p50_ms_mean", 99999.0))
        return (ph3_ok, fh_ok, m1gi_ok, st_ok, ip_f1, neg_p50)

    finalists = [a for a in ("P3-R", "P3-L") if (gate_verdicts.get(a) or {}).get("passed")]
    if finalists:
        selected_arm = max(finalists, key=_selection_score)
    elif (gate_verdicts.get("P3-K") or {}).get("passed"):
        selected_arm = "P3-K"
    else:
        selected_arm = "NONE_PASSED_HARD_GATES"

    if selected_arm in routed_matrix:
        routed_matrix["P3-C"] = {**routed_matrix[selected_arm], "selected_arm_alias_of": selected_arm}
        m1gi_iso_matrix["P3-C"] = {**m1gi_iso_matrix[selected_arm], "selected_arm_alias_of": selected_arm}
        if selected_arm in ip3_41_cb:
            ip3_41_cb["P3-C"] = {**ip3_41_cb[selected_arm], "selected_arm_alias_of": selected_arm}

    fresh_sha_after = _sha256_file(FRESH_HOLDOUT_PATH)
    ph3_sha_after = _sha256_file(PH3_HOLDOUT_PATH)
    if fresh_sha_after != EXPECTED_FRESH_SHA256:
        raise AssertionError(f"Fresh holdout mutated during eval: {fresh_sha_after}")
    if ph3_sha_after != EXPECTED_PH3_SHA256:
        raise AssertionError(f"Phase 3 holdout mutated during eval: {ph3_sha_after}")

    exp_doc = {
        "schema_version": "axo-model1-phase3-experiment-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_holdouts_evaluated_single_shot": include_locked,
        "fresh_holdout_lock_sha256": EXPECTED_FRESH_SHA256,
        "phase3_holdout_lock_sha256": EXPECTED_PH3_SHA256,
        "arms_evaluated": requested_arms,
        "selected_phase3_arm": "P3-C",
        "selected_arm_alias_of": selected_arm,
        "promotion_gate_verdicts": gate_verdicts,
        "routed_evaluation_matrix": routed_matrix,
        "m1gi_isolated_matrix": m1gi_iso_matrix,
        "counterbalanced_ip3_41": ip3_41_cb,
        "runtime_telemetry_end_of_arm": telemetry_end,
    }
    RESULTS_PATH.write_text(json.dumps(exp_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    comp_doc = {
        "schema_version": "axo-model1-phase3-comparison/1",
        "generated_at_utc": exp_doc["generated_at_utc"],
        "selected_phase3_arm": "P3-C",
        "selected_arm_alias_of": selected_arm,
        "promotion_gate_verdicts": gate_verdicts,
        "p2_c_baseline": {
            "routed": routed_matrix.get("P2-C"),
            "m1gi_iso": m1gi_iso_matrix.get("P2-C"),
            "ip3_41": ip3_41_cb.get("P2-C"),
        },
        "p2_t_reference": {
            "routed": routed_matrix.get("P2-T"),
            "m1gi_iso": m1gi_iso_matrix.get("P2-T"),
            "ip3_41": ip3_41_cb.get("P2-T"),
        },
        "p3_r_vs_p3_l": {
            a: {
                "gate": gate_verdicts.get(a),
                "ip3_41": ip3_41_cb.get(a),
                "m1gi_iso": m1gi_iso_matrix.get(a),
                "m1gi": (routed_matrix.get(a) or {}).get("Model1-Gen-Invariance-64"),
                "fresh_72": (routed_matrix.get(a) or {}).get("Fresh-Holdout-72"),
                "phase3_holdout_88": (routed_matrix.get(a) or {}).get("Phase3-Capability-Holdout-88"),
            }
            for a in ("P3-R", "P3-L")
        },
        "selected_metrics": {
            "routed": routed_matrix.get(selected_arm),
            "m1gi_iso": m1gi_iso_matrix.get(selected_arm),
            "ip3_41": ip3_41_cb.get(selected_arm),
        },
    }
    COMPARISON_PATH.write_text(json.dumps(comp_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] selected_arm_alias_of={selected_arm} ph3_sha={ph3_sha_after} fresh_sha={fresh_sha_after}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
