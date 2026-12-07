"""Step 1: Verify Phase 11 baseline, model identities, and safely reclaim eligible unregistered post-2026-12-05 SS1 scratch."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN_P11 = REPO / "docs/evaluation/geometry/runs/model1-semantic-reliability-hybrid"
RUN_P12 = Path(__file__).resolve().parents[1]
SS2_WT = REPO.parent / "geometry-model2-development"
STORAGE_ROOT = Path(r"D:\Documents\axo-storage")
SLM_ROOT = Path(r"C:\tmp\axo-slm")


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def collect_baseline() -> dict[str, Any]:
    iso = json.loads((RUN_P11 / "ISOLATED_AND_HYBRID_EVALUATION.json").read_text(encoding="utf-8"))
    ss2 = json.loads((RUN_P11 / "SS2_COMPATIBILITY_REPLAY.json").read_text(encoding="utf-8"))
    lnx = json.loads((RUN_P11 / "LINUX_4C4G_QUALIFICATION.json").read_text(encoding="utf-8"))
    dec = json.loads((RUN_P11 / "CANDIDATE_SELECTION_DECISION.json").read_text(encoding="utf-8"))
    rdy = json.loads((RUN_P11 / "INTEGRATED_READINESS_AND_BLOCKERS.json").read_text(encoding="utf-8"))

    l100 = iso["locked_p11_holdout_100"]
    p11h = l100["p11_hybrid_prod"]
    p11i = l100["p11_selected_isolated"]

    manifest = json.loads((STORAGE_ROOT / "storage-manifest.json").read_text(encoding="utf-8"))
    cache_lock = json.loads((REPO / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    active_model = json.loads((SLM_ROOT / "active_model.json").read_text(encoding="utf-8"))

    return {
        "schema": "p12-baseline-and-phase11-audit/1",
        "verified_environment": {
            "ss1_branch": subprocess.check_output(["git", "-C", str(REPO), "branch", "--show-current"], text=True).strip(),
            "ss1_head": subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip(),
            "ss1_clean": not bool(subprocess.check_output(["git", "-C", str(REPO), "status", "--short"], text=True).strip()),
            "ss2_branch": subprocess.check_output(["git", "-C", str(SS2_WT), "branch", "--show-current"], text=True).strip(),
            "ss2_head": subprocess.check_output(["git", "-C", str(SS2_WT), "rev-parse", "HEAD"], text=True).strip(),
            "ss2_clean": not bool(subprocess.check_output(["git", "-C", str(SS2_WT), "status", "--short"], text=True).strip()),
            "disk_free_before_cleanup_gib": {d: round(shutil.disk_usage(d + "\\").free / (1024**3), 3) for d in ("C:", "D:")},
            "storage_manifest_registry_revision": manifest.get("registry_revision"),
            "cache_identity_lock": cache_lock,
            "other_session_ports_untouched": {
                "3000": "PID 14900 (static_proxy_server.mjs in session 3ba1bc28)",
                "8000": "PID 2548 (uvicorn app.main:app in session 3ba1bc28)",
            },
        },
        "verified_model_identities": {
            "active_model_json_sha256": _sha256(SLM_ROOT / "active_model.json"),
            "active_model_json": active_model,
            "AxoV9_Q4_K_M": _sha256(SLM_ROOT / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf"),
            "AxoV10R_Q4_K_M": _sha256(SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"),
            "AxoP10R2Full_Q4_K_M": _sha256(STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf"),
            "AxoP11R2Mixed_Q5_K_M": _sha256(SLM_ROOT / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf"),
        },
        "phase11_verified_metrics": {
            "hybrid_holdout": f"{p11h['summary']['correct']}/{p11h['summary']['n']}",
            "hybrid_strict_correctness": f"{p11h['summary']['correct_strict_refusal']}/{p11h['summary']['n']}",
            "isolated_model1": f"{p11i['summary']['correct_route']}/{p11i['summary']['n']}",
            "positive_hybrid": f"{p11h['summary']['positive_correct']}/{p11h['summary']['n_positive']}",
            "positive_isolated": f"{p11i['summary']['positive_correct']}/{p11i['summary']['n_positive']}",
            "negative_correctness": f"{p11h['summary']['negative_correct']}/{p11h['summary']['n_negative']}",
            "strict_negative_refusal": f"{p11h['summary']['negative_strict_refusal']}/{p11h['summary']['n_negative']}",
            "safe_negative_refusal": "25/25 (0 wrong-served)",
            "s1_language": f"{p11h['by_stratum']['S1_language']['correct']}/{p11h['by_stratum']['S1_language']['n']}",
            "s2_compositional": f"{p11h['by_stratum']['S2_compositional']['correct']}/{p11h['by_stratum']['S2_compositional']['n']}",
            "s3_unseen_host_goal": f"{p11h['by_stratum']['S3_unseen_host_goal']['correct']}/{p11h['by_stratum']['S3_unseen_host_goal']['n']}",
            "s4_hard_negative": f"{p11h['by_stratum']['S4_hard_negative']['correct']}/{p11h['by_stratum']['S4_hard_negative']['n']}",
            "curved_circumscribed_cases": "24/26",
            "wrong_served": p11h["summary"]["wrong_served"],
            "hybrid_latency_p50_ms": p11h["summary"]["p50_ms"],
            "hybrid_latency_p95_ms": p11h["summary"]["p95_ms"],
            "ss2_self_generated_replay": f"{ss2['summary']['p11_m1_self_generated']['dc_equivalent']}/{ss2['summary']['p11_m1_self_generated']['tested']}",
            "linux_4c4g_peak_memory_mib": lnx["arms"]["p11_hybrid"]["resources"]["cgroup_peak_mib"],
        },
        "phase11_distinctions_and_governance": {
            "benchmark_vs_strict_note": (
                "94/100 (benchmark correctness) accepts non-specific safe refusals (e.g. WIRE_V2_REJECTED on 3 S4 cases plus 18 exact reason refusals = 22/25 + 4 non-exact), "
                "whereas 90/100 (strict semantic correctness) counts only exact refusal reasons on negatives (18/25); 25/25 negatives were safely refused (0 wrong-served). "
                "Notice: when Phase 12 uses Phase 11's 100-case holdout for root-cause diagnostics, it is reclassified as EXPOSED_DIAGNOSTIC_DEVELOPMENT."
            ),
            "phase11_limitations_audited": [
                "1. IP3-41 (41/41) in Phase 11 was measured on preserved AxoV10-R post-edit, NOT directly on AxoP11R2Mixed-Q5_K_M.",
                "2. 13 longer legacy suites (D-144, lfa_nf_12, Prospective-28, SLM_V9_UNSEEN_40_STRATIFIED, SLM_V9_UNSEEN_110_REMAINDER, LFCA-120, LFCA-80, IP-3_188, Stress_11_Clauses, Model1-Gen-Invariance-64, Fresh-72, Phase3-88, Phase4-60) were NOT_MEASURED in Phase 11.",
                "3. Formal L6 student-construction-bundle/1 was NOT_MEASURED.",
                "4. Full T3 post-SS2 merge was NOT_MEASURED.",
                "5. Independent H-1 Validation was NOT_MEASURED.",
                "6. SS2 compatibility was tested only on historical snapshot fc9a4bf662 prior to verified SS2 UCP commit 9a7c73c5e.",
                "7. Live interactive Chromium browser E2E execution of P11 Q5 + P11-Hybrid + Scene3D was NOT_MEASURED.",
                "8. 7 legacy midpoint_construction cases (6 P9 + 1 P10) remained MISSING_GOAL in SS2 Dynamic Construction.",
                "9. score_predictions_p11.py r2 scorer was incompatible with isolated V10 (ValueError: Unsupported wire_mode='v10').",
            ],
            "governance_flags_from_p11": rdy["governance_flags"],
            "historical_retirement_vs_p11_production": (
                "HYBRID_DEFAULT_CUTOVER_COMPLETE=YES and LEGACY_EXECUTION_RETIRED=YES refer to the 2026-11-04 Hybrid /4 architecture cutover and 2026-12-01 local-native default AxoV10-R + P8-S. "
                "They do NOT mean P11 Q5 is in production; active_model.json remains untouched and Phase 11 OPTION_A is strictly an opt-in trial recommendation pending OWNER_REVIEW."
            ),
            "phase11_option_a_scope": dec["decision_label"],
        },
    }


def reclaim_and_audit_storage(execute_reclaim: bool) -> dict[str, Any]:
    disk_before = {d: round(shutil.disk_usage(d + "\\").free / (1024**3), 3) for d in ("C:", "D:")}

    preserved_comparators = {
        "AxoV9_Q4_K_M": {"path": "<AXO_SLM>/models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf", "class": "PROTECTED", "sha256": _sha256(SLM_ROOT / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf")},
        "AxoV10R_Q4_K_M": {"path": "<AXO_SLM>/models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf", "class": "PROTECTED", "sha256": _sha256(SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf")},
        "AxoCompactRefs_P9_r1_Q4_K_M": {"path": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/model/AxoCompactRefs-Q4_K_M.gguf", "class": "RESEARCH_COMPARATOR", "sha256": _sha256(STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/model/AxoCompactRefs-Q4_K_M.gguf")},
        "AxoCompactRefs_P9_r1_best_adapter": {"path": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/best/adapter_model.safetensors", "class": "RESEARCH_COMPARATOR", "sha256": _sha256(STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/best/adapter_model.safetensors")},
        "AxoP10R2Full_Q4_K_M": {"path": "<AXO_STORAGE>/research/SS1/semantic-learning-generalization-20261206/p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf", "class": "RESEARCH_COMPARATOR", "sha256": _sha256(STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf")},
        "AxoP10R2Same83_Q4_K_M": {"path": "<AXO_STORAGE>/research/SS1/semantic-learning-generalization-20261206/ablation-same83/model/AxoP10R2Same83-Q4_K_M.gguf", "class": "RESEARCH_COMPARATOR", "sha256": _sha256(STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/ablation-same83/model/AxoP10R2Same83-Q4_K_M.gguf")},
        "AxoP11R2Mixed_Q5_K_M": {"path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf", "class": "ACTIVE", "sha256": _sha256(SLM_ROOT / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf")},
        "AxoP11R2Mixed_Q4_K_M": {"path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q4_k_m/AxoP11R2Mixed-Q4_K_M.gguf", "class": "RESEARCH_COMPARATOR", "sha256": _sha256(SLM_ROOT / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q4_k_m/AxoP11R2Mixed-Q4_K_M.gguf")},
        "AxoP11R2Mixed_best_adapter": {"path": "<AXO_STORAGE>/research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/best/adapter_model.safetensors", "class": "REUSABLE", "sha256": _sha256(STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/best/adapter_model.safetensors")},
    }

    reclaim_candidates = [
        {
            "id": "REC-01_p9_merged_hf_fp16",
            "path": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/merged_hf",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/merged_hf",
            "class": "REGENERABLE",
            "reason": "Unregistered post-2026-12-05 intermediate FP16 merge (~1.12 GiB); reproducible from base_hf + AxoCompactRefs best/ adapter; P9 GGUF & best adapter preserved.",
        },
        {
            "id": "REC-02_p9_adapter_root_trainer_state",
            "path": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/trainer_state.pt",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/trainer_state.pt",
            "class": "SAFE_DELETE",
            "reason": "Completed Phase 9 optimizer state (~77 MiB), not needed for inference or best LoRA reproducibility.",
        },
        {
            "id": "REC-03_p9_adapter_epoch_1_nonbest",
            "path": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_1",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_1",
            "class": "SAFE_DELETE",
            "reason": "Non-selected Epoch 1 checkpoint/optimizer state (~116 MiB); Epoch 2/best preserved.",
        },
        {
            "id": "REC-04_p9_adapter_epoch2_trainer_state",
            "path": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_2/trainer_state.pt",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_2/trainer_state.pt",
            "class": "SAFE_DELETE",
            "reason": "Obsolete optimizer state (~77 MiB) alongside identical best/adapter_model.safetensors.",
        },
        {
            "id": "REC-05_p9_adapter_best_trainer_state",
            "path": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/best/trainer_state.pt",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/best/trainer_state.pt",
            "class": "SAFE_DELETE",
            "reason": "Obsolete optimizer state (~77 MiB); best/adapter_model.safetensors & training logs preserved.",
        },
        {
            "id": "REC-06_p11_adapter_trainer_state",
            "path": STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/trainer_state.pt",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/trainer_state.pt",
            "class": "SAFE_DELETE",
            "reason": "Completed Phase 11 Run 1 optimizer state (~77 MiB); best/adapter_model.safetensors preserved.",
        },
        {
            "id": "REC-07_p10_tmp_gbnf_smoke",
            "path": STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/tmp_gbnf_smoke",
            "redacted": "<AXO_STORAGE>/research/SS1/semantic-learning-generalization-20261206/tmp_gbnf_smoke",
            "class": "SAFE_DELETE",
            "reason": "Completed temporary GBNF smoke dir.",
        },
    ]

    reclaimed_records = []
    total_reclaimed_bytes = 0
    for item in reclaim_candidates:
        p = item["path"]
        exists = p.exists()
        sz = _dir_bytes(p)
        action = "DRY_RUN"
        if exists and execute_reclaim:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            action = "DELETED"
            total_reclaimed_bytes += sz
        elif not exists:
            action = "ALREADY_ABSENT"
        reclaimed_records.append({
            "id": item["id"],
            "path": item["redacted"],
            "class": item["class"],
            "bytes": sz,
            "mib": round(sz / (1024**2), 2),
            "action": action,
            "reason": item["reason"],
        })

    # Re-verify preserved hashes didn't move
    preserved_after = {k: {**v, "post_sha256": _sha256(Path(str(v["path"]).replace("<AXO_SLM>", str(SLM_ROOT)).replace("<AXO_STORAGE>", str(STORAGE_ROOT))))} for k, v in preserved_comparators.items()}
    for k, v in preserved_after.items():
        assert v["sha256"] and v["sha256"] == v["post_sha256"], f"Preserved hash mismatch for {k}"

    disk_after = {d: round(shutil.disk_usage(d + "\\").free / (1024**3), 3) for d in ("C:", "D:")}
    return {
        "schema": "p12-storage-lifecycle-audit/1",
        "manifest_registry_revision": 7,
        "manifest_protected_untouched": [
            "MODEL-STORAGE-01 (<AXO_SLM> base/models/active_model.json)",
            "SS1-01..SS1-04 (2026-12-04/05 DENY manifest assets)",
            "SS2-OUTPUT-DEST & SS2-ARCHIVES",
            "EVIDENCE-01 & OCR-WT02-ASSETS & EVAL-DOCS",
            "MANAGED-TEMP/wt-product-completion (owned by active session 3ba1bc28)",
        ],
        "classification_summary": {
            "ACTIVE": ["WT-03 SS1 worktree", "AxoP11R2Mixed-Q5_K_M.gguf", "active_model.json"],
            "PROTECTED": ["WT-MAIN", "WT-01 (SS2)", "AxoV9", "AxoV10-R", "Candidate 166 lock", "SS1-01..04", "H-1"],
            "RESEARCH_COMPARATOR": ["AxoCompactRefs (P9 r1 GGUF + best adapter)", "AxoP10R2Full (P10 Q4)", "AxoP10R2Same83", "AxoP11R2Mixed-Q4_K_M"],
            "REUSABLE": ["AxoP11R2Mixed best/ adapter", "P10/P11 datasets"],
            "REGENERABLE": ["P9 learned-refs/merged_hf"],
            "SAFE_DELETE": ["Obsolete trainer_state.pt optimizer dumps", "P9 epoch_1 non-best", "tmp_gbnf_smoke", "transient __pycache__ / scratch"],
            "UNKNOWN": ["None touched"],
        },
        "reclaimed_items": reclaimed_records,
        "total_reclaimed_bytes": total_reclaimed_bytes,
        "total_reclaimed_gib": round(total_reclaimed_bytes / (1024**3), 3),
        "disk_free_before_gib": disk_before,
        "disk_free_after_phase1_gib": disk_after,
        "preserved_comparators_verified": preserved_after,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reclaim", action="store_true")
    args = ap.parse_args()
    RUN_P12.mkdir(parents=True, exist_ok=True)
    (RUN_P12 / "inputs").mkdir(exist_ok=True)
    (RUN_P12 / "tools").mkdir(exist_ok=True)
    (RUN_P12 / "screenshots").mkdir(exist_ok=True)
    base = collect_baseline()
    (RUN_P12 / "BASELINE_AND_PHASE11_AUDIT.json").write_text(json.dumps(base, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    st = reclaim_and_audit_storage(execute_reclaim=args.reclaim)
    (RUN_P12 / "STORAGE_LIFECYCLE_AUDIT.json").write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"reclaimed_gib": st["total_reclaimed_gib"], "disk_after": st["disk_free_after_phase1_gib"], "ss1_head": base["verified_environment"]["ss1_head"]}, indent=2))


if __name__ == "__main__":
    main()
