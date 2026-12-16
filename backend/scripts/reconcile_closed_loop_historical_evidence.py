# -*- coding: utf-8 -*-
"""Cycle 0 (Phase A, B1-B7, I1-I2): Baseline Receipt & Historical Evidence Reconciliation.

Emits without mutating any historical artifact:
1. RUN_DIR/BASELINE_AND_OWNERSHIP_RECEIPT.json
2. RUN_DIR/receipts/preregistration_identity_correction_receipt.json
3. RUN_DIR/HISTORICAL_EVIDENCE_RECONCILIATION.json
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_ROOT = Path(r"D:\Documents\projects\algo-sim")
SS1_ROOT = Path(r"D:\Documents\projects\algo-sim\.superpowers\worktrees\model1-development-optimization")
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import build_multistep_hard_dataset as DS  # noqa: E402
import construction_policy_pipeline as PIPE  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import run_model2_v6_campaign as V6  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402
from app.ai.local_slm_runtime import resolve_local_slm_cache_dir  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import OPERATOR_SPECS, SUPPORTED_GOAL_KINDS  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.geometry_functions import registry as REG  # noqa: E402

PRIOR_RUN_DIR = REPO_ROOT / "docs/evaluation/geometry/runs/learnable-multi-step-construction-intelligence"
RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-closed-loop")
MS_SPLITS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json")
MS_DEV_DATASET_PATH = Path(r"D:\tmp\axo-session2-ms-intel\datasets\ms_dev_counterfactual.json")
V6_TMP_HIST = Path(r"D:\tmp\axo-session2-model2-experience-learning")

V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
AXOV9_PATH = resolve_local_slm_cache_dir() / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf"


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _git_out(cwd: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False)
    return (p.stdout or "").strip()


def _build_baseline_receipt() -> dict[str, Any]:
    host = EV._host_environment_snapshot()
    ss2_head = _git_out(REPO_ROOT, "rev-parse", "HEAD")
    ss2_branch = _git_out(REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD")
    ss2_dirty = _git_out(REPO_ROOT, "status", "--short").splitlines()
    main_head = _git_out(MAIN_ROOT, "rev-parse", "HEAD")
    main_dirty = _git_out(MAIN_ROOT, "status", "--short").splitlines()
    ss1_head = _git_out(SS1_ROOT, "rev-parse", "HEAD") if SS1_ROOT.exists() else None
    ss1_dirty = _git_out(SS1_ROOT, "status", "--short").splitlines() if SS1_ROOT.exists() else []
    wt_list = _git_out(REPO_ROOT, "worktree", "list").splitlines()

    ancestry_targets = {
        "previous_handoff": "06bc48a7c79767918788e34971f69ed08cd2805c",
        "previous_code": "c20bd9d4c3adfad2c5286505e80c8f0733ef9aec",
        "prior_lcp_handoff": "b5b0829dba46b96840d18732992933ca501533df",
        "integrated_c166_main": "2864d1fb58693e8dac55649ab5af25cd405be6ff",
        "frozen_c166": "309657d2582f461ac9bc338ef44738702dd2bb8f",
    }
    ancestry_ok = {
        k: (subprocess.run(["git", "-C", str(REPO_ROOT), "merge-base", "--is-ancestor", v, ss2_head], check=False).returncode == 0)
        for k, v in ancestry_targets.items()
    }

    import re  # noqa: PLC0415

    m_cv = re.search(r'^CACHE_VERSION\s*=\s*["\']([^"\']+)["\']', (BACKEND_DIR / "app/main.py").read_text(encoding="utf-8"), re.M)
    CACHE_VERSION = m_cv.group(1) if m_cv else "UNKNOWN"

    v5_art = json.loads(V5_PATH.read_text(encoding="utf-8"))
    v6_art = json.loads(V6_PATH.read_text(encoding="utf-8"))
    ms_art = json.loads(MS_PATH.read_text(encoding="utf-8"))

    implemented_goals = sorted(g for g in SUPPORTED_GOAL_KINDS if g != "unsupported_goal")
    reg_entries = sorted(getattr(REG, "REGISTRY", {}))
    reg_version = getattr(REG, "REGISTRY_VERSION", "geometry-functions/33")

    receipt = {
        "schema_version": "baseline-and-ownership-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_state": {
            "ss2_worktree": str(REPO_ROOT),
            "ss2_branch": ss2_branch,
            "ss2_head": ss2_head,
            "ss2_dirty_count_pre_campaign": len(ss2_dirty),
            "ss2_dirty_entries_pre_campaign": ss2_dirty,
            "ancestry_verified": ancestry_ok,
            "main_worktree": str(MAIN_ROOT),
            "main_head": main_head,
            "main_dirty_count": len(main_dirty),
            "ss1_worktree": str(SS1_ROOT),
            "ss1_head": ss1_head,
            "ss1_dirty_count": len(ss1_dirty),
            "active_worktrees": wt_list,
        },
        "artifacts": {
            "V5": {
                "path": str(V5_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
                "bytes": V5_PATH.stat().st_size,
                "sha256": _sha256_file(V5_PATH),
                "model_id": f"{v5_art['model_id']}@{v5_art['model_version']}",
                "feature_schema": v5_art["feature_schema"],
                "feature_dim": len(v5_art["feature_names"]),
                "operator_contract": v5_art["operator_contract"],
                "hidden": v5_art["architecture"]["hidden"],
                "status": "SHIPPED_DEFAULT_PRESERVED_UNMODIFIED",
            },
            "V6": {
                "path": str(V6_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
                "bytes": V6_PATH.stat().st_size,
                "sha256": _sha256_file(V6_PATH),
                "model_id": f"{v6_art['model_id']}@{v6_art['model_version']}",
                "feature_schema": v6_art["feature_schema"],
                "feature_dim": len(v6_art["feature_names"]),
                "operator_contract": v6_art["operator_contract"],
                "hidden": v6_art["architecture"]["hidden"],
                "status": "OPT_IN_CANDIDATE_PRESERVED_UNMODIFIED",
            },
            "MS_V1": {
                "path": str(MS_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
                "bytes": MS_PATH.stat().st_size,
                "sha256": _sha256_file(MS_PATH),
                "model_id": f"{ms_art['model_id']}@{ms_art['model_version']}",
                "feature_schema": ms_art["feature_schema"],
                "feature_dim": len(ms_art["feature_names"]),
                "operator_contract": ms_art["operator_contract"],
                "hidden": ms_art["architecture"]["hidden"],
                "status": "SELECTIVE_ADOPTION_CANDIDATE_PRESERVED_UNMODIFIED",
            },
            "AxoV9": {
                "path": str(AXOV9_PATH),
                "exists": AXOV9_PATH.is_file(),
                "bytes": AXOV9_PATH.stat().st_size if AXOV9_PATH.is_file() else None,
                "sha256": _sha256_file(AXOV9_PATH) if AXOV9_PATH.is_file() else None,
                "status": "MODEL1_OUT_OF_SS2_OWNERSHIP_PRESERVED",
            },
        },
        "source_verified_inventory": {
            "construction_operators_count": len(OPERATOR_SPECS),
            "goal_enum_total_count": len(SUPPORTED_GOAL_KINDS),
            "implemented_goal_kinds_count": len(implemented_goals),
            "unsupported_guard_entries": [g for g in sorted(SUPPORTED_GOAL_KINDS) if g == "unsupported_goal"],
            "v1_operator_contract_hash": P.operator_contract_hash(),
            "v2_operator_contract_hash": P.operator_contract_hash_v2(),
            "registry_version": reg_version,
            "registry_entries_count": len(reg_entries),
            "cache_version": CACHE_VERSION,
            "allow_live_ai": os.environ.get("ALLOW_LIVE_AI"),
        },
        "ownership_boundaries": {
            "ss2_owned": [
                "backend/app/simulation/construction/**",
                "backend/scripts/**",
                "backend/tests/geometry/**",
                "docs/evaluation/geometry/runs/closed-loop-construction-policy-intelligence/**",
            ],
            "forbidden_untouched": [
                "MAIN d:/Documents/projects/algo-sim",
                "SS1 .superpowers/worktrees/model1-development-optimization",
                "backend/app/ai/**",
                "backend/app/simulation/geometry_functions/registry.py",
                "frontend/**",
                "cache_identity.lock.json",
                "EVALUATION_CANDIDATE.json",
                "prior runs & archives",
            ],
        },
        "host_environment": host,
    }
    return receipt


def _build_preregistration_correction_receipt() -> dict[str, Any]:
    """Phase B4: Append-only correction receipt without modifying prior manifest."""
    orig_manifest_p = PRIOR_RUN_DIR / "manifests/preregistered_acceptance_gates.json"
    orig_raw = orig_manifest_p.read_bytes()
    orig_json = json.loads(orig_raw.decode("utf-8"))
    recorded_sha = orig_json["selected_candidate_checkpoint"]["sha256"]
    actual_sha = _sha256_file(MS_PATH)
    perf_json = json.loads((PRIOR_RUN_DIR / "MATCHED_POLICY_PERFORMANCE.json").read_text(encoding="utf-8"))
    learn_json = json.loads((PRIOR_RUN_DIR / "VERIFIED_LEARNING_AND_CORRECTION_RESULTS.json").read_text(encoding="utf-8"))

    # Inspect git commits & file mtimes
    ms_git_log = _git_out(REPO_ROOT, "log", "--format=%H|%aI|%cI|%s", "-n", "3", "--", str(MS_PATH.relative_to(REPO_ROOT)))
    gate_git_log = _git_out(REPO_ROOT, "log", "--format=%H|%aI|%cI|%s", "-n", "3", "--", str(orig_manifest_p.relative_to(REPO_ROOT)))

    return {
        "schema_version": "preregistration-identity-correction-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "append_only": True,
        "historical_manifest_modified": False,
        "original_manifest_path": str(orig_manifest_p.relative_to(REPO_ROOT)).replace("\\", "/"),
        "original_manifest_sha256": hashlib.sha256(orig_raw).hexdigest(),
        "recorded_locked_at_utc": orig_json.get("locked_at_utc"),
        "recorded_incorrect_checkpoint_sha256": recorded_sha,
        "recorded_incorrect_len_chars": len(recorded_sha),
        "actual_artifact_path": str(MS_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
        "actual_artifact_sha256": actual_sha,
        "actual_artifact_len_chars": len(actual_sha),
        "shared_prefix_16": recorded_sha[:16] == actual_sha[:16],
        "artifact_filesystem_mtime_utc": datetime.fromtimestamp(MS_PATH.stat().st_mtime, tz=timezone.utc).isoformat(),
        "manifest_filesystem_mtime_utc": datetime.fromtimestamp(orig_manifest_p.stat().st_mtime, tz=timezone.utc).isoformat(),
        "training_report_generated_at_utc": learn_json.get("generated_at_utc"),
        "eval_before_utc": perf_json["host_environment"]["before"].get("timestamp_utc"),
        "eval_after_utc": perf_json["host_environment"]["after"].get("timestamp_utc"),
        "git_history": {
            "artifact_commits": ms_git_log.splitlines(),
            "preregistration_manifest_commits": gate_git_log.splitlines(),
        },
        "evaluation_loader_audit": {
            "script": "backend/scripts/run_model2_multistep_eval.py:593",
            "uses_load_policy_artifact_without_expected_sha256": True,
            "verified_against_preregistered_manifest_hash_before_eval": False,
        },
        "correction_reason": (
            "The historical preregistered_acceptance_gates.json recorded a manually truncated/mis-transcribed "
            "62-character hex string ('e0c2a816fc2bcbbb89fc0c13e2c4419d2051822aae3f037d8265ef1324bc2f') instead "
            "of the true 64-character SHA-256 ('e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294'). "
            "Additionally, both files were committed only after evaluation in commits c20bd9d4c3 and 06bc48a7c7, "
            "and run_model2_multistep_eval.py did not assert expected_sha256 against the preregistered manifest."
        ),
        "preregistration_identity_status": "PREREGISTERED_CHECKPOINT_IDENTITY_NOT_FULLY_VERIFIED",
    }


def _reproduce_b2_b3_checkpoints(splits: dict[str, Any], ds: dict[str, Any]) -> dict[str, Any]:
    """Phase B2/B3: Reproduce L3, L4, L5 checkpoints from historical ms_dev counterfactual data & compare."""
    ms_dev_probs = splits["ms_dev"]
    forbidden_ids = {p["problem_id"] for p in splits["ms_final_eval"]} | {p["problem_id"] for p in splits["ms_structural_holdout"]}
    ms_groups, max_v2_diff = TR._extract_ms_dev_v3(splits, ds)
    v3_cmp_cols, v3_sel = TR._select_compact_v3_cols(ms_groups)
    folds = TR._make_family_folds(ms_groups, k=5)
    raw_vecs_all = [c["features_v3"] for g in ms_groups for c in g["candidates"]]

    vc57_v3 = TR._replay_vc57_v3(V6_TMP_HIST)
    l3_fold_pols = []
    for f_id in range(5):
        tr_g = [g for g, gf in zip(ms_groups, folds) if gf != f_id]
        tr_v = [c["features_v3"] for g in tr_g for c in g["candidates"]]
        tr_p, _ = TR._make_pair_examples(tr_g, mode="counterfactual", seed=20261212 + f_id)
        l3_fold_pols.append(TR._train_linear_policy(tr_v, v3_cmp_cols, tr_p, lr=0.04, epochs=36, l2=1e-3, seed=20261212 + f_id))

    sp_data = json.loads((V6_TMP_HIST / "dataset/structured_problems.json").read_text(encoding="utf-8"))
    dev_v6_probs = [p for p in sp_data["problems"] if p.get("family") in DS.DEV_FAMILIES and p["problem_id"] not in forbidden_ids][:84]
    ms_err_recs, dev_v6_err_recs = TR._mine_policy_error_corrections(ms_groups, folds, l3_fold_pols, v3_cmp_cols, dev_v6_probs, ms_dev_probs)
    dev_v6_err_pairs = [pr for r in dev_v6_err_recs for pr in r["pairs"]]
    vc_dev_only = [g for g in vc57_v3 if g.get("structural_family") in DS.DEV_FAMILIES]
    vc_dev_pairs = []
    for g in vc_dev_only:
        cs = g["candidates"]
        prefs = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        others = [i for i, c in enumerate(cs) if c["label"] != "PREFERRED_VERIFIED"]
        for pi in prefs:
            for oi in others:
                vc_dev_pairs.append((cs[pi]["features_v3"], cs[oi]["features_v3"], 1.25))

    all_corr = [pr for r in ms_err_recs for pr in r["pairs"]] + dev_v6_err_pairs + vc_dev_pairs
    base_full, _ = TR._make_pair_examples(ms_groups, mode="counterfactual", seed=20261212)

    # Reproduce L3, L4, L5
    pol_l3 = TR._train_linear_policy(
        raw_vecs_all, v3_cmp_cols, base_full, lr=0.04, epochs=36, l2=1e-3, seed=20261212,
        model_id="axo-construction-policy-ms-repro-l3", model_version="repro-l3",
    )
    rng_dm = random.Random(20261212)
    l4_pairs, _ = TR._make_pair_examples(
        ms_groups, mode="counterfactual", seed=20261212,
        extra_pairs=([rng_dm.choice(base_full) for _ in range(len(all_corr))] if base_full and all_corr else []),
    )
    pol_l4 = TR._train_linear_policy(
        raw_vecs_all, v3_cmp_cols, l4_pairs, lr=0.04, epochs=36, l2=1e-3, seed=20261212,
        model_id="axo-construction-policy-ms-repro-l4", model_version="repro-l4",
    )
    l5_pairs, _ = TR._make_pair_examples(ms_groups, mode="counterfactual", seed=20261212, extra_pairs=all_corr)
    pol_l5 = TR._train_linear_policy(
        raw_vecs_all, v3_cmp_cols, l5_pairs, lr=0.04, epochs=36, l2=1e-3, seed=20261212,
        model_id="axo-construction-policy-ms", model_version="1-candidate",
    )
    saved_ms = P.load_policy_artifact(MS_PATH)
    saved_matches_repro_l5 = (saved_ms.artifact["weights_sha256"] == pol_l5.artifact["weights_sha256"])

    # Save reproduced L3 & L4 weights to TMP_ROOT for Phase C/E diagnostics
    repro_dir = TMP_ROOT / "repro_checkpoints"
    repro_dir.mkdir(parents=True, exist_ok=True)
    for name, pol in (("repro_l3.json", pol_l3), ("repro_l4.json", pol_l4), ("repro_l5.json", pol_l5)):
        (repro_dir / name).write_text(json.dumps(pol.artifact, indent=2), encoding="utf-8")

    # Compare M0, V5, L3, L4, L5 on frozen planner + ms_dev at max_plans=1 and max_plans=3
    v5_pol = P.load_policy_artifact(V5_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    ms_dev_hydrated = EV._hydrate_ms(ms_dev_probs)
    eval_arms = [
        ("M0_Baseline", None, {}),
        ("Adaptive_V5", v5_pol, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": False, "skip_single_candidate": False}),
        ("Repro_L3_Adaptive", pol_l3, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
        ("Repro_L4_Adaptive", pol_l4, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
        ("Saved_MS_V1_L5_Adaptive", saved_ms, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
    ]
    ms_dev_comparison: dict[str, Any] = {}
    for mp in (1, 3):
        mp_block = {}
        for aname, pol, gkw in eval_arms:
            solved = exp_sum = cand_sum = calls_sum = skips_sum = plans_total = 0
            for it in ms_dev_hydrated:
                guide = P.PolicyGuide(policy=pol, **gkw) if pol is not None else None
                b = SearchBudget(max_plans=mp, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
                r = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b) if guide else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
                solved += int(r.status == "GOAL_VERIFIED" and r.best_plan is not None)
                exp_sum += int(r.telemetry.get("expanded_states") or 0)
                cand_sum += int(r.telemetry.get("candidate_operators_evaluated") or 0)
                plans_total += len(r.plans)
                if guide is not None:
                    calls_sum += guide.calls
                    skips_sum += guide.skipped_calls
            mp_block[aname] = {
                "n": len(ms_dev_hydrated),
                "solved": solved,
                "exp_sum": exp_sum,
                "cand_eval_sum": cand_sum,
                "plans_total": plans_total,
                "policy_calls": calls_sum,
                "policy_skips": skips_sum,
            }
        ms_dev_comparison[f"max_plans_{mp}"] = mp_block

    return {
        "ms_dev_v2_parity_max_diff": max_v2_diff,
        "compact_dim": len(v3_cmp_cols),
        "saved_ms_v1_weights_sha256": saved_ms.artifact["weights_sha256"],
        "reproduced_l5_weights_sha256": pol_l5.artifact["weights_sha256"],
        "saved_ms_v1_exact_reproduction_of_l5": saved_matches_repro_l5,
        "reproduced_l3_weights_sha256": pol_l3.artifact["weights_sha256"],
        "reproduced_l4_weights_sha256": pol_l4.artifact["weights_sha256"],
        "selection_audit": {
            "exact_source_line": "backend/scripts/train_and_ablate_multistep_policy.py:1081-1084",
            "candidate_pool_coded": ["L5_Counterfactual_Plus_VerifiedCorrection", "L6_Counterfactual_Correction_Plus_DevReplay"],
            "excluded_from_selection_pool": ["L3_Counterfactual_Pairwise_Base (31/32 = 96.88%, ms_dev max_plans=3 exp=3898)", "L4_Counterfactual_DataMatched_Control (30/32 = 93.75%, ms_dev max_plans=3 exp=3897)"],
            "why_l5_beat_l6": "L5 tied L4 on Hard Top-1 (30/32) and had 1 fewer ms_dev expansion at max_plans=3 (3897 vs L6 3898 and L3 3898).",
            "clarification": "31/32 (96.875%) belonged to L3_Counterfactual_Pairwise_Base (representation/offline CV peak), NOT saved checkpoint MS-V1 (L5, 30/32 = 93.75%).",
        },
        "ms_dev_frozen_planner_comparison": ms_dev_comparison,
        "reproduced_artifacts_tmp_dir": str(repro_dir),
    }


def _audit_b5_exposed_sigs(splits: dict[str, Any]) -> dict[str, Any]:
    """Phase B5: Identify the 3 geometry signatures overlapping V6-exposed data & re-score clean subset."""
    old_dev, old_eval, _ = V6.build_disjoint_v6_splits(seed=20261202, per_family=8)
    exposed_by_sig: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for x in old_dev + old_eval:
        exposed_by_sig[x["geom_sig"]].append(x)

    # Also check historical datasets used to train V5 / V6
    v5_hist_sp = json.loads((V6_TMP_HIST / "dataset/structured_problems.json").read_text(encoding="utf-8"))["problems"]
    v5_pids = {p["problem_id"] for p in v5_hist_sp}
    ms_eval = splits["ms_final_eval"]
    overlaps = []
    exposed_eval_ids: set[str] = set()
    for p in ms_eval:
        gsig = p["geom_sig"]
        if gsig in exposed_by_sig:
            matches = exposed_by_sig[gsig]
            ev_goals = [g["goal_kind"] for g in p.get("goal_specs") or ()]
            m_info = []
            same_goal_any = False
            models_using = []
            for m in matches:
                raw_gs = m.get("goal_specs") or ()
                if raw_gs:
                    mg = [g.goal_kind if hasattr(g, "goal_kind") else g["goal_kind"] for g in raw_gs]
                elif m.get("goal_kind"):
                    mg = [m["goal_kind"]]
                else:
                    mg = []
                sg = (ev_goals == mg) or bool(set(ev_goals) & set(mg))
                same_goal_any = same_goal_any or sg
                split_tag = m.get("split", "v6_dev_or_eval")
                in_v6_dev = (m.get("family") in DS.DEV_FAMILIES) or (split_tag == "dev_v6") or str(m.get("problem_id") or m.get("case_id") or "").startswith("V6DEV_")
                m_info.append({
                    "exposed_problem_id": m.get("problem_id") or m.get("case_id"),
                    "exposed_split": split_tag,
                    "exposed_family": m.get("family"),
                    "exposed_goal_kinds": mg,
                    "exposed_structural_fingerprint": m.get("structural_fingerprint"),
                    "in_v6_dev_split": in_v6_dev,
                })
                if in_v6_dev:
                    models_using.append("V6_dev_split_unrankable_single_candidate" if split_tag == "dev_v6" and m.get("family") not in DS.DEV_FAMILIES else "V6_dev_split")
                else:
                    models_using.append("V6_eval_split_only")
            if p["problem_id"] in v5_pids:
                models_using.append("V5")
            exposed_eval_ids.add(p["problem_id"])
            overlaps.append({
                "ms_final_eval_problem_id": p["problem_id"],
                "family": p.get("family"),
                "geom_sig": gsig,
                "structural_fingerprint": p.get("structural_fingerprint"),
                "eval_goal_kinds": ev_goals,
                "goal_overlap_with_exposed": same_goal_any,
                "geometry_only_collision": not same_goal_any,
                "state_action_supervision_overlap": any(m.get("family") in DS.DEV_FAMILIES for m in matches),
                "models_that_touched_exposed_source": sorted(set(models_using)),
                "matched_exposed_items": m_info,
            })

    # Re-run deterministic expansion comparison on full (105), non-overlapping geom_sig (102), and strictly goal-and-sig-independent subset
    ms_eval_h = EV._hydrate_ms(ms_eval)
    v5_pol = P.load_policy_artifact(V5_PATH)
    v6_pol = P.load_policy_artifact(V6_PATH)
    ms_pol = P.load_policy_artifact(MS_PATH)
    arms = [a for a in EV._build_arm_specs(v5_pol, v6_pol, ms_pol) if a["name"] in ("M0_Baseline", "Adaptive_V5", "Adaptive_V6", "Adaptive_MS_V1")]
    planner = DynamicConstructionPlanner(mode="v2")

    per_mp: dict[str, Any] = {}
    for mp in (1, 3):
        rows_by_arm: dict[str, list[dict[str, Any]]] = {a["name"]: [] for a in arms}
        for it in ms_eval_h:
            for arm in arms:
                guide = P.PolicyGuide(policy=arm["policy"], **arm["guide_kwargs"]) if arm["policy"] else None
                b = SearchBudget(max_plans=mp, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
                r = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b) if guide else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
                rows_by_arm[arm["name"]].append({
                    "case_id": it["case_id"],
                    "solved": r.status == "GOAL_VERIFIED" and r.best_plan is not None,
                    "exp": int(r.telemetry.get("expanded_states") or 0),
                    "calls": guide.calls if guide else 0,
                    "skips": guide.skipped_calls if guide else 0,
                })

        def _agg(sub_ids: set[str]) -> dict[str, Any]:
            return {
                an: {
                    "n": len(sub_ids),
                    "solved": sum(1 for row in rlist if row["case_id"] in sub_ids and row["solved"]),
                    "exp_sum": sum(row["exp"] for row in rlist if row["case_id"] in sub_ids),
                    "calls": sum(row["calls"] for row in rlist if row["case_id"] in sub_ids),
                }
                for an, rlist in rows_by_arm.items()
            }

        all_ids = {x["case_id"] for x in ms_eval_h}
        clean_sig_ids = all_ids - exposed_eval_ids
        # Note: strictly independent subset excludes exposed_eval_ids and anything with family in V5/V6 dev (EVAL_FAMILIES are disjoint from DEV_FAMILIES by construction)
        strict_indep_ids = {
            p["problem_id"] for p in ms_eval
            if p["problem_id"] not in exposed_eval_ids and p.get("spec_kind") != "cycle3"
        }
        per_mp[f"max_plans_{mp}"] = {
            "full_105": _agg(all_ids),
            "excluding_3_exposed_geom_sigs_102": _agg(clean_sig_ids),
            "strictly_independent_pipeline_100": _agg(strict_indep_ids),
        }

    return {
        "exposed_count": len(overlaps),
        "why_it_happened": "c3_eval (5 fixed Cycle 3 H1/H2 items) were appended in build_multistep_hard_dataset.py:572-586 after the forbidden-signature check loop.",
        "overlaps": overlaps,
        "subset_comparison": per_mp,
    }


def _audit_b6_censored_pairs(splits: dict[str, Any], ds: dict[str, Any]) -> dict[str, Any]:
    """Phase B6: Individual audit of all 79 censored pairs + 3-way training ablation."""
    pairs_audited = []
    valid_search_effort_bound = 0
    for g in ds["groups"]:
        cs = g["candidates"]
        for pr in g.get("preference_pairs") or ():
            if pr.get("pair_evidence_kind") != "CENSORED_EFFORT_BOUND_DOMINANCE":
                continue
            p_rec = cs[pr["pref_idx"]]
            o_rec = cs[pr["other_idx"]]
            p_sc = p_rec.get("search_cost") or {}
            o_sc = o_rec.get("search_cost") or {}
            p_exp = int(p_sc.get("rem_expansions") or 0)
            o_exp = int(o_sc.get("rem_expansions") or 0)
            p_ops = int(p_sc.get("rem_cand_evals") or 0)
            o_ops = int(o_sc.get("rem_cand_evals") or 0)
            # Search effort lower bound holds iff losing continuation hit budget with strictly more search effort than preferred solved branch
            effort_dom_valid = (
                p_rec["outcome_class"] == "VERIFIED_PREFERRED_ACTION"
                and o_rec["outcome_class"] == "BUDGET_EXHAUSTED_CONTINUATION"
                and p_exp <= 16
                and (o_exp > p_exp or o_ops > p_ops)
            )
            if effort_dom_valid:
                valid_search_effort_bound += 1
            pairs_audited.append({
                "problem_id": g["problem_id"],
                "depth": g["depth"],
                "pref_op": p_rec["operator_id"],
                "pref_rem_exp": p_exp,
                "pref_rem_cand_evals": p_ops,
                "other_op": o_rec["operator_id"],
                "other_rem_exp": o_exp,
                "other_rem_cand_evals": o_ops,
                "math_cost_censored": o_rec.get("math_cost") is None,
                "valid_as_bounded_continuation_search_effort_dominance": effort_dom_valid,
            })

    # 3-way OOF + closed-loop ablation on ms_dev: (1) verified-success only, (2) verified + justified search-effort bounds, (3) historical full
    ms_dev_probs = splits["ms_dev"]
    ms_groups, _ = TR._extract_ms_dev_v3(splits, ds)
    v3_cmp_cols, _ = TR._select_compact_v3_cols(ms_groups)
    folds = TR._make_family_folds(ms_groups, k=5)
    raw_vecs_all = [c["features_v3"] for g in ms_groups for c in g["candidates"]]

    def _build_pairs_filtered(groups: list[dict[str, Any]], mode_k: str) -> list[tuple[list[float], list[float], float]]:
        out: list[tuple[list[float], list[float], float]] = []
        for g in groups:
            cs = g["candidates"]
            for pr in g.get("preference_pairs") or ():
                kind = pr.get("pair_evidence_kind")
                if mode_k == "verified_success_only":
                    if kind != "VERIFIED_COST_DOMINANCE":
                        continue
                elif mode_k == "verified_plus_deadend_only":
                    if kind not in ("VERIFIED_COST_DOMINANCE", "VERIFIED_VS_PROVEN_DEAD_END"):
                        continue
                elif mode_k == "verified_plus_calibrated_effort_bound":
                    if kind == "CENSORED_EFFORT_BOUND_DOMINANCE":
                        # Weight solely by search-effort gap, capped lower (0.4) than exact math-cost dominance
                        wt = 0.4
                        out.append((cs[pr["pref_idx"]]["features_v3"], cs[pr["other_idx"]]["features_v3"], wt))
                        continue
                wt = 1.5 if kind == "VERIFIED_VS_PROVEN_DEAD_END" else (0.75 if kind == "CENSORED_EFFORT_BOUND_DOMINANCE" else min(2.0, 0.75 + 0.35 * max(0.0, float(pr.get("margin_obj") or 1.0))))
                out.append((cs[pr["pref_idx"]]["features_v3"], cs[pr["other_idx"]]["features_v3"], wt))
        return out

    ms_dev_h = EV._hydrate_ms(ms_dev_probs)
    planner = DynamicConstructionPlanner(mode="v2")
    ablation_res = {}
    for arm_name, mode_k in (
        ("1_Verified_Cost_Only", "verified_success_only"),
        ("1b_Verified_Plus_DeadEnd", "verified_plus_deadend_only"),
        ("2_Verified_Plus_Calibrated_Effort_Bounds", "verified_plus_calibrated_effort_bound"),
        ("3_Historical_Full_Supervision", "historical_full"),
    ):
        oof_sc: dict[int, list[float]] = {}
        for f_id in range(5):
            tr_g = [g for g, gf in zip(ms_groups, folds) if gf != f_id]
            va_i = [idx for idx, gf in enumerate(folds) if gf == f_id]
            tr_v = [c["features_v3"] for g in tr_g for c in g["candidates"]]
            tr_p = _build_pairs_filtered(tr_g, mode_k)
            random.Random(20261212 + f_id).shuffle(tr_p)
            pol_f = TR._train_linear_policy(tr_v, v3_cmp_cols, tr_p, lr=0.04, epochs=36, l2=1e-3, seed=20261212 + f_id)
            for idx in va_i:
                oof_sc[idx] = pol_f.score([[float(c["features_v3"][k]) for k in v3_cmp_cols] for c in ms_groups[idx]["candidates"]])
        t1 = h_t1 = h_tot = p_ok = p_tot = 0
        for idx, g in enumerate(ms_groups):
            cs = g["candidates"]
            sc = oof_sc[idx]
            rk = sorted(range(len(cs)), key=lambda i: (-sc[i], i))
            ps = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
            t1 += int(rk[0] in ps)
            if not g.get("m0_first_is_preferred", True):
                h_tot += 1
                h_t1 += int(rk[0] in ps)
            for pr in g.get("preference_pairs") or ():
                if pr.get("pair_evidence_kind") == "VERIFIED_COST_DOMINANCE":
                    p_tot += 1
                    p_ok += int(sc[pr["pref_idx"]] > sc[pr["other_idx"]])

        full_p = _build_pairs_filtered(ms_groups, mode_k)
        random.Random(20261212).shuffle(full_p)
        pol_full = TR._train_linear_policy(raw_vecs_all, v3_cmp_cols, full_p, lr=0.04, epochs=36, l2=1e-3, seed=20261212)
        cl = {}
        for mp in (1, 3):
            solved = exp_sum = 0
            for it in ms_dev_h:
                guide = P.PolicyGuide(policy=pol_full, beta=0.75, first_plan_only=True, stall_expansions=36, fast_linear_scoring=True, skip_single_candidate=True, multistep_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=0.25)
                b = SearchBudget(max_plans=mp, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
                r = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
                solved += int(r.status == "GOAL_VERIFIED" and r.best_plan is not None)
                exp_sum += int(r.telemetry.get("expanded_states") or 0)
            cl[f"mp_{mp}"] = {"solved": solved, "exp_sum": exp_sum}

        ablation_res[arm_name] = {
            "train_pairs": len(full_p),
            "oof_top1": round(t1 / len(ms_groups), 4),
            "oof_hard_top1": round(h_t1 / max(1, h_tot), 4),
            "oof_verified_pair_acc": round(p_ok / max(1, p_tot), 4),
            "closed_loop_ms_dev": cl,
        }

    return {
        "total_censored_pairs": len(pairs_audited),
        "valid_as_bounded_continuation_search_effort_dominance": valid_search_effort_bound,
        "valid_as_global_mathematical_cost_dominance": 0,
        "scope_limitation": (
            "All 79 CENSORED_EFFORT_BOUND_DOMINANCE pairs compare a solved branch (rem_expansions <= 16) against an "
            "M0 continuation branch that exhausted budget (rem_cand_evals=220 or max_depth=7, math_cost=None). They "
            "provide valid relative search-effort dominance under that continuation protocol, NOT mathematical construction-cost dominance."
        ),
        "sample_pairs": pairs_audited[:6],
        "three_way_training_ablation": ablation_res,
    }


def _recompute_b7_and_i1_i2_counters(cohorts: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Phase B7 + I1/I2: Recompute true per-case counters & separate max_plans=1 vs max_plans=3 cleanly."""
    v5_pol = P.load_policy_artifact(V5_PATH)
    v6_pol = P.load_policy_artifact(V6_PATH)
    ms_pol = P.load_policy_artifact(MS_PATH)
    arms = [a for a in EV._build_arm_specs(v5_pol, v6_pol, ms_pol) if a["name"] in ("M0_Baseline", "Adaptive_V5", "Adaptive_V6", "MS_V1_Ungated", "Adaptive_MS_V1")]
    planner = DynamicConstructionPlanner(mode="v2")

    # Run deterministic search across primary cohorts and store strictly per-row counters!
    primary_names = ("ms_final_eval", "ms_structural_holdout", "Prospective_75", "S2_48", "Bridged_D144_DC_and_LFA12")
    results: dict[str, Any] = {}
    for mp in (1, 3):
        per_case_by_cohort: dict[str, dict[str, dict[str, Any]]] = {cn: {} for cn in primary_names}
        for cn in primary_names:
            for an_dict in arms:
                an = an_dict["name"]
                rows = []
                for it in cohorts[cn]:
                    guide = P.PolicyGuide(policy=an_dict["policy"], **an_dict["guide_kwargs"]) if an_dict["policy"] is not None else None
                    b = SearchBudget(max_plans=mp, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
                    t0 = time.perf_counter()
                    r = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b) if guide else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    tele = r.telemetry or {}
                    solved = r.status == "GOAL_VERIFIED" and r.best_plan is not None
                    rows.append({
                        "case_id": it["case_id"],
                        "stratum": it["stratum"],
                        "multi_goal": len(it["goal_specs"]) >= 2,
                        "expected_positive": it["expected_positive"],
                        "solved": solved,
                        "n_plans": len(r.plans),
                        "exp": int(tele.get("expanded_states") or 0),
                        "cand_eval": int(tele.get("candidate_operators_evaluated") or 0),
                        "calls": guide.calls if guide else 0,
                        "skips": guide.skipped_calls if guide else 0,
                        "fused_ms": round(guide.fused_extract_and_score_ms_total, 4) if guide else 0.0,
                        "gate_ms": round(guide.gate_ms_total, 4) if guide else 0.0,
                        "wall_ms": round(dt_ms, 4),
                    })
                per_case_by_cohort[cn][an] = {row["case_id"]: row for row in rows}

        def _summarize_rows(cname: str, row_filter_fn: Any) -> dict[str, Any]:
            out_arms: dict[str, Any] = {}
            for an_dict in arms:
                an = an_dict["name"]
                if isinstance(cname, tuple):
                    sel = [row for src_c in cname for row in per_case_by_cohort[src_c][an].values() if row_filter_fn(row)]
                else:
                    sel = [row for row in per_case_by_cohort[cname][an].values() if row_filter_fn(row)]
                solved_r = [row for row in sel if row["solved"]]
                out_arms[an] = {
                    "n": len(sel),
                    "solved": len(solved_r),
                    "multi_plan_ge2_count": sum(1 for row in solved_r if row["n_plans"] >= 2),
                    "exp_sum": sum(row["exp"] for row in sel),
                    "cand_eval_sum": sum(row["cand_eval"] for row in sel),
                    "policy_calls_exact_per_case_sum": sum(row["calls"] for row in sel),
                    "policy_skips_exact_per_case_sum": sum(row["skips"] for row in sel),
                    "fused_ms_exact_per_case_sum": round(sum(row["fused_ms"] for row in sel), 3),
                    "gate_ms_exact_per_case_sum": round(sum(row["gate_ms"] for row in sel), 3),
                }
            # Add explicit paired delta vs Adaptive_V5 cleanly distinguishing abs_delta, rel_pct_change, and reduction_pct
            v5_exp = out_arms["Adaptive_V5"]["exp_sum"]
            v5_calls = out_arms["Adaptive_V5"]["policy_calls_exact_per_case_sum"]
            ms_exp = out_arms["Adaptive_MS_V1"]["exp_sum"]
            ms_calls = out_arms["Adaptive_MS_V1"]["policy_calls_exact_per_case_sum"]
            exp_delta = ms_exp - v5_exp
            exp_rel_pct = (exp_delta / v5_exp * 100.0) if v5_exp else 0.0
            calls_delta = ms_calls - v5_calls
            calls_rel_pct = (calls_delta / v5_calls * 100.0) if v5_calls else 0.0
            out_arms["Adaptive_MS_V1_vs_Adaptive_V5_delta"] = {
                "exp_abs_delta": exp_delta,
                "exp_rel_pct_change": round(exp_rel_pct, 3),
                "exp_reduction_pct": round(-exp_rel_pct, 3),
                "calls_abs_delta": calls_delta,
                "calls_rel_pct_change": round(calls_rel_pct, 3),
                "calls_reduction_pct": round(-calls_rel_pct, 3),
            }
            return out_arms

        results[f"max_plans_{mp}"] = {
            "ms_final_eval": _summarize_rows("ms_final_eval", lambda r: True),
            "ms_hard_diagnostic_70": _summarize_rows("ms_final_eval", lambda r: r["stratum"] in ("Ambiguous_decision_state", "Multi_goal_hard", "Policy_sensitive", "Hard")),
            "ms_structural_holdout": _summarize_rows("ms_structural_holdout", lambda r: True),
            "Prospective_75": _summarize_rows("Prospective_75", lambda r: True),
            "S2_48": _summarize_rows("S2_48", lambda r: True),
            "Bridged_D144_DC_and_LFA12": _summarize_rows("Bridged_D144_DC_and_LFA12", lambda r: True),
            "Multi_goal_cohort_57": _summarize_rows(("ms_final_eval", "ms_structural_holdout"), lambda r: r["multi_goal"]),
            "Negative_and_unsupported_cohort_20": _summarize_rows(("S2_48", "Bridged_D144_DC_and_LFA12"), lambda r: not r["expected_positive"]),
        }

    return {
        "telemetry_conflation_root_cause": (
            "run_model2_multistep_eval.py:259 executed SearchBudget(max_plans=3), which explains multi_plan_ge2_count=48/49. "
            "However, planner.py did not emit `first_plan_expanded_states` or `first_plan_elapsed_ms`, so eval lines 276-281 "
            "fell back to total 3-plan `expanded_states` and total 3-plan `full_ms`, producing `first_plan_ms == full_ms` and "
            "conflating 3-plan cumulative metrics as single-plan metrics. Additionally, eval lines 653-670 copied parent-sweep "
            "`calls`/`skips`/`fused_ms`/`gate_ms` into derived cohorts (`ms_hard_diagnostic`, `Multi_goal_cohort`, `Negative_and_unsupported`)."
        ),
        "recomputed_per_case_cohorts": results,
    }


def main() -> int:
    import argparse  # noqa: PLC0415

    ap = argparse.ArgumentParser()
    ap.add_argument("--patch-b5-b6", action="store_true")
    args = ap.parse_args()

    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "receipts").mkdir(parents=True, exist_ok=True)

    splits = json.loads(MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ds = json.loads(MS_DEV_DATASET_PATH.read_text(encoding="utf-8"))

    if args.patch_b5_b6:
        rec_p = RUN_DIR / "HISTORICAL_EVIDENCE_RECONCILIATION.json"
        reconcil = json.loads(rec_p.read_text(encoding="utf-8"))
        b5 = _audit_b5_exposed_sigs(splits)
        b6 = _audit_b6_censored_pairs(splits, ds)
        reconcil["B5_split_contamination_audit"] = b5
        reconcil["B6_censored_preference_audit"] = b6
        rec_p.write_text(json.dumps(reconcil, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"patched": True, "b5_overlaps": [(x["ms_final_eval_problem_id"], x["models_that_touched_exposed_source"]) for x in b5["overlaps"]], "b6_ablation": b6["three_way_training_ablation"]}, indent=2))
        return 0

    baseline = _build_baseline_receipt()
    (RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    prereg_corr = _build_preregistration_correction_receipt()
    (RUN_DIR / "receipts/preregistration_identity_correction_receipt.json").write_text(json.dumps(prereg_corr, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    cohorts = EV._load_cohorts()

    b2_b3 = _reproduce_b2_b3_checkpoints(splits, ds)
    b5 = _audit_b5_exposed_sigs(splits)
    b6 = _audit_b6_censored_pairs(splits, ds)
    b7_i1_i2 = _recompute_b7_and_i1_i2_counters(cohorts)

    reconcil = {
        "schema_version": "historical-evidence-reconciliation/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "B1_reported_claims_scope": {
            "ms_dev_problems": 123,
            "rankable_decision_groups": ds["summary"]["total_rankable_groups"],
            "m0_suboptimal_hard_groups": ds["summary"]["m0_suboptimal_hard_groups"],
            "counterfactual_preference_pairs": ds["summary"]["total_preference_pairs"],
            "v3_compact_oof_hard_top1_arm": "L3_Counterfactual_Pairwise_Base (31/32 = 96.875%, overall 0.9908)",
            "ms_v1_selected_arm": "L5_Counterfactual_Plus_VerifiedCorrection (30/32 = 93.75%)",
            "vc57_outcome_conflicts": {"V1_86d": 13, "V2_130d_and_133d": 2, "V3_83d_and_141d": 0},
            "scientific_interpretation": "V3 representation reduced conflicts 13->2->0 and L3 hit 31/32 OOF Top-1, while MS-V1 (L5) cut policy calls 87.7% at max_plans=3 with matched 104/105 & 35/36 solve coverage, NOT uniform closed-loop expansion dominance over V5 under max_plans=3.",
        },
        "B2_B3_representation_vs_checkpoint_selection": b2_b3,
        "B4_preregistration_correction_ref": "receipts/preregistration_identity_correction_receipt.json",
        "B5_split_contamination_audit": b5,
        "B6_censored_preference_audit": b6,
        "B7_I1_I2_counter_and_multiplan_reconciliation": b7_i1_i2,
    }
    (RUN_DIR / "HISTORICAL_EVIDENCE_RECONCILIATION.json").write_text(json.dumps(reconcil, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "saved_matches_repro_l5": b2_b3["saved_ms_v1_exact_reproduction_of_l5"],
        "ms_dev_mp1_exps": {k: v["exp_sum"] for k, v in b2_b3["ms_dev_frozen_planner_comparison"]["max_plans_1"].items()},
        "ms_dev_mp3_exps": {k: v["exp_sum"] for k, v in b2_b3["ms_dev_frozen_planner_comparison"]["max_plans_3"].items()},
        "b5_overlaps": [x["ms_final_eval_problem_id"] for x in b5["overlaps"]],
        "b6_valid_search_effort": f"{b6['valid_as_bounded_continuation_search_effort_dominance']}/{b6['total_censored_pairs']}",
        "b7_hard_mp3_calls_ms_v1": b7_i1_i2["recomputed_per_case_cohorts"]["max_plans_3"]["ms_hard_diagnostic_70"]["Adaptive_MS_V1"]["policy_calls_exact_per_case_sum"],
        "b7_hard_mp1_delta_ms_v1_vs_v5": b7_i1_i2["recomputed_per_case_cohorts"]["max_plans_1"]["ms_hard_diagnostic_70"]["Adaptive_MS_V1_vs_Adaptive_V5_delta"],
        "b7_hard_mp3_delta_ms_v1_vs_v5": b7_i1_i2["recomputed_per_case_cohorts"]["max_plans_3"]["ms_hard_diagnostic_70"]["Adaptive_MS_V1_vs_Adaptive_V5_delta"],
        "elapsed_s": reconcil["elapsed_s"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
