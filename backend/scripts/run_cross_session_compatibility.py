# -*- coding: utf-8 -*-
"""Cycle 3 Step 2: Cross-Session Contract Compatibility, Registry Audit & Product Route Matrix.

Executes read-only checks against MAIN & SS1_WT and offline compatibility probes (ALLOW_LIVE_AI=0)
against SS2_WT, emitting:
  - docs/evaluation/geometry/runs/model2-integration-runtime-qualification/CROSS_SESSION_CONTRACT_COMPATIBILITY.json
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["PYTHONUTF8"] = "1"
sys.dont_write_bytecode = True

BASE_CLEAN_ENV: dict[str, str] = {
    k: v
    for k, v in os.environ.items()
    if not k.startswith("AXO_")
}

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = Path(r"D:\Documents\projects\algo-sim")
SS1_WT = MAIN_REPO / ".superpowers/worktrees/model1-development-optimization"
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai import adapter4_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.main import CACHE_VERSION, ROUTE_D_CACHE_POLICY, _effective_route_d_cache_policy  # noqa: E402
from app.runtime_identity import semantic_environment_hash  # noqa: E402
from app.simulation.construction import integration as ITG  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.geometry_functions import registry as REG  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import evaluate_closed_loop_geometry_quality as GQ  # noqa: E402
import run_model2_qualification_cycle0_1 as C01  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"model2-integration-runtime-qualification", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
C166_HEAD = "2864d1fb58693e8dac55649ab5af25cd405be6ff"

NEW_DYNAMIC_OPS = (
    "op.sphere_plane_intersection",
    "op.sphere_plane_tangency",
    "op.curved_solid_plane_section",
    "op.inscribed_sphere_polyhedron",
)


def _restore_env() -> None:
    for k in list(os.environ.keys()):
        if k.startswith("AXO_"):
            os.environ.pop(k, None)
    os.environ.update(BASE_CLEAN_ENV)


def _git_readonly_audit(path: Path) -> dict[str, Any]:
    head = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    br = subprocess.check_output(["git", "-C", str(path), "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    st = subprocess.check_output(["git", "-C", str(path), "status", "-s"], text=True).splitlines()
    app_diff = subprocess.check_output(
        ["git", "-C", str(path), "diff", "--name-only", f"{C166_HEAD}..HEAD", "--", "backend/app"],
        text=True,
    ).splitlines()
    all_diff = subprocess.check_output(
        ["git", "-C", str(path), "diff", "--name-only", f"{C166_HEAD}..HEAD"],
        text=True,
    ).splitlines()
    return {
        "path": str(path),
        "branch": br,
        "head": head,
        "dirty_count": len(st),
        "backend_app_changed_since_c166": app_diff,
        "all_files_changed_since_c166_count": len(all_diff),
    }


def main() -> int:
    baseline_rec = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))
    art_93d = baseline_rec["preserved_policy_artifacts"]["DomainAware_93d"]

    # 1. Worktree git + cache lock audit
    main_git = _git_readonly_audit(MAIN_REPO)
    ss1_git = _git_readonly_audit(SS1_WT)
    ss2_git = _git_readonly_audit(REPO_ROOT)
    app_overlap_ss1_ss2 = sorted(set(ss1_git["backend_app_changed_since_c166"]) & set(ss2_git["backend_app_changed_since_c166"]))
    app_overlap_main_ss2 = sorted(set(main_git["backend_app_changed_since_c166"]) & set(ss2_git["backend_app_changed_since_c166"]))

    ss1_lock = json.loads((SS1_WT / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    ss2_lock = json.loads((REPO_ROOT / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    comp_keys = sorted(set(ss1_lock.get("components", {})) | set(ss2_lock.get("components", {})))
    comp_diff = {
        k: {
            "ss1": ss1_lock.get("components", {}).get(k),
            "ss2": ss2_lock.get("components", {}).get(k),
            "identical": ss1_lock.get("components", {}).get(k) == ss2_lock.get("components", {}).get(k),
        }
        for k in comp_keys
    }

    # 2. Shared registry.py audit for the 4 new Dynamic Construction operators
    reg_src = (REPO_ROOT / "backend/app/simulation/geometry_functions/registry.py").read_text(encoding="utf-8")
    reg_keys = sorted(getattr(REG, "REGISTRY", {}).keys())
    reg_audit = {}
    for op_id in NEW_DYNAMIC_OPS:
        short = op_id.split(".", 1)[1]
        reg_audit[op_id] = {
            "in_registry_mapping": op_id in reg_keys or short in reg_keys,
            "present_in_registry_py_source": (op_id in reg_src) or (short in reg_src),
        }

    # 3. Cache namespace isolation across profiles + default V5 parity
    _restore_env()
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
    os.environ.pop("AXO_MODEL2_POLICY_PROFILE", None)
    default_suffix = ITG.dynamic_cache_policy_suffix()
    default_effective_policy = _effective_route_d_cache_policy()
    os.environ["AXO_MODEL2_POLICY_PROFILE"] = "v5_shipped"
    v5_explicit_suffix = ITG.dynamic_cache_policy_suffix()
    os.environ["AXO_MODEL2_POLICY_PROFILE"] = "ms_v1_scoped"
    ms_v1_suffix = ITG.dynamic_cache_policy_suffix()
    os.environ["AXO_MODEL2_POLICY_PROFILE"] = "domain_aware_93d_scoped_cap8"
    os.environ["AXO_MODEL2_POLICY_PATH"] = str(art_93d["path"])
    os.environ["AXO_MODEL2_POLICY_SHA256"] = str(art_93d["sha256"])
    d93_suffix = ITG.dynamic_cache_policy_suffix()
    os.environ.pop("AXO_MODEL2_POLICY_PATH", None)
    os.environ.pop("AXO_MODEL2_POLICY_SHA256", None)
    os.environ["AXO_MODEL2_POLICY_PROFILE"] = "unknown_invalid_profile"
    invalid_suffix = ITG.dynamic_cache_policy_suffix()
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
    off_suffix = ITG.dynamic_cache_policy_suffix()
    _restore_env()

    # 4. End-to-end product route (`adapter4_route.run_typed_fact_next_v2_route`) across solvable + multigoal + refusal + fault
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    vi = QS._load_vietnamese_138(BACKEND_DIR)
    solv_cases = []
    for c in vi:
        if bool(c.get("expect_refused")) or (c.get("expect") or {}).get("expect_refused"):
            continue
        pr = parse_geometry_problem_locally(c["text"])
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            solv_cases.append({"case_id": c["id"], "kind": "solvable", "text": c["text"], "payload": pr.payload.model_dump() if hasattr(pr.payload, "model_dump") else pr.payload})
        if len(solv_cases) >= 6:
            break

    # Multi-goal product text cases
    mg_texts = [
        ("P3G11_MG", "Cho tứ diện đều ABCD có cạnh bằng 2. Tính thể tích khối tứ diện ABCD và khoảng cách từ D đến mặt phẳng (ABC)."),
        *[
            (c["id"], c["text"])
            for c in vi
            if " và " in c["text"] and not (bool(c.get("expect_refused")) or (c.get("expect") or {}).get("expect_refused"))
        ][:3],
    ]
    for cid, txt in mg_texts:
        pr = parse_geometry_problem_locally(txt)
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None and not any(x["case_id"] == cid for x in solv_cases):
            solv_cases.append({"case_id": cid, "kind": "solvable_multigoal", "text": txt, "payload": pr.payload.model_dump() if hasattr(pr.payload, "model_dump") else pr.payload})

    ref_cases = []
    for c in vi:
        if not (bool(c.get("expect_refused")) or (c.get("expect") or {}).get("expect_refused")):
            continue
        pr = parse_geometry_problem_locally(c["text"])
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            ref_cases.append({"case_id": c["id"], "kind": "refusal_negative", "text": c["text"], "payload": pr.payload.model_dump() if hasattr(pr.payload, "model_dump") else pr.payload})
        if len(ref_cases) >= 5:
            break

    all_route_cases = solv_cases + ref_cases
    profile_configs = [
        {"id": "off", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "off"}},
        {"id": "v5_shipped", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "v5_shipped"}},
        {"id": "ms_v1_scoped", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "ms_v1_scoped"}},
        {"id": "domain_aware_93d_scoped_cap8", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "domain_aware_93d_scoped_cap8", "AXO_MODEL2_POLICY_PATH": str(art_93d["path"]), "AXO_MODEL2_POLICY_SHA256": str(art_93d["sha256"])}},
        {"id": "fault_unknown_profile", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "nonexistent_profile_x"}},
        {"id": "fault_bad_sha", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "v5_shipped", "AXO_MODEL2_POLICY_SHA256": "0" * 64}},
        {"id": "fault_missing_path", "env": {"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline", "AXO_MODEL2_ADVISOR_MODE": "trained_policy", "AXO_MODEL2_POLICY_PROFILE": "v5_shipped", "AXO_MODEL2_POLICY_PATH": "app/simulation/construction/policy_artifacts/does_not_exist.json"}},
    ]

    route_matrix: dict[str, list[dict[str, Any]]] = {}
    for pcfg in profile_configs:
        rows = []
        _restore_env()
        os.environ.update(pcfg["env"])
        try:
            for item in all_route_cases:
                kq = adapter4_route.run_typed_fact_next_v2_route(item["payload"])
                resp = adapter4_route.build_adapter4_response(kq, item["text"])
                env_ = resp["envelope"]
                dc = env_.get("dynamic_construction") or {}
                m2 = dc.get("model2_policy") or {}
                alt = env_.get("alternative_plans") or []
                rows.append({
                    "case_id": item["case_id"],
                    "kind": item["kind"],
                    "route_d_status": resp["route_d"]["status"],
                    "route_d_error_code": resp["route_d"].get("error_code"),
                    "route_d_answers": resp["route_d"].get("answers"),
                    "dc_attached": ("dynamic_construction" in env_) and (dc.get("status") is None),
                    "answer_agreement": dc.get("answer_agreement"),
                    "plans_count": len(alt),
                    "plan_answers": [p.get("answer") for p in alt],
                    "m2_profile": m2.get("profile"),
                    "m2_loaded": m2.get("loaded"),
                    "m2_load_failure": m2.get("load_failure"),
                    "m2_fallback_classification": m2.get("fallback_classification"),
                    "m2_policy_calls": m2.get("policy_calls"),
                })
        finally:
            _restore_env()
        route_matrix[pcfg["id"]] = rows

    # Assert strict compatibility invariants
    off_rows = route_matrix["off"]
    solv_cnt = len(solv_cases)
    solv_all_served = all(
        r["route_d_status"] == "SERVED" and r["dc_attached"] and r["answer_agreement"] == "EQUIVALENT"
        for pid in ("off", "v5_shipped", "ms_v1_scoped", "domain_aware_93d_scoped_cap8")
        for r in route_matrix[pid][:solv_cnt]
    )
    ref_all_untouched = all(
        r["route_d_status"] == off_r["route_d_status"]
        and r["route_d_error_code"] == off_r["route_d_error_code"]
        and not r["dc_attached"]
        for pid in ("v5_shipped", "ms_v1_scoped", "domain_aware_93d_scoped_cap8", "fault_unknown_profile", "fault_bad_sha", "fault_missing_path")
        for r, off_r in zip(route_matrix[pid][solv_cnt:], off_rows[solv_cnt:])
    )
    authority_answers_untouched = all(
        r["route_d_status"] == off_r["route_d_status"] and r["route_d_answers"] == off_r["route_d_answers"]
        for pid in route_matrix
        for r, off_r in zip(route_matrix[pid], off_rows)
    )
    fault_m0_identical = all(
        r["plan_answers"] == off_r["plan_answers"]
        and r["m2_loaded"] is False
        and r["m2_fallback_classification"] == "ARTIFACT_FALLBACK"
        and r["m2_policy_calls"] == 0
        for pid in ("fault_unknown_profile", "fault_bad_sha", "fault_missing_path")
        for r, off_r in zip(route_matrix[pid][:solv_cnt], off_rows[:solv_cnt])
    )

    # 5. Direct H1/H2/H3 probes (including H2_CONE_APEX_IRR_CHORD + H3 counterexample) via plan_for_advisor_mode
    planner = DynamicConstructionPlanner(mode="v2")
    j_probes = GQ._build_j1_j2_probes()
    h1_h2_h3_results: dict[str, list[dict[str, Any]]] = {}
    for pcfg in profile_configs[:4]:
        pid = pcfg["id"]
        _restore_env()
        os.environ.update(pcfg["env"])
        advisor_mode = "off" if pid == "off" else "trained_policy"
        prow = []
        try:
            for pr in j_probes:
                b = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600)
                r = P.plan_for_advisor_mode(planner, advisor_mode, frame=pr["frame"], goal_specs=pr["goals"], budget=b)
                ans = r.best_plan.answer if r.best_plan else None
                ok = (r.status == pr["expect_status"]) and (pr["expect_answer"] is None or ans == pr["expect_answer"])
                m2 = (r.telemetry or {}).get("model2_policy") or {}
                prow.append({
                    "probe_id": pr["id"],
                    "status": r.status,
                    "answer": ans,
                    "passed": ok,
                    "m2_profile": m2.get("profile"),
                    "m2_fallback": m2.get("fallback_classification"),
                })
        finally:
            _restore_env()
        h1_h2_h3_results[pid] = prow
    h1_h2_h3_all_passed = all(x["passed"] for arr in h1_h2_h3_results.values() for x in arr)

    compat_doc = {
        "schema_version": "cross-session-contract-compatibility/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_ownership_audit": {
            "MAIN": main_git,
            "SS1_WT": ss1_git,
            "SS2_WT": ss2_git,
            "app_file_overlap_ss1_vs_ss2": app_overlap_ss1_ss2,
            "app_file_overlap_main_vs_ss2": app_overlap_main_ss2,
        },
        "cache_identity_audit": {
            "cache_version": CACHE_VERSION,
            "route_d_cache_policy_default": ROUTE_D_CACHE_POLICY,
            "ss2_semantic_env_hash": semantic_environment_hash(),
            "ss1_semantic_env_hash": ss1_lock.get("semantic_environment_hash"),
            "ss1_vs_ss2_lock_component_diff": comp_diff,
            "default_v5_parity_suffix_identical": default_suffix == v5_explicit_suffix,
            "distinct_cache_namespaces_across_profiles": len({off_suffix, default_suffix, ms_v1_suffix, d93_suffix, invalid_suffix}) == 5,
            "cache_suffixes": {
                "off": off_suffix,
                "default_unset_v5": default_suffix,
                "explicit_v5_shipped": v5_explicit_suffix,
                "ms_v1_scoped": ms_v1_suffix,
                "domain_aware_93d_scoped_cap8": d93_suffix,
                "invalid_profile": invalid_suffix,
            },
            "coordinated_relock_required_at_ss1_ss2_merge": ss1_lock.get("semantic_environment_hash") != ss2_lock.get("semantic_environment_hash"),
        },
        "shared_registry_operator_audit": {
            "registry_version": REG.REGISTRY_VERSION,
            "registry_py_registered_count": len(reg_keys),
            "new_dynamic_operators": reg_audit,
            "any_registered_in_shared_registry": any(v["in_registry_mapping"] or v["present_in_registry_py_source"] for v in reg_audit.values()),
            "integration_note": (
                "All 4 dynamic construction operators (`op.sphere_plane_intersection`, `op.sphere_plane_tangency`, "
                "`op.curved_solid_plane_section`, `op.inscribed_sphere_polyhedron`) remain exclusively in Session 2 "
                "`construction/operators.py` and `construction/policy.py` and are NOT registered in shared `registry.py`."
            ),
        },
        "product_route_compatibility": {
            "solvable_cases_tested": len(solv_cases),
            "refusal_cases_tested": len(ref_cases),
            "all_solvable_attached_and_equivalent": solv_all_served,
            "all_refusals_untouched": ref_all_untouched,
            "authority_answers_invariant": authority_answers_untouched,
            "fault_profiles_fallback_to_m0_identical": fault_m0_identical,
            "matrix": route_matrix,
        },
        "h1_h2_h3_product_wiring_preservation": {
            "all_passed": h1_h2_h3_all_passed,
            "probes_per_profile": len(j_probes),
            "results": h1_h2_h3_results,
        },
    }

    out_path = RUN_DIR / "CROSS_SESSION_CONTRACT_COMPATIBILITY.json"
    out_path.write_text(json.dumps(compat_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "app_overlap_ss1_ss2": app_overlap_ss1_ss2,
        "coordinated_relock_required": compat_doc["cache_identity_audit"]["coordinated_relock_required_at_ss1_ss2_merge"],
        "default_v5_parity": compat_doc["cache_identity_audit"]["default_v5_parity_suffix_identical"],
        "distinct_cache_namespaces_5": compat_doc["cache_identity_audit"]["distinct_cache_namespaces_across_profiles"],
        "any_new_op_in_registry": compat_doc["shared_registry_operator_audit"]["any_registered_in_shared_registry"],
        "solv_all_served": solv_all_served,
        "ref_all_untouched": ref_all_untouched,
        "authority_answers_untouched": authority_answers_untouched,
        "fault_m0_identical": fault_m0_identical,
        "h1_h2_h3_all_passed": h1_h2_h3_all_passed,
    }, indent=2), flush=True)

    assert len(app_overlap_ss1_ss2) == 0 and len(app_overlap_main_ss2) == 0
    assert compat_doc["cache_identity_audit"]["default_v5_parity_suffix_identical"]
    assert compat_doc["cache_identity_audit"]["distinct_cache_namespaces_across_profiles"]
    assert solv_all_served and ref_all_untouched and authority_answers_untouched and fault_m0_identical and h1_h2_h3_all_passed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
