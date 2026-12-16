# -*- coding: utf-8 -*-
"""Lock the CIRC candidate baseline and emit the preregistered confirmatory runtime protocol."""
from __future__ import annotations

import json
import pathlib
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))

import circ_common as C  # noqa: E402
from app.runtime_identity import runtime_identity  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402

LOCKED_REL_FILES = [
    "backend/app/simulation/construction/__init__.py",
    "backend/app/simulation/construction/answer_equivalence.py",
    "backend/app/simulation/construction/bridge.py",
    "backend/app/simulation/construction/graph.py",
    "backend/app/simulation/construction/integration.py",
    "backend/app/simulation/construction/objects.py",
    "backend/app/simulation/construction/operators.py",
    "backend/app/simulation/construction/planner.py",
    "backend/app/simulation/construction/policy.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/app/simulation/construction/research_contracts_c1_c5.py",
    "backend/app/simulation/construction/state.py",
    "backend/app/simulation/construction/verifier.py",
    "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json",
    "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
    "backend/app/runtime_identity.py",
    "backend/cache_identity.lock.json",
]

ARMS = [
    "v5_shipped",
    "frozen_cicesq_rc",
    "stage_b_candidate",
    "stage_b_cand_work_units",
    "matched_m0_stage_b",
]


def _latin_square_orders(n: int) -> list[list[int]]:
    """Deterministic 5x5 balanced Latin square order matrix."""
    return [[(r + c) % n for c in range(n)] for r in range(n)]


def main() -> int:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    cache_lock = json.loads((REPO_ROOT / "backend" / "cache_identity.lock.json").read_text(encoding="utf-8"))
    rel98_rel = "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
    rel98_sha = C.sha256_file(REPO_ROOT / rel98_rel)

    assert P.DEFAULT_SEARCH_ENGINE == "optimized", P.DEFAULT_SEARCH_ENGINE
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped", P.DEFAULT_MODEL2_POLICY_PROFILE
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c", P.operator_contract_hash_v2()
    assert str(cache_lock.get("cache_version")) == "166", cache_lock.get("cache_version")
    rt_id = runtime_identity()
    assert str(rt_id.get("cache_version", "")) == "166", rt_id.get("cache_version")
    assert rel98_sha == "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580", rel98_sha

    file_hashes = {rel: C.sha256_file(REPO_ROOT / rel) for rel in LOCKED_REL_FILES}
    now = datetime.now(timezone.utc).isoformat()

    arm_definitions = {
        "v5_shipped": {
            "engine": "optimized",
            "profile": "v5_shipped",
            "timeout_mode": "wall_clock",
            "role": "shipped_product_baseline",
        },
        "frozen_cicesq_rc": {
            "engine": "optimized",
            "profile": "unified_rel98_consolidated",
            "timeout_mode": "wall_clock",
            "role": "cicesq_policy_only_reference",
        },
        "stage_b_candidate": {
            "engine": "optimized-s2-deep-prereq-certified",
            "profile": "unified_rel98_consolidated",
            "timeout_mode": "wall_clock",
            "role": "primary_ss2_candidate",
        },
        "stage_b_cand_work_units": {
            "engine": "optimized-s2-deep-prereq-certified",
            "profile": "unified_rel98_consolidated",
            "timeout_mode": "work_units",
            "max_call_work_units": 4096,
            "role": "operational_deterministic_mode",
        },
        "matched_m0_stage_b": {
            "engine": "optimized-s2-deep-prereq-certified",
            "profile": None,
            "timeout_mode": None,
            "role": "matched_m0_untrained_ablation",
        },
    }

    lock_doc = {
        "schema": "circ-candidate-lock/1",
        "generated_at_utc": now,
        "campaign": "coordinated-integration-reliability-closure",
        "candidate_id": "ss2-cicesq-unified-rel98-s2cert-v1.0-rc",
        "locked_source_commit": head,
        "preserved_invariants": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "CACHE_VERSION": str(cache_lock["cache_version"]),
            "semantic_environment_hash": str(cache_lock["semantic_environment_hash"]),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "rel98_artifact_path": rel98_rel,
            "rel98_artifact_sha256": rel98_sha,
        },
        "selected_arms": arm_definitions,
        "locked_file_sha256": file_hashes,
        "circ_source_closures_included": {
            "cycle1_exposure_sbrc1_line_relation_domain": "COMMITTED_AND_VERIFIED",
            "cycle2_model2_work_unit_determinism": "COMMITTED_AND_VERIFIED",
            "cycle3_cow_immutable_search_state": "COMMITTED_AND_VERIFIED",
            "cycle4_ss1_compatibility_hooks": "COMMITTED_AND_VERIFIED",
        },
        "single_shot_freeze_rule": (
            "No edits to product code or policy artifacts are permitted after this lock commit "
            "for Cycle 3 confirmatory runtime qualification or Cycle 6 fresh adversarial evaluation."
        ),
    }

    proto_doc = {
        "schema": "circ-runtime-confirmatory-protocol/1",
        "generated_at_utc": now,
        "campaign": "coordinated-integration-reliability-closure",
        "locked_source_commit": head,
        "candidate_lock_ref": "manifests/CIRC_CANDIDATE_LOCK.json",
        "locked_file_sha256": {
            k: file_hashes[k]
            for k in (
                "backend/app/simulation/construction/planner.py",
                "backend/app/simulation/construction/policy.py",
                "backend/app/simulation/construction/operators.py",
                "backend/app/simulation/construction/bridge.py",
                "backend/app/simulation/construction/graph.py",
                "backend/app/simulation/construction/state.py",
                "backend/app/simulation/construction/presentation_adapter.py",
                "backend/app/simulation/construction/answer_equivalence.py",
            )
        },
        "arms": arm_definitions,
        "arm_names": ARMS,
        "design": {
            "workload": "cicesq_dev_185",
            "warmup": {
                "scope": "full_pre_measurement_warmup_wl24_and_wl185_all_arms_mp1_mp3",
                "post_warmup_gc_collect": True,
                "rationale": "Eliminate Round-0 cold operator/cache initialization bias diagnosed in Cycle 3a.",
            },
            "rounds": 5,
            "seed": 20261206,
            "arm_order_matrix": [[ARMS[idx] for idx in row] for row in _latin_square_orders(len(ARMS))],
            "inter_cell_gc_normalization": {
                "gc_collect_before_every_round_arm_cell": True,
                "within_cell_gc_enabled": True,
                "within_cell_gc_threshold": [700, 10, 10],
                "rationale": "Prevent cross-arm survivor GC debt transfer while preserving authentic in-arm GC behavior.",
            },
            "max_plans_modes": [1, 3],
            "bootstrap_iterations": 4000,
            "separated_stage_breakdown": {
                "workload": "cicesq_wl24_verified_multistage",
                "stages": [
                    "search_first_plan_ms",
                    "search_total_ms",
                    "proof_graph_ms",
                    "presentation_compile_ms",
                    "scene3d_adapter_ms",
                    "student_projection_ms",
                    "json_serialization_ms",
                ],
            },
        },
        "environments": {
            "linux_docker": {
                "docker_flags": ["--cpus=4", "--memory=4g", "--network=none"],
                "required_cgroup_cpus": 4.0,
                "required_cgroup_memory_gib": 4.0,
            },
            "windows_host": {
                "max_pre_run_background_cpu_pct": 15.0,
                "cpu_sample_seconds": 5,
            },
        },
        "acceptance_criteria": {
            "primary_arm": "stage_b_candidate",
            "deterministic_arm": "stage_b_cand_work_units",
            "baseline_arm": "v5_shipped",
            "required_checks_per_platform": {
                "mp1_primary_wall_p95_ci95_upper_max": 1.05,
                "mp1_primary_net_p95_ci95_upper_max": 1.05,
                "mp3_primary_wall_p95_ci95_upper_max": 1.05,
                "mp3_primary_net_p95_ci95_upper_max": 1.05,
                "mp1_work_units_wall_p95_ci95_upper_max": 1.05,
                "mp1_work_units_net_p95_ci95_upper_max": 1.05,
                "mp3_work_units_wall_p95_ci95_upper_max": 1.05,
                "mp3_work_units_net_p95_ci95_upper_max": 1.05,
            },
        },
        "single_shot_rule": "Execute ONCE on Linux 4c/4g Docker and ONCE on idle Windows after lock commit; no post-unseal tuning.",
    }

    C.assert_zero_paths(lock_doc, "CIRC_CANDIDATE_LOCK")
    C.assert_zero_paths(proto_doc, "CIRC_RUNTIME_CONFIRMATORY_PROTOCOL")
    C.write_json(RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json", lock_doc)
    C.write_json(RUN_DIR / "preregistered" / "CIRC_RUNTIME_CONFIRMATORY_PROTOCOL.json", proto_doc)
    print(f"LOCKED HEAD={head} Rel98={rel98_sha[:16]}... files={len(file_hashes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
