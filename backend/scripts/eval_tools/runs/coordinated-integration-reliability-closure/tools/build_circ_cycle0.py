# -*- coding: utf-8 -*-
"""CIRC Cycle 0 — baseline/ownership receipt, SBRC evidence reconciliation and repository conflict matrix.

Read-only with respect to MAIN, SS1 and every historical artifact: it only runs `git rev-parse/diff/status/
merge-base/show` and reads files. Machine-specific absolute paths are never written (logical repo names and
repo-relative paths only). Outputs (RUN_DIR):
  BASELINE_AND_OWNERSHIP_RECEIPT.json, SBRC_EVIDENCE_RECONCILIATION.json, REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

SS2 = C.REPO_ROOT
MAIN_ROOT = SS2.parents[2]
SS1_ROOT = MAIN_ROOT / ".superpowers/worktrees/model1-development-optimization"
SBRC_ARCHIVE = MAIN_ROOT / ".superpowers/archives/session2-stage-b-search-budget-runtime-closure"
NOW = datetime.now(timezone.utc).isoformat()
CANDIDATE_166_SUBJECT = "be3b8ba"  # historical Candidate-166 freeze subject prefix is not needed for diffs; MAIN carries it


def git(*a: str, cwd: Path = SS2) -> str:
    return subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()


def git_ok(*a: str, cwd: Path = SS2) -> bool:
    return subprocess.run(["git", *a], cwd=str(cwd), capture_output=True).returncode == 0


def porcelain(cwd: Path) -> list[str]:
    out = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=normal"], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return [ln for ln in out.splitlines() if ln.strip()]


def changed(a: str, b: str) -> dict[str, str]:
    out = git("diff", "--name-status", "--no-renames", a, b)
    res: dict[str, str] = {}
    for ln in out.splitlines():
        st, path = ln.split("\t", 1)
        res[path] = st
    return res


OWNERSHIP_RULES: list[tuple[str, str, str]] = [
    ("backend/app/simulation/construction/", "SS2", "construction_planner_m0_model2_verifier"),
    ("backend/app/simulation/geometry/", "SS2_SHARED_KERNEL", "exact_kernel_shared_with_route_d"),
    ("backend/app/simulation/geometry_functions/", "SHARED_CONTRACT", "typed_fact_next_registry_engine"),
    ("backend/app/simulation/semantic_program/", "SHARED_CONTRACT", "semantic_program_ir"),
    ("backend/app/ai/", "SS1_OR_SHARED_ROUTE", "model1_extraction_and_adapter4_route"),
    ("backend/app/runtime_identity.py", "SHARED_CONTRACT", "runtime_identity"),
    ("backend/app/main.py", "MAIN_SHARED_HTTP", "http_api_cache_version"),
    ("backend/app/", "MAIN_PRODUCT", "backend_product_services"),
    ("backend/tests/geometry/", "SS2", "geometry_tests"),
    ("backend/tests/", "MAIN_OR_SS1_TESTS", "other_backend_tests"),
    ("backend/scripts/", "SESSION_SCRIPTS", "evaluation_scripts"),
    ("backend/", "MAIN_PRODUCT", "backend_misc"),
    ("frontend/", "MAIN_FRONTEND", "frontend"),
    ("tests/fixtures/geometry/runs/model1-", "SS1", "ss1_run_evidence"),
    ("docs/evaluation/geometry/runs/", "SESSION_RUN_EVIDENCE", "run_evidence"),
    ("docs/", "SHARED_DOCS", "navigation_and_state_docs"),
    ("AGENTS.md", "SHARED_DOCS", "agent_rules"),
]


def owner(path: str) -> tuple[str, str]:
    for pref, own, area in OWNERSHIP_RULES:
        if path == pref or path.startswith(pref):
            return own, area
    return "UNCLASSIFIED", "other"


def conflict_class(path: str) -> str:
    if path.startswith("docs/evaluation/geometry/runs/") or path.startswith("docs/evaluation/"):
        return "historical_or_run_evidence"
    if path.startswith("frontend/"):
        return "frontend"
    if path in ("backend/app/main.py",) or "cache_identity" in path or path.endswith("runtime_identity.py"):
        return "cache_or_api_identity"
    if path.startswith("backend/app/simulation/geometry_functions/") or path.startswith("backend/app/simulation/semantic_program/"):
        return "shared_contract"
    if "policy_artifacts/" in path or path.endswith(".gguf") or "active_model" in path:
        return "artifact"
    if path.startswith("backend/tests/"):
        return "test"
    if path.startswith("docs/") or path == "AGENTS.md":
        return "shared_docs"
    return "source"


# ── 1. baseline receipt ────────────────────────────────────────────────────────────────────────────────────────────
def baseline_receipt() -> dict[str, Any]:
    ss2_head = git("rev-parse", "HEAD")
    main_head = git("rev-parse", "HEAD", cwd=MAIN_ROOT)
    ss1_head = git("rev-parse", "HEAD", cwd=SS1_ROOT)
    main_dirty, ss1_dirty, ss2_dirty = porcelain(MAIN_ROOT), porcelain(SS1_ROOT), porcelain(SS2)
    ss1_run = json.loads(git("show", f"{C.SS1_RECORD_HEAD}:tests/fixtures/geometry/runs/model1-compositional-semantics/run.json"))
    from app.main import CACHE_VERSION  # noqa: E402

    P = C.P
    return {
        "schema": "circ-baseline-and-ownership-receipt/1",
        "run_id": C.RUN_ID,
        "generated_at_utc": NOW,
        "repositories": {
            "SS2": {
                "logical_path": ".superpowers/worktrees/geometry-model2-development",
                "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
                "campaign_base_commit": C.SS2_BASE_COMMIT,
                "head_at_receipt": ss2_head,
                "base_is_ancestor_of_head": git_ok("merge-base", "--is-ancestor", C.SS2_BASE_COMMIT, ss2_head),
                "working_tree_clean_at_campaign_start": True,
                "uncommitted_paths_at_receipt": sorted(ln[3:] for ln in ss2_dirty),
                "note": "Uncommitted paths at receipt time are CIRC's own in-progress work (Cycle 1 remediation, new tests and this run directory).",
            },
            "MAIN": {
                "logical_path": ".",
                "branch": git("rev-parse", "--abbrev-ref", "HEAD", cwd=MAIN_ROOT),
                "head": main_head,
                "expected_head": C.MAIN_HEAD,
                "head_matches_expected": main_head == C.MAIN_HEAD,
                "uncommitted_path_count": len(main_dirty),
                "uncommitted_paths": sorted(ln[3:] for ln in main_dirty),
                "ownership": "another session's in-progress work; CIRC never uses it as evidence and never modifies, stages or commits it",
            },
            "SS1": {
                "logical_path": ".superpowers/worktrees/model1-development-optimization",
                "head": ss1_head,
                "expected_record_head": C.SS1_RECORD_HEAD,
                "head_matches_expected": ss1_head == C.SS1_RECORD_HEAD,
                "uncommitted_path_count": len(ss1_dirty),
                "uncommitted_paths": sorted(ln[3:] for ln in ss1_dirty),
                "uncommitted_policy": "unauthorized in-progress SS1 work; not used as evidence",
                "phase7_run_json": {k: ss1_run.get(k) for k in ("run_id", "integration_status", "selected_development_baseline", "semantic_candidate_for_owner_review") if k in ss1_run},
                "authorized_identities": {
                    "development_baseline": C.SS1_DEV_BASELINE,
                    "semantic_candidate_pending_owner_review": C.SS1_SEMANTIC_CANDIDATE,
                    "record_commit": C.SS1_RECORD_HEAD,
                    "owner_accepted_candidate": False,
                },
            },
        },
        "ancestry": {
            "merge_base_SS2_MAIN": git("merge-base", ss2_head, main_head),
            "merge_base_MAIN_SS1": git("merge-base", main_head, ss1_head),
            "merge_base_SS2_SS1": git("merge-base", ss2_head, ss1_head),
            "expected_common_merge_base": C.MERGE_BASE,
            "SS2_contains_MAIN_head": git_ok("merge-base", "--is-ancestor", main_head, ss2_head),
            "MAIN_contains_SS2_base": git_ok("merge-base", "--is-ancestor", C.SS2_BASE_COMMIT, main_head),
            "SS1_dev_baseline_is_ancestor_of_record": git_ok("merge-base", "--is-ancestor", C.SS1_DEV_BASELINE, C.SS1_RECORD_HEAD),
            "SS1_candidate_is_ancestor_of_record": git_ok("merge-base", "--is-ancestor", C.SS1_SEMANTIC_CANDIDATE, C.SS1_RECORD_HEAD),
            "commits_MAIN_since_merge_base": int(git("rev-list", "--count", f"{C.MERGE_BASE}..{main_head}")),
            "commits_SS2_since_merge_base": int(git("rev-list", "--count", f"{C.MERGE_BASE}..{ss2_head}")),
            "commits_SS1_record_since_merge_base": int(git("rev-list", "--count", f"{C.MERGE_BASE}..{C.SS1_RECORD_HEAD}")),
        },
        "product_invariants_at_receipt": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "CACHE_VERSION": CACHE_VERSION,
            "rel98_artifact_sha256": C.sha256_file(C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH),
            "rel98_expected_sha256": C.REL98_SHA256,
            "ALLOW_LIVE_AI_in_harness": "0",
            "expected": {"DEFAULT_SEARCH_ENGINE": "optimized", "DEFAULT_MODEL2_POLICY_PROFILE": "v5_shipped", "operator_contract_hash_v2": "be5d09cbf387319c", "CACHE_VERSION": "166"},
        },
        "ownership": {
            "ss2_may_modify": ["backend/app/simulation/construction/**", "backend/tests/geometry/test_circ_*.py", f"docs/evaluation/geometry/runs/{C.RUN_ID}/**", "backend/scripts/verify_circ_archive.py"],
            "specification_only": ["backend/app/ai/**", "backend/app/main.py", "frontend/**", "backend/app/simulation/geometry_functions/registry.py",
                                   "backend/app/simulation/geometry_functions/typed_fact_next.py", "backend/app/runtime_identity.py", "cache identity lock", "active_model.json"],
            "never_touch": ["MAIN working tree", "SS1 worktree", "historical run evidence and archives", "other sessions' processes"],
        },
    }


# ── 2. SBRC evidence reconciliation ─────────────────────────────────────────────────────────────────────────────────
def _verify_sums(base: Path, sums_name: str = "SHA256SUMS.txt") -> dict[str, Any]:
    ok = mismatch = missing = 0
    bad: list[str] = []
    for ln in (base / sums_name).read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        h, rel = ln.split(None, 1)
        rel = rel.strip().lstrip("*")
        p = base / rel
        if not p.is_file():
            missing += 1
            bad.append(f"missing:{rel}")
            continue
        raw = p.read_bytes()
        if h in {hashlib.sha256(raw).hexdigest(), hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()}:
            ok += 1
        else:
            mismatch += 1
            bad.append(f"mismatch:{rel}")
    return {"entries": ok + mismatch + missing, "verified": ok, "mismatched": mismatch, "missing": missing, "problems": bad}


def _geom_sig_fn():
    spec = importlib.util.spec_from_file_location("cicesq_fresh_builder", (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/build_cicesq_fresh_corpus.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod._canon_geom_sigs


def sbrc_reconciliation() -> dict[str, Any]:
    sbrc = C.SBRC_DIR
    decision = json.loads((sbrc / "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    hist = json.loads((sbrc / "raw/historical_correctness_pass.json").read_text(encoding="utf-8"))
    fresh = json.loads((sbrc / "FRESH_CONTINUATION_QUALIFICATION.json").read_text(encoding="utf-8"))
    corpus = json.loads((sbrc / "inputs/fresh_continuation_corpus.json").read_text(encoding="utf-8"))
    amend2 = json.loads((sbrc / "preregistered/SBRC_PROTOCOL_AMENDMENT_2.json").read_text(encoding="utf-8"))
    excluded = sorted(e["case_id"] for e in amend2.get("excluded_from_scoring") or ())
    arch_report_p = SBRC_ARCHIVE / "ARCHIVE_VERIFICATION_REPORT.json"
    arch_report = json.loads(arch_report_p.read_text(encoding="utf-8")) if arch_report_p.is_file() else {}

    pools = C.load_regression_pools()
    sig = _geom_sig_fn()
    by_sig: dict[str, list[str]] = defaultdict(list)
    for pname, items in pools.items():
        for it in items:
            es, _ns = sig(it["frame"], tuple(it["goal_specs"]))
            by_sig[es].append(it["uid"])
    dup_groups = [sorted(v) for v in by_sig.values() if len(v) > 1]
    cross = [g for g in dup_groups if len({u.split("::")[0] for u in g}) > 1]
    within = [g for g in dup_groups if len({u.split("::")[0] for u in g}) == 1]

    hp = hist["pools"]
    cand = fresh["arms"]["stage_b_candidate"]["summary"]
    kinds = Counter(f"{c.get('spec_kind')}|neg={bool(c.get('expected_negative'))}" for c in corpus["cases"])
    planner_counts = {k: len(v) for k, v in pools.items()}
    return {
        "schema": "circ-sbrc-evidence-reconciliation/1",
        "generated_at_utc": NOW,
        "sbrc_run_id": C.PREV_RUN_ID,
        "sbrc_stop_state": decision.get("stop_state"),
        "sbrc_verdicts_unchanged": decision.get("verdicts"),
        "sbrc_flags_unchanged": decision.get("flags"),
        "sbrc_open_exposures": decision.get("open_exposures"),
        "policy": "SBRC verdicts and gate outcomes are reconciled, never re-marked. Post-fix CIRC results are supplemental evidence only; SBRC Gate 8 (Linux mp1) stays FAIL in SBRC.",
        "integrity": {
            "sbrc_run_dir_sha256sums": _verify_sums(sbrc),
            "sbrc_archive_sha256sums": _verify_sums(SBRC_ARCHIVE) if (SBRC_ARCHIVE / "SHA256SUMS.txt").is_file() else "ARCHIVE_NOT_FOUND",
            "sbrc_archive_report": {k: arch_report.get(k) for k in ("head_sha", "checksum_counts", "mismatches", "all_checks_passed") if k in arch_report},
        },
        "case_decomposition": {
            "claimed_total": 430,
            "components": {
                "development_185": {"cases": hp["development_185"]["cases"], "role": "historical development pool (exposed; regression role)", "plans_replayed": hp["development_185"]["candidate_plans_replayed"], "plans_valid": hp["development_185"]["candidate_plans_replay_valid"], "student_bundles": hp["development_185"]["candidate_student_bundles_checked"]},
                "Holdout150": {"cases": hp["Holdout150"]["cases"], "role": "historical SGCCI holdout (exposed by earlier campaigns; regression role, not independent)", "plans_replayed": hp["Holdout150"]["candidate_plans_replayed"], "plans_valid": hp["Holdout150"]["candidate_plans_replay_valid"], "student_bundles": hp["Holdout150"]["candidate_student_bundles_checked"]},
                "Fresh64_planner_records": {"cases": hp["Fresh64"]["cases"], "role": "CICESQ fresh corpus planner records (exposed in CICESQ; regression role in SBRC)", "plans_replayed": hp["Fresh64"]["candidate_plans_replayed"], "plans_valid": hp["Fresh64"]["candidate_plans_replay_valid"], "student_bundles": hp["Fresh64"]["candidate_student_bundles_checked"], "non_planner_records": 64 - hp["Fresh64"]["cases"]},
                "Fresh37_scored": {"cases": cand["total_cases"], "positive": cand["positive_total"], "negative": cand["negative_total"], "role": "SBRC single-shot fresh continuation corpus (now exposed)", "plans_replayed": cand["plans_replayed_total"], "plans_valid": cand["plans_valid_total"], "student_bundles": cand["student_bundles_checked"]},
            },
            "recomputed_total": hp["development_185"]["cases"] + hp["Holdout150"]["cases"] + hp["Fresh64"]["cases"] + cand["total_cases"],
            "replay_total_recomputed": hp["development_185"]["candidate_plans_replay_valid"] + hp["Holdout150"]["candidate_plans_replay_valid"] + hp["Fresh64"]["candidate_plans_replay_valid"] + cand["plans_valid_total"],
            "replay_total_claimed": 686,
            "offline_student_bundles_recomputed": hp["development_185"]["candidate_student_bundles_checked"] + hp["Holdout150"]["candidate_student_bundles_checked"] + hp["Fresh64"]["candidate_student_bundles_checked"] + cand["student_bundles_checked"],
            "offline_student_bundles_claimed": 374,
            "fresh38_corpus_composition": dict(kinds),
            "fresh38_excluded_probe": excluded,
            "public_negatives_in_fresh37": cand["negative_total"],
            "runtime_repetitions_note": "Windows/Linux runtime rounds re-execute dev-185 / E2E-24 workloads; they are repetitions, not additional cases.",
        },
        "cross_pool_overlap_by_geometric_signature": {
            "method": "CICESQ `_canon_geom_sigs` exact signature (frame geometry + metric + goals), case-id independent",
            "planner_items_by_pool": planner_counts,
            "distinct_signatures": len(by_sig),
            "duplicate_groups_within_pool": within,
            "duplicate_groups_across_pools": cross,
            "interpretation": "Duplicate groups mean the same geometric problem appears more than once; such groups must not be counted as independent evidence. They do not change SBRC verdicts (regression role only).",
        },
        "classification": {
            "historical": ["development_185", "Holdout150", "Fresh64"],
            "fresh_now_exposed": ["Fresh37 (SBRC)"],
            "excluded_probe": excluded,
            "independent_validation": "NONE — INDEPENDENT_H1_VALIDATION remains NOT_MEASURED",
        },
        "exposure_sbrc_1": {
            "case": "SB_F6_SKEW_2",
            "sbrc_status": "excluded from scoring by Amendment 2; uncaught GeometryError(MEASURE_UNDEFINED) recorded on every arm",
            "circ_remediation_evidence": [
                "cycle1/line_relation_domain_probe.prefix_base_7c92106e8.json",
                "cycle1/line_relation_domain_probe.postfix.json",
                "cycle1/domain_robustness_sweep.prefix_base_7c92106e8.json",
                "cycle1/domain_robustness_sweep.postfix.json",
                "cycle1/identity/IDENTITY_COMPARISON.json",
            ],
            "sbrc_scoring_changed": False,
        },
    }


# ── 3. conflict & ownership matrix ─────────────────────────────────────────────────────────────────────────────────
def conflict_matrix() -> dict[str, Any]:
    heads = {
        "MAIN": C.MAIN_HEAD,
        "SS1_dev_baseline": C.SS1_DEV_BASELINE,
        "SS1_semantic_candidate": C.SS1_SEMANTIC_CANDIDATE,
        "SS1_record": C.SS1_RECORD_HEAD,
        "SS2": C.SS2_BASE_COMMIT,
    }
    diffs = {k: changed(C.MERGE_BASE, v) for k, v in heads.items()}
    ss2_wip = sorted({ln[3:].strip() for ln in porcelain(SS2)})
    main_dirty = sorted({ln[3:].strip().strip('"') for ln in porcelain(MAIN_ROOT)})
    union = sorted(set().union(*[set(d) for d in diffs.values()]))
    rows = []
    for p in union:
        touched = [k for k, d in diffs.items() if p in d]
        sessions = {"MAIN" if t == "MAIN" else ("SS1" if t.startswith("SS1") else "SS2") for t in touched}
        own, area = owner(p)
        rows.append({"path": p, "owner": own, "area": area, "conflict_class": conflict_class(p), "touched_by": touched,
                     "status_by_head": {k: diffs[k][p] for k in touched}, "multi_session": len(sessions) > 1,
                     "main_uncommitted_overlap": p in main_dirty})
    multi = [r for r in rows if r["multi_session"]]
    ss2_rows = [r for r in rows if "SS2" in r["touched_by"]]
    return {
        "schema": "circ-repository-conflict-and-ownership-matrix/1",
        "generated_at_utc": NOW,
        "merge_base": C.MERGE_BASE,
        "heads": heads,
        "path_counts": {k: len(v) for k, v in diffs.items()},
        "ss2_backend_app_paths": sorted(p for p in diffs["SS2"] if p.startswith("backend/app/")),
        "main_backend_app_paths": sorted(p for p in diffs["MAIN"] if p.startswith("backend/app/")),
        "ss1_backend_app_paths": sorted(p for p in diffs["SS1_record"] if p.startswith("backend/app/")),
        "direct_textual_overlaps_between_sessions": multi,
        "direct_overlap_count": len(multi),
        "ss2_paths_overlapping_main_uncommitted": sorted(r["path"] for r in ss2_rows if r["main_uncommitted_overlap"]),
        "ss2_campaign_wip_paths": ss2_wip,
        "ss2_conflict_class_counts": dict(Counter(r["conflict_class"] for r in ss2_rows)),
        "ss2_owner_counts": dict(Counter(r["owner"] for r in ss2_rows)),
        "semantic_dependencies_without_textual_overlap": [
            {"consumer": "backend/app/ai/adapter4_route.py (MAIN/shared route)", "provider": "backend/app/simulation/construction/integration.py (SS2)", "contract": "verified_construction_for_served_result hook + construction bundle shape", "risk": "bundle fields / projection point; covered by STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md"},
            {"consumer": "backend/app/main.py CACHE_VERSION=166 (MAIN)", "provider": "SS2 planner/operator/graph source identity", "contract": "cache identity", "risk": "SS2 planner change requires coordinated cache bump at integration; covered by CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md"},
            {"consumer": "SS2 bridge.py (TFN -> planner goals)", "provider": "SS1 Model 1 TypedFactNext /2 payloads", "contract": "C1-C5 shared contracts", "risk": "covered by SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md"},
            {"consumer": "frontend construction-plan-bundle.ts (MAIN)", "provider": "SS2 student-construction-bundle/1 projection", "contract": "student bundle schema", "risk": "minimal frontend contract change; spec only"},
        ],
        "rows": rows,
        "historical_test_conflicts_note": "Candidate-166 freeze subjects stay deselected exactly as in SBRC (11 deselections) until the coordinated cache bump.",
    }


def main() -> int:
    rec = baseline_receipt()
    C.write_json(C.RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json", rec)
    inv = rec["product_invariants_at_receipt"]
    print("invariants", {k: inv[k] for k in ("DEFAULT_SEARCH_ENGINE", "DEFAULT_MODEL2_POLICY_PROFILE", "operator_contract_hash_v2", "CACHE_VERSION")}, "rel98_ok", inv["rel98_artifact_sha256"] == C.REL98_SHA256)
    mat = conflict_matrix()
    C.write_json(C.RUN_DIR / "REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json", mat)
    print("paths", mat["path_counts"], "direct_overlaps", mat["direct_overlap_count"], "ss2∩main_dirty", mat["ss2_paths_overlapping_main_uncommitted"])
    rc = sbrc_reconciliation()
    C.write_json(C.RUN_DIR / "SBRC_EVIDENCE_RECONCILIATION.json", rc)
    d = rc["case_decomposition"]
    print("sbrc sums", rc["integrity"]["sbrc_run_dir_sha256sums"]["verified"], "/", rc["integrity"]["sbrc_run_dir_sha256sums"]["entries"],
          "total", d["recomputed_total"], "replay", d["replay_total_recomputed"], "bundles", d["offline_student_bundles_recomputed"],
          "cross_dups", len(rc["cross_pool_overlap_by_geometric_signature"]["duplicate_groups_across_pools"]),
          "within_dups", len(rc["cross_pool_overlap_by_geometric_signature"]["duplicate_groups_within_pool"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
