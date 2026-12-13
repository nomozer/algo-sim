# -*- coding: utf-8 -*-
"""SBRC — write the immutable candidate + evaluation lock (run once, committed BEFORE the fresh corpus / fresh evaluation)."""
from __future__ import annotations

from datetime import datetime, timezone
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

from app.simulation.construction.policy import operator_contract_hash_v2  # noqa: E402

CAND = "optimized-s2-deep-prereq-certified-stage-b-progress"
RC = "optimized-s2-deep-prereq-certified"
PROFILE = "unified_rel98_consolidated"
RUN_REL = C.RUN_DIR.relative_to(C.REPO_ROOT).as_posix()
CICESQ_REL = C.CICESQ_DIR.relative_to(C.REPO_ROOT).as_posix()
LOCKED = [
    "backend/app/simulation/construction/planner.py",
    "backend/app/simulation/construction/policy.py",
    f"backend/{C.P.UNIFIED_REL98_MODEL2_POLICY_PATH}",
    "backend/tests/geometry/test_sbrc_stage_b_controller.py",
    "backend/tests/geometry/test_sbrc_acceptance_gates_negative.py",
    f"{RUN_REL}/tools/sbrc_common.py",
    f"{RUN_REL}/tools/sbrc_acceptance_gates.py",
    f"{RUN_REL}/tools/build_sbrc_fresh_continuation_corpus.py",
    f"{RUN_REL}/tools/run_sbrc_fresh_qualification.py",
    f"{RUN_REL}/tools/run_sbrc_cycle3_runtime.py",
    f"{RUN_REL}/preregistered/SBRC_PROTOCOL.json",
    f"{RUN_REL}/preregistered/SBRC_PROTOCOL_AMENDMENT_1.json",
    f"{RUN_REL}/preregistered/SBRC_RUNTIME_PROTOCOL.json",
    f"{CICESQ_REL}/tools/run_cicesq_cycle4_fresh_eval.py",
    f"{CICESQ_REL}/tools/run_cicesq_cycle3_runtime_docker.py",
    f"{CICESQ_REL}/tools/build_cicesq_fresh_corpus.py",
]


def main() -> int:
    src = subprocess.run(["git", "rev-parse", "b2210c08e"], cwd=str(C.REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()
    diff = subprocess.run(["git", "diff", "--name-only", src, "--", "backend/app"], cwd=str(C.REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()
    assert not diff, f"product code changed after the locked source commit: {diff}"
    from app.main import CACHE_VERSION
    doc = {
        "schema_version": "sbrc-candidate-lock/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_before_fresh_evaluation": True,
        "locked_before_fresh_corpus_generation": True,
        "source_commit_sha": src,
        "source_commit_note": "commit containing the opt-in Stage-B progress engine (planner.py + policy.py); product code under backend/app is byte-identical at lock time",
        "selected_candidate": {
            "designation": "SS2 standalone Stage-B candidate (NOT Candidate 167)",
            "search_engine": CAND,
            "effective_engine_config": dict(C.P.SEARCH_ENGINES[CAND]),
            "policy_profile": PROFILE,
            "policy_profile_config": dict(C.P.MODEL2_POLICY_PROFILES[PROFILE]),
            "model2_artifact_path": C.P.UNIFIED_REL98_MODEL2_POLICY_PATH,
            "model2_artifact_sha256": C.P.UNIFIED_REL98_MODEL2_POLICY_SHA256,
            "stage_b_controller": {"stage_b_progress_window": C.P.SEARCH_ENGINES[CAND].get("stage_b_progress_window"), "stage_b_max_expansions": C.P.SEARCH_ENGINES[CAND].get("stage_b_max_expansions"),
                                   "semantics": "after verified Plan 1, stop continuation with CONTINUATION_PROGRESS_LIMIT when W expansions pass without a new verified plan (window re-anchored at every plan milestone); global budgets unchanged"},
            "global_budgets": dict(C.BUDGET_COMMON),
            "max_plans_supported": [1, 3],
            "por_enabled": False,
            "reuse_verified_proof_fragments": False,
            "student_projection_contract": "student-construction-bundle/1",
        },
        "frozen_reference_cicesq_rc": {"search_engine": RC, "effective_engine_config": dict(C.P.SEARCH_ENGINES[RC]), "policy_profile": PROFILE},
        "product_defaults_at_lock": {"DEFAULT_SEARCH_ENGINE": C.P.DEFAULT_SEARCH_ENGINE, "DEFAULT_MODEL2_POLICY_PROFILE": C.P.DEFAULT_MODEL2_POLICY_PROFILE,
                                     "operator_contract_hash_v2": operator_contract_hash_v2(), "CACHE_VERSION": str(CACHE_VERSION)},
        "locked_files_sha256": {rel: C.sha256_file(C.REPO_ROOT / rel) for rel in LOCKED},
        "fresh_corpus": {"builder": f"{RUN_REL}/tools/build_sbrc_fresh_continuation_corpus.py", "generated_after_this_lock": True,
                         "manifest": f"{RUN_REL}/manifests/FRESH_CONTINUATION_CORPUS_MANIFEST.json (binds this lock's sha256)"},
        "evaluation_identity": {"fresh_qualification": f"{RUN_REL}/tools/run_sbrc_fresh_qualification.py (single shot)",
                                "runtime": f"{RUN_REL}/tools/run_sbrc_cycle3_runtime.py", "gates": f"{RUN_REL}/tools/sbrc_acceptance_gates.py"},
    }
    C.write_json(C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json", doc)
    print(f"LOCK written | source={src[:12]} files={len(LOCKED)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
