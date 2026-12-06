# -*- coding: utf-8 -*-
"""Clean-room and in-repo verification script for the CPSEQ evidence package.

Usage:
    python tools/reproduce_cpseq.py --verify [--run-dir <path>] [--json]

Verifies without mutating any frozen artifact or output:
1. All entries in SHA256SUMS.txt exist and match SHA-256 byte-for-byte.
2. Zero forbidden local user/workspace path tokens across all text artifacts in run dir.
3. All pre-registered Cycle 0-5 JSON gates, candidate lock hashes, and regression receipts pass.
4. When run inside the full repository, verifies frozen Rel98 SHA-256 and cache_identity.lock.json=166.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
FORBIDDEN_PATH_TOKENS = (
    "C:\\" + "Users\\",
    "D:\\" + "Documents\\",
    "D:\\" + "tmp\\",
    "C:/" + "Users/",
    "D:/" + "Documents/",
    "D:/" + "tmp/",
)
TEXT_SUFFIXES = {".json", ".md", ".py", ".txt"}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_run_dir(run_dir: Path) -> dict[str, Any]:
    run_dir = run_dir.resolve()
    sha_file = run_dir / "SHA256SUMS.txt"
    assert sha_file.is_file(), f"Missing SHA256SUMS.txt in {run_dir}"

    sha_lines = [ln.strip() for ln in sha_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(sha_lines) >= 20, f"Unexpectedly few SHA256SUMS entries: {len(sha_lines)}"
    sha_checked = 0
    for ln in sha_lines:
        expected_hex, rel_path = ln.split("  ", 1)
        target = run_dir / rel_path
        assert target.is_file(), f"Missing file listed in SHA256SUMS.txt: {rel_path}"
        actual_hex = _sha256_file(target)
        assert actual_hex == expected_hex, f"SHA-256 mismatch for {rel_path}: {actual_hex} != {expected_hex}"
        sha_checked += 1

    path_leaks: list[str] = []
    scanned_text_files = 0
    for p in sorted(run_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        scanned_text_files += 1
        txt = p.read_text(encoding="utf-8", errors="replace")
        for tok in FORBIDDEN_PATH_TOKENS:
            if tok in txt:
                path_leaks.append(f"{p.relative_to(run_dir).as_posix()}: {tok}")
    assert not path_leaks, f"Forbidden path tokens detected: {path_leaks}"

    def _load(rel: str) -> dict[str, Any]:
        return json.loads((run_dir / rel).read_text(encoding="utf-8"))

    rec = _load("CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json")
    assert rec["a1_csisv_artifact_and_ancestry_verification"]["sha256sums_verified"] == 30

    eff = _load("STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json")
    assert eff["exact_search_and_method_parity_verified"] is True
    assert eff["exhaustive_heuristic_parity"]["bit_identical"] is True

    mg = _load("MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json")
    assert mg["all_9_categories_present"] is True

    m2 = _load("MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json")
    assert m2["d1_frozen_rel98_integrity"]["sha256"] == FROZEN_REL98_SHA256
    assert m2["final_model2_selection_verdict"] == "FROZEN_REL98_REMAINS_PREFERRED"

    eq = _load("INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json")
    assert eq["disjointness_verification"]["pair_id_overlap"] == 0
    assert eq["disjointness_verification"]["synthetic_sig_pair_overlap"] == 0
    assert eq["method_equivalence_results"]["post_fix_false_splits"] == []
    assert eq["method_equivalence_results"]["post_fix_false_merges"] == []

    comp = _load("CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json")
    assert comp["exact_parity_b7_cpseq_vs_b5_frozen_csisv"]["all_10_exact_match"] is True
    assert comp["equal_verification_boundary_f5"]["all_arms_all_pools_clean"] is True

    lock = _load("manifests/CPSEQ_CANDIDATE_LOCK.json")
    assert lock["selected_model2_sha256"] == FROZEN_REL98_SHA256
    assert _sha256_file(run_dir / "inputs/fresh_cpseq_structural_corpus.json") == lock["fresh_corpus_sha256"]
    assert _sha256_file(run_dir / "preregistered/CPSEQ_EVALUATION_PROTOCOL.json") == lock["protocol_sha256"]

    conf = _load("FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json")
    sel = conf["arm_summaries"]["CPSEQ_SELECTED"]
    assert sel["pos_solved"] == 50 and sel["pos_total"] == 50
    assert sel["pos_analytic_exact"] == 50
    assert sel["neg_fail_closed_refused"] == 6 and sel["neg_total"] == 6
    assert conf["h6_canonical_operator_sequence_invariance"]["invariant_100pct"] is True
    assert conf["all_arm_verification_and_zero_leak_gate"]["all_7_arms_uncached_l0_l4_clean"] is True
    assert conf["all_arm_verification_and_zero_leak_gate"]["all_7_arms_student_zero_leak_clean"] is True

    rt = _load("MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json")
    assert rt["deadline_cancellation_recovery"]["recovery_verified"] is True

    reg = _load("raw/regression_receipts.json")
    assert reg["all_regression_gates_passed"] is True

    dec = _load("FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json")
    run_doc = _load("run.json")
    assert dec["selected_candidate_arm"] == "B7b_CPSEQ_Rel98"
    assert run_doc["stop_state"] == "SESSION2_CONSTRUCTION_PLANNING_SCIENTIFIC_CONSOLIDATION_AND_EFFICIENCY_QUALIFICATION_REVIEW"
    assert run_doc["llm_calls"] == 0

    in_repo_checks: dict[str, Any] = {"checked": False}
    for cand_repo in run_dir.parents:
        rel98_art = cand_repo / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
        lock_id = cand_repo / "backend/cache_identity.lock.json"
        if rel98_art.is_file() and lock_id.is_file():
            in_repo_checks = {
                "checked": True,
                "frozen_rel98_sha_match": _sha256_file(rel98_art) == FROZEN_REL98_SHA256,
                "cache_version": json.loads(lock_id.read_text(encoding="utf-8")).get("cache_version"),
            }
            assert in_repo_checks["frozen_rel98_sha_match"], "Live repo Frozen Rel98 SHA mismatch!"
            assert str(in_repo_checks["cache_version"]) == "166", "Live repo cache_version != 166!"
            break

    return {
        "schema_version": "cpseq-reproduce-receipt/1",
        "sha_entries_verified": sha_checked,
        "text_files_scanned_for_leaks": scanned_text_files,
        "path_leaks": len(path_leaks),
        "gates_passed": True,
        "selected_candidate": dec["selected_candidate_arm"],
        "stop_state": run_doc["stop_state"],
        "in_repo_checks": in_repo_checks,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify CPSEQ frozen evidence package & SHA256SUMS.")
    ap.add_argument("--verify", action="store_true", help="Verify SHA256SUMS, JSON gates, and zero path leaks.")
    ap.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent.parent, help="CPSEQ run directory.")
    ap.add_argument("--json", action="store_true", help="Print structured JSON summary.")
    args = ap.parse_args(argv)
    res = verify_run_dir(args.run_dir)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"REPRODUCE_CPSEQ_VERIFIED sha_entries={res['sha_entries_verified']} "
            f"scanned={res['text_files_scanned_for_leaks']} path_leaks={res['path_leaks']} gates_passed={res['gates_passed']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
