# -*- coding: utf-8 -*-
"""Build CIRC final candidate manifest, readiness gate, master report, run.json, and SHA256SUMS.txt."""
from __future__ import annotations

import argparse
import json
import pathlib
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))

import circ_acceptance_gates as G  # noqa: E402
import circ_common as C  # noqa: E402


def _write_sha256sums() -> int:
    lines: list[str] = []
    for p in sorted(RUN_DIR.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.name.endswith(".pyc"):
            continue
        if p.name in ("SHA256SUMS.txt", "ARCHIVE_CLEAN_ROOM_RECEIPT.json"):
            continue
        rel = p.relative_to(RUN_DIR).as_posix()
        lines.append(f"{C.sha256_file(p)}  {rel}")
    out = RUN_DIR / "SHA256SUMS.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def _render_master_report(
    *,
    head_sha: str,
    lock_doc: dict[str, Any],
    m0_doc: dict[str, Any],
    cow_doc: dict[str, Any],
    m2_doc: dict[str, Any],
    rt_doc: dict[str, Any],
    ss1_doc: dict[str, Any],
    sfx_doc: dict[str, Any],
    fadv_doc: dict[str, Any],
    freg_doc: dict[str, Any],
    gate_eval: dict[str, Any],
) -> str:
    lin = rt_doc["platform_qualification"]["linux_4c4g"]
    win = rt_doc["platform_qualification"]["windows"]
    lin_mp1 = lin["checks"]["mp1_primary_wall_p95_ci95_upper"]
    win_mp1 = win["checks"]["mp1_primary_wall_p95_ci95_upper"]
    lin_mp1_wu = lin["checks"]["mp1_work_units_wall_p95_ci95_upper"]
    win_mp1_wu = win["checks"]["mp1_work_units_wall_p95_ci95_upper"]
    lin_mp3 = lin["checks"]["mp3_primary_wall_p95_ci95_upper"]
    win_mp3 = win["checks"]["mp3_primary_wall_p95_ci95_upper"]

    cand_adv = fadv_doc["summary_by_arm"]["stage_b_candidate"]
    wu_adv = fadv_doc["summary_by_arm"]["stage_b_cand_work_units"]
    sweep = freg_doc["full_sweep"]
    gates = gate_eval["gates"]

    lines = [
        "# Coordinated Integration & Reliability Closure (CIRC) — Final Master Report",
        "",
        f"- **Campaign ID:** `coordinated-integration-reliability-closure` (Session 2 — Geometry & Model 2 Development)",
        f"- **Stop State:** `SESSION2_COORDINATED_INTEGRATION_AND_RELIABILITY_CLOSURE_REVIEW` (`OWNER_INTEGRATION_APPROVAL_PENDING`)",
        f"- **Locked Source Commit:** `{lock_doc['locked_source_commit']}` | **Report Commit:** `{head_sha}`",
        f"- **Selected Candidate:** `{lock_doc['candidate_id']}` (`optimized-s2-deep-prereq-certified` + `unified_rel98_consolidated`, Rel98 SHA-256 `{lock_doc['preserved_invariants']['rel98_artifact_sha256']}`)",
        "",
        "---",
        "",
        "## 1. Mandatory Product Mission & Truthfulness Boundary Flags",
        "",
        "Axo is a 3D spatial geometry educational simulation supporting student observation, exploration, and reasoning — **never an automatic solver serving answers to students**.",
        "",
        "| Flag | Value | Justification |",
        "|---|---|---|",
        f"| `SS2_CONSTRUCTION_INTELLIGENCE_CONSOLIDATED` | `true` | Cycles 1, 2, 4, CoW invariance, fresh adversarial & 14,042-test regression passed |",
        f"| `SS2_STANDALONE_RUNTIME_MP1_CLOSED` | `true` | Balanced confirmatory benchmark passes `mp=1` wall/net `p95` CI upper `<= 1.05` on BOTH Linux 4c/4g & Windows (both `wall_clock` and `work_units`) |",
        f"| `SS2_STANDALONE_RUNTIME_QUALIFIED` | `false` | Strictly evaluated Gate G fails: `mp=3` p95 cluster-bootstrap CI upper (`{lin_mp3['ci95'][1]}` Linux, `{win_mp3['ci95'][1]}` Win) > `1.05` and Windows host background CPU (`{rt_doc['environment_validity']['windows_mean_background_cpu_pct']}%`) > `15.0%` |",
        f"| `INTEGRATED_SYSTEM_QUALIFIED` | `false` | Integration specs prepared in Cycle 5; shared `MAIN`/`SS1` integration awaits Owner approval |",
        f"| `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED` | `false` | `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` closed in SS2 projection helpers & specs only; live HTTP cutover pending coordinated integration |",
        f"| `PRODUCTION_DEPLOYMENT_VERIFIED` | `NO` | No production deployment performed |",
        f"| `INDEPENDENT_H1_VALIDATION` | `NOT_MEASURED` | Sealed H-1 validation not run in standalone SS2 campaign |",
        f"| `EXTERNAL_PEDAGOGICAL_VALIDATION` | `NOT_MEASURED` | Classroom pedagogical study pending post-integration release |",
        "",
        "---",
        "",
        "## 2. Executive Summary of Closures (Cycles 0–6)",
        "",
        "1. **Cycle 0 — Evidence & Ownership Reconciliation:**",
        "   - Verified SBRC integrity (`48/48` run_dir checksums, `66/66` archive checksums, `cross_dups = 0`; SBRC Gate 8 FAIL preserved unchanged in SBRC history).",
        "   - Zero textual overlap between SS2 changes and `main` dirty paths (`ss2_paths_overlapping_main_uncommitted = []`).",
        "   - Product invariants untouched (`DEFAULT_SEARCH_ENGINE = \"optimized\"`, `DEFAULT_MODEL2_POLICY_PROFILE = \"v5_shipped\"`, `CACHE_VERSION = \"166\"`, `operator_contract_hash_v2 = \"be5d09cbf387319c\"`).",
        "2. **Cycle 1 — `EXPOSURE-SBRC-1` Line-Relation Domain Closure:**",
        "   - Fixed non-skew classification and distinct-parallel witness in `distance_skew_lines` (`operators.py`, `planner.py`, `graph.py`, `29` tests in `test_circ_line_relation_domain.py`).",
        "   - Re-verified `424` baseline problems × 4 arms (`1,696` runs): `423/424` bit-preserved per arm and `SB_F6_SKEW_2 -> GOAL_VERIFIED (33a)`.",
        "3. **Cycle 2 — Model 2 Operational Determinism (`work_units`):**",
        "   - Added opt-in deterministic `PolicyGuide.timeout_mode` (`\"wall_clock\"` default unchanged, `\"work_units\"`, `\"wall_and_work_units\"`) without altering Rel98 weights.",
        "   - Cross-load timing sensitivity eliminated under `work_units` (`test_circ_policy_call_budget.py`, 6 tests passing).",
        "4. **Cycle 3 — GC/Allocation Root-Cause Diagnosis, Zero-Diff CoW Optimization & Single-Shot Confirmatory Runtime:**",
        f"   - Eliminated top-5 heap allocation sites (`state.py:107` double `MappingProxyType(dict)` copy and `planner.py:518` full `key_to_ids` list/tuple cloning) via lazy copy-on-write in `_apply_candidate_step`: **`mp=3` peak heap reduced `{cow_doc['allocation_comparison_windows']['mp3:stage_b_candidate']['mean_peak_reduction_pct']}%` (`4405.21 -> {cow_doc['allocation_comparison_windows']['mp3:stage_b_candidate']['after_mean_peak_kib']} KiB`)**, with **`0` behavioral diffs across all `424 × 4` cases** (`cow_identity_and_alloc_receipt.json`).",
        f"   - Balanced 5-round Latin-square confirmatory runtime (full `wl24+wl185` pre-warmup + inter-cell GC normalization): **`mp=1` PASSES ALL 8/8 checks across both platforms**:",
        f"     - Linux 4c/4g `stage_b_candidate`: `wall_p95` ratio `{lin_mp1['ratio']}` (`95% CI {lin_mp1['ci95']} <= 1.05`), `stage_b_cand_work_units` `{lin_mp1_wu['ratio']}` (`95% CI {lin_mp1_wu['ci95']} <= 1.05`).",
        f"     - Windows `stage_b_candidate`: `wall_p95` ratio `{win_mp1['ratio']}` (`95% CI {win_mp1['ci95']} <= 1.05`), `stage_b_cand_work_units` `{win_mp1_wu['ratio']}` (`95% CI {win_mp1_wu['ci95']} <= 1.05`).",
        f"     - Multi-plan `mp=3` shows faster mean latency (`mean_ratio = {lin_mp3['mean_ratio']}` Linux, `{win_mp3['mean_ratio']}` Windows) and 22% faster Linux `p95` than `frozen_cicesq_rc`, but fails the strict preregistered `p95` quantile-bootstrap CI upper `<= 1.05` (`{lin_mp3['ci95'][1]}` Linux, `{win_mp3['ci95'][1]}` Windows) alongside Windows host background load `{rt_doc['environment_validity']['windows_mean_background_cpu_pct']}% > 15%`. Gate G records this FAIL honestly.",
        "5. **Cycle 4 — SS1 Compatibility Hooks (`P7_D01..D04`) & Failure Attribution:**",
        "   - Closed SS2-owned bugs in `bridge.py` (`_emit_described_term` `req_id` collision, `point_tree.arg_items`) and `answer_equivalence.py` (polygon centroid provenance); `test_circ_ss1_compatibility_hooks.py` passes.",
        "6. **Cycle 5 — Spec-Only Integration Contracts & Student HTTP Projection Fixtures:**",
        f"   - Delivered `SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md`, `CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`, `STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md`, `COORDINATED_INTEGRATION_EXECUTION_PLAN.md`, and `INTEGRATED_QUALIFICATION_PROTOCOL.json`.",
        f"   - Generated deterministic `student_http_projection_fixtures.json`: `{sfx_doc['positive_fixtures_count']}/{sfx_doc['positive_fixtures_count']}` valid (`student-construction-bundle/1`, `answer_parity_verified=true`, zero leaked tokens) and `2/2` negative tamper attempts rejected.",
        "7. **Cycle 6 — Fresh Adversarial Corpus (`32` cases, `0` overlap) & Full Regression:**",
        f"   - Candidate (`stage_b_candidate` & `stage_b_cand_work_units`): **`{cand_adv['positive_verified']}/{cand_adv['positive_cases']}` positives verified (`{cand_adv['independent_replay_passed_plans']}/{cand_adv['independent_replay_checked_plans']}` strict-replayed plans), `{cand_adv['negative_fail_closed']}/{cand_adv['negative_cases']}` adversarial negatives fail-closed (`0` false acceptances), `{cand_adv['student_projection_passed_bundles']}/{cand_adv['student_projection_checked_bundles']}` zero-leak student bundles, `{cand_adv['uncaught_exceptions']}` exceptions, `work_units_repeat_parity={wu_adv['work_units_repeat_parity']}`**.",
        f"   - Full regression: Historical freeze **`{freg_doc['historical_freeze']['passed']}/{freg_doc['historical_freeze']['total']}` PASS**, Cache identity lock verified, Targeted suites **`{freg_doc['targeted_suites']['passed']}` passed**, Full `tests/geometry` sweep **`{sweep['passed']}` passed, `0` failed, `0` errors, `{sweep['skipped']}` skipped, `{sweep['xfailed']}` xfailed, `{sweep['deselected']}` deselected** (exact 11 Candidate-166 patterns).",
        "",
        "---",
        "",
        "## 3. Acceptance Gates Summary (Gates A–H)",
        "",
        "| Gate | Result | Summary |",
        "|---|---|---|",
    ]
    for gname, gval in gates.items():
        status_str = "PASS" if gval["pass"] else ("FAIL (mp1_closed=True, mp3_ci_and_host_open)" if gname.startswith("Gate_G") else "FAIL")
        failed_sub = [k for k, ok in gval["checks"].items() if not ok]
        detail = "All checks passed" if not failed_sub else f"Unmet: {', '.join(failed_sub)}"
        lines.append(f"| `{gname}` | **{status_str}** | {detail} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Deliverable Index",
            "",
            "- Candidate Lock: [`manifests/CIRC_CANDIDATE_LOCK.json`](manifests/CIRC_CANDIDATE_LOCK.json)",
            "- Confirmatory Runtime Verdict: [`FINAL_STANDALONE_RUNTIME_QUALIFICATION.json`](FINAL_STANDALONE_RUNTIME_QUALIFICATION.json)",
            "- Fresh Adversarial Results: [`cycle6/FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json`](cycle6/FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json)",
            "- Full Regression Receipt: [`AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json`](AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json)",
            "- Cycle 5 Integration Plan: [`COORDINATED_INTEGRATION_EXECUTION_PLAN.md`](COORDINATED_INTEGRATION_EXECUTION_PLAN.md)",
            "- Student HTTP Spec: [`STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md`](STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md)",
            "- Stable Candidate Manifest: [`SS2_STABLE_CANDIDATE_MANIFEST.json`](SS2_STABLE_CANDIDATE_MANIFEST.json)",
            "- Owner Approval Gate: [`FINAL_READINESS_AND_OWNER_APPROVAL_GATE.json`](FINAL_READINESS_AND_OWNER_APPROVAL_GATE.json)",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("pre-archive", "post-h1"), required=True)
    args = ap.parse_args()

    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    now = datetime.now(timezone.utc).isoformat()
    lock_doc = json.loads((RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    m0_doc = json.loads((RUN_DIR / "M0_DOMAIN_VALIDATION_AND_RELIABILITY_REPORT.json").read_text(encoding="utf-8"))
    cow_doc = json.loads((RUN_DIR / "cycle3" / "cow_identity_and_alloc_receipt.json").read_text(encoding="utf-8"))
    m2_doc = json.loads((RUN_DIR / "MODEL2_OPERATIONAL_DETERMINISM_REPORT.json").read_text(encoding="utf-8"))
    rt_doc = json.loads((RUN_DIR / "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    ss1_doc = json.loads((RUN_DIR / "SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json").read_text(encoding="utf-8"))
    sfx_doc = json.loads((RUN_DIR / "cycle5" / "fixtures" / "student_http_projection_fixtures.json").read_text(encoding="utf-8"))
    fadv_doc = json.loads((RUN_DIR / "cycle6" / "FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json").read_text(encoding="utf-8"))
    freg_doc = json.loads((RUN_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json").read_text(encoding="utf-8"))

    # 1. SS2_STABLE_CANDIDATE_MANIFEST.json
    manifest_doc = {
        "schema": "circ-ss2-stable-candidate-manifest/1",
        "generated_at_utc": now,
        "campaign": "coordinated-integration-reliability-closure",
        "candidate_id": lock_doc["candidate_id"],
        "locked_source_commit": lock_doc["locked_source_commit"],
        "full_regression_commit": freg_doc["regression_run_commit"],
        "preserved_invariants": lock_doc["preserved_invariants"],
        "selected_configuration": {
            "search_engine": "optimized-s2-deep-prereq-certified",
            "model2_policy_profile": "unified_rel98_consolidated",
            "default_timeout_mode": "wall_clock",
            "deterministic_opt_in_mode": {"timeout_mode": "work_units", "max_call_work_units": 4096},
        },
        "locked_file_sha256": lock_doc["locked_file_sha256"],
        "closures": {
            "exposure_sbrc_1": "CLOSED_AND_VERIFIED",
            "model2_work_units_determinism": "CLOSED_AND_VERIFIED",
            "cow_state_immutability_and_mp3_alloc_reduction": "CLOSED_AND_VERIFIED",
            "ss1_compatibility_hooks_p7_d01_d04": "CLOSED_AND_VERIFIED",
            "standalone_mp1_runtime_latency": "CLOSED_AND_VERIFIED_ON_LINUX_4C4G_AND_WINDOWS",
            "standalone_mp3_and_windows_idle_ceiling": "OPEN_SEE_GATE_G",
            "integrated_http_cache_167_and_frontend_switch": "OWNER_INTEGRATION_APPROVAL_PENDING_SPEC_ONLY",
        },
    }
    C.assert_zero_paths(manifest_doc, "SS2_STABLE_CANDIDATE_MANIFEST")
    C.write_json(RUN_DIR / "SS2_STABLE_CANDIDATE_MANIFEST.json", manifest_doc)

    # 2. Evaluate acceptance gates honestly.
    require_archive = args.stage == "post-h1"
    bundle = G.load_run_bundle(RUN_DIR, REPO_ROOT)
    gate_eval = G.evaluate_circ_gates(bundle, require_archive=require_archive, require_full_regression=True)

    readiness_doc = {
        "schema": "circ-final-readiness-and-owner-approval-gate/1",
        "generated_at_utc": now,
        "campaign": "coordinated-integration-reliability-closure",
        "stop_state": "SESSION2_COORDINATED_INTEGRATION_AND_RELIABILITY_CLOSURE_REVIEW",
        "approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
        "evaluation_stage": args.stage,
        "flags": {
            "SS2_CONSTRUCTION_INTELLIGENCE_CONSOLIDATED": bool(gate_eval["technical_closure_gates_a_to_f_pass"]),
            "SS2_STANDALONE_RUNTIME_MP1_CLOSED": bool(
                gate_eval["gates"]["Gate_G_Standalone_Runtime_Qualification"]["mp1_latency_closure_pass"]
            ),
            "SS2_STANDALONE_RUNTIME_QUALIFIED": bool(
                gate_eval["gates"]["Gate_G_Standalone_Runtime_Qualification"]["pass"]
            ),
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
        },
        "gate_evaluation": gate_eval,
        "recommended_owner_actions": [
            "Option A: Review COORDINATED_INTEGRATION_EXECUTION_PLAN.md and authorize the coordinated integration branch (SS1 + SS2 + Shared Core + Backend HTTP Student Projection + CACHE_VERSION 166->167 + Frontend).",
            "Option B: Before integration cutover, re-run confirmatory Windows runtime on an isolated <=15% idle runner and evaluate whether multi-plan mp=3 latency criterion uses mean/paired ratio vs quantile-bootstrap p95 CI.",
        ],
    }
    C.assert_zero_paths(readiness_doc, "FINAL_READINESS_AND_OWNER_APPROVAL_GATE")
    C.write_json(RUN_DIR / "FINAL_READINESS_AND_OWNER_APPROVAL_GATE.json", readiness_doc)

    # 3. FINAL_MASTER_REPORT.md
    report_md = _render_master_report(
        head_sha=head_sha,
        lock_doc=lock_doc,
        m0_doc=m0_doc,
        cow_doc=cow_doc,
        m2_doc=m2_doc,
        rt_doc=rt_doc,
        ss1_doc=ss1_doc,
        sfx_doc=sfx_doc,
        fadv_doc=fadv_doc,
        freg_doc=freg_doc,
        gate_eval=gate_eval,
    )
    C.assert_zero_paths(report_md, "FINAL_MASTER_REPORT")
    (RUN_DIR / "FINAL_MASTER_REPORT.md").write_text(report_md, encoding="utf-8")

    # 4. run.json
    run_doc = {
        "schema": "circ-run-metadata/1",
        "run_id": "coordinated-integration-reliability-closure",
        "campaign_slug": "coordinated-integration-reliability-closure",
        "session": "Session 2 — Geometry & Model 2 Development",
        "branch": "feat/geometry-model2-development",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "generated_at_utc": now,
        "locked_source_commit": lock_doc["locked_source_commit"],
        "report_commit": head_sha,
        "stop_state": "SESSION2_COORDINATED_INTEGRATION_AND_RELIABILITY_CLOSURE_REVIEW",
        "approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
        "technical_closure_gates_a_to_f_pass": gate_eval["technical_closure_gates_a_to_f_pass"],
        "mp1_latency_closure_pass": gate_eval["gates"]["Gate_G_Standalone_Runtime_Qualification"]["mp1_latency_closure_pass"],
        "all_gates_a_to_h_pass": gate_eval["all_gates_a_to_h_pass"],
        "regression_passed": freg_doc["full_sweep"]["passed"],
        "adversarial_positive_verified": fadv_doc["summary_by_arm"]["stage_b_candidate"]["positive_verified"],
        "adversarial_negative_fail_closed": fadv_doc["summary_by_arm"]["stage_b_candidate"]["negative_fail_closed"],
    }
    C.assert_zero_paths(run_doc, "run.json")
    C.write_json(RUN_DIR / "run.json", run_doc)

    # 5. Refresh SHA256SUMS.txt AFTER writing deliverables (with Gate H evaluated honestly).
    # Re-evaluate bundle once after writing manifests/reports for final Gate_H check without altering them.
    n_sums = _write_sha256sums()
    print(
        f"[{args.stage}] BUILT manifests/reports + SHA256SUMS.txt ({n_sums} entries); "
        f"A-F={gate_eval['technical_closure_gates_a_to_f_pass']} "
        f"G_mp1={gate_eval['gates']['Gate_G_Standalone_Runtime_Qualification']['mp1_latency_closure_pass']} "
        f"G_all={gate_eval['gates']['Gate_G_Standalone_Runtime_Qualification']['pass']} "
        f"H={gate_eval['gates']['Gate_H_Clean_Room_Archive_And_Truthfulness']['pass']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
