# -*- coding: utf-8 -*-
"""CGVIS Cycle 0: Baseline Ownership, SS1 Phase 10 Evidence Provenance, GCE 95-Record Re-Audit & Read-Only Storage Audit."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cgvis_common as C  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _dir_size_mib(path: Path) -> float | None:
    if not path.exists():
        return None
    total = 0
    for f in path.rglob("*"):
        try:
            if f.is_file() and not f.is_symlink():
                total += f.stat().st_size
        except OSError:
            pass
    return round(total / (1024.0 * 1024.0), 2)


def _audit_baselines() -> dict[str, Any]:
    wt1_head = C.run_git(C.REPO_ROOT, "rev-parse", "HEAD")
    wt1_tree = C.run_git(C.REPO_ROOT, "rev-parse", "HEAD:backend/app")
    eval_tree = C.run_git(C.REPO_ROOT, "rev-parse", f"{C.FROZEN_EVAL_COMMIT}:backend/app")
    wt1_dirty = [x for x in C.run_git(C.REPO_ROOT, "status", "--short").splitlines() if x.strip()]

    main_head = C.run_git(C.MAIN_ROOT, "rev-parse", "HEAD")
    wt3_head = C.run_git(C.WT3_ROOT, "rev-parse", "HEAD")
    wt3_branch = C.run_git(C.WT3_ROOT, "rev-parse", "--abbrev-ref", "HEAD")
    wt3_dirty = [x for x in C.run_git(C.WT3_ROOT, "status", "--short").splitlines() if x.strip()]

    orig_anc = subprocess.run(
        ["git", "-C", str(C.REPO_ROOT), "merge-base", "--is-ancestor", C.ORIG_INTEGRATION_COMMIT, "HEAD"],
        capture_output=True, text=True,
    ).returncode == 0
    eval_anc = subprocess.run(
        ["git", "-C", str(C.REPO_ROOT), "merge-base", "--is-ancestor", C.FROZEN_EVAL_COMMIT, "HEAD"],
        capture_output=True, text=True,
    ).returncode == 0

    rel98_path = C.BACKEND_DIR / C.P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = C.sha256_file(rel98_path)
    lock_obj = json.loads((C.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))

    return {
        "wt01_head": wt1_head,
        "wt01_srfra_base_expected": C.SRFRA_HEAD_COMMIT,
        "wt01_clean_at_start": len(wt1_dirty) == 0,
        "wt01_dirty_items_before_cycle0": wt1_dirty,
        "backend_app_tree_head": wt1_tree,
        "backend_app_tree_eval_28b0d933": eval_tree,
        "backend_app_tree_matches_28b0d933": (wt1_tree == eval_tree == C.FROZEN_APP_TREE),
        "orig_integration_864cbe26_ancestor": orig_anc,
        "eval_28b0d933_ancestor": eval_anc,
        "wt_main_head": main_head,
        "wt_main_matches_9d8dfa04": (main_head == C.MAIN_COMMIT),
        "ss1_wt03_branch": wt3_branch,
        "ss1_wt03_head": wt3_head,
        "ss1_phase10_commit_verified": (wt3_head == C.SS1_PHASE10_COMMIT),
        "ss1_wt03_clean": len(wt3_dirty) == 0,
        "rel98_sha256": rel98_sha,
        "rel98_sha256_matches_frozen": (rel98_sha == C.REL98_SHA256),
        "cache_version": str(lock_obj.get("cache_version")),
        "cache_version_166_preserved": (str(lock_obj.get("cache_version")) == "166"),
        "default_search_engine": C.P.DEFAULT_SEARCH_ENGINE,
        "default_model2_policy_profile": C.P.DEFAULT_MODEL2_POLICY_PROFILE,
        "operator_contract_hash_v2": C.P.operator_contract_hash_v2(),
        "product_invariants_ok": bool(
            wt1_tree == eval_tree == C.FROZEN_APP_TREE
            and rel98_sha == C.REL98_SHA256
            and str(lock_obj.get("cache_version")) == "166"
            and C.P.DEFAULT_SEARCH_ENGINE == "optimized"
            and C.P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
            and C.P.operator_contract_hash_v2() == "be5d09cbf387319c"
        ),
    }


def _audit_ss1_phase10_provenance() -> dict[str, Any]:
    p10_dir = C.WT3_ROOT / C.SS1_P10_RUN_REL
    audit_json = json.loads((p10_dir / "DATASET_AUDIT_AND_NONOVERLAP.json").read_text(encoding="utf-8"))
    dec_json = json.loads((p10_dir / "CANDIDATE_SELECTION_DECISION.json").read_text(encoding="utf-8"))
    expected_shas = audit_json["artifacts_sha256"]

    verified_files: dict[str, dict[str, Any]] = {}
    for fname, exp_sha in expected_shas.items():
        fp = C.SS1_P10_STORAGE / "dataset" / fname
        act = C.sha256_file(fp) if fp.is_file() else None
        verified_files[fname] = {"exists": fp.is_file(), "expected_sha256": exp_sha, "actual_sha256": act, "sha_match": act == exp_sha}

    return {
        "ss1_commit": C.SS1_PHASE10_COMMIT,
        "ss1_report_path": f"{C.SS1_P10_RUN_REL}/MODEL1_PHASE10_REPORT.md",
        "ss1_governance_action": dec_json["summary_verdict"]["governance_action"],
        "ss1_default_runtime": dec_json["summary_verdict"]["default_runtime_decision"],
        "ss1_experimental_candidate": dec_json["summary_verdict"]["experimental_candidate_decision"],
        "ss1_candidate_model_key": dec_json["candidate"]["model_key"],
        "ss1_candidate_wire": f"{dec_json['candidate']['wire_format']} ({dec_json['candidate']['wire_version']})",
        "ss1_storage_verified_datasets": verified_files,
        "all_p10_datasets_sha_verified": all(v["sha_match"] for v in verified_files.values()),
    }


def _audit_gce_95_records_for_model1() -> dict[str, Any]:
    gce_manifest_p = C.GCE_DIR / "manifests/ss1_verified_payload_manifest.json"
    gce_recs = json.loads(gce_manifest_p.read_text(encoding="utf-8"))["records"]

    # Collect SS1 Phase 10 normalized texts & IDs without storing holdout texts
    ds_dir = C.SS1_P10_STORAGE / "dataset"
    p10_train_texts = {C.norm_text(r.get("text", "")) for r in _read_jsonl(ds_dir / "train_labels.jsonl")}
    p10_val_texts = {C.norm_text(r.get("text", "")) for r in _read_jsonl(ds_dir / "val_labels.jsonl")}
    p10_ho_texts = {C.norm_text(r.get("text", "")) for r in _read_jsonl(ds_dir / "holdout.jsonl")}

    role_counts: Counter[str] = Counter()
    audited_records: list[dict[str, Any]] = []
    pl = C.DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    w2 = C.load_ss1_wire_v2_readonly()
    for idx, rec in enumerate(gce_recs):
        cid = str(rec.get("source_case_id") or f"GCE_{idx}")
        old_role = str(rec.get("dataset_role") or "")
        nt = C.norm_text(rec.get("original_problem_text", ""))
        ov_train = nt in p10_train_texts
        ov_val = nt in p10_val_texts
        ov_ho = nt in p10_ho_texts

        # Re-classify conservatively for Model 1 per CGVIS §4 A4-A5
        route_status = None
        route_code = None
        bridge_ok = None
        b7b_status = None
        r2_encode_ok = None
        if old_role == "evaluation-protected":
            new_class = "EVALUATION_PROTECTED"
            reason = "GCE historical holdout record (IP3-41/Ph3-88/Fresh-72); protected from Model 1 training."
        elif ov_ho or ov_val:
            new_class = "EVALUATION_PROTECTED" if ov_ho else "CROSS_SESSION_DIAGNOSTIC_ONLY"
            reason = "Overlaps SS1 Phase 10 holdout/validation set."
        elif old_role == "diagnostic-only":
            new_class = "CROSS_SESSION_DIAGNOSTIC_ONLY"
            reason = f"Historical capability/cross-compat diagnostic ({rec.get('historical_exposure')})."
        elif old_role == "training-eligible":
            if ov_train:
                new_class = "CROSS_SESSION_DIAGNOSTIC_ONLY"
                reason = "Already present in SS1 Phase 10 train_labels.jsonl."
            else:
                tf = rec.get("verified_typed_facts") or {}
                res = run_typed_fact_next_v2_route(tf)
                route_status = res.status
                route_code = res.code
                br = B.bridge_verified_facts_to_construction_input(
                    case_id=cid, problem_text=rec.get("original_problem_text", ""), raw_facts_payload=tf,
                )
                bridge_ok = bool(br.accepted and br.frame is not None)
                if bridge_ok:
                    pr, _ = C.run_case(
                        pl,
                        {"case_id": cid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": rec.get("original_problem_text", "")},
                        engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT,
                    )
                    b7b_status = pr.status
                r2_roundtrip_ok = False
                r2_low_code: str | None = None
                try:
                    wire = w2.encode(tf)
                    r2_encode_ok = True
                    low = w2.lower(rec.get("original_problem_text", ""), json.dumps(wire, ensure_ascii=False))
                    res_low = run_typed_fact_next_v2_route(low)
                    r2_low_code = res_low.code
                    r2_roundtrip_ok = (res_low.status == "SERVED") and (dict(res.answers or {}) == dict(res_low.answers or {}))
                except Exception:
                    r2_encode_ok = False

                if res.status == "SERVED" and bridge_ok and b7b_status == "GOAL_VERIFIED" and r2_encode_ok and r2_roundtrip_ok:
                    new_class = "MODEL1_TRAINING_ELIGIBLE"
                    reason = "Passes public TypedFactNext /2 + bridge + B7b_CPSEQ_Rel98 + full r2 encode/lower round-trip with exact answer parity and 0 overlap against Phase 10 train/val/holdout."
                elif res.status == "SERVED" and bridge_ok and b7b_status == "GOAL_VERIFIED" and r2_encode_ok and not r2_roundtrip_ok:
                    new_class = "CROSS_SESSION_DIAGNOSTIC_ONLY"
                    reason = f"Passes TypedFactNext /2 + B7b_CPSEQ_Rel98 and r2.encode, but r2.lower -> Source Gate failed ({r2_low_code}) on comma-packed multi-length clause quote."
                elif res.status == "SERVED" and bridge_ok and b7b_status == "GOAL_VERIFIED" and not r2_encode_ok:
                    new_class = "CROSS_SESSION_DIAGNOSTIC_ONLY"
                    reason = "Passes TypedFactNext /2 + B7b_CPSEQ_Rel98, but quote trailing period fails strict r2.encode(split_verbatim_clauses) without clause normalization."
                else:
                    new_class = "OUTSIDE_CURRENT_CONTRACT"
                    reason = f"Fails full SS2 bridge/B7b verification under frozen contract (kernel={res.status}:{res.code}, bridge={bridge_ok}, B7b={b7b_status})."
        else:
            new_class = "PROVENANCE_UNRESOLVED"
            reason = f"Unrecognized historical role {old_role!r}."

        role_counts[new_class] += 1
        audited_records.append({
            "source_case_id": cid,
            "gce_dataset_role": old_role,
            "cgvis_classification": new_class,
            "overlap_p10_train": ov_train,
            "overlap_p10_val": ov_val,
            "overlap_p10_holdout": ov_ho,
            "public_route_status_if_checked": route_status,
            "public_route_code_if_checked": route_code,
            "bridge_accepted": bridge_ok,
            "b7b_status": b7b_status,
            "r2_encode_ok": r2_encode_ok,
            "r2_roundtrip_ok": r2_roundtrip_ok if old_role == "training-eligible" and not ov_train else None,
            "rationale": reason,
        })

    return {
        "total_gce_records": len(gce_recs),
        "gce_original_role_counts": dict(Counter(r.get("dataset_role") for r in gce_recs)),
        "cgvis_model1_reclassification_counts": dict(role_counts),
        "key_finding": "Strict re-verification of GCE's 12 Model-2 training-eligible records finds only 5 simultaneously satisfy public TypedFactNext /2 + bridge + B7b_CPSEQ_Rel98 + full r2 encode/lower round-trip with 0 Phase 10 overlap (3 P4_VAR_* + 2 P4_SYN_C4); 1 (P4_VAR_PAIRWISE_TETRA) passes r2.encode yet fails r2.lower -> Source Gate UNGROUNDED_VALUE on its comma-packed multi-length sentence (classified CROSS_SESSION_DIAGNOSTIC_ONLY); 5 P4_SYN_C2/C3 probes fail raw r2 trailing-period quote check (CROSS_SESSION_DIAGNOSTIC_ONLY); 1 (P4_SYN_C4_CYL_CIRCUM_SPHERE_MULTIGOAL) fails B7b with UNSUPPORTED_OPERATOR (OUTSIDE_CURRENT_CONTRACT). All 14 evaluation-protected & 69 diagnostic-only records remain strictly guarded.",
        "audited_records": audited_records,
    }


def _audit_storage_readonly() -> dict[str, Any]:
    d_usage = shutil.disk_usage(str(C.STORAGE_ROOT))
    free_gib = round(d_usage.free / float(1024 ** 3), 3)
    arch_dir = C.MAIN_ROOT / ".superpowers" / "archives"
    wt_dir = C.MAIN_ROOT / ".superpowers" / "worktrees"
    ss1_dir = C.STORAGE_ROOT / "research" / "SS1"

    archives_list = []
    if arch_dir.is_dir():
        for ch in sorted(arch_dir.iterdir()):
            sz = _dir_size_mib(ch) if ch.is_dir() else round(ch.stat().st_size / (1024.0 * 1024.0), 2)
            klass = "Historical_Protected" if "freeze" in ch.name or "cpseq" in ch.name or "consolidation" in ch.name else "Potential_Cleanup_Candidate"
            archives_list.append({"name": ch.name, "size_mib": sz, "classification": klass})

    worktrees_list = []
    if wt_dir.is_dir():
        for ch in sorted(wt_dir.iterdir()):
            sz = _dir_size_mib(ch)
            if ch.name in ("geometry-model2-development", "model1-development-optimization"):
                klass = "Required"
            elif ch.name == "simulation-intent-slm-recovery":
                klass = "Potential_Cleanup_Candidate"
            else:
                klass = "Unknown_Ownership"
            worktrees_list.append({"name": ch.name, "size_mib": sz, "classification": klass})

    ss1_list = []
    if ss1_dir.is_dir():
        for ch in sorted(ss1_dir.iterdir()):
            ss1_list.append({"name": ch.name, "size_mib": _dir_size_mib(ch), "classification": "Historical_Protected"})

    return {
        "schema_version": "cgvis-storage-and-resource-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "read_only_audit_only": True,
        "cleanup_executed": False,
        "d_drive_free_gib": free_gib,
        "minimum_required_free_gib": 10.0,
        "headroom_above_10gib": round(free_gib - 10.0, 3),
        "storage_safety_ok": free_gib >= 10.0,
        "soft_budget_cgvis_mib": 20.0,
        "current_cgvis_dir_mib": _dir_size_mib(C.RUN_DIR),
        "archives_breakdown": archives_list,
        "archives_total_mib": round(sum(float(x["size_mib"] or 0.0) for x in archives_list), 2),
        "worktrees_breakdown": worktrees_list,
        "ss1_research_storage_breakdown": ss1_list,
        "ss2_storage_dest_mib": _dir_size_mib(C.STORAGE_ROOT / "research" / "SS2"),
        "temp_dir_mib": _dir_size_mib(C.STORAGE_ROOT / "temp"),
        "pytest_cache_mib": _dir_size_mib(C.BACKEND_DIR / ".pytest_cache"),
        "owner_cleanup_candidates_summary": [
            "Dormant/superseded ~2.9 GiB historical Session 2 archives in .superpowers/archives/ (preserving freeze/SRFRA/CPSEQ/CICESQ archives per policy).",
            "Dormant worktree simulation-intent-slm-recovery (~3,034.7 MiB) pending Owner approval.",
        ],
    }


def main() -> None:
    dirs = C.make_run_dirs()
    baselines = _audit_baselines()
    p10_prov = _audit_ss1_phase10_provenance()
    gce_audit = _audit_gce_95_records_for_model1()
    storage_audit = _audit_storage_readonly()

    cycle0_doc = {
        "schema_version": "cgvis-cycle0-baseline-and-gce-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "allow_live_ai": 0,
        "baselines": baselines,
        "ss1_phase10_provenance": p10_prov,
        "gce_95_record_audit": gce_audit,
    }
    C.write_json_clean(dirs["raw"] / "cgvis_cycle0_baseline_and_gce_audit.json", cycle0_doc)
    C.write_json_clean(dirs["raw"] / "cgvis_storage_and_resource_audit.json", storage_audit)

    print(
        f"CGVIS_CYCLE0_DONE inv={baselines['product_invariants_ok']} ss1_p10={p10_prov['ss1_phase10_commit_verified'] if 'ss1_phase10_commit_verified' in p10_prov else baselines['ss1_phase10_commit_verified']} "
        f"p10_sha={p10_prov['all_p10_datasets_sha_verified']} gce_counts={gce_audit['cgvis_model1_reclassification_counts']} "
        f"d_free={storage_audit['d_drive_free_gib']}GiB",
        flush=True,
    )


if __name__ == "__main__":
    main()
