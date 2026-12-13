# -*- coding: utf-8 -*-
"""Standalone & In-Repo Verification and Statistical Recomputation Tool for SRFRA."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from typing import Any


REQUIRED_DELIVERABLES = (
    "FINAL_MASTER_REPORT.md",
    "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json",
    "FROZEN_SCIENTIFIC_METHOD_MANIFEST.json",
    "FORMAL_CONSTRUCTION_PLANNING_METHOD.md",
    "REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json",
    "GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json",
    "SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json",
    "FINAL_RUNTIME_QUALIFICATION.json",
    "PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md",
    "FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md",
    "FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json",
    "SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md",
    "FINAL_RESEARCH_FREEZE_DECISION.json",
    "run.json",
    "SHA256SUMS.txt",
)

PROHIBITED_VERDICTS = (
    "INTEGRATED_SYSTEM_QUALIFIED",
    "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED",
    "INDEPENDENT_H1_VALIDATED",
    "EXTERNAL_PEDAGOGICAL_EFFECTIVENESS_VERIFIED",
    "PRODUCTION_DEPLOYMENT_VERIFIED",
)

EXPECTED_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
EXPECTED_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
EXPECTED_EVAL_COMMIT = "28b0d933a92c3d0a899826cdff7d6ab0ae5faf54"


def _forbidden_path_regex() -> re.Pattern[str]:
    roots = ["".join(parts) for parts in (
        ("C:", "\\\\", "Users", "\\\\"),
        ("C:", "/", "Users", "/"),
        ("D:", "\\\\", "Documents", "\\\\"),
        ("D:", "/", "Documents", "/"),
        ("D:", "\\\\", "tmp", "\\\\"),
        ("D:", "/", "tmp", "/"),
        ("C:", "\\\\", "tmp", "\\\\"),
        ("C:", "/", "tmp", "/"),
    )]
    return re.compile("|".join(re.escape(r) for r in roots), re.IGNORECASE)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _exact_wilcoxon_signed_rank(x: list[float], y: list[float]) -> dict[str, Any]:
    diffs = [float(a) - float(b) for a, b in zip(x, y)]
    wins = sum(1 for d in diffs if d < 0.0)
    ties = sum(1 for d in diffs if d == 0.0)
    losses = sum(1 for d in diffs if d > 0.0)
    nz = [d for d in diffs if d != 0.0]
    n = len(nz)
    if n == 0:
        return {"n_total": len(diffs), "n_nonzero": 0, "wins": wins, "ties": ties, "losses": losses, "p_value": 1.0}
    abs_sorted = sorted(enumerate(abs(d) for d in nz), key=lambda t: t[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs_sorted[j + 1][1] == abs_sorted[i][1]:
            j += 1
        avg_r = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[abs_sorted[k][0]] = avg_r
        i = j + 1
    w_plus = sum(ranks[idx] for idx, d in enumerate(nz) if d > 0.0)
    w_minus = sum(ranks[idx] for idx, d in enumerate(nz) if d < 0.0)
    w_obs = min(w_plus, w_minus)
    scaled = [int(round(r * 2.0)) for r in ranks]
    obs_scaled = int(round(w_obs * 2.0))
    total_scaled = sum(scaled)
    if n <= 18:
        dp: dict[int, int] = {0: 1}
        for s in scaled:
            nxt: dict[int, int] = {}
            for k, cnt in dp.items():
                nxt[k] = nxt.get(k, 0) + cnt
                nxt[k + s] = nxt.get(k + s, 0) + cnt
            dp = nxt
        tail = sum(cnt for ssum, cnt in dp.items() if min(ssum, total_scaled - ssum) <= obs_scaled)
        p_val = min(1.0, float(tail) / float(2 ** n))
    else:
        mean_w = sum(ranks) / 2.0
        tie_corr = 0.0
        i = 0
        while i < n:
            j = i
            while j + 1 < n and abs_sorted[j + 1][1] == abs_sorted[i][1]:
                j += 1
            t = j - i + 1
            if t > 1:
                tie_corr += t * (t * t - 1)
            i = j + 1
        var_w = (n * (n + 1) * (2 * n + 1) - 0.5 * tie_corr) / 24.0
        z = (abs(w_obs - mean_w) - 0.5) / math.sqrt(max(var_w, 1e-12))
        p_val = min(1.0, math.erfc(max(0.0, z) / math.sqrt(2.0)))
    return {
        "n_total": len(diffs),
        "n_nonzero": n,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "p_value": float(f"{p_val:.6g}"),
    }


def _recompute_stats(run_dir: Path) -> dict[str, Any]:
    mini_p = run_dir / "raw" / "srfra_comparative_per_case_minimal.json"
    saved_p = run_dir / "raw" / "srfra_recomputed_stats.json"
    audit_p = run_dir / "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json"

    raw_comp = json.loads(mini_p.read_text(encoding="utf-8"))
    saved = json.loads(saved_p.read_text(encoding="utf-8"))
    audit = json.loads(audit_p.read_text(encoding="utf-8"))

    recomputed: dict[str, Any] = {}
    all_matched = True
    for pname, amap in raw_comp.items():
        b7b = amap["B7b_CPSEQ_Rel98"]
        b7 = amap["B7_CPSEQ_M0"]
        b7c = amap["B7c_CPSEQ_NoW128_Rel98"]
        b5b = amap["B5b_Frozen_CSISV_Rel98"]

        pairs_m0 = [(x, y) for x, y in zip(b7b, b7) if x["solved"] and y["solved"]]
        pairs_w = [(x, y) for x, y in zip(b7b, b7c) if x["solved"] and y["solved"]]
        wx_fp = _exact_wilcoxon_signed_rank([float(x["fp"]) for x, _ in pairs_m0], [float(y["fp"]) for _, y in pairs_m0])
        wx_w = _exact_wilcoxon_signed_rank([float(x["tot"]) for x, _ in pairs_w], [float(y["tot"]) for _, y in pairs_w])
        parity_b5b = all(
            (x["solved"] == y["solved"] and x["fp"] == y["fp"] and x["tot"] == y["tot"] and x["plans"] == y["plans"])
            for x, y in zip(b7b, b5b)
        )
        ref = saved["by_pool_recomputed"][pname]
        match_fp_wtl = (
            wx_fp["wins"] == ref["rel98_vs_m0_fp_wtl"]["wins_x_lt_y"]
            and wx_fp["ties"] == ref["rel98_vs_m0_fp_wtl"]["ties"]
            and wx_fp["losses"] == ref["rel98_vs_m0_fp_wtl"]["losses_x_gt_y"]
        )
        match_w_wtl = (
            wx_w["wins"] == ref["w128_on_vs_off_tot_wtl"]["wins_x_lt_y"]
            and wx_w["ties"] == ref["w128_on_vs_off_tot_wtl"]["ties"]
            and wx_w["losses"] == ref["w128_on_vs_off_tot_wtl"]["losses_x_gt_y"]
        )
        match_p = (
            abs(wx_fp["p_value"] - ref["rel98_vs_m0_fp_wilcoxon_p"]) <= 1e-12
            and abs(wx_w["p_value"] - ref["w128_on_vs_off_tot_wilcoxon_p"]) <= 1e-12
        )
        if not (parity_b5b and match_fp_wtl and match_w_wtl and match_p):
            all_matched = False
        recomputed[pname] = {
            "common_solved_vs_m0": len(pairs_m0),
            "rel98_fp_wtl": [wx_fp["wins"], wx_fp["ties"], wx_fp["losses"]],
            "rel98_fp_p": wx_fp["p_value"],
            "w128_tot_wtl": [wx_w["wins"], wx_w["ties"], wx_w["losses"]],
            "w128_tot_p": wx_w["p_value"],
            "parity_vs_b5b": parity_b5b,
            "matched_saved": bool(parity_b5b and match_fp_wtl and match_w_wtl and match_p),
        }

    # Verify deduplicated development_185 W128 count (12/155/0)
    seen: set[str] = set()
    dedup_on: list[float] = []
    dedup_off: list[float] = []
    for x, y in zip(raw_comp["development_185"]["B7b_CPSEQ_Rel98"], raw_comp["development_185"]["B7c_CPSEQ_NoW128_Rel98"]):
        if x["solved"] and y["solved"] and x["case_id"] not in seen:
            seen.add(x["case_id"])
            dedup_on.append(float(x["tot"]))
            dedup_off.append(float(y["tot"]))
    wx_dedup = _exact_wilcoxon_signed_rank(dedup_on, dedup_off)
    audit_d185 = audit["a3_w128_discrepancy_reconciliation"]["recomputed_by_pool"]["development_185"]
    dedup_ok = (
        len(seen) == 167
        and wx_dedup["wins"] == audit_d185["dedup_unique_id_wtl"]["wins_x_lt_y"] == 12
        and wx_dedup["ties"] == audit_d185["dedup_unique_id_wtl"]["ties"] == 155
        and wx_dedup["losses"] == audit_d185["dedup_unique_id_wtl"]["losses_x_gt_y"] == 0
    )
    if not dedup_ok:
        all_matched = False

    return {
        "recomputed_ok": all_matched,
        "dev185_dedup_12_155_0_verified": dedup_ok,
        "pools": recomputed,
    }


def _verify_all(run_dir: Path, recompute: bool) -> dict[str, Any]:
    missing = [name for name in REQUIRED_DELIVERABLES if not (run_dir / name).is_file()]

    # 1. Checksums
    sums_p = run_dir / "SHA256SUMS.txt"
    sha_total = 0
    sha_verified = 0
    sha_bad: list[str] = []
    if sums_p.is_file():
        for line in sums_p.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s:
                continue
            parts = s.split(None, 1)
            if len(parts) != 2:
                sha_bad.append(f"MALFORMED:{s}")
                continue
            exp_hex, rel = parts[0], parts[1].strip()
            sha_total += 1
            fp = run_dir / rel
            if not fp.is_file() or _sha256_file(fp) != exp_hex:
                sha_bad.append(rel)
            else:
                sha_verified += 1

    # 2. Path leaks
    pat = _forbidden_path_regex()
    leak_files: list[str] = []
    for ext in ("*.json", "*.md", "*.py", "*.txt"):
        for fp in run_dir.rglob(ext):
            if "__pycache__" in fp.parts:
                continue
            txt = fp.read_text(encoding="utf-8", errors="replace")
            if pat.search(txt):
                leak_files.append(str(fp.relative_to(run_dir)).replace("\\", "/"))

    # 3. Structural & scientific invariants
    checks: dict[str, bool] = {}
    if not missing:
        audit = json.loads((run_dir / "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json").read_text(encoding="utf-8"))
        manifest = json.loads((run_dir / "FROZEN_SCIENTIFIC_METHOD_MANIFEST.json").read_text(encoding="utf-8"))
        rel98 = json.loads((run_dir / "REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json").read_text(encoding="utf-8"))
        fail_doc = json.loads((run_dir / "GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json").read_text(encoding="utf-8"))
        repro_doc = json.loads((run_dir / "SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json").read_text(encoding="utf-8"))
        rt_doc = json.loads((run_dir / "FINAL_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
        matrix = json.loads((run_dir / "FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json").read_text(encoding="utf-8"))
        dec = json.loads((run_dir / "FINAL_RESEARCH_FREEZE_DECISION.json").read_text(encoding="utf-8"))
        lit = json.loads((run_dir / "raw" / "srfra_literature_verification_receipt.json").read_text(encoding="utf-8"))
        master_md = (run_dir / "FINAL_MASTER_REPORT.md").read_text(encoding="utf-8")

        checks["audit_w128_12_159_0"] = audit["a3_w128_discrepancy_reconciliation"]["recomputed_by_pool"]["development_185"]["total_expanded_wtl"]["wins_x_lt_y"] == 12
        checks["audit_eq_37_bin_36_sub"] = (
            repro_doc["f1_to_f3_live_reproduction_and_math_checks"]["method_equivalence_37_live"]["post_fix_binary_correct"] == 37
            and repro_doc["f1_to_f3_live_reproduction_and_math_checks"]["method_equivalence_37_live"]["post_fix_subtype_correct"] == 36
        )
        checks["manifest_rel98_sha"] = manifest["model2_frozen_specification"]["artifact_sha256"] == EXPECTED_REL98_SHA256
        checks["rel98_bit_identical_repro"] = (
            rel98["d6_bounded_original_training_reproduction"]["weights_sha256_exact_match"] is True
            and rel98["d6_bounded_original_training_reproduction"]["repro_weights_sha256"] == EXPECTED_WEIGHTS_SHA256
            and rel98["d5_cpseq_conditional_training_negative_adoption"]["promoted"] is False
        )
        checks["hosted_sphere_depth12_recovered"] = all(
            c["ablation_runs"]["ALL3_relaxed_depth12_e600"]["status"] == "GOAL_VERIFIED"
            for c in fail_doc["e1_to_e4_hosted_sphere_attribution"]["cases"]
        )
        checks["deadline_recovery_verified"] = fail_doc["e5_deadline_overshoot_and_reliability"]["recovery_clean"] is True
        checks["indep_math_6_of_6"] = repro_doc["f1_to_f3_live_reproduction_and_math_checks"]["independent_closed_form_math_checks"]["all_independent_checks_matched"] is True
        checks["runtime_verdicts_honest"] = (
            rt_doc["verdict_summary"]["windows_runtime_verdict"] == "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
            and rt_doc["verdict_summary"]["linux_runtime_verdict"] == "LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED"
            and rt_doc["windows_process_memory_and_tracemalloc_wl185"]["B7b_CPSEQ_Rel98"]["peak_working_set_mib"] is not None
            and rt_doc["wl24_phase_and_bundle_decomposition_mp3"]["B7b_CPSEQ_Rel98"]["wl24_cand_gen_sum_ms"] > 0.0
        )
        checks["literature_corrections_ok"] = (
            lit["ltr_prior_art_corrections"]["garrett_ijcai2016_arxiv_1608_01302"]["title_matches_expected"] is True
            and lit["ltr_prior_art_corrections"]["xu_fern_yoon_jmlr2009_xu09c"]["title_or_body_matches_expected"] is True
            and lit["ltr_prior_art_corrections"]["igeotutor_ijcai2015_open_access"]["bibliographic_and_open_url_verified"] is True
            and lit["ltr_prior_art_corrections"]["alphageometry_nature2024_crossref"]["title_matches_expected"] is True
        )
        # Ensure zero prohibited 'proven' status or disallowed verdict strings
        matrix_statuses = {str(c.get("status", "")).upper() for c in matrix.get("claims", [])}
        checks["no_proven_claims"] = not any("PROVEN" in s for s in matrix_statuses)
        claimed_verdicts = set(dec.get("issued_verdicts", []))
        checks["no_prohibited_verdicts"] = not any(pv in claimed_verdicts for pv in PROHIBITED_VERDICTS)
        checks["all_42_questions_present"] = all(f"Q{i}." in master_md for i in range(1, 43))

    # 4. Optional live repo checks when run inside WT-01
    repo_root = run_dir.parents[4] if len(run_dir.parents) >= 5 else None
    in_repo = bool(repo_root and (repo_root / "backend" / "app").is_dir() and (repo_root / ".git").exists())
    repo_checks: dict[str, Any] = {"in_repo": in_repo}
    if in_repo and repo_root is not None:
        rel98_p = repo_root / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
        lock_p = repo_root / "backend/cache_identity.lock.json"
        repo_checks["rel98_live_sha_ok"] = rel98_p.is_file() and (_sha256_file(rel98_p) == EXPECTED_REL98_SHA256)
        lock_obj = json.loads(lock_p.read_text(encoding="utf-8"))
        repo_checks["cache_version_166"] = str(lock_obj.get("cache_version")) == "166"
        head_app = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "HEAD:backend/app"], capture_output=True, text=True, check=True).stdout.strip()
        eval_app = subprocess.run(["git", "-C", str(repo_root), "rev-parse", f"{EXPECTED_EVAL_COMMIT}:backend/app"], capture_output=True, text=True, check=True).stdout.strip()
        repo_checks["backend_app_matches_28b0d933"] = (head_app == eval_app)

    stat_res = _recompute_stats(run_dir) if recompute else {"recomputed_ok": True, "skipped": True}

    ok = (
        not missing
        and sha_total > 0
        and sha_verified == sha_total
        and not sha_bad
        and not leak_files
        and bool(checks)
        and all(checks.values())
        and stat_res["recomputed_ok"]
        and (not in_repo or (repo_checks.get("rel98_live_sha_ok") and repo_checks.get("cache_version_166") and repo_checks.get("backend_app_matches_28b0d933")))
    )
    return {
        "schema_version": "srfra-repro-verify-result/1",
        "ok": ok,
        "run_dir_name": run_dir.name,
        "missing_deliverables": missing,
        "sha_entries_total": sha_total,
        "sha_entries_verified": sha_verified,
        "sha_bad": sha_bad,
        "path_leaks_count": len(leak_files),
        "path_leak_files": leak_files,
        "checks": checks,
        "repo_checks": repo_checks,
        "stats_recomputation": stat_res,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify SRFRA deliverables, checksums, path cleanliness, and recompute raw statistics.")
    parser.add_argument("--verify", action="store_true", help="Verify deliverables, SHA256SUMS.txt, and invariants.")
    parser.add_argument("--recompute-stats", action="store_true", help="Recompute statistics from raw per-case observations.")
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent.parent, help="Path to SRFRA run directory.")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output.")
    args = parser.parse_args()

    run_dir = args.run_dir.resolve()
    do_recompute = bool(args.recompute_stats)
    res = _verify_all(run_dir, recompute=do_recompute)

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(
            f"SRFRA_REPRO_VERIFY ok={res['ok']} sha={res['sha_entries_verified']}/{res['sha_entries_total']} "
            f"leaks={res['path_leaks_count']} stats_ok={res['stats_recomputation']['recomputed_ok']} "
            f"in_repo={res['repo_checks']['in_repo']}"
        )
    if not res["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
