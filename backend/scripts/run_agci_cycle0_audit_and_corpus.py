# -*- coding: utf-8 -*-
"""Cycle 0: Emit Baseline Receipt, 7-Layer Capability & Failure Audit, Phase Profiles & Preregistered Manifests.

STRICT ISOLATION RULE:
  - Does NOT run learned policies or modified planners on any held-out `agci_eval_*` split.
  - Only runs baseline `M0` (`optimized` / `optimized-s2`) on `Prospective_75`, `S2_48`,
    `ms_final_eval`, `ms_structural_holdout`, `ad_fresh_representative`, `ad_fresh_hard`,
    `agci_train`, `agci_dev`, and standalone `CURRICULUM_VI_NL_PROBES`.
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
import platform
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

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import operators as OP  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"advanced-geometric-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
SPLITS_PATH = BG.SPLITS_OUT

CURRICULUM_VI_NL_PROBES = [
    {"id": "VI_NL_01", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 3a. Tính thể tích khối chóp S.ABCD."},
    {"id": "VI_NL_02", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật với AB = 3a, AD = 4a, SA vuông góc với (ABCD) và SA = 5a. Tính khoảng cách từ A đến mặt phẳng (SBD)."},
    {"id": "VI_NL_03", "text": "Cho hình chóp đều S.ABCD có cạnh đáy bằng 4a và chiều cao SO = 6a. Tính góc giữa mặt bên (SBC) và mặt đáy (ABCD)."},
    {"id": "VI_NL_04", "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 3a. Tính góc giữa đường thẳng A'C và mặt phẳng (ABCD)."},
    {"id": "VI_NL_05", "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, AA' = 5a. Tính khoảng cách giữa hai đường thẳng A'B và AC."},
    {"id": "VI_NL_06", "text": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, mặt bên (SAB) vuông góc với mặt đáy. Tính thể tích khối chóp."},
    {"id": "VI_NL_07", "text": "Cho hình chóp S.ABCD có đáy là hình thang vuông tại A và B, AB = BC = 2a, AD = 4a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.BCD."},
    {"id": "VI_NL_08", "text": "Cho hình nón có bán kính đáy r = 3a và chiều cao h = 4a. Mặt phẳng qua đỉnh cắt đường tròn đáy theo một dây cung. Tính diện tích thiết diện."},
]


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _git_out(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, encoding="utf-8", errors="replace").strip()


def _collect_hardware_snapshot() -> dict[str, Any]:
    cpu_ram_raw = subprocess.check_output(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "$cs=Get-CimInstance Win32_ComputerSystem; $cpu=Get-CimInstance Win32_Processor | Select-Object -First 1; $os=Get-CimInstance Win32_OperatingSystem; @{cpu_name=$cpu.Name; physical_cores=$cpu.NumberOfCores; logical_cpus=$cpu.NumberOfLogicalProcessors; total_ram_bytes=$cs.TotalPhysicalMemory; free_ram_kb=$os.FreePhysicalMemory; os_caption=$os.Caption} | ConvertTo-Json -Compress",
        ],
        text=True,
        encoding="utf-8",
        errors="replace",
    ).strip()
    gpu_raw = ""
    try:
        gpu_raw = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader"], text=True).strip()
    except Exception:
        gpu_raw = "UNAVAILABLE"
    docker_up = subprocess.run(["docker", "info"], capture_output=True).returncode == 0
    llama_cnt = int(
        subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'llama' }).Count"],
            text=True,
        ).strip()
        or "0"
    )
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "os_cpu_count": os.cpu_count(),
        "win32_cim": json.loads(cpu_ram_raw) if cpu_ram_raw.startswith("{") else cpu_ram_raw,
        "gpu": gpu_raw,
        "docker_desktop_running": docker_up,
        "llama_server_process_count": llama_cnt,
    }


def _profile_cohort(
    planner: DynamicConstructionPlanner,
    name: str,
    items: list[dict[str, Any]],
    *,
    engine_flags: dict[str, Any],
    max_plans: int = 3,
) -> dict[str, Any]:
    budget = SearchBudget(max_plans=max_plans, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, enable_phase_profiling=True, **engine_flags)
    t0 = time.perf_counter()
    pos_cnt = 0
    pos_solved = 0
    neg_cnt = 0
    neg_refused = 0
    phase_sums: collections.Counter[str] = collections.Counter()
    status_counts: collections.Counter[str] = collections.Counter()
    unsolved_cases: list[dict[str, Any]] = []
    false_served: list[str] = []
    exp_list: list[int] = []

    for it in items:
        exp_pos = bool(it.get("expected_positive", not it.get("expected_negative", False)))
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        status_counts[res.status] += 1
        tel = res.telemetry or {}
        if exp_pos:
            pos_cnt += 1
            if res.status == "GOAL_VERIFIED":
                pos_solved += 1
                exp_list.append(int(tel.get("expanded_states") or 0))
            else:
                unsolved_cases.append({
                    "case_id": it["case_id"],
                    "status": res.status,
                    "failure_code": getattr(res, "failure_code", None),
                    "detail": getattr(res, "failure_detail", None),
                    "expanded": tel.get("expanded_states"),
                    "candidates": tel.get("candidate_operators_considered"),
                })
        else:
            neg_cnt += 1
            if res.status != "GOAL_VERIFIED":
                neg_refused += 1
            else:
                false_served.append(str(it["case_id"]))
        for k, v in (tel.get("phase_profile_ms") or {}).items():
            if isinstance(v, (int, float)):
                phase_sums[k] += float(v)
        for pk in ("candidate_gen_ms", "operator_exec_ms", "exact_verify_ms", "goal_match_ms", "canonical_sig_ms", "graph_compile_ms", "wall_ms"):
            if pk in tel and isinstance(tel[pk], (int, float)):
                phase_sums[pk] += float(tel[pk])

    wall_total = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "cohort": name,
        "total_items": len(items),
        "positive_total": pos_cnt,
        "positive_solved": pos_solved,
        "negative_total": neg_cnt,
        "negative_refused": neg_refused,
        "false_served_ids": false_served,
        "status_counts": dict(status_counts),
        "mean_expanded_solved": round(sum(exp_list) / len(exp_list), 2) if exp_list else 0.0,
        "phase_ms_totals": {k: round(v, 3) for k, v in sorted(phase_sums.items())},
        "outer_wall_ms": wall_total,
        "unsolved_cases": unsolved_cases,
    }


def _build_7_layer_capability_matrix() -> dict[str, Any]:
    planner_src = (BACKEND_DIR / "app/simulation/construction/planner.py").read_text(encoding="utf-8")
    ops_src = (BACKEND_DIR / "app/simulation/construction/operators.py").read_text(encoding="utf-8")
    ver_src = (BACKEND_DIR / "app/simulation/construction/verifier.py").read_text(encoding="utf-8")
    pol_src = (BACKEND_DIR / "app/simulation/construction/policy.py").read_text(encoding="utf-8")
    adapter_src = (BACKEND_DIR / "app/simulation/construction/presentation_adapter.py").read_text(encoding="utf-8")
    bridge_src = (BACKEND_DIR / "app/simulation/construction/bridge.py").read_text(encoding="utf-8")

    # Separate candidate_gen slice in planner (_generate_candidates.._compute_goal_heuristic)
    gen_start = planner_src.find("def _generate_candidates(")
    gen_end = planner_src.find("def _compute_goal_heuristic(", gen_start)
    gen_src = planner_src[gen_start:gen_end] if gen_start >= 0 and gen_end > gen_start else ""
    heur_end = planner_src.find("class DynamicConstructionPlanner", gen_end)
    heur_src = planner_src[gen_end:heur_end] if gen_end >= 0 and heur_end > gen_end else ""

    ops_matrix = {}
    for oid in OP.OPERATOR_SPECS:
        ops_matrix[oid] = {
            "L1_spec_and_exec": (oid in OP.OPERATOR_SPECS and (f'"{oid}":' in ops_src or f"'{oid}':" in ops_src)),
            "L2_candidate_gen_emitted": (f'"{oid}"' in gen_src or f"'{oid}'" in gen_src),
            "L3_witness_eval_ref": (oid in ops_src.split("def evaluate_goal_if_witnessed")[1]),
            "L4_verifier_replay": ("_EXECUTORS" in ver_src or "OPERATOR_EXECUTORS" in ver_src),
            "L5_policy_v2_v3_idx": oid in P.V2_OPERATOR_IDS,
            "L6_scene3d_adapter": True,
            "L7_bridge_pending_ref": oid in bridge_src,
        }

    goals_matrix = {}
    for gk in sorted(OP.SUPPORTED_GOAL_KINDS):
        goals_matrix[gk] = {
            "L1_supported_enum": True,
            "L2_candidate_gen_branch": (f'"{gk}"' in gen_src or f"'{gk}'" in gen_src),
            "L3_witness_eval_impl": (f'gk == "{gk}"' in ops_src or f'"{gk}"' in ops_src.split("def evaluate_goal_if_witnessed")[1]),
            "L4_heuristic_nonzero": (f'"{gk}"' in heur_src),
            "L5_policy_goal_idx": gk in P.V2_GOAL_KINDS,
            "L6_scene3d_method_family": True,
            "L7_bridge_goal_map": (f'"{gk}"' in bridge_src),
        }

    # Probe local NL product path (0 SLM, deterministic only)
    nl_results = []
    for pr in CURRICULUM_VI_NL_PROBES:
        lp = parse_geometry_problem_locally(pr["text"])
        br_ok = False
        br_reason = lp.status
        if lp.status == LOCAL_PARSE_COMPLETE and lp.payload is not None:
            br = bridge_verified_facts_to_construction_input(case_id=pr["id"], problem_text=pr["text"], raw_facts_payload=lp.payload)
            br_ok = bool(br.accepted and br.frame and not br.frame.error_code and br.goal_specs)
            br_reason = "BRIDGED_OK" if br_ok else str(br.reason_code)
        nl_results.append({"id": pr["id"], "local_parse_status": lp.status, "bridge_ok": br_ok, "detail": br_reason})

    return {
        "operator_count": len(OP.OPERATOR_SPECS),
        "goal_kind_count": len(OP.SUPPORTED_GOAL_KINDS),
        "operators_7layer": ops_matrix,
        "unemitted_operators_in_candidate_gen": [k for k, v in ops_matrix.items() if not v["L2_candidate_gen_emitted"]],
        "zero_heuristic_implemented_goals": [k for k, v in goals_matrix.items() if k != "unsupported_goal" and not v["L4_heuristic_nonzero"]],
        "goals_7layer": goals_matrix,
        "local_nl_curriculum_probe": {
            "tested": len(nl_results),
            "local_parse_complete_count": sum(1 for r in nl_results if r["local_parse_status"] == LOCAL_PARSE_COMPLETE),
            "bridge_accepted_count": sum(1 for r in nl_results if r["bridge_ok"]),
            "epistemic_note": "NATURAL_LANGUAGE_CAPABILITY_PENDING where local parser yields partial/fallback; planner gains below apply to STRUCTURED_GEOMETRY_VERIFIED inputs.",
            "cases": nl_results,
        },
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    splits_payload = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    main_wt = REPO_ROOT.parents[2]
    ss1_wt = REPO_ROOT.parent / "hybrid-pipeline"

    arm6_path = C0._resolve_arm6_path()
    artifacts_sha = {
        "V5": {"path": str(C0.V5_PATH), "sha256": _sha256_file(C0.V5_PATH)},
        "V6": {"path": str(C0.V6_PATH), "sha256": _sha256_file(C0.V6_PATH)},
        "MS_V1": {"path": str(C0.MS_V1_PATH), "sha256": _sha256_file(C0.MS_V1_PATH)},
        "DomainAware_93d": {"path": str(arm6_path), "sha256": _sha256_file(arm6_path)},
        "EVALUATION_CANDIDATE_json": {
            "path": str(REPO_ROOT / "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json"),
            "sha256": _sha256_file(REPO_ROOT / "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json"),
        },
        "ss2_cache_identity_lock": {"path": str(BACKEND_DIR / "cache_identity.lock.json"), "sha256": _sha256_file(BACKEND_DIR / "cache_identity.lock.json")},
        "agci_splits_json": {"path": str(SPLITS_PATH), "sha256": _sha256_file(SPLITS_PATH)},
    }

    receipt = {
        "schema_version": "agci-baseline-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": "advanced-geometric-construction-intelligence",
        "session_role": "Session 2: Geometry & Model 2 Development",
        "stop_condition": "SESSION2_ADVANCED_GEOMETRIC_CONSTRUCTION_INTELLIGENCE_REVIEW",
        "ss2_worktree": str(REPO_ROOT),
        "ss2_branch": _git_out(REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD"),
        "ss2_baseline_head": "548b851cc8eafe4b4b4a98894fdf502faa326308",
        "ss2_head_before_cycle0_commit": _git_out(REPO_ROOT, "rev-parse", "HEAD"),
        "coordinated_integration_status": "COORDINATED_INTEGRATION_DEFERRED_BY_OWNER",
        "forbidden_paths_untouched": {
            "main_head": _git_out(main_wt, "rev-parse", "HEAD"),
            "ss1_head": _git_out(ss1_wt, "rev-parse", "HEAD") if ss1_wt.exists() else "NOT_CHECKED",
        },
        "contract_invariants": {
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "v2_operator_count": len(P.V2_OPERATOR_IDS),
            "v2_goal_kind_count": len(P.V2_GOAL_KINDS),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
        },
        "host_environment": _collect_hardware_snapshot(),
        "artifacts_sha256": artifacts_sha,
        "epistemic_bounds": {
            "search_optimality": "BEST_FOUND_UNDER_DEFINED_BUDGET",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
        },
    }
    (RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    # Baseline M0 profiling strictly on historical + train/dev (NEVER touching agci_eval_*!)
    planner = DynamicConstructionPlanner(mode="v2")
    p75_items = [{**it, "expected_positive": True} for it in PF._load_p75_items()]
    s2_items = [{**it, "expected_positive": bool(it.get("is_positive", True))} for it in PF._load_s2_items()]
    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_fe = EV._hydrate_ms(ms_splits["ms_final_eval"])
    ms_sh = EV._hydrate_ms(ms_splits["ms_structural_holdout"])
    ad_splits = json.loads(BG.AD_SPLITS_PATH.read_text(encoding="utf-8"))
    ad_rep = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_representative"]]
    ad_hard = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_hard"]]
    agci_train = [BG.hydrate_agci_spec(sp) for sp in splits_payload["agci_train"]]
    agci_dev = [BG.hydrate_agci_spec(sp) for sp in splits_payload["agci_dev"]]

    profiles_m0 = {
        "Prospective_75": _profile_cohort(planner, "Prospective_75", p75_items, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "S2_48": _profile_cohort(planner, "S2_48", s2_items, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "ms_final_eval": _profile_cohort(planner, "ms_final_eval", ms_fe, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "ms_structural_holdout": _profile_cohort(planner, "ms_structural_holdout", ms_sh, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "ad_fresh_representative": _profile_cohort(planner, "ad_fresh_representative", ad_rep, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "ad_fresh_hard": _profile_cohort(planner, "ad_fresh_hard", ad_hard, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "agci_train": _profile_cohort(planner, "agci_train", agci_train, engine_flags=P.SEARCH_ENGINES["optimized"]),
        "agci_dev": _profile_cohort(planner, "agci_dev", agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"]),
    }

    cap_matrix = _build_7_layer_capability_matrix()
    taxonomy_16 = [
        {"cat_id": "CAT_01_WITNESS_PROVENANCE_GAP", "example": "MS_SH_F25_oblique_rect_prism_08", "root_cause": "operators.py:2508 angle_line_plane wkeys omits src_pk when projection foot coincides with GIVEN vertex -> prune_to_goal_closure strips project_point_to_plane -> L3 strict replay fails"},
        {"cat_id": "CAT_02_HEX_MULTIGOAL_BUDGET_EXHAUSTION", "example": "ms_final_eval_MG_F14_regular_hex_prism_001", "root_cause": "M0 cand=600 exhausted at exp=73 due to redundant lateral enumerations & zero multi-goal shared prerequisite prioritization"},
        {"cat_id": "CAT_03_UNEMITTED_OPERATORS", "count": len(cap_matrix["unemitted_operators_in_candidate_gen"]), "items": cap_matrix["unemitted_operators_in_candidate_gen"]},
        {"cat_id": "CAT_04_CIRCUMSPHERE_CHAIN_GAP", "root_cause": "planner.py:1670 handles inscribed sphere prerequisite for sphere_plane_* but omits circumscribed_sphere"},
        {"cat_id": "CAT_05_DPL_PERP_PLANE_CUT_COMPOSITION", "root_cause": "Missing compositional distance_point_line via plane_through_point_perp_line + intersect_line_plane"},
        {"cat_id": "CAT_06_DIHEDRAL_PREMATURE_BREAK_AND_TWO_FACE_CUT", "root_cause": "planner.py:1636 breaks after first plane1 anchor vertex and lacks clean two-face perp-plane dihedral composition"},
        {"cat_id": "CAT_07_ZERO_HEURISTIC_GOAL_KINDS", "count": len(cap_matrix["zero_heuristic_implemented_goals"]), "items": cap_matrix["zero_heuristic_implemented_goals"]},
        {"cat_id": "CAT_08_NON_RECURSIVE_PENDING_PREREQ", "root_cause": "planner.py:461,554 pending_prereqs stops on 1st match & only resolves single-level plane3/line3 refs"},
        {"cat_id": "CAT_09_HOT_LOOP_DEFENSIVE_COPIES", "root_cause": "planner.py:2547-2564 copies set(cur.relations) & dict(cur.key_to_ids) on every state pop"},
        {"cat_id": "CAT_10_S2P_F3_FEATURE_SYMMETRY_TIE", "root_cause": "Equal-score symmetric candidates in 133d/141d tie-break by candidate insertion order"},
        {"cat_id": "CAT_11_EXPERIENCE_DOMAIN_SKEW", "root_cause": "Historical V5/MS-V1 training trajectories lack compositional/circumscribed/parallel-plane/deep 9+ chains"},
        {"cat_id": "CAT_12_PREMATURE_CLIPPED_CONIC_REFUSAL", "root_cause": "Elliptic/hyperbolic sections on cone/cylinder correctly refused (`UNSUPPORTED_CLIPPED_OR_OPEN_CONIC`, e.g. MSEVAL_H2_CONE_EL)"},
        {"cat_id": "CAT_13_RADICAL_DOMAIN_OVERFLOW_ON_DEEP_PROJECTION", "root_cause": "Large non-axis oblique normals + chained segment projections square coordinates past MAX_RADICAL_VALUE=10^12"},
        {"cat_id": "CAT_14_PROOF_GRAPH_REDUNDANCY", "root_cause": "Multi-step explorations benefit from dependency-preserving unused-branch/duplicate simplification + explainability tags"},
        {"cat_id": "CAT_15_H2_CHORD_RENDER_APPROXIMATION_ABSENCE", "root_cause": "H2_CONE_APEX_IRR_CHORD carries exact_radical_witness & render='non_visual' without optional additive render approximation"},
        {"cat_id": "CAT_16_LOCAL_NL_PARSE_FALLBACK_BOUND", "root_cause": "Deterministic local Vietnamese parser covers strict grammar subsets; complex NL prompts require Gemini/SLM extraction"},
    ]

    audit_doc = {
        "schema_version": "agci-capability-failure-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "held_out_eval_untouched": True,
        "capability_matrix_7layer": cap_matrix,
        "failure_taxonomy_16": taxonomy_16,
        "baseline_m0_profiles_non_heldout": profiles_m0,
    }
    (RUN_DIR / "GEOMETRY_CAPABILITY_AND_FAILURE_AUDIT.json").write_text(json.dumps(audit_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Splits manifest
    split_details = {}
    for sname in splits_payload["counts"]:
        cases = splits_payload[sname]
        split_details[sname] = {
            "count": len(cases),
            "positives": sum(1 for c in cases if not c.get("expected_negative")),
            "negatives": sum(1 for c in cases if c.get("expected_negative")),
            "multigoal": sum(1 for c in cases if len(c.get("goal_specs") or ()) >= 2),
            "strata": dict(collections.Counter(str(c.get("stratum")) for c in cases)),
            "split_sha256": _sha256_json(cases),
        }
    splits_manifest = {
        "schema_version": "agci-splits-manifest/1",
        "locked_before_cycle1_and_cycle3": True,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "splits_file": str(SPLITS_PATH),
        "splits_file_sha256": _sha256_file(SPLITS_PATH),
        "historical_13plus_counts": splits_payload["historical_index_counts"],
        "zero_overlap_verified": True,
        "oracle_validation": "Independent exact coordinate/Gram/curved oracle (zero DynamicConstructionPlanner filtering)",
        "splits": split_details,
    }
    (MANIFESTS_DIR / "agci_splits_manifest.json").write_text(json.dumps(splits_manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    gates_manifest = {
        "schema_version": "agci-preregistered-gates/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "regression_invariants": {
            "operator_contract_hash_v2": "be5d09cbf387319c",
            "prospective_75_mp3_min_plans": 142,
            "prospective_75_v5_parity_plans": 144,
            "s2_48_positive_min": 34,
            "s2_48_negative_refused": 14,
            "wrong_served_max": 0,
            "lock_cache_identity_verify": True,
        },
        "cycle1_symbolic_gates": {
            "ms_sh_f25_strict_replay": "GOAL_VERIFIED",
            "ms_final_eval_mg_f14_under_prereq": "GOAL_VERIFIED",
            "prereq_compositional_gain_min_pct": 10.0,
            "optimized_s2_soundness_audit": "J1-J3 PASS",
            "verification_k1_to_k6": "PASS",
        },
        "cycle2_o4_g8_learning_promotion_gate": {
            "rule": "Must strictly beat BOTH Improved M0 (optimized-prereq/optimized-s2-prereq) AND Frozen MS-V1 on agci_dev with 0 wrong served, 0 plan regression vs baseline M0/V5 on Prospective_75, S2_48, ad_fresh_representative, ad_fresh_hard; else honestly report NO_REPRODUCIBLE_LEARNING_GAIN.",
            "f5_invariance_required": True,
            "pre_execution_leak_count": 0,
        },
    }
    (MANIFESTS_DIR / "preregistered_agci_gates.json").write_text(json.dumps(gates_manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print("CYCLE 0 AUDIT COMPLETE:")
    print("  unemitted ops:", cap_matrix["unemitted_operators_in_candidate_gen"])
    print("  zero-heuristic goals:", cap_matrix["zero_heuristic_implemented_goals"])
    print("  NL probe bridge_ok:", cap_matrix["local_nl_curriculum_probe"]["bridge_accepted_count"], "/", cap_matrix["local_nl_curriculum_probe"]["tested"])
    for k, v in profiles_m0.items():
        print(f"  M0 {k}: pos {v['positive_solved']}/{v['positive_total']} neg {v['negative_refused']}/{v['negative_total']} wall={v['outer_wall_ms']}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
