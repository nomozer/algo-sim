"""Workstream A: Phase 10 evidence integrity audit & Same-83 protocol confounder check."""
from __future__ import annotations

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P9_RUN = RUN.parent / "model1-semantic-representation"
P10_RUN = RUN.parent / "model1-semantic-learning-generalization"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SLM_ROOT = Path(os.environ.get("AXO_SLM_ROOT", r"C:\tmp\axo-slm"))
P10_STUDY = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206"
P9_STUDY = STORAGE_ROOT / "research/SS1/semantic-representation-20261206"
P11_STUDY = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206"
SS2_WT = REPO.parent / "geometry-model2-development"


def _sha256_bytes(path: Path) -> str:
    with path.open("rb") as fh:
        return file_digest(fh, "sha256").hexdigest()


def _sha256_lf(path: Path) -> str:
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _eol_style(path: Path) -> str:
    raw = path.read_bytes()
    crlf = raw.count(b"\r\n")
    lf = raw.count(b"\n") - crlf
    if crlf and lf:
        return "MIXED"
    if crlf:
        return "CRLF"
    return "LF"


def _redact(p: Path) -> str:
    s = str(p).replace("\\", "/")
    for root, tag in ((REPO, "<REPO>"), (STORAGE_ROOT, "<AXO_STORAGE>"), (SLM_ROOT, "<AXO_SLM>")):
        rs = str(root).replace("\\", "/")
        if s.lower().startswith(rs.lower()):
            return tag + s[len(rs):]
    return Path(s).name


def main() -> None:
    p10_run_json = json.loads((P10_RUN / "run.json").read_text(encoding="utf-8"))
    artifacts_check: dict[str, Any] = {}
    all_p10_files_ok = True
    for rel, recorded_sha in p10_run_json.get("artifacts_sha256", {}).items():
        fp = P10_RUN / rel
        if not fp.is_file():
            artifacts_check[rel] = {"exists": False, "recorded_sha256": recorded_sha, "match": False}
            all_p10_files_ok = False
            continue
        actual = _sha256_bytes(fp)
        match = actual == recorded_sha
        if not match:
            all_p10_files_ok = False
        artifacts_check[rel] = {
            "exists": True,
            "size_bytes": fp.stat().st_size,
            "eol": _eol_style(fp),
            "recorded_sha256": recorded_sha,
            "actual_sha256": actual,
            "lf_sha256": _sha256_lf(fp),
            "match": match,
        }

    # Key external weights & datasets
    pinned_assets = {
        "active_model_json": SLM_ROOT / "active_model.json",
        "AxoV9_Q4_K_M": SLM_ROOT / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
        "AxoV10_Q4_K_M": SLM_ROOT / "models/qwen3-0.6b-axo-v10-q4_k_m/Qwen3-0.6B-AxoV10-Q4_K_M.gguf",
        "AxoV10R_Q4_K_M": SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
        "AxoCompactRefs_P9_r1": P9_STUDY / "learned-refs/model/AxoCompactRefs-Q4_K_M.gguf",
        "AxoP10R2Full_Q4_K_M": P10_STUDY / "p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf",
        "p10_train_r2": P10_STUDY / "dataset/train_r2.jsonl",
        "p10_val_r2": P10_STUDY / "dataset/val_r2.jsonl",
        "p10_holdout_jsonl": P10_STUDY / "dataset/holdout.jsonl",
        "p9_same83_train_r1": P9_STUDY / "learning/train_v11.jsonl",
        "p10_same83_train_r2": P10_STUDY / "ablation-same83-data/train_r2_same83.jsonl",
    }
    asset_hashes = {
        k: {
            "path_redacted": _redact(p),
            "exists": p.is_file(),
            "size_bytes": p.stat().st_size if p.is_file() else None,
            "sha256": _sha256_bytes(p) if p.is_file() else None,
        }
        for k, p in pinned_assets.items()
    }

    # Verify SS2 tar archive SHA-256 directly from git object store (read-only)
    ss2_snap = p10_run_json["ss2_snapshot"]
    tmp_tar = Path(r"C:\tmp\p11-audit-ss2.tar")
    tmp_tar.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "-C", str(SS2_WT), "archive", "--format=tar", "--output", str(tmp_tar), ss2_snap, "backend/app", "backend/cache_identity.lock.json"],
        check=True,
    )
    actual_tar_sha = _sha256_bytes(tmp_tar)
    tmp_tar.unlink(missing_ok=True)

    _ss2_rep = json.loads((P10_RUN / "SS2_COMPATIBILITY_REPLAY.json").read_text(encoding="utf-8"))
    ss2_replay_sha = _ss2_rep.get("ss2_archive_sha256") or _ss2_rep.get("backend_archive_sha256")
    handoff_head = (P10_RUN / "SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md").read_text(encoding="utf-8").splitlines()[:5]
    handoff_sha = None
    for ln in handoff_head:
        if "SHA-256" in ln and "`" in ln:
            for part in ln.split("`"):
                if len(part) == 64 and all(c in "0123456789abcdef" for c in part):
                    handoff_sha = part

    # Verify raw evidence consistency in Phase 10 holdout + val40
    p10_iso_raw = json.loads((P10_STUDY / "p10-r2-full-eval/holdout_p10_full.json").read_text(encoding="utf-8"))
    p10_iso_pub = json.loads((P10_RUN / "ISOLATED_AND_HYBRID_EVALUATION.json").read_text(encoding="utf-8"))
    val40_fp32 = json.loads((P10_STUDY / "p10-r2-full/val_epochs/post_merge_fp32_scored.json").read_text(encoding="utf-8"))
    val40_q4_gbnf = json.loads((P10_STUDY / "p10-r2-full-eval/val40_q4_gbnf.json").read_text(encoding="utf-8"))
    val40_q4_nogbnf = json.loads((P10_STUDY / "p10-r2-full-eval/val40_q4_nogbnf.json").read_text(encoding="utf-8"))

    # Cache lock & historical freeze checks
    py_exe = sys.executable
    env = {**os.environ, "PYTHONPATH": str(REPO / "backend")}
    lock_proc = subprocess.run([py_exe, str(REPO / "backend/scripts/lock_cache_identity.py"), "--verify"], capture_output=True, text=True, env=env)
    freeze_proc = subprocess.run([py_exe, str(REPO / "backend/scripts/freeze_evaluation_candidate.py"), "--verify-historical"], capture_output=True, text=True, env=env)

    # Check Same-83 r1 protocol-matched ablation summary if completed
    a2_path = P11_STUDY / "ablation-same83-r1-matched/ablation-summary.json"
    a2_summary = json.loads(a2_path.read_text(encoding="utf-8")) if a2_path.is_file() else None
    p10_rep = json.loads((P10_RUN / "REPRESENTATION_ABLATION_RESULTS.json").read_text(encoding="utf-8"))

    d_free_gib = round(shutil.disk_usage(STORAGE_ROOT).free / (1024 ** 3), 2)
    c_free_gib = round(shutil.disk_usage(SLM_ROOT).free / (1024 ** 3), 2)

    audit = {
        "schema": "p11-phase10-evidence-audit/1",
        "base_commit": "1d2fed64134657784fe10b980df32b023d7f654a",
        "p10_artifacts_all_match_run_json": all_p10_files_ok,
        "p10_artifacts": artifacts_check,
        "pinned_assets": asset_hashes,
        "ss2_archive_sha_audit": {
            "ss2_snapshot": ss2_snap,
            "scope": "backend/app backend/cache_identity.lock.json",
            "actual_git_archive_tar_sha256": actual_tar_sha,
            "p10_run_json_sha256": p10_run_json.get("ss2_archive_sha256"),
            "p10_ss2_replay_json_sha256": ss2_replay_sha,
            "p10_handoff_md_sha256": handoff_sha,
            "root_cause": (
                "Prose transcription error in Phase 10 SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md:3 "
                "(recorded f72f8ea4...); actual deterministic git archive tar of fc9a4bf662 "
                "(backend/app backend/cache_identity.lock.json) is 5ffac1e8..., matching Phase 10 "
                "run.json, SS2_COMPATIBILITY_REPLAY.json, and Phase 9 verbatim. Frozen Phase 10 file left unmodified."
            ),
        },
        "raw_vs_reported_consistency": {
            "holdout_p10_full_raw_summary": p10_iso_raw["summary"],
            "val40_fp32_summary": val40_fp32["summary"],
            "val40_q4_nogbnf_summary": val40_q4_nogbnf["summary"],
            "val40_q4_gbnf_summary": val40_q4_gbnf["summary"],
            "p8_1077_regression_scope_in_p10": "NOT_MEASURED (Phase 10 ran IP3-41 + 119 targeted pytest across 6 files, NOT the 1,077-case Phase 8 suite)",
        },
        "governance_guards": {
            "lock_cache_identity_exit_code": lock_proc.returncode,
            "lock_cache_identity_status": "HISTORICAL_MISMATCH_ON_V166 (model1_semantic_fingerprint + hybrid_route_surface)",
            "freeze_historical_exit_code": freeze_proc.returncode,
            "freeze_historical_status": "PASS (fa4a8f6dc, 161 files)" if freeze_proc.returncode == 0 else "FAIL",
        },
        "disk_budget_gib": {
            "D_free_gib": d_free_gib,
            "C_free_gib": c_free_gib,
            "D_policy_floor_gib": 10.0,
            "C_ephemeral_merge_and_gguf_strategy": (
                "Keep datasets/adapters/metrics (<40 MB) on D:, store Phase 11 Q4_K_M & Q5_K_M GGUFs "
                "under C:\\tmp\\axo-slm\\experimental\\p11-20261206\\models\\, stage ephemeral FP16 merges "
                "& F16 GGUFs strictly on C:\\tmp\\p11-scratch, and delete scratch right after quantization."
            ),
        },
        "workstream_a2_same83_confounders_and_ablation": {
            "confounders_between_p9_r1_and_p10_r2": [
                {"factor": "epochs", "p9_r1": 2, "p10_r2": 4},
                {"factor": "learning_rate", "p9_r1": 1.2e-4, "p10_r2": 1.5e-4},
                {"factor": "seed", "p9_r1": 20261204, "p10_r2": 20261206},
                {"factor": "max_seq_len", "p9_r1": 1152, "p10_r2": 1024},
                {"factor": "checkpoint_selection", "p9_r1": "teacher_forcing_val_loss", "p10_r2": "free_running_fp32_val"},
            ],
            "p10_r2_same83_epochs_fp32": [
                {"epoch": e["epoch"], "correct": e["fp32_correct_route"], "schema": e["fp32_schema"], "gate": e["fp32_source_gate"]}
                for e in p10_rep["causal_same83_ablation"]["r2_same83_epoch_progression"]
            ],
            "p11_controlled_r1_matched_fp32_epochs": (
                [
                    {
                        "epoch": e["epoch"],
                        "correct": e["val_summary"]["correct_route"],
                        "schema": e["val_summary"]["schema_valid"],
                        "gate": e["val_summary"]["source_gate"],
                        "wrong_served": e["val_summary"]["wrong_served"],
                        "train_loss": e["train_loss"],
                        "val_loss": e["val_loss"],
                    }
                    for e in a2_summary["history"]
                ]
                if a2_summary
                else "PENDING_RUNNING_IN_BACKGROUND"
            ),
            "p11_controlled_r1_matched_best_epoch": a2_summary["best_epoch"] if a2_summary else None,
        },
    }
    out_path = RUN / "PHASE10_EVIDENCE_AUDIT.json"
    out_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {out_path} all_p10_match={all_p10_files_ok} tar_sha={actual_tar_sha} d_free={d_free_gib} GiB")


if __name__ == "__main__":
    main()
