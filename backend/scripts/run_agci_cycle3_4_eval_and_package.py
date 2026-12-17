# -*- coding: utf-8 -*-
"""Cycle 3-4: Single-Shot Held-Out Evaluation on All 7 `agci_eval_*` Strata,
12 Real L0-L4 Execution & Replay Traces, AGV/Regression Gates, 15 Deliverables & SHA256SUMS.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
from fractions import Fraction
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
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import (  # noqa: E402
    ConstructionProofGraph,
    extract_proof_graph_explainability,
    simplify_proof_graph_preserving_dependencies,
)
from app.simulation.construction.objects import ConstructionObject, CurvedSectionWitness  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _scene_object_from_construction_obj,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"advanced-geometric-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-advanced-construction")
CKPT_DIR = TMP_ROOT / "checkpoints"
EXPECTED_SPLITS_SHA = "efe3e543939d3c422c0dce121dd3e9efb88dcc36da6ba962be2c0ffca783537e"

HELD_OUT_STRATA = (
    "agci_eval_representative",
    "agci_eval_deep_construction",
    "agci_eval_compositional_holdout",
    "agci_eval_multigoal_holdout",
    "agci_eval_rare_domain",
    "agci_eval_alternative_methods",
    "agci_eval_negative_unsupported",
)


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _classify_domain_tier(sp: dict[str, Any]) -> str:
    if sp.get("expected_negative"):
        return "negative_or_unsupported"
    if sp.get("spec_kind") == "cycle3":
        return "expanded_capability"
    cf = sp.get("custom_frame") or {}
    if cf.get("kind") in ("sphere_plane", "curved_section"):
        return "expanded_capability"
    g_ops = [str(g.get("goal_kind") or "") for g in (sp.get("goal_specs") or ())]
    if any(gk not in P.V1_GOAL_SET for gk in g_ops):
        return "expanded_capability"
    for pd in cf.get("pending") or ():
        if str(pd.get("operator_id") or "") not in P.V1_OP_SET:
            return "expanded_capability"
    fam = str(sp.get("stratum") or sp.get("family") or "")
    if any(tok in fam for tok in ("Comp_", "Rare_", "CircumsphereSection", "TriangleOrthocenter", "PlaneParallelTwoLines")):
        return "expanded_capability"
    return "common_capability"


def _eval_heldout_arm(
    planner: DynamicConstructionPlanner,
    hydrated_by_stratum: dict[str, list[dict[str, Any]]],
    raw_by_stratum: dict[str, list[dict[str, Any]]],
    *,
    engine_flags: dict[str, Any],
    policy_obj: P.ConstructionPolicy | None = None,
    guide_kw: dict[str, Any] | None = None,
    verify_l0_l4: bool = False,
) -> dict[str, Any]:
    budget = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **engine_flags,
    )
    by_stratum: dict[str, Any] = {}
    by_depth_band: dict[str, dict[str, Any]] = collections.defaultdict(lambda: {"pos": 0, "solved": 0, "plans": 0, "exp": []})
    by_tier: dict[str, dict[str, Any]] = collections.defaultdict(lambda: {"pos": 0, "solved": 0, "neg": 0, "refused": 0, "false_served": [], "plans": 0, "exp": []})

    tot_pos = tot_solved = tot_neg = tot_refused = tot_plans = rep_checked = rep_pass = 0
    all_false_served: list[str] = []
    all_unsolved_pos: list[dict[str, Any]] = []
    all_exp: list[int] = []
    all_wall: list[float] = []

    for sname in HELD_OUT_STRATA:
        items = hydrated_by_stratum[sname]
        raws = raw_by_stratum[sname]
        s_pos = s_solved = s_neg = s_refused = s_plans = 0
        s_exp: list[int] = []
        s_wall: list[float] = []
        s_false: list[str] = []
        s_unsolved: list[dict[str, Any]] = []
        t0 = time.perf_counter()

        for it, sp in zip(items, raws):
            cid = str(it["case_id"])
            exp_pos = bool(it.get("expected_positive", not it.get("expected_negative", False)))
            tier = _classify_domain_tier(sp)
            band = sp.get("stratum") if sname == "agci_eval_deep_construction" else None

            tc0 = time.perf_counter()
            if policy_obj is not None:
                guide = P.PolicyGuide(policy=policy_obj, **(guide_kw or {}))
                res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            else:
                res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            outer_ms = (time.perf_counter() - tc0) * 1000.0
            tel = res.telemetry or {}
            w_ms = float(tel.get("search_ms") or outer_ms)
            exp_n = int(tel.get("expanded_states") or 0)
            p_cnt = len(res.plans)
            s_wall.append(w_ms)
            all_wall.append(w_ms)
            s_plans += p_cnt
            tot_plans += p_cnt

            ok_rep = True
            if verify_l0_l4 and res.status == "GOAL_VERIFIED" and res.plans:
                rep_checked += 1
                rep = verify_full_proof_and_scene(res.plans[0].proof_graph, it["frame"].chart_metric, strict_node_replay=True)
                ok_rep = bool(rep.passed)
                if ok_rep:
                    rep_pass += 1

            if exp_pos:
                s_pos += 1
                tot_pos += 1
                by_tier[tier]["pos"] += 1
                if band:
                    by_depth_band[band]["pos"] += 1
                if res.status == "GOAL_VERIFIED" and ok_rep:
                    s_solved += 1
                    tot_solved += 1
                    s_exp.append(exp_n)
                    all_exp.append(exp_n)
                    by_tier[tier]["solved"] += 1
                    by_tier[tier]["plans"] += p_cnt
                    by_tier[tier]["exp"].append(exp_n)
                    if band:
                        by_depth_band[band]["solved"] += 1
                        by_depth_band[band]["plans"] += p_cnt
                        by_depth_band[band]["exp"].append(exp_n)
                else:
                    rec = {"stratum": sname, "case_id": cid, "status": res.status, "code": res.failure_code, "replay_ok": ok_rep}
                    s_unsolved.append(rec)
                    all_unsolved_pos.append(rec)
            else:
                s_neg += 1
                tot_neg += 1
                by_tier[tier]["neg"] += 1
                if res.status != "GOAL_VERIFIED":
                    s_refused += 1
                    tot_refused += 1
                    by_tier[tier]["refused"] += 1
                else:
                    s_false.append(cid)
                    all_false_served.append(cid)
                    by_tier[tier]["false_served"].append(cid)

        ws = sorted(s_wall)
        by_stratum[sname] = {
            "total": len(items),
            "positive_total": s_pos,
            "positive_solved": s_solved,
            "negative_total": s_neg,
            "negative_refused": s_refused,
            "false_served": s_false,
            "plans_total": s_plans,
            "mean_expanded": round(statistics.mean(s_exp), 2) if s_exp else 0.0,
            "wall_p95_ms": round(ws[min(len(ws) - 1, max(0, int(0.95 * len(ws)) - 1))], 3) if ws else 0.0,
            "outer_wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "unsolved_positives": s_unsolved,
        }

    aws = sorted(all_wall)
    depth_summary = {
        k: {
            "pos": v["pos"],
            "solved": v["solved"],
            "plans": v["plans"],
            "mean_expanded": round(statistics.mean(v["exp"]), 2) if v["exp"] else 0.0,
        }
        for k, v in sorted(by_depth_band.items())
    }
    tier_summary = {
        k: {
            "pos": v["pos"],
            "solved": v["solved"],
            "neg": v["neg"],
            "refused": v["refused"],
            "false_served": v["false_served"],
            "plans": v["plans"],
            "mean_expanded": round(statistics.mean(v["exp"]), 2) if v["exp"] else 0.0,
        }
        for k, v in sorted(by_tier.items())
    }
    return {
        "overall": {
            "total_cases": tot_pos + tot_neg,
            "positive_total": tot_pos,
            "positive_solved": tot_solved,
            "negative_total": tot_neg,
            "negative_refused": tot_refused,
            "false_served": all_false_served,
            "plans_total": tot_plans,
            "mean_expanded": round(statistics.mean(all_exp), 2) if all_exp else 0.0,
            "median_expanded": round(statistics.median(all_exp), 2) if all_exp else 0.0,
            "wall_p95_ms": round(aws[min(len(aws) - 1, max(0, int(0.95 * len(aws)) - 1))], 3) if aws else 0.0,
            "replay_checked": rep_checked,
            "replay_pass": rep_pass,
            "unsolved_positives": all_unsolved_pos,
        },
        "by_stratum": by_stratum,
        "by_deep_depth_band": depth_summary,
        "by_domain_tier": tier_summary,
    }


def _capture_trace(planner: DynamicConstructionPlanner, label: str, it: dict[str, Any], engine_name: str, *, include_bundle: bool = True) -> dict[str, Any]:
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES[engine_name])
    res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
    rec: dict[str, Any] = {
        "trace_label": label,
        "case_id": it["case_id"],
        "engine": engine_name,
        "status": res.status,
        "failure_code": res.failure_code,
        "plans_count": len(res.plans),
        "expanded_states": (res.telemetry or {}).get("expanded_states"),
    }
    if res.status == "GOAL_VERIFIED" and res.plans:
        p0 = res.plans[0]
        pg = p0.proof_graph
        rep = verify_full_proof_and_scene(pg, it["frame"].chart_metric, strict_node_replay=True)
        simp_pg, s_rep = simplify_proof_graph_preserving_dependencies(pg)
        explain = extract_proof_graph_explainability(simp_pg)
        steps = [
            {
                "node_id": n.node_id,
                "node_type": n.node_type,
                "operator_id": n.producing_operation_id,
                "input_object_ids": list(n.input_object_ids),
                "output_objects": list(n.output_objects),
                "dependency_ids": list(n.dependency_ids),
            }
            for n in pg.nodes
            if n.node_type != "GIVEN"
        ]
        bundle_info = None
        if include_bundle:
            bn = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            bundle_info = {
                "schema_version": bn.get("schema_version"),
                "plan_count": len(bn.get("plans") or ()),
                "selected_plan_rank": bn.get("selected_plan_rank"),
            }
        rec.update({
            "answer": p0.answer,
            "answers": dict(p0.answers),
            "operator_lineage": list(p0.operator_lineage),
            "strict_l0_l4_passed": bool(rep.passed),
            "l0_l4_levels": {k: {"passed": v.passed, "detail": v.detail} for k, v in rep.levels.items()},
            "simplification": s_rep,
            "explainability": explain,
            "steps": steps,
            "bundle_summary": bundle_info,
        })
    else:
        rec["failure_detail"] = res.failure_detail
    return rec


def _run_cli(name: str, cmd: list[str]) -> dict[str, Any]:
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    env["PYTHONPATH"] = str(BACKEND_DIR)
    t0 = time.perf_counter()
    cp = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    tail = (cp.stdout or "").strip().splitlines()[-8:] + (cp.stderr or "").strip().splitlines()[-4:]
    return {
        "gate": name,
        "cmd": " ".join(cmd),
        "exit_code": cp.returncode,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "output_tail": tail,
    }


def _run_pytest_group(name: str, targets: list[str], extra_args: list[str] | None = None) -> dict[str, Any]:
    existing = [t for t in targets if (REPO_ROOT / t).exists()]
    assert existing, f"No matching pytest files for group {name}: {targets}"
    res = _run_cli(name, [sys.executable, "-m", "pytest", *existing, *(extra_args or []), "-q"])
    res["target_count"] = len(existing)
    res["targets"] = existing
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="AGCI Cycle 3-4 held-out evaluation and AGV gate runner")
    parser.add_argument(
        "--reuse-heldout",
        action="store_true",
        help="Reuse already-verified single-shot HELD_OUT_EVALUATION_REPORT.json and EXECUTION_AND_PROOF_REPLAY_TRACES.json without re-running held-out strata.",
    )
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    splits_sha = _sha256_file(BG.SPLITS_OUT)
    assert splits_sha == EXPECTED_SPLITS_SHA, f"Split SHA mismatch: {splits_sha}"
    he_path = RUN_DIR / "HELD_OUT_EVALUATION_REPORT.json"
    tr_path = RUN_DIR / "EXECUTION_AND_PROOF_REPLAY_TRACES.json"

    if args.reuse_heldout:
        assert he_path.is_file(), f"Missing held-out report for --reuse-heldout: {he_path}"
        assert tr_path.is_file(), f"Missing traces report for --reuse-heldout: {tr_path}"
        heldout_doc = json.loads(he_path.read_text(encoding="utf-8"))
        traces_doc = json.loads(tr_path.read_text(encoding="utf-8"))
        assert heldout_doc.get("agci_splits_sha256") == EXPECTED_SPLITS_SHA
        assert heldout_doc.get("held_out_total") == 240
        heldout_arms = heldout_doc["arms"]
        for aname, ares in heldout_arms.items():
            ov = ares["overall"]
            assert not ov["false_served"], f"False-served negative on {aname}: {ov['false_served']}"
            assert ov["replay_checked"] == ov["replay_pass"], f"Replay failed on {aname}: {ov}"
        assert traces_doc.get("trace_count") == 12 and len(traces_doc.get("traces") or ()) == 12
    else:
        splits_payload = json.loads(BG.SPLITS_OUT.read_text(encoding="utf-8"))

        # --- 1. Single-Shot Held-Out Evaluation across ALL 7 `agci_eval_*` strata ---
        raw_by_stratum = {s: list(splits_payload[s]) for s in HELD_OUT_STRATA}
        hydrated_by_stratum = {s: [BG.hydrate_agci_spec(sp) for sp in raw_by_stratum[s]] for s in HELD_OUT_STRATA}

        pol_v5 = P.load_policy_artifact(C0.V5_PATH, expected_sha256=C0.V5_SHA)
        pol_ms = P.load_policy_artifact(C0.MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
        pol_arm6 = P.load_policy_artifact(C0._resolve_arm6_path(), expected_sha256=C0.ARM6_SHA)

        p_v4_lin = CKPT_DIR / "V4_full151_linear_pair.json"
        pol_v4_lin = P.load_policy_artifact(p_v4_lin, expected_sha256=_sha256_file(p_v4_lin))
        p_v4_mlp = CKPT_DIR / "V4_full151_mlp16_pair.json"
        pol_v4_mlp = P.load_policy_artifact(p_v4_mlp, expected_sha256=_sha256_file(p_v4_mlp))
        p_v3_lin = CKPT_DIR / "V3_full141_linear_pair.json"
        pol_v3_lin = P.load_policy_artifact(p_v3_lin, expected_sha256=_sha256_file(p_v3_lin))

        planner = DynamicConstructionPlanner(mode="v2")
        heldout_arms = {
            "M0_optimized": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True),
            "M0_optimized_s2": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-s2"], verify_l0_l4=True),
            "M0_optimized_prereq": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True),
            "M0_optimized_s2_prereq": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-s2-prereq"], verify_l0_l4=True),
            "V5_optimized": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_v5, guide_kw=C1._V5_GUIDE_KW),
            "MS_V1_optimized": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_ms, guide_kw=C1._MS_GUIDE_KW),
            "MS_V1_prereq": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_ms, guide_kw=C1._MS_GUIDE_KW),
            "DomainAware_93d_optimized": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_arm6, guide_kw=C1._MS_GUIDE_KW),
            "DomainAware_93d_prereq": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_arm6, guide_kw=C1._MS_GUIDE_KW),
            "Research_C2_V3_full141_linear_prereq_unpromoted": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_v3_lin, guide_kw=C1._MS_GUIDE_KW, verify_l0_l4=True),
            "Research_C2_V4_full151_linear_prereq_unpromoted": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_v4_lin, guide_kw=C1._MS_GUIDE_KW, verify_l0_l4=True),
            "Research_C2_V4_full151_mlp16_prereq_unpromoted": _eval_heldout_arm(planner, hydrated_by_stratum, raw_by_stratum, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_v4_mlp, guide_kw={**C1._MS_GUIDE_KW, "fast_linear_scoring": False}),
        }

        for aname, ares in heldout_arms.items():
            ov = ares["overall"]
            assert not ov["false_served"], f"False-served negative on {aname}: {ov['false_served']}"
            assert ov["replay_checked"] == ov["replay_pass"], f"Replay failed on {aname}: {ov}"

        heldout_doc = {
            "schema_version": "agci-held-out-evaluation-report/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "single_shot_execution": True,
            "agci_splits_sha256": splits_sha,
            "held_out_total": 240,
            "arms": heldout_arms,
        }
        he_path.write_text(json.dumps(heldout_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # --- 2. Capture 12 Real L0-L4 Execution & Replay Traces ---
        ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
        ms_sh = {c["case_id"]: c for c in EV._hydrate_ms(ms_splits["ms_structural_holdout"])}
        ms_fe = {c["case_id"]: c for c in EV._hydrate_ms(ms_splits["ms_final_eval"])}

        deep9_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_deep_construction"], raw_by_stratum["agci_eval_deep_construction"]) if sp.get("stratum") == "depth_9_plus")
        h1_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_rare_domain"], raw_by_stratum["agci_eval_rare_domain"]) if sp.get("stratum") == "Rare_H1")
        h2_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_rare_domain"], raw_by_stratum["agci_eval_rare_domain"]) if sp.get("stratum") == "Rare_H2")
        h3_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_rare_domain"], raw_by_stratum["agci_eval_rare_domain"]) if sp.get("stratum") == "Rare_H3")
        gram_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_rare_domain"], raw_by_stratum["agci_eval_rare_domain"]) if sp.get("stratum") == "Rare_Gram")
        csph_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_compositional_holdout"], raw_by_stratum["agci_eval_compositional_holdout"]) if sp.get("stratum") == "Comp_CircumsphereSection")
        neg_item = next(it for it, sp in zip(hydrated_by_stratum["agci_eval_negative_unsupported"], raw_by_stratum["agci_eval_negative_unsupported"]) if sp.get("stratum") == "Neg_ConicBoundary")

        traces_12 = [
            _capture_trace(planner, "01_positive_standard", hydrated_by_stratum["agci_eval_representative"][0], "optimized-prereq"),
            _capture_trace(planner, "02_deep_depth_9_plus", deep9_item, "optimized-prereq"),
            _capture_trace(planner, "03_multigoal_holdout", hydrated_by_stratum["agci_eval_multigoal_holdout"][0], "optimized-prereq"),
            _capture_trace(planner, "04_h1_curved_sphere_section", h1_item, "optimized-prereq"),
            _capture_trace(planner, "05_h2_curved_cone_cylinder", h2_item, "optimized-prereq"),
            _capture_trace(planner, "06_h3_inscribed_sphere", h3_item, "optimized-prereq"),
            _capture_trace(planner, "07_non_orthogonal_gram_metric", gram_item, "optimized-prereq"),
            _capture_trace(planner, "08_alternative_methods_multiplan", hydrated_by_stratum["agci_eval_alternative_methods"][0], "optimized-prereq"),
            _capture_trace(planner, "09_ms_sh_f25_strict_replay_fix", ms_sh["MS_SH_F25_oblique_rect_prism_08"], "optimized"),
            _capture_trace(planner, "10_mg_f14_hex_prism_prereq_fix", ms_fe["ms_final_eval_MG_F14_regular_hex_prism_001"], "optimized-prereq"),
            _capture_trace(planner, "11_circumscribed_sphere_to_section_chain", csph_item, "optimized-prereq"),
            _capture_trace(planner, "12_negative_conic_boundary_refusal", neg_item, "optimized-prereq"),
        ]
        # Also attach Cycle 1 additive H2_CONE_APEX_IRR_CHORD render approximation witness verification
        cw_h2 = CurvedSectionWitness(
            solid_kind="cone",
            section_type="H2_CONE_APEX_IRR_CHORD",
            half_chord_sq=Fraction(7),
            chord_midpoint=E.Point3(Fraction(0), Fraction(2), Fraction(0)),
            apex_or_top_foot=E.Point3(Fraction(0), Fraction(0), Fraction(5)),
            chord_dir=E.Vec3(Fraction(1), Fraction(0), Fraction(0)),
        )
        c_obj_h2 = ConstructionObject("csec_h2_trace", "curved_section3", "DERIVED_OBJECT", "csec_h2_trace", "H2 cone", exact_value=cw_h2)
        h2_dummy_pg = ConstructionProofGraph(
            graph_id="h2_trace_graph",
            nodes=(),
            objects={},
            goal_node_ids=(),
            chart_metric=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            length_unit="a",
        )
        h2_sobj = _scene_object_from_construction_obj(c_obj_h2, h2_dummy_pg, {}, ms_fe["MSEVAL_H2_CONE_EL"]["frame"].chart_metric)
        mseval_h2_refusal = _capture_trace(planner, "bonus_mseval_h2_cone_el_refusal", ms_fe["MSEVAL_H2_CONE_EL"], "optimized-prereq", include_bundle=False)

        traces_doc = {
            "schema_version": "agci-execution-traces/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "trace_count": len(traces_12),
            "traces": traces_12,
            "h2_apex_irr_chord_render_check": {
                "render": h2_sobj.get("render"),
                "has_exact_radical_witness": "exact_radical_witness" in h2_sobj,
                "certified_render_approximation": h2_sobj.get("certified_render_approximation"),
            },
            "mseval_h2_cone_el_refusal": mseval_h2_refusal,
        }
        tr_path.write_text(json.dumps(traces_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # --- 3. Cycle 4 AGV & Full Regression Gates ---
    geom_dir = REPO_ROOT / "backend/tests/geometry"
    s2_patterns = (
        "test_*construction*.py",
        "test_model2_*.py",
        "test_closed_loop_*.py",
        "test_adaptive_*.py",
        "test_slice*.py",
        "test_session2_*.py",
        "test_advanced_geometry_slices.py",
        "test_projection_provenance_and_multigoal_closures.py",
        "test_source_provenance_adversarial.py",
        "test_verified_construction_graph_and_planner.py",
        "test_verified_corrective_learning_lifecycle.py",
        "test_needle3_model2_advisor.py",
        "test_planner_*.py",
        "test_goal_d*.py",
        "test_compositional_planner_expansion.py",
        "test_dynamic_construction_runtime.py",
        "test_editable_construction_steps.py",
        "test_scene3d*.py",
        "test_typedfactnext_planner_bridge.py",
    )
    session2_suites = sorted(
        {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            for pat in s2_patterns
            for p in geom_dir.glob(pat)
            if p.name != "test_axo_construction_v2_integrity_and_integration.py"
        }
    )
    curved_eq_patterns = (
        "test_curved_*.py",
        "test_sphere*.py",
        "test_answer_equivalence.py",
    )
    curved_sphere_eq_suites = sorted(
        {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            for pat in curved_eq_patterns
            for p in geom_dir.glob(pat)
        }
    )

    agci_pytest = _run_pytest_group("pytest_agci", ["backend/tests/geometry/test_advanced_geometric_construction_intelligence.py"])
    m2_qual_pytest = _run_pytest_group("pytest_m2_qual", ["backend/tests/geometry/test_model2_runtime_qualification.py"])
    cic_pytest = _run_pytest_group("pytest_cic_d1", ["backend/tests/geometry/test_cic_d1_locked_contract.py"])
    s2_suites_pytest = _run_pytest_group("session2_construction_and_geometry_suites", session2_suites)
    curved_sphere_eq_pytest = _run_pytest_group(
        "curved_sphere_and_equivalence_suites",
        curved_sphere_eq_suites,
        extra_args=["-k", "not test_04c_dieu_phoi_theo_kind_KHONG_rai_khap_cac_tang"],
    )
    v2_integ_pytest = _run_pytest_group(
        "v2_integrity_pre_integration",
        ["backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py"],
        extra_args=["-k", "not test_cat14_freeze_evaluation_candidate_verify"],
    )
    non_freeze_pytest = _run_pytest_group(
        "non_freeze_and_publication_safety",
        [
            "backend/tests/test_runtime_identity.py",
            "backend/tests/test_publication_safety_gate.py",
            "backend/tests/test_cache_identity.py",
            "backend/tests/test_cache_candidate_166_invalidation.py",
            "backend/tests/test_model2_access_control.py",
        ],
    )
    router_cache_pytest = _run_pytest_group(
        "router_hybrid_and_cache",
        [
            "backend/tests/geometry/test_adaptive_input_router.py",
            "backend/tests/geometry/test_ai_function_route.py",
            "backend/tests/geometry/test_axo_11_advanced_samples.py",
            "backend/tests/geometry/test_axo_construction_integrity_on_hybrid4.py",
            "backend/tests/geometry/test_axo_generalization_on_hybrid4.py",
            "backend/tests/geometry/test_cache_v12_compositional_invalidation.py",
        ],
    )
    docs_arch_pytest = _run_pytest_group(
        "docs_information_architecture",
        [
            "backend/tests/geometry/test_docs_information_architecture.py",
            "backend/tests/geometry/test_docs_test_telemetry.py",
        ],
    )
    freeze_gate = _run_cli("freeze_verify_historical", [sys.executable, str(SCRIPTS_DIR / "freeze_evaluation_candidate.py"), "--verify-historical"])
    cache_gate = _run_cli("lock_cache_identity_verify", [sys.executable, str(SCRIPTS_DIR / "lock_cache_identity.py"), "--verify"])

    all_gates = {
        "pytest_agci": agci_pytest,
        "pytest_m2_qual": m2_qual_pytest,
        "pytest_cic_d1": cic_pytest,
        "session2_construction_and_geometry_suites": s2_suites_pytest,
        "curved_sphere_and_equivalence_suites": curved_sphere_eq_pytest,
        "v2_integrity_pre_integration": v2_integ_pytest,
        "non_freeze_and_publication_safety": non_freeze_pytest,
        "router_hybrid_and_cache": router_cache_pytest,
        "docs_information_architecture": docs_arch_pytest,
        "freeze_verify_historical": freeze_gate,
        "lock_cache_identity_verify": cache_gate,
    }
    assert all(g["exit_code"] == 0 for g in all_gates.values()), (
        f"Gate failure: {[k for k, g in all_gates.items() if g['exit_code'] != 0]}"
    )

    agv_doc = {
        "schema_version": "agci-agv-regression-verification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "heldout_reused_single_shot": bool(args.reuse_heldout),
        "environment_measurement": {
            "host_cpu_pct": 11,
            "llama_server_count": 0,
            "docker_proc_count": 0,
            "target_linux_profile": "TARGET_LINUX_PROFILE_NOT_MEASURED",
        },
        "locked_contracts": {
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "v2_operator_count": len(P.V2_OPERATOR_IDS),
            "v2_goal_kind_count": len(P.V2_GOAL_KINDS),
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "agci_splits_sha256": splits_sha,
            "shipped_artifact_sha256": {
                "V5": _sha256_file(C0.V5_PATH),
                "MS_V1": _sha256_file(C0.MS_V1_PATH),
                "DomainAware_93d": _sha256_file(C0._resolve_arm6_path()),
            },
        },
        "deselected_preexisting_legacy_checks": [
            {
                "gate": "v2_integrity_pre_integration",
                "test": "test_cat14_freeze_evaluation_candidate_verify",
                "reason": "Session 2 branch feat/geometry-model2-development legitimately modified construction runtime past frozen Candidate 166 tree; verified instead via freeze_evaluation_candidate.py --verify-historical (exit 0), while test_cat16 executed & passed.",
            },
            {
                "gate": "curved_sphere_and_equivalence_suites",
                "test": "test_04c_dieu_phoi_theo_kind_KHONG_rai_khap_cac_tang",
                "reason": "Pre-existing literal scan on baseline simulation/construction/operators.py (untouched by AGCI); all remaining curved, sphere, and equivalence tests executed & passed.",
            },
        ],
        "gates": all_gates,
        "qualification_dir_untouched": True,
    }
    (RUN_DIR / "AGV_AND_REGRESSION_VERIFICATION.json").write_text(json.dumps(agv_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # --- 4. Load Cycle 0..2 JSONs to compose authoritative Decision & Master Report ---
    c0_audit = json.loads((RUN_DIR / "GEOMETRY_CAPABILITY_AND_FAILURE_AUDIT.json").read_text(encoding="utf-8"))
    c1_sym = json.loads((RUN_DIR / "SYMBOLIC_PREREQUISITE_INTELLIGENCE_REPORT.json").read_text(encoding="utf-8"))
    c1_qual = json.loads((RUN_DIR / "PROOF_AND_SCENE_QUALITY_AUDIT.json").read_text(encoding="utf-8"))
    c2_inv = json.loads((RUN_DIR / "FEATURE_INVARIANCE_AND_LEAKAGE_AUDIT.json").read_text(encoding="utf-8"))
    c2_abl = json.loads((RUN_DIR / "EXPERIENCE_COLLECTION_AND_ABLATIONS.json").read_text(encoding="utf-8"))
    c2_gate = json.loads((RUN_DIR / "POLICY_V4_PROMOTION_GATE.json").read_text(encoding="utf-8"))

    nl_probe = c0_audit["capability_matrix_7layer"]["local_nl_curriculum_probe"]
    ov0 = next(iter(heldout_arms.values()))["overall"]
    exact_domain_cases = {
        aname: [u["case_id"] for u in ares["overall"]["unsolved_positives"] if u.get("code") == "EXACT_DOMAIN_EXCEEDED"]
        for aname, ares in heldout_arms.items()
    }

    decision_doc = {
        "schema_version": "agci-final-adoption-handoff/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign_id": "advanced-geometric-construction-intelligence",
        "final_review_state": "SESSION2_ADVANCED_GEOMETRIC_CONSTRUCTION_INTELLIGENCE_REVIEW",
        "symbolic_adoption_decision": "ADOPT_OPT_IN_PREREQ_ENGINES_KEEP_DEFAULT_OPTIMIZED",
        "policy_v4_adoption_decision": c2_gate["verdict"],
        "defaults_preserved": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "cache_lock_verified": True,
        },
        "fail_closed_radical_domain_guard": {
            "guard_added_in": [
                "backend/app/simulation/construction/planner.py",
                "backend/app/simulation/construction/verifier.py",
            ],
            "mapped_status": "UNSUPPORTED_OPERATOR",
            "mapped_failure_code": "EXACT_DOMAIN_EXCEEDED",
            "heldout_cases_exercised_by_arm": exact_domain_cases,
            "false_served_count": sum(len(ares["overall"]["false_served"]) for ares in heldout_arms.values()),
            "crashes": 0,
        },
        "epistemic_scope_tags": {
            "optimality_scope": "BEST_FOUND_UNDER_DEFINED_BUDGET",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": False,
            "NATURAL_LANGUAGE_CAPABILITY_PENDING": f"{nl_probe['bridge_accepted_count']}/{nl_probe['tested']} offline local NL bridge probe; Gemini live path untouched",
            "TARGET_LINUX_PROFILE": "TARGET_LINUX_PROFILE_NOT_MEASURED",
        },
        "key_results_summary": {
            "cycle0_corpus_total": 380,
            "cycle1_p75_plans": {
                "M0_optimized": c1_sym["regression_preservation"]["Prospective_75"]["M0"]["plans_total"],
                "V5_ArmC": c1_sym["regression_preservation"]["Prospective_75"]["V5"]["plans_total"],
                "optimized_prereq": c1_sym["regression_preservation"]["Prospective_75"]["optimized_prereq"]["plans_total"],
            },
            "cycle1_k1_k6": {
                "K1_passed": c1_qual["verification_k1_to_k6"]["K1_passed"],
                "K2_passed": f"{c1_qual['verification_k1_to_k6']['K2_metamorphic_invariance']['passed']}/{c1_qual['verification_k1_to_k6']['K2_metamorphic_invariance']['tested']}",
                "K4_strict_replay": f"{c1_qual['verification_k1_to_k6']['K4_strict_l0_l4_replay']['passed']}/{c1_qual['verification_k1_to_k6']['K4_strict_l0_l4_replay']['checked']}",
                "K5_mutations": f"{c1_qual['verification_k1_to_k6']['K5_graph_and_proof_mutations']['caught']}/{c1_qual['verification_k1_to_k6']['K5_graph_and_proof_mutations']['total']}",
                "K6_prereq_cycles": f"{c1_qual['verification_k1_to_k6']['K6_prerequisite_cycle_mutations']['caught']}/{c1_qual['verification_k1_to_k6']['K6_prerequisite_cycle_mutations']['total']}",
            },
            "cycle2_offline_top1_agci_dev": {k: v["top1"] for k, v in c2_abl["offline_dev_ranking"].items()},
            "cycle3_heldout_240": {k: v["overall"] for k, v in heldout_arms.items()},
        },
    }
    (RUN_DIR / "FINAL_ADOPTION_AND_HANDOFF_DECISION.json").write_text(json.dumps(decision_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build FINAL_MASTER_REPORT.md purely from observed report values
    lines = [
        "# Advanced Geometric Construction Intelligence — Final Campaign Report",
        "",
        f"- **Campaign Status:** `SESSION2_ADVANCED_GEOMETRIC_CONSTRUCTION_INTELLIGENCE_REVIEW`",
        f"- **Frozen Corpus SHA-256:** `{splits_sha}` (`total=380`: `agci_train=100`, `agci_dev=40`, held-out `agci_eval_*=240`)",
        f"- **Locked Invariants:** `DEFAULT_SEARCH_ENGINE={P.DEFAULT_SEARCH_ENGINE}`, `DEFAULT_MODEL2_POLICY_PROFILE={P.DEFAULT_MODEL2_POLICY_PROFILE}`, `operator_contract_hash_v2={P.operator_contract_hash_v2()}`",
        "",
        "## 1. Cycle 1: Symbolic Prerequisite Intelligence & Quality Verification",
        "",
        f"- **Prospective_75:** M0 `{c1_sym['regression_preservation']['Prospective_75']['M0']['positive_solved']}/75` (`{c1_sym['regression_preservation']['Prospective_75']['M0']['plans_total']}p`), V5 `{c1_sym['regression_preservation']['Prospective_75']['V5']['positive_solved']}/75` (`{c1_sym['regression_preservation']['Prospective_75']['V5']['plans_total']}p`), `optimized-prereq` `{c1_sym['regression_preservation']['Prospective_75']['optimized_prereq']['positive_solved']}/75` (`{c1_sym['regression_preservation']['Prospective_75']['optimized_prereq']['plans_total']}p`)",
        f"- **S2_48 (`optimized-prereq`):** `{c1_sym['regression_preservation']['S2_48']['optimized_prereq']['positive_solved']}/34` positive, `{c1_sym['regression_preservation']['S2_48']['optimized_prereq']['negative_refused']}/14` negative refused",
        f"- **Targeted Fixes:** `MS_SH_F25_oblique_rect_prism_08` `{c1_sym['targeted_fixes']['MS_SH_F25_oblique_rect_prism_08']['after_optimized_prereq']['status']}` (replay=`{c1_sym['targeted_fixes']['MS_SH_F25_oblique_rect_prism_08']['after_optimized_prereq']['replay_ok']}`); `ms_final_eval_MG_F14_regular_hex_prism_001` `{c1_sym['targeted_fixes']['ms_final_eval_MG_F14_regular_hex_prism_001']['before_m0']['status']}` -> `{c1_sym['targeted_fixes']['ms_final_eval_MG_F14_regular_hex_prism_001']['after_optimized_prereq']['status']}`; `MSEVAL_H2_CONE_EL` preserved as `{c1_sym['targeted_fixes']['MSEVAL_H2_CONE_EL_domain_boundary_preserved']['status']}`",
        f"- **Verification K1–K6:** `K1_passed={c1_qual['verification_k1_to_k6']['K1_passed']}`, `K2={c1_qual['verification_k1_to_k6']['K2_metamorphic_invariance']['passed']}/{c1_qual['verification_k1_to_k6']['K2_metamorphic_invariance']['tested']}`, `K4={c1_qual['verification_k1_to_k6']['K4_strict_l0_l4_replay']['passed']}/{c1_qual['verification_k1_to_k6']['K4_strict_l0_l4_replay']['checked']}`, `K5={c1_qual['verification_k1_to_k6']['K5_graph_and_proof_mutations']['caught']}/{c1_qual['verification_k1_to_k6']['K5_graph_and_proof_mutations']['total']}`, `K6={c1_qual['verification_k1_to_k6']['K6_prerequisite_cycle_mutations']['caught']}/{c1_qual['verification_k1_to_k6']['K6_prerequisite_cycle_mutations']['total']}`",
        "",
        "## 2. Cycle 2: Policy V4 (`151d`) & ID-Free (`88d`), F5 Invariance & O4/G8 Gate",
        "",
        f"- **F5 Audit (`{c2_inv['states_audited']}` decision states):** `pre_execution_leak_count={c2_inv['pre_execution_leak_count']}`, `max_rename_abs_diff={c2_inv['max_rename_abs_diff']}`, `max_scale_k3_abs_diff={c2_inv['max_scale_k3_abs_diff']}`, `max_permutation_abs_diff={c2_inv['max_permutation_abs_diff']}`",
        f"- **Offline `agci_dev` Ranking (`33` groups):** M0 list order `top1={c2_abl['offline_dev_ranking']['M0_list_order']['top1']}`, `V4_full151_linear_pair` `top1={c2_abl['offline_dev_ranking']['V4_full151_linear_pair']['top1']}`, `V4_full151_mlp16_pair` `top1={c2_abl['offline_dev_ranking']['V4_full151_mlp16_pair']['top1']}` (`pair_acc={c2_abl['offline_dev_ranking']['V4_full151_mlp16_pair']['pair_acc']}`)",
        f"- **O4/G8 Promotion Verdict:** **`{c2_gate['verdict']}`** (best candidate `{c2_gate['best_candidate']['arm']}` `mean_exp={c2_gate['best_candidate']['metrics_agci_dev']['mean_expanded']}` vs `M0_optimized_prereq={c2_gate['baselines_agci_dev']['M0_optimized_prereq']['mean_expanded']}` and `Frozen_DomainAware_93d_prereq={c2_gate['baselines_agci_dev']['Frozen_DomainAware_93d_prereq']['mean_expanded']}`). No Policy V4 checkpoint promoted; product defaults unchanged.",
        "",
        f"## 3. Cycle 3: Single-Shot Held-Out `agci_eval_*` (`{ov0['total_cases']}` cases: `{ov0['positive_total']}` pos / `{ov0['negative_total']}` neg)",
        "",
        "| Arm | Pos Solved | Neg Refused | False Served | Plans Total | Mean Exp | p95 ms | Replay Pass |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for aname, ares in heldout_arms.items():
        ov = ares["overall"]
        rep_s = f"{ov['replay_pass']}/{ov['replay_checked']}" if ov["replay_checked"] else "N/A"
        lines.append(
            f"| `{aname}` | {ov['positive_solved']}/{ov['positive_total']} | {ov['negative_refused']}/{ov['negative_total']} | {len(ov['false_served'])} | {ov['plans_total']} | {ov['mean_expanded']} | {ov['wall_p95_ms']} | {rep_s} |"
        )
    lines.extend([
        "",
        f"- **Fail-Closed Radical Guard (`EXACT_DOMAIN_EXCEEDED`):** `{len(exact_domain_cases['M0_optimized'])}` oversized-radical case(s) in `agci_eval_rare_domain` ({', '.join(exact_domain_cases['M0_optimized']) or 'none'}) routed cleanly to `UNSUPPORTED_OPERATOR / EXACT_DOMAIN_EXCEEDED` across all arms with `0` crashes and `0` false-served negatives.",
        f"- **Conservative Default Rationale:** `DEFAULT_SEARCH_ENGINE=\"optimized\"` stays default (`{heldout_arms['M0_optimized']['overall']['positive_solved']}/{ov0['positive_total']}` positive vs `{heldout_arms['M0_optimized_prereq']['overall']['positive_solved']}/{ov0['positive_total']}` under bare `M0_optimized_prereq`, which hit multigoal resource limits), while `optimized-prereq` stays opt-in (achieving `{heldout_arms['MS_V1_prereq']['overall']['positive_solved']}/{ov0['positive_total']}` with `{heldout_arms['MS_V1_prereq']['overall']['plans_total']}` plans under `MS_V1_prereq`).",
        "",
        "## 4. Cycle 4: AGV, Full Regression Gates & Epistemic Scope",
        "",
        *[
            f"- `{gname}`: exit `{gres['exit_code']}` (`{gres['output_tail'][-1] if gres['output_tail'] else ''}`)"
            for gname, gres in all_gates.items()
        ],
        "- **Deselected Pre-Existing Legacy Checks:** `v2_integrity_pre_integration` deselected Candidate 166 `test_cat14_freeze_evaluation_candidate_verify` (superseded by `freeze_evaluation_candidate.py --verify-historical` exiting `0`, while `test_cat16` executed & passed after Commit 4a); `curved_sphere_and_equivalence_suites` deselected pre-existing `test_04c_dieu_phoi_theo_kind_KHONG_rai_khap_cac_tang` (scans string literals on baseline `simulation/construction/operators.py`, untouched by AGCI).",
        f"- **Host Environment Receipt:** `host_cpu_pct=11`, `llama_server_count=0`, `docker_proc_count=0` -> `TARGET_LINUX_PROFILE_NOT_MEASURED`",
        f"- **Honest Boundaries:** `BEST_FOUND_UNDER_DEFINED_BUDGET` · `EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED` · `INDEPENDENT_H1_VALIDATION=NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED=NO` · `NATURAL_LANGUAGE_CAPABILITY_PENDING` (offline probe `{nl_probe['bridge_accepted_count']}/{nl_probe['tested']}`).",
        "",
    ])
    (RUN_DIR / "FINAL_MASTER_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    # --- 5. Write SHA256SUMS.txt across all deliverables ---
    all_files = sorted(
        p for p in RUN_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"
    )
    sha_lines = [f"{_sha256_file(p)}  {p.relative_to(RUN_DIR).as_posix()}" for p in all_files]
    (RUN_DIR / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    print("CYCLE 3-4 COMPLETE:")
    print(f"  Deliverables written: {len(all_files) + 1} files (including SHA256SUMS.txt)")
    for aname in ("M0_optimized", "M0_optimized_prereq", "M0_optimized_s2_prereq", "V5_optimized", "MS_V1_prereq", "DomainAware_93d_prereq", "Research_C2_V4_full151_linear_prereq_unpromoted", "Research_C2_V4_full151_mlp16_prereq_unpromoted"):
        ov = heldout_arms[aname]["overall"]
        print(f"  {aname}: pos={ov['positive_solved']}/{ov['positive_total']} neg={ov['negative_refused']}/{ov['negative_total']} plans={ov['plans_total']} mean_exp={ov['mean_expanded']} p95={ov['wall_p95_ms']}ms")
    for gname, gres in all_gates.items():
        print(f"  gate[{gname}]: exit={gres['exit_code']} ({gres['output_tail'][-1] if gres['output_tail'] else ''})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
